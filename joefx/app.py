"""Private loopback API. Browser sessions and native bridge authority are separate."""
import asyncio
from contextlib import asynccontextmanager, suppress
import io
import logging
import os
from pathlib import Path
import secrets
import time
from typing import Annotated, Literal
import zipfile

from fastapi import FastAPI, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from .core import RiskPolicy
from .models import AckRequest, AgentRequest, ArmRequest, AutomationRequest, BacktestRequest, CalendarImport, DatasetRequest, EmergencyReset, ForecastEvaluateRequest, ForecastRequest, MarketImport, MarketSample, NewsRequest, PaperReset, ScanRequest, SizeRequest, Snapshot
from .events import stream_events
from .service import Conflict, Service

logger=logging.getLogger('joefx')
ROOT=Path(__file__).resolve().parent.parent
MAX_BODY=2_000_000
ORIGINS={'http://127.0.0.1:8765','http://localhost:8765'}
HOSTS={'127.0.0.1:8765','localhost:8765','127.0.0.1','localhost'}
# Hosted research demo (Vercel; entered only from main.py). Nothing on the other
# end of these paths exists there: no terminal, no order authority, no background
# work and no long-lived connections. They are refused before any handler or
# bridge-key check runs.
HOSTED_REFUSED=('/api/bridge/','/api/integration/','/api/market/use-terminal','/api/automation','/api/stream')
HOSTED_REFUSAL=('Not available in the hosted research demo: it has no terminal connection, no order '
                'authority and no background work. Run JoeFX on your own computer for this.')


class LocalSecurity:
    def __init__(self,app,service,testing=False,hosted=False):
        self.app=app; self.service=service; self.testing=testing; self.hosted=hosted; self.sessions={}

    async def __call__(self,scope,receive,send):
        if scope['type']!='http':
            await self.app(scope,receive,send); return
        pairs=scope.get('headers',[]); headers={k.decode('latin1').lower():v.decode('latin1') for k,v in pairs}
        async def respond(status,detail):
            await JSONResponse({'detail':detail},status_code=status)(scope,receive,secure_send)
        async def secure_send(message):
            if message['type']=='http.response.start':
                message['headers']=list(message.get('headers',[]))+[
                    (b'content-security-policy',b"default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"),
                    (b'x-content-type-options',b'nosniff'),(b'x-frame-options',b'DENY'),
                    (b'referrer-policy',b'no-referrer'),(b'cache-control',b'no-store'),
                    (b'permissions-policy',b'camera=(), microphone=(), geolocation=()')]
            await send(message)
        host=headers.get('host','').lower()
        if sum(k.lower()==b'host' for k,v in pairs)!=1 or (not host if self.hosted else host not in HOSTS):
            if self.hosted:logger.warning('Hosted request refused: missing or repeated Host header')
            await respond(400,'Host must be the local JoeFX address'); return
        client=(scope.get('client') or ('',0))[0]
        if not self.testing and not self.hosted and client not in ('127.0.0.1','::1'):
            await respond(403,'JoeFX accepts local clients only'); return
        # Hosted: the platform routes by Host, so the guard that matters is same-origin.
        origin=headers.get('origin')
        if origin is not None and origin not in ({f'https://{host}',f'http://{host}'} if self.hosted else ORIGINS):
            if self.hosted:logger.warning('Hosted request refused: origin %r does not match host %r',origin[:200],host[:200])
            await respond(403,'Origin is not allowed'); return
        path=scope['path']; api=path.startswith('/api/')
        # A hosted link opened from chat, GitHub or Vercel's login redirect is a cross-site
        # top-level navigation: it may load the page and its assets, never the API.
        navigation=self.hosted and scope['method'] in ('GET','HEAD') and not api
        if headers.get('sec-fetch-site')=='cross-site' and not navigation:
            await respond(403,'Cross-site access is not allowed'); return
        try:
            length=int(headers.get('content-length','0'))
            if length<0:raise ValueError
        except ValueError:
            await respond(400,'Invalid content length'); return
        if length>MAX_BODY:
            await respond(413,'Request body exceeds 2 MB'); return
        if self.hosted and path.startswith(HOSTED_REFUSED):
            await respond(403,HOSTED_REFUSAL); return
        if path.startswith('/api/bridge/'):
            provided=headers.get('x-joefx-bridge-key','')
            if not provided or not secrets.compare_digest(provided.encode('utf-8'),self.service.store.bridge_key.encode('ascii')):
                await respond(401,'Native bridge key required'); return
        elif api and path not in ('/api/health','/api/bootstrap'):
            cookie=headers.get('cookie','')
            values={part.partition('=')[0].strip():part.partition('=')[2].strip() for part in cookie.split(';') if '=' in part}
            session=self.sessions.get(values.get('joefx_session',''))
            if not session or session['expires']<time.monotonic():
                await respond(401,'Local browser session required; reload JoeFX'); return
            if scope['method'] not in ('GET','HEAD') and not secrets.compare_digest(headers.get('x-csrf-token','').encode('utf-8'),session['csrf'].encode('ascii')):
                await respond(403,'Valid CSRF token required'); return
        # Bounded buffering before JSON parsing also handles chunked requests.
        if scope['method'] not in ('GET','HEAD'):
            body=bytearray()
            while True:
                message=await receive()
                if message['type']=='http.disconnect':return
                body.extend(message.get('body',b''))
                if len(body)>MAX_BODY:
                    await respond(413,'Request body exceeds 2 MB'); return
                if not message.get('more_body',False):break
            delivered=False
            original_receive=receive
            async def buffered_receive():
                nonlocal delivered
                if not delivered:
                    delivered=True; return {'type':'http.request','body':bytes(body),'more_body':False}
                return await original_receive()
            receive=buffered_receive
        scope.setdefault('state',{})['local_security']=self
        await self.app(scope,receive,secure_send)

    def bootstrap(self,existing=None):
        """Return (session, csrf). Reuse a still-valid session so tabs share one token.

        Minting a new session per tab overwrote the shared cookie, so every older
        tab's actions (including the emergency stop) failed CSRF validation.
        """
        now=time.monotonic()
        self.sessions={k:v for k,v in self.sessions.items() if v['expires']>now}
        if existing and existing in self.sessions:
            self.sessions[existing]['expires']=now+8*3600
            return existing,self.sessions[existing]['csrf']
        if len(self.sessions)>=128:
            self.sessions.pop(next(iter(self.sessions)))
        session=secrets.token_urlsafe(32); csrf=secrets.token_urlsafe(32)
        self.sessions[session]={'csrf':csrf,'expires':now+8*3600}
        return session,csrf


async def automation_tick(service):
    """One paper-replay tick. Never lets an exception end the loop.

    Previously a failure inside the except-handler itself (for example a
    locked database while switching automation off) escaped and silently
    killed the background task until restart, with no log entry.
    """
    try:
        await asyncio.to_thread(service.paper_step,True)
    except Exception:
        # A loop failure halts automation rather than being retried blindly.
        logger.exception('Paper replay step failed; switching paper automation off')
        try:
            await asyncio.to_thread(service.automation,False)
        except Exception:
            logger.exception('Could not switch paper automation off; will retry next tick')


def create_app(data_dir=None,testing=False,hosted=False):
    """Build the app. hosted=True is the research-only Vercel demo and is passed only by main.py."""
    service=Service(data_dir or os.environ.get('JOEFX_DATA_DIR') or ROOT/'.runtime')
    @asynccontextmanager
    async def lifespan(app):
        async def automation_loop():
            while True:
                await asyncio.sleep(2)
                await automation_tick(service)
        task=None if testing or hosted else asyncio.create_task(automation_loop())
        app.state.automation_task=task
        yield
        service.events.close()  # end open SSE streams so shutdown is not held open
        if task:
            task.cancel()
            with suppress(asyncio.CancelledError):await task
    app=FastAPI(title='JoeFX local research workbench',version='0.1.0',lifespan=lifespan,
                docs_url=None,redoc_url=None,openapi_url=None)
    app.state.service=service; app.state.hosted=hosted; app.state.automation_task=None
    app.add_middleware(LocalSecurity,service=service,testing=testing,hosted=hosted)

    @app.exception_handler(Conflict)
    async def conflict_handler(request,error):return JSONResponse({'detail':str(error)},status_code=409)
    @app.exception_handler(ValueError)
    async def value_handler(request,error):return JSONResponse({'detail':str(error)[:500]},status_code=422)
    @app.exception_handler(ValidationError)
    async def model_validation_handler(request,error):
        issues=[{'location':list(x['loc']),'message':x['msg'][:150]} for x in error.errors()[:10]]
        return JSONResponse({'detail':'Invalid validated data','issues':issues},status_code=422)
    @app.exception_handler(RequestValidationError)
    async def validation_handler(request,error):
        # Pydantic's default error representation can echo secrets and nonfinite input.
        issues=[{'location':list(x['loc']),'message':x['msg'][:150]} for x in error.errors()[:10]]
        return JSONResponse({'detail':'Invalid request','issues':issues},status_code=422)

    @app.get('/api/health')
    def health():return {'app':'JoeFX','version':'0.1.0','status':'ok','hosted':hosted,
                         'execution_scope':'paper only (hosted research demo)' if hosted else 'paper and explicitly armed demo only'}
    @app.get('/api/bootstrap')
    def bootstrap(request:Request):
        session,csrf=request.state.local_security.bootstrap(request.cookies.get('joefx_session'))
        response=JSONResponse({'csrf_token':csrf,'app':'JoeFX','session_hours':8,'hosted':hosted})
        response.set_cookie('joefx_session',session,httponly=True,samesite='strict',secure=hosted,max_age=8*3600,path='/api')
        return response
    @app.get('/api/state')
    def state():return service.state()
    @app.get('/api/stream')
    async def stream(max_events:int=Query(default=0,ge=0,le=10_000)):
        # Server-Sent Events. The session check in LocalSecurity already ran;
        # streams end after 30 minutes so EventSource reconnects and rechecks it.
        queue=service.events.subscribe()
        hello={'revision':service.store.revision,'subscribers':service.events.subscriber_count,
               'events':['state','quote','replay','scan','library'],'authority':'notifications only; no commands'}
        return StreamingResponse(stream_events(service.events,queue,hello,max_events=max_events),
                                 media_type='text/event-stream',headers={'X-Accel-Buffering':'no'})
    @app.post('/api/backtest')
    def backtest(body:BacktestRequest):return service.backtest(body)
    @app.post('/api/market/import')
    def market_import(body:MarketImport):return service.market_import(body)
    @app.post('/api/market/sample')
    def market_sample(body:MarketSample):return service.market_sample(body.symbol)
    @app.post('/api/market/sample-all')
    def market_sample_all():return service.load_all_samples()
    @app.post('/api/market/activate')
    def market_activate(body:DatasetRequest):return service.activate_dataset(body.symbol)
    @app.post('/api/forecast')
    def forecast(body:ForecastRequest):return service.forecast(body.symbol,body.horizon,body.samples)
    @app.post('/api/forecast/evaluate')
    def forecast_evaluate(body:ForecastEvaluateRequest):return service.forecast_evaluate(body.symbol,body.horizon,body.samples,body.cuts)
    @app.post('/api/scan')
    def scan(body:ScanRequest):return service.scan(body.equity,body.include_backtests,body.symbols)
    @app.get('/api/size')  # read-only: a GET, so it needs a session but no CSRF token and changes nothing
    def size(query:Annotated[SizeRequest,Query()]):return service.size(query.symbol,query.equity,query.stop_atr,query.side)
    @app.post('/api/market/use-terminal')
    def use_terminal():return service.use_terminal()
    @app.post('/api/agent/run')
    def agent_run(body:AgentRequest):return service.agent_run(body.message)
    @app.post('/api/news/refresh')
    def news_refresh():return service.news_refresh()
    @app.post('/api/news/analyze')
    def news_analyze(body:NewsRequest):return service.news_analyze(body)
    @app.post('/api/calendar/import')
    def calendar_import(body:CalendarImport):return service.calendar_import(body)
    @app.post('/api/paper/reset')
    def reset(body:PaperReset):return service.reset_paper(body.equity)
    @app.post('/api/paper/step')
    def step():return service.paper_step()
    @app.post('/api/automation')
    def automation(body:AutomationRequest):return service.automation(body.enabled)
    @app.post('/api/risk')
    def risk(body:dict):return service.risk(body)
    @app.post('/api/emergency-stop')
    def stop():return service.stop()
    @app.post('/api/emergency-reset')
    def reset_stop(body:EmergencyReset):return service.reset_stop()
    @app.post('/api/integration/key')
    def key():return {'bridge_key':service.store.bridge_key,'warning':'Private local terminal secret. Never commit or share it.'}
    @app.post('/api/integration/arm')
    def arm(body:ArmRequest):return service.arm(body)
    @app.post('/api/integration/disarm')
    def disarm():return service.disarm()
    @app.post('/api/bridge/snapshot')
    def snapshot(body:Snapshot):return service.bridge_snapshot(body)
    @app.get('/api/bridge/commands')
    def commands(account_id:str,platform:Literal['MT4','MT5'],server:str,symbol:str|None=None):return service.commands(account_id,platform,server,symbol)
    @app.post('/api/bridge/ack')
    def ack(body:AckRequest):return service.ack(body)
    @app.get('/api/export')
    def export():
        return JSONResponse(service.state(),headers={'Content-Disposition':'attachment; filename="joefx-research-export.json"'})
    @app.get('/api/integration/download')
    def download(platform:Literal['MT4','MT5']='MT5'):
        folder=platform.lower(); extension='mq5' if platform=='MT5' else 'mq4'
        files=[ROOT/'integrations'/folder/f'JoeFXBridge.{extension}',ROOT/'integrations'/'common'/'JoeFXCommon.mqh']
        if not all(path.is_file() for path in files):return JSONResponse({'detail':'Integration source is not available in this build'},status_code=404)
        memory=io.BytesIO()
        with zipfile.ZipFile(memory,'w',zipfile.ZIP_DEFLATED) as archive:
            for file in files:archive.write(file,'JoeFX/'+file.relative_to(ROOT/'integrations').as_posix())
            readme=ROOT/'integrations'/'README.md'
            if readme.is_file():archive.write(readme,'JoeFX/README.md')
            binary=ROOT/'integrations'/folder/'JoeFXBridge.ex5'
            if platform=='MT5' and binary.is_file():archive.write(binary,'JoeFX/mt5/JoeFXBridge.ex5')
        return Response(memory.getvalue(),media_type='application/zip',headers={'Content-Disposition':f'attachment; filename="JoeFX-{platform}-integration.zip"'})
    @app.get('/')
    def index():
        file=Path(__file__).parent/'static'/'index.html'
        if not file.is_file():return JSONResponse({'detail':'Dashboard assets are not installed'},status_code=404)
        return FileResponse(file)
    static=Path(__file__).parent/'static'
    static.mkdir(exist_ok=True)
    app.mount('/static',StaticFiles(directory=static),name='static')
    return app
