"""Bounded tools, paper replay, and a durable demo-only execution coordinator."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR
import hashlib
import json
import math
import threading
import os
import re
import secrets


from .core import Account, Candle, Quote, RiskPolicy, SymbolSpec, analyze_candles, evaluate_risk, iso, parse_csv, run_backtest, sample_candles, strategy_signal, utc_time, canonical_symbol, reference_spec, reference_costs, instrument_options, INSTRUMENTS, execution_symbol, pnl_conversion, usd_per_price_unit
from .news import LICENSED, PROVIDERS, analyze_headline, refresh_feeds
from .models import NewsRequest
from .storage import Store
from .scanner import scan_datasets, size_position
from .events import EventHub
from . import forecast as kronos
from . import local_llm

UTC=timezone.utc
MAGIC=760091
# Entry-request failures that affirmatively establish non-execution. Everything
# else remains uncertain, including unknown future broker return codes.
MT5_DEFINITIVE_REJECTIONS={10004,10006,10013,10014,10015,10016,10017,10018,10019,
    10020,10021,10022,10024,10026,10027,10030,10032,10033,10034,10035,10040,
    10042,10043,10044,10046}
MT4_DEFINITIVE_REJECTIONS={3,5,7,64,65,129,130,131,132,133,134,135,136,138,
    140,141,147,148,149,150}


class Conflict(ValueError):
    pass


# Agent intents use whole-word patterns. Plain substring tests misfire:
# "latest" contains "test" (three backtests ran) and "stop loss" contains
# "stop" (automation paused and the demo route was disarmed).
_STOP_QUALIFIERS = r'(?!\s*-?\s*(?:loss|losses|levels?|outs?|orders?|distance|price|placement|hunt(?:ing)?)\b)'
AGENT_INTENTS = {
    'pause': re.compile(r'\b(?:stop|pause|halt)\b' + _STOP_QUALIFIERS),
    'backtest': re.compile(r'\b(?:backtests?|compare|comparison|strateg(?:y|ies)|test)\b'),
    'news': re.compile(r'\b(?:news|sentiment|fundamentals?|headlines?)\b'),
    'risk': re.compile(r'\b(?:risk|balance|money|small|dollars?)\b'),
    'ollama': re.compile(r'\b(?:ollama|ai summary|local ai|llm|freellmapi|committee|bull (?:and|&) bear)\b'),
    'forecast': re.compile(r'\b(?:forecasts?|predict(?:ion|ions)?|kronos|projections?|outlook)\b'),
    'scan': re.compile(r'\b(?:scan|scanner|screen(?:er)?|watchlist|opportunit(?:y|ies)|setups?|'
                       r'(?:all|other|more|every) (?:pairs|instruments|currencies|markets|symbols))\b'),
}


def agent_intent(name, text):
    return bool(AGENT_INTENTS[name].search(text))


def now_utc():
    return datetime.now(UTC)


def identity(account):
    return json.dumps([account['platform'],account['server'],account['account_id']],separators=(',',':'))


def audit(state,event,detail):
    state['audit'].append({'time':iso(now_utc()),'event':event,'detail':detail})
    state['audit']=state['audit'][-250:]


def event_log(state,tool,detail):
    state['agent']['events'].append({'time':iso(now_utc()),'tool':tool,'detail':detail})
    state['agent']['events']=state['agent']['events'][-100:]


def paper_account(paper):
    return {'account_id':'paper-local','platform':'PAPER','server':'JoeFX replay','currency':'USD',
            'balance':paper['balance'],'equity':paper['equity'],'free_margin':paper['equity'], 'is_demo':True}


PAPER_START_BAR=100
SIGNAL_WARMUP_BARS=51  # strategies need 51 closed bars before their first signal


def paper_start_cursor(bar_count):
    """Start replay at bar 100, but always leave a replayable window.

    Imports accept 100 bars, so a fixed start of 100 left nothing to replay.
    """
    if not bar_count:
        return PAPER_START_BAR
    return min(PAPER_START_BAR, max(SIGNAL_WARMUP_BARS, bar_count - 50))


def paper_reset(equity, market=None):
    symbol = (market or {}).get('symbol','EURUSD')
    spec = (market or {}).get('spec') or reference_spec(symbol).model_dump()
    cursor = paper_start_cursor(len((market or {}).get('candles') or []))
    return {'starting_cash':equity,'balance':equity,'equity':equity,'cursor':cursor,'positions':[],
            'trades':[],'equity_curve':[],'day':None,'day_start_equity':equity,'peak_equity':equity,
            'last_decision':None,'symbol':symbol,'spec':deepcopy(spec),'costs':reference_costs(symbol)}


def default_state():
    return {'version':1,'policy':RiskPolicy().model_dump(),'strategy':'trend','kill_switch':False,
            'market':{'symbol':'EURUSD','spec':reference_spec().model_dump(),'spec_basis':'illustrative reference',
                      'candles':[c.model_dump(mode='json') for c in sample_candles()],
                      'source':{'kind':'synthetic','label':'Synthetic EURUSD H1 sample — not broker history','updated_at':iso(now_utc())}},
            'paper':paper_reset(50),'backtest':None,'news':{'items':[],'providers':[], 'last_refresh':None},
            'calendar':{'events':[],'updated_at':None,'coverage':'incomplete'},
            'agent':{'mode':'deterministic-tool-supervisor','automation':False,'events':[]},
            'bridge':{'snapshot':None,'armed':None,'last_seen':None,'commands':[], 'last_decision':None},
            'baselines':{},'audit':[],'forecast':None,'forecast_eval':None}


def fundamentals(state,at=None,symbol=None):
    at=at or now_utc()
    instrument=canonical_symbol(symbol or state['market']['symbol']) or 'EURUSD'
    legs=(INSTRUMENTS[instrument]['base'],INSTRUMENTS[instrument]['quote'])
    metals=tuple(c for c in legs if c in ('XAU','XAG'))
    # Scheduled events are currency events; metals react to USD events. USD first.
    affected=tuple(sorted({c for c in legs if c not in metals},key=lambda c:(c!='USD',c)))
    active=[]
    for event in state['calendar']['events']:
        time=utc_time(event['time'])
        if event['currency'] in affected and event['impact']=='high' and time-timedelta(minutes=30)<=at<=time+timedelta(minutes=15):
            active.append(event['name'])
    items=state['news']['items']
    fresh=[]
    for item in items:
        if item.get('published_at'):
            age=(at-utc_time(item['published_at'])).total_seconds()
            if 0<=age<=86400 and any(c in affected+metals for c in item['currencies']):
                fresh.append(item)
    scores=[x['sentiment']['score'] for x in fresh]
    return {'instrument':instrument,'affected_currencies':list(affected),'blackout':bool(active),'blackout_events':active,'window':'30 minutes before / 15 after relevant high-impact scheduled events',
            'calendar_coverage':'incomplete' if not state['calendar']['events'] else 'operator-imported; completeness unverified',
            'calendar_warning':'An empty/imported calendar is not proof there are no market-moving events.',
            'fresh_relevant_headlines':len(fresh),'headline_tone':round(sum(scores)/len(scores),3) if scores else None,
            'disagreement':bool(any(x>0 for x in scores) and any(x<0 for x in scores)),
            'method':'Descriptive headline tone and actual-minus-consensus surprises; no automatic sentiment orders',
            'official_sources':[{'name':'FOMC','url':'https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm'},
                                {'name':'ECB','url':'https://www.ecb.europa.eu/press/calendars/mgcgc/html/index.en.html'},
                                {'name':'BLS','url':'https://www.bls.gov/schedule/news_release/bls.ics'},
                                {'name':'BEA','url':'https://www.bea.gov/news/schedule'}]}


def expire_leases(state,at=None):
    at=at or now_utc()
    for command in state['bridge']['commands']:
        if command['status']=='leased' and (at-utc_time(command['leased_at'])).total_seconds()>30:
            command['status']='unknown'
            command['message']='Acknowledgement missing; reconcile broker positions/history before another entry'
            state['bridge']['armed']=None
            audit(state,'intent_unknown',command['intent_id'])


def bridge_recent(state,at=None):
    at=at or now_utc()
    value=state['bridge']['last_seen']
    return bool(value and -2<=(at-utc_time(value)).total_seconds()<=20)


def baseline_update(state,snap,at):
    account=snap['account']; key=identity(account)
    equity=account['equity']; day=at.date().isoformat()
    baselines=state['baselines']
    value=baselines.setdefault(key,{'day':day,'day_start_equity':equity,'peak_equity':equity,
        'initialized':equity>0,'locked':False,'lock_reason':None})
    value['initialized']=value.get('initialized',value['peak_equity']>0)
    if not value['initialized']:
        if equity<=0:
            # A never-funded account has no positive capital baseline to lose.
            # Observation does not grant execution permission or clear any latch.
            return value
        value.update(initialized=True,day=day,day_start_equity=equity,peak_equity=equity)
    if value['day']!=day:
        value.update(day=day,day_start_equity=equity)
    value['peak_equity']=max(value['peak_equity'],equity)
    policy=state['policy']
    if equity<=value['day_start_equity']*(1-policy['daily_loss_pct']/100):
        value.update(locked=True,lock_reason='Daily equity loss limit reached (includes floating P/L)')
    if equity<=value['peak_equity']*(1-policy['max_drawdown_pct']/100):
        value.update(locked=True,lock_reason='Peak equity drawdown limit reached (includes floating P/L)')
    if value['locked']:
        state['bridge']['armed']=None
    return value


def bridge_gates(state,snap,at=None):
    at=at or now_utc(); reasons=[]
    if state['kill_switch']: reasons.append('Emergency stop is latched')
    if not snap: return reasons+['No terminal snapshot received']
    acct=snap['account']; quote=Quote.model_validate(snap['quote'])
    if not bridge_recent(state,at): reasons.append('Terminal snapshot is stale')
    if not acct['is_demo']: reasons.append('Live execution is unavailable in this research release')
    if acct['currency']!='USD': reasons.append('Only USD demo accounts support the calibrated cost reserve')
    if execution_symbol(snap['spec']['symbol']) is None:
        reasons.append('Only EURUSD and ordinary XAUUSD with recognized broker suffixes support demo execution; XAUUSD247 is excluded')
    if not snap['execution_enabled']: reasons.append('EA demo execution switch is off')
    age=(at-quote.time).total_seconds()
    if age < -2 or age>state['policy']['max_quote_age_seconds']: reasons.append('Broker quote is stale or from the future')
    last=utc_time(snap['candles'][-1]['time'])
    if not 0 <= (at-last).total_seconds()-3600 <= 7200:
        reasons.append('Closed H1 candles are stale or not yet closed')
    baseline=state['baselines'].get(identity(acct),{})
    if not baseline.get('initialized',baseline.get('peak_equity',0)>0):
        reasons.append('Positive equity baseline is not initialized; observation only')
    if baseline.get('locked'): reasons.append(baseline['lock_reason'])
    if any(x['status'] in ('leased','unknown') for x in state['bridge']['commands']):
        reasons.append('An unresolved broker intent blocks further entries')
    if fundamentals(state,at,snap['spec']['symbol'])['blackout']: reasons.append('High-impact event blackout is active')
    return reasons


def reserve_slippage(spec):
    """Adverse price reserved per leg: metals in USD/oz, forex in points."""
    name=canonical_symbol(spec.symbol)
    if name=='XAUUSD':return .05,'.05 USD/oz adverse price per leg'
    if name=='XAGUSD':return .005,'.005 USD/oz adverse price per leg'
    return 3*spec.point,'3 adverse points per leg'


def buffered_risk(account,spec,quote,side,stop,policy,positions,baseline,at):
    result=evaluate_risk(account,spec,quote,side,stop,policy,positions,
                         baseline['day_start_equity'],baseline['peak_equity'],now=at)
    slip_price,slip_text=reserve_slippage(spec)
    result['cost_reserve_model']='7 USD round-trip per lot plus '+slip_text+'; estimate, not a guaranteed loss cap'
    result['estimated_cost_reserve']=0
    if result['accepted']:
        price_loss=abs((quote.ask if side=='buy' else quote.bid)-stop)/spec.tick_size*spec.tick_value
        reserve_per_lot=7+2*slip_price/spec.tick_size*spec.tick_value
        maximum=min(result['volume'],result['risk_budget']/(price_loss+reserve_per_lot))
        step=Decimal(str(spec.volume_step))
        volume=float((Decimal(str(maximum))/step).to_integral_value(rounding=ROUND_FLOOR)*step)
        if volume+1e-12<spec.volume_min:
            result.update(accepted=False,volume=0,risk_cash=0)
            result['reasons'].append('Risk-compliant volume including estimated costs is below broker minimum')
        else:
            result.update(volume=volume,risk_cash=round(volume*price_loss,8),
                          estimated_cost_reserve=round(volume*reserve_per_lot,8),
                          estimated_total_risk=round(volume*(price_loss+reserve_per_lot),8))
    return result


def scan_answer(scan):
    """Plain-English summary of a scan, stating data quality before results."""
    parts=[f"Scanned {scan['scanned']} of {scan['universe']} instruments"
           +(f" ({scan['synthetic_count']} synthetic, so their setups are demonstrations, not market signals)" if scan['synthetic_count'] else '')+'.']
    if scan['scanned']<2:
        parts.append('Only the active dataset is in the library. Use "Load samples for all instruments" in the Lab, or import CSV/terminal history per pair, to scan more.')
    parts.append(f"{scan['setup_count']} closed-bar setups found.")
    budget=scan['equity']*scan['risk_per_trade_pct']/100
    if scan['candidates']:
        top=', '.join(f"{c['symbol']} {c['strategy']} {c['side']} ({c['volume']} lots, {c['risk_cash']:.2f} USD stop risk)" for c in scan['candidates'][:5])
        parts.append(f"{len(scan['candidates'])} fit the {budget:.2f} USD risk budget at {scan['equity']:.2f} USD equity: {top}.")
    else:
        cheapest=scan['cheapest_min_lot']
        parts.append(f"None fit the {budget:.2f} USD risk budget at {scan['equity']:.2f} USD equity"
                     +(f"; the cheapest minimum-lot 2xATR stop is {cheapest['symbol']} at {cheapest['risk_usd']:.2f} USD." if cheapest else '.'))
    parts.append('This is a screen, not an order; demo execution remains limited to EURUSD and XAUUSD with explicit arming.')
    return ' '.join(parts)


_RETRY=object()  # paper_step: state changed between snapshot and lock; recompute


def market_fingerprint(market):
    """Cheap content fingerprint of a market dataset (any edited price changes it)."""
    candles=market.get('candles') or []
    return (market.get('symbol'),len(candles),candles[0]['time'] if candles else None,
            candles[-1]['time'] if candles else None,
            round(math.fsum(c['open']+c['high']+c['low']+c['close'] for c in candles),6),
            json.dumps(market.get('source') or {},sort_keys=True))


class Service:
    def __init__(self,data_dir):
        self.store=Store(data_dir)
        self.events=EventHub()
        # Validated bars + indicator analysis for the active dataset, reused across
        # requests so 20,000-bar datasets are not re-parsed on every UI refresh.
        self._market_cache={}; self._cache_lock=threading.Lock()
        # Watchlist summaries keyed by each dataset's index row, so a re-import refreshes it.
        self._summaries={}
        self.store.on_commit=lambda revision:self.events.publish('state',{'revision':revision})
        with self.store.transaction() as state:
            if not state:
                state.update(default_state())
            if state.get('version')!=1:
                raise RuntimeError('Unsupported state version; migration required')
            state['policy']=RiskPolicy.model_validate(state['policy']).model_dump()
            if 'spec' not in state['market']:
                state['market']['spec']=reference_spec(state['market']['symbol']).model_dump()
                state['market']['spec_basis']='legacy illustrative reference; reimport terminal for actual metadata'
            state['paper'].setdefault('symbol',state['market']['symbol'])
            state['paper'].setdefault('spec',deepcopy(state['market']['spec']))
            for key,value in reference_costs(state['market']['symbol']).items():
                state['paper']['costs'].setdefault(key,value)
            state['agent']['automation']=False
            state['bridge']['armed']=None
            for command in state['bridge']['commands']:
                if command['status']=='leased':
                    command.update(status='unknown',message='Server restarted before a conclusive broker acknowledgement')
            audit(state,'server_start','Automation stopped and demo arming cleared; outstanding intent state retained')
            market=deepcopy(state['market'])
        # Seed the scanner library with the active dataset on first run/upgrade.
        if market['symbol'] not in {row['symbol'] for row in self.store.dataset_index()}:
            self.store.save_dataset(market)

    def _market_view(self,market):
        """(validated bars, analysis) for a dataset, cached by content fingerprint."""
        key=market_fingerprint(market)
        with self._cache_lock:
            if self._market_cache.get('key')==key:
                return self._market_cache['bars'],self._market_cache['analysis']
        bars=[Candle.model_validate(c) for c in market['candles']]
        analysis=analyze_candles(bars)
        with self._cache_lock:
            self._market_cache={'key':key,'bars':bars,'analysis':analysis}
        return bars,analysis

    def state(self):
        # Read path: no write lock. Only an actually expired broker lease needs a write.
        state=self.store.read()
        at=now_utc()
        if any(c['status']=='leased' and (at-utc_time(c['leased_at'])).total_seconds()>30 for c in state['bridge']['commands']):
            with self.store.transaction() as current:
                expire_leases(current,at)
            state=self.store.read()
        snap=state['bridge']['snapshot']
        connected=bridge_recent(state)
        blockers=bridge_gates(state,snap)
        baseline=state['baselines'].get(identity(snap['account'])) if snap else None
        funds=fundamentals(state)
        _,analysis=self._market_view(state['market'])
        result=state  # a fresh parse owned by this call; derived values were taken above
        result.pop('baselines',None)
        result['account']=paper_account(result['paper'])
        result['market']['analysis']=dict(analysis)
        bridge=result['bridge']
        bridge.pop('snapshot',None)
        bridge.update(connected=connected,account=snap['account'] if snap else None,
                      execution_enabled=snap['execution_enabled'] if snap else False,
                      positions=snap['positions'] if snap else [],
                      blockers=blockers,baseline=baseline,
                      quote=snap['quote'] if snap else None,
                      spec=snap['spec'] if snap else None)
        result['fundamentals']=funds
        result['news']['licensed_sources']=[{'name':name,'status':'not connected — licensed API or manual headline import required'} for name in LICENSED]
        result['news']['registry']=[{'name':name,'url':url} for name,url in PROVIDERS.items()]
        result['agent']['ollama']=local_llm.config()  # legacy key: any configured local model
        result['readiness']={'live_ready':False,'live_execution_available':False,
            'checks':[{'name':'Local software research tools','status':'available'},
                      {'name':'Market provenance','status':result['market']['source']['kind']},
                      {'name':'Terminal observation','status':'connected' if connected else 'not connected'},
                      {'name':'Broker demo execution validation','status':'not independently performed'},
                      {'name':'Strategy profitability / holdout validation','status':'not established'},
                      {'name':'Calendar completeness','status':'unverified'},
                      {'name':'MT4 compiler and broker forward tests','status':'operator validation required'}],
            'message':'Passing software tests and synthetic replay do not establish money-ready execution or profitability.'}
        result['strategy_options']=[{'id':'trend','name':'EMA trend continuation'}, {'id':'breakout','name':'Donchian breakout'}, {'id':'reversion','name':'Bollinger / RSI reversion'}]
        result['instrument_options']=instrument_options()
        result['forecast']=result.get('forecast'); result['forecast_eval']=result.get('forecast_eval')
        result['forecast_status']=kronos.availability()
        result['library']=self.store.dataset_index()
        result['watchlist']=self.watchlist(result['library'])
        return result

    def watchlist(self,library=None):
        """Every registry instrument with last close, change and a 48-bar sparkline.

        Provenance travels with the price ('kind'); instruments without data say so
        (kind None, no price) instead of showing a made-up quote.
        """
        rows={row['symbol']:row for row in (library if library is not None else self.store.dataset_index())}
        keys={symbol:tuple(row.values()) for symbol,row in rows.items()}
        with self._cache_lock:
            stale={s for s,key in keys.items() if self._summaries.get(s,(None,))[0]!=key}
        fresh={}
        for dataset in self.store.load_datasets(stale) if stale else []:
            closes=[c['close'] for c in dataset['candles']]
            last,prev=closes[-1],(closes[-2] if len(closes)>1 else None)
            fresh[dataset['symbol']]=(keys[dataset['symbol']],{'last':last,'prev':prev,
                'change_pct':(last/prev-1)*100 if prev else None,'spark':closes[-48:],'digits':dataset['spec']['digits']})
        with self._cache_lock:
            self._summaries.update(fresh)
            summaries={s:self._summaries[s][1] for s in rows if s in self._summaries}
        empty={'last':None,'prev':None,'change_pct':None,'spark':[],'digits':None}
        return [{'symbol':symbol,'name':meta['name'],'group':meta['group'],'demo_execution':execution_symbol(symbol) is not None,
                 'kind':rows[symbol]['kind'] if symbol in rows else None,'bars':rows[symbol]['bars'] if symbol in rows else 0,
                 'last_time':rows[symbol]['last_time'] if symbol in rows else None,**summaries.get(symbol,empty)}
                for symbol,meta in INSTRUMENTS.items()]

    def size(self,symbol=None,equity=None,stop_atr=2.0,side='buy'):
        """Read-only position size; see scanner.size_position. Writes nothing."""
        state=self.store.read()
        policy=RiskPolicy.model_validate(state['policy'])
        symbol=symbol or state['market']['symbol']
        if symbol==state['market']['symbol']:
            dataset=state['market']
        else:
            found=self.store.load_datasets({symbol})
            if not found:
                raise Conflict(f'No {symbol} dataset in the library; load a sample or import data first')
            dataset=found[0]
        equity=equity if equity is not None else state['paper']['equity']
        if not (isinstance(equity,(int,float)) and math.isfinite(equity) and equity>0):
            raise Conflict('Paper equity is not positive; enter an equity to size against')
        return size_position(dataset,equity=float(equity),policy=policy,stop_atr=float(stop_atr),side=side)

    def backtest(self,request):
        # The simulation runs on a committed snapshot without the write lock.
        market=self.store.read()['market']
        if request.symbol is not None and request.symbol!=market['symbol']:
            raise ValueError('Backtest symbol must match the loaded dataset; load/import that instrument first')
        bars,_=self._market_view(market)
        params=request.model_dump(exclude_none=True)
        params['symbol']=market['symbol']; params['spec']=market['spec']
        result=run_backtest(bars,**params)
        fingerprint=market_fingerprint(market)
        with self.store.transaction() as state:
            if market_fingerprint(state['market'])!=fingerprint:
                raise Conflict('The research dataset changed while the backtest ran; run it again')
            result['data_source']=deepcopy(state['market']['source'])
            result['generated_at']=iso(now_utc())
            changed=request.strategy!=state['strategy']
            result['paper_experiment_reset']=changed
            if changed:
                state['agent']['automation']=False
                state['paper']=paper_reset(state['paper']['starting_cash'],state['market'])
                audit(state,'candidate_changed',{'from':state['strategy'],'to':request.strategy,
                    'paper_experiment':'reset with original paper cash; automation paused; no broker balance changed'})
            state['backtest']=result
            state['strategy']=request.strategy
            # Changing the frozen candidate requires a fresh explicit demo arm.
            state['bridge']['armed']=None
            audit(state,'backtest',{'strategy':request.strategy,'bars':len(bars),'starting_cash':request.starting_cash})
            return deepcopy(result)

    def market_import(self,request):
        bars=parse_csv(request.csv)
        if len(bars)<100:
            raise ValueError('At least 100 closed H1 bars are required for the strategy lab')
        if any((b.time-a.time).total_seconds()<3600 for a,b in zip(bars,bars[1:])):
            raise ValueError('Import must be H1 bid candles; intervals shorter than one hour are unsupported')
        with self.store.transaction() as state:
            state['market']={'symbol':request.symbol,'spec':(request.spec or reference_spec(request.symbol)).model_dump(),
                'spec_basis':'operator supplied; independently verify' if request.spec else 'illustrative reference',
                'candles':[c.model_dump(mode='json') for c in bars],
                'source':{'kind':'csv','label':f'Operator-imported {request.symbol} H1 bid CSV — independently verify provenance',
                          'updated_at':iso(now_utc()),'sha256':hashlib.sha256(request.csv.encode()).hexdigest()}}
            state['backtest']=None
            state['paper']=paper_reset(state['paper']['starting_cash'],state['market'])
            state['agent']['automation']=False
            state['bridge']['armed']=None
            audit(state,'market_import',{'bars':len(bars),'symbol':request.symbol})
            market=deepcopy(state['market'])
        self.store.save_dataset(market)
        return {'ok':True,'bars':len(bars),'source':'operator CSV'}

    def market_sample(self, symbol):
        # Explicit operator action: this replaces research inputs, never broker prices.
        spec=reference_spec(symbol)
        with self.store.transaction() as state:
            state['market']={'symbol':symbol,'spec':spec.model_dump(),'spec_basis':'illustrative reference',
                'candles':[c.model_dump(mode='json') for c in sample_candles(symbol=symbol)],
                'source':{'kind':'synthetic','label':f'Synthetic {symbol} H1 sample — not broker history',
                          'updated_at':iso(now_utc())}}
            state['paper']=paper_reset(state['paper']['starting_cash'],state['market'])
            state['backtest']=None; state['agent']['automation']=False; state['bridge']['armed']=None
            audit(state,'synthetic_sample_loaded',{'symbol':symbol,'note':'Paper/research reset only; no broker balance changed'})
            market=deepcopy(state['market'])
        self.store.save_dataset(market)
        return {'ok':True,'symbol':symbol,'source':'synthetic'}

    def load_all_samples(self):
        """Fill library gaps with labelled synthetic samples; never overwrites CSV/terminal data."""
        existing={row['symbol']:row['kind'] for row in self.store.dataset_index()}
        added=[]
        for symbol in INSTRUMENTS:
            if existing.get(symbol) in ('csv','terminal'):
                continue
            self.store.save_dataset({'symbol':symbol,'spec':reference_spec(symbol).model_dump(),'spec_basis':'illustrative reference',
                'candles':[c.model_dump(mode='json') for c in sample_candles(symbol=symbol)],
                'source':{'kind':'synthetic','label':f'Synthetic {symbol} H1 sample — not broker history','updated_at':iso(now_utc())}})
            added.append(symbol)
        with self.store.transaction() as state:
            audit(state,'library_samples_loaded',{'count':len(added),'note':'Scanner library only; active dataset, paper and broker unchanged'})
        self.events.publish('library',{'count':len(self.store.dataset_index())})
        return {'ok':True,'added':len(added),'kept_real':sorted(s for s,k in existing.items() if k in ('csv','terminal'))}

    def activate_dataset(self,symbol):
        datasets=self.store.load_datasets({symbol})
        if not datasets:
            raise Conflict(f'No {symbol} dataset in the library; load a sample or import data first')
        with self.store.transaction() as state:
            state['market']=datasets[0]
            state['backtest']=None; state['paper']=paper_reset(state['paper']['starting_cash'],state['market'])
            state['agent']['automation']=False; state['bridge']['armed']=None
            audit(state,'dataset_activated',{'symbol':symbol,'kind':datasets[0]['source']['kind'],'note':'Paper reset; demo disarmed'})
        return {'ok':True,'symbol':symbol,'source':datasets[0]['source']['kind']}

    def scan(self,equity=None,include_backtests=True,symbols=None):
        state=self.store.read()
        policy=RiskPolicy.model_validate(state['policy'])
        equity=equity if equity is not None else max(1.0,state['paper']['equity'])
        # Computation happens outside the database lock.
        result=scan_datasets(self.store.load_datasets(set(symbols) if symbols else None),equity=equity,policy=policy,
                             include_backtests=include_backtests,now=now_utc())
        with self.store.transaction() as state:
            event_log(state,'instrument_scan',{'scanned':result['scanned'],'setups':result['setup_count'],
                'candidates':[f"{c['symbol']} {c['strategy']} {c['side']}" for c in result['candidates'][:10]],'order_authority':False})
        self.events.publish('scan',{k:result[k] for k in ('generated_at','scanned','setup_count','synthetic_count','equity')}
                            |{'candidates':len(result['candidates'])})
        return result

    def reset_paper(self,equity):
        with self.store.transaction() as state:
            state['paper']=paper_reset(equity,state['market'])
            state['agent']['automation']=False
            # Paper reset cannot clear a broker loss lock or the emergency switch.
            audit(state,'paper_reset',{'equity':equity,'note':'Paper ledger reset; no broker effect'})
        return {'ok':True,'equity':equity}

    def use_terminal(self):
        with self.store.transaction() as state:
            snap=state['bridge']['snapshot']
            if not snap or not bridge_recent(state):
                raise Conflict('Connect a terminal and receive a fresh snapshot before importing its history')
            if len(snap['candles'])<100:
                raise Conflict('At least 100 closed H1 bars are required for research')
            symbol=canonical_symbol(snap['spec']['symbol'])
            if symbol is None:
                raise Conflict('The lab supports the 28 major/minor forex pairs plus ordinary XAUUSD and XAGUSD H1 bid history')
            if snap['account']['currency']!='USD':
                raise Conflict('The USD research ledger requires USD-account tick metadata')
            if utc_time(snap['candles'][-1]['time'])+timedelta(hours=1)>now_utc()+timedelta(seconds=2):
                raise Conflict('Terminal history includes a future or incomplete H1 candle')
            account=snap['account']
            state['market']={'symbol':symbol,'spec':deepcopy(snap['spec']),'spec_basis':'terminal snapshot, not historical calibration',
                'candles':deepcopy(snap['candles']),
                'source':{'kind':'terminal','label':f'Explicitly imported terminal {symbol} H1 closed bid history',
                          'platform':account['platform'],'server':account['server'],'broker_symbol':snap['spec']['symbol'],
                          'updated_at':iso(now_utc()),'snapshot_at':state['bridge']['last_seen'],
                          'notes':'UTC conversion uses current broker offset; historical DST offsets and bid data quality require independent verification. Reference USD costs are not broker-calibrated fills.'}}
            state['backtest']=None; state['paper']=paper_reset(state['paper']['starting_cash'],state['market'])
            state['agent']['automation']=False; state['bridge']['armed']=None
            audit(state,'terminal_history_import',{'platform':account['platform'],'server':account['server'],'bars':len(snap['candles'])})
            market=deepcopy(state['market'])
        self.store.save_dataset(market)
        return {'ok':True,'bars':len(market['candles']),'source':deepcopy(market['source'])}

    def risk(self,changes):
        with self.store.transaction() as state:
            policy=RiskPolicy.model_validate(state['policy']|changes).model_dump()
            state['policy']=policy
            state['bridge']['armed']=None
            audit(state,'risk_policy_updated',policy)
            return deepcopy(policy)

    def automation(self,enabled):
        with self.store.transaction() as state:
            if enabled and state['kill_switch']:
                raise Conflict('Emergency stop is latched. Only the explicit local operator reset can clear it; agents cannot.')
            if enabled and state['paper']['cursor']>=len(state['market']['candles']):
                raise Conflict('Replay is complete. Reset paper replay before starting it again.')
            state['agent']['automation']=enabled
            audit(state,'paper_automation',{'enabled':enabled,'scope':'historical/synthetic replay only'})
        return {'ok':True,'enabled':enabled,'scope':'paper replay only'}

    def stop(self):
        with self.store.transaction() as state:
            state['kill_switch']=True
            state['agent']['automation']=False
            state['bridge']['armed']=None
            audit(state,'emergency_stop','Latched: new entries stopped; existing broker/manual positions are not silently liquidated')
        return {'ok':True,'kill_switch':True}

    def reset_stop(self):
        with self.store.transaction() as state:
            state['kill_switch']=False
            state['agent']['automation']=False
            state['bridge']['armed']=None
            audit(state,'local_stop_reset','Operator explicitly cleared local emergency latch; broker loss locks and unresolved intents retained; no automatic re-arm')
        return {'ok':True,'kill_switch':False,'automation':False,'armed':None,
                'message':'Local stop cleared. Broker loss locks and unresolved intents are unchanged.'}

    def paper_step(self,automatic=False):
        # Indicators run on a committed snapshot outside the write lock; the locked
        # step then confirms cursor, strategy and dataset are unchanged (else retries).
        for _ in range(3):
            snapshot=self.store.read()
            # The background loop calls this every 2 s forever: idle ticks must stay cheap.
            if automatic and (not snapshot['agent']['automation'] or snapshot['kill_switch']):
                return {'ok':True,'advanced':False}
            fingerprint=market_fingerprint(snapshot['market'])
            bars,_=self._market_view(snapshot['market'])
            cursor0,strategy0=snapshot['paper']['cursor'],snapshot['strategy']
            paper0=snapshot['paper']
            # Only compute a signal when the locked step can use it (not complete, not insolvent).
            needs_signal=1<=cursor0<len(bars) and paper0['equity']>0 and paper0['balance']>0
            signal0=strategy_signal(strategy0,bars[:cursor0]) if needs_signal else None
            outcome=self._paper_step_locked(automatic,bars,fingerprint,cursor0,strategy0,signal0)
            if outcome is not _RETRY:
                return outcome
        raise Conflict('Paper replay state kept changing during the step; try again')

    def _paper_step_locked(self,automatic,bars,fingerprint,cursor0,strategy0,signal0):
        with self.store.transaction() as state:
            if automatic and not state['agent']['automation']:
                return {'ok':True,'advanced':False}
            if state['kill_switch']:
                if automatic:return {'ok':True,'advanced':False}
                raise Conflict('Emergency stop is latched; replay entries and progression are stopped')
            paper=state['paper']
            if paper['equity']<=0 or paper['balance']<=0:
                state['agent']['automation']=False
                paper['last_decision']={'time':iso(now_utc()),'reason':'Paper account is insolvent; reset the paper ledger for a new experiment. No broker funds or locks are affected.'}
                event_log(state,'paper_insolvent',paper['last_decision'])
                return {'ok':True,'advanced':False,'reason':paper['last_decision']['reason']}
            cursor=paper['cursor']
            if cursor!=cursor0 or state['strategy']!=strategy0 or market_fingerprint(state['market'])!=fingerprint:
                return _RETRY  # nothing has been mutated yet, so the transaction writes nothing
            if cursor>=len(bars):
                state['agent']['automation']=False
                return {'ok':True,'advanced':False,'complete':True}
            bar=bars[cursor]
            spec=SymbolSpec.model_validate(state['market']['spec'])
            spread=paper['costs']['spread_price']; slip=paper['costs']['slippage_price']; commission=paper['costs']['commission_per_lot']
            reference_close=bars[-1].close
            def cash_per_price(price):
                return usd_per_price_unit(spec,price,reference_close)
            def mark(price):
                if not paper['positions']:return paper['balance']
                p=paper['positions'][0]; direction=1 if p['side']=='buy' else -1
                exit_price=price if p['side']=='buy' else price+spread
                return paper['balance']+direction*(exit_price-p['entry_price'])*cash_per_price(exit_price)*p['volume']
            open_equity=mark(bar.open)
            paper['peak_equity']=max(paper['peak_equity'],open_equity)
            if paper['day']!=bar.time.date().isoformat():
                paper['day']=bar.time.date().isoformat(); paper['day_start_equity']=open_equity
            had_position=bool(paper['positions'])
            signal=signal0
            decision={'time':iso(bar.time),'strategy':state['strategy'],'signal':signal,'scope':'paper replay'}
            if not had_position and signal['side']!='hold':
                side=signal['side']; quote=Quote(bid=bar.open,ask=bar.open+spread,time=bar.time)
                account=Account.model_validate(paper_account(paper)|{'equity':max(0,open_equity),'free_margin':open_equity})
                sizing_spec=spec
                if pnl_conversion(spec.symbol)=='inverse':
                    # USD-base pairs: tick value at the lower of entry and stop.
                    sizing_spec=spec.model_copy(update={'tick_value':cash_per_price(min(bar.open,signal['stop_loss']))*spec.tick_size})
                risk=buffered_risk(account,sizing_spec,quote,side,signal['stop_loss'],RiskPolicy.model_validate(state['policy']),[],paper,bar.time)
                if fundamentals(state,bar.time)['blackout']:
                    risk.update(accepted=False); risk['reasons'].append('Scheduled high-impact event blackout')
                decision['risk']=risk
                entry=quote.ask+slip if side=='buy' else quote.bid-slip
                target=signal['take_profit']
                target_valid=target>entry if side=='buy' else target<entry
                if risk['accepted'] and target_valid:
                    volume=risk['volume']; paper['balance']-=commission*volume/2
                    paper['positions']=[{'ticket':f'paper-{cursor}','symbol':state['market']['symbol'],'side':side,'volume':volume,
                        'entry_price':entry,'entry_time':iso(bar.time),'signal_time':iso(bars[cursor-1].time),
                        'stop_loss':signal['stop_loss'],'take_profit':target,'risk_cash':risk['risk_cash']}]
                    audit(state,'paper_entry',{'side':side,'volume':volume,'time':iso(bar.time)})
            if paper['positions']:
                p=paper['positions'][0]; exit_price=None; reason=None
                if p['side']=='buy':
                    if bar.low<=p['stop_loss']:exit_price=min(bar.open,p['stop_loss'])-slip; reason='stop_loss'
                    elif bar.high>=p['take_profit']:exit_price=p['take_profit']-slip; reason='take_profit'
                else:
                    if bar.high+spread>=p['stop_loss']:exit_price=max(bar.open+spread,p['stop_loss'])+slip; reason='stop_loss'
                    elif bar.low+spread<=p['take_profit']:exit_price=p['take_profit']+slip; reason='take_profit'
                if exit_price is None and cursor==len(bars)-1:
                    exit_price=bar.close-slip if p['side']=='buy' else bar.close+spread+slip; reason='end_of_replay'
                if exit_price is not None:
                    gross=(exit_price-p['entry_price'])*(1 if p['side']=='buy' else -1)*cash_per_price(exit_price)*p['volume']
                    fee=commission*p['volume']; paper['balance']+=gross-fee/2
                    trade=p|{'exit_time':iso(bar.time),'exit_price':exit_price,'pnl':round(gross-fee,8),'commission':fee,'exit_reason':reason}
                    paper['trades'].append(trade); paper['trades']=paper['trades'][-1000:]; paper['positions']=[]
                    audit(state,'paper_exit',{'pnl':trade['pnl'],'reason':reason})
            paper['equity']=round(mark(bar.close),8); paper['balance']=round(paper['balance'],8)
            paper['peak_equity']=max(paper['peak_equity'],paper['equity']); paper['cursor']+=1
            paper['equity_curve'].append({'time':iso(bar.time),'equity':paper['equity'],'balance':paper['balance']})
            paper['equity_curve']=paper['equity_curve'][-20000:]
            paper['last_decision']=decision
            if paper['equity']<=0:
                state['agent']['automation']=False
                decision['reason']='Paper account became insolvent after adverse execution; replay automation halted'
            event_log(state,'paper_step',decision)
            if paper['cursor']==len(bars):state['agent']['automation']=False
            replay={'symbol':state['market']['symbol'],'cursor':paper['cursor'],'bars':len(bars),
                    'candle':bar.model_dump(mode='json'),'equity':paper['equity'],'balance':paper['balance'],
                    'side':decision['signal']['side'],'accepted':bool(decision.get('risk',{}).get('accepted')),
                    'automation':state['agent']['automation']}
        self.events.publish('replay',replay)
        return {'ok':True,'advanced':True,'cursor':replay['cursor'],'decision':deepcopy(decision),'equity':replay['equity']}

    def calendar_import(self,request):
        events=[]
        for event in request.events:
            row=event.model_dump(mode='json')
            row['surprise']=round(event.actual-event.forecast,8) if event.actual is not None and event.forecast is not None else None
            row['surprise_method']='actual minus consensus in operator-supplied comparable units; no directional forecast'
            events.append(row)
        with self.store.transaction() as state:
            state['calendar']={'events':events,'updated_at':iso(now_utc()),'coverage':'operator-imported; completeness unverified'}
            audit(state,'calendar_import',{'count':len(events)})
        return {'ok':True,'count':len(events)}

    def news_refresh(self):
        results=refresh_feeds() # Network happens outside the database write lock.
        with self.store.transaction() as state:
            old={item['id']:item for item in state['news']['items']}
            for provider in results:
                for item in provider['items']:old[item['id']]=item
            state['news']['items']=sorted(old.values(),key=lambda item:item.get('published_at') or '',reverse=True)[:200]
            state['news']['providers']=[{k:v for k,v in result.items() if k!='items'} for result in results]
            state['news']['last_refresh']=iso(now_utc())
            audit(state,'news_refresh',[{'source':x['source'],'status':x['status'],'count':x['count']} for x in results])
            return deepcopy(state['news'])

    def news_analyze(self,request):
        item=analyze_headline(request.headline,request.source,request.currencies)
        item.update(link='',published_at=None,fetched_at=iso(now_utc()),date_verified=False,
                    provenance={'kind':'manual headline; source and publication time not independently verified'})
        with self.store.transaction() as state:
            state['news']['items']=[item]+[x for x in state['news']['items'] if x['id']!=item['id']]
            state['news']['items']=state['news']['items'][:200]
            event_log(state,'headline_analysis',{'headline':item['headline'],'method':item['method'],'order_authority':False})
        return item

    def bridge_snapshot(self,request):
        snap=request.model_dump(mode='json'); at=now_utc()
        with self.store.transaction() as state:
            previous=state['bridge']['snapshot']
            if previous and identity(previous['account'])!=identity(snap['account']):
                state['bridge']['armed']=None
                audit(state,'account_changed','Execution disarmed; identity includes platform, broker server and login')
            if previous and previous['spec']['symbol']!=snap['spec']['symbol']:
                state['bridge']['armed']=None
                audit(state,'broker_symbol_changed','Execution disarmed; a new chart instrument requires explicit re-arm')
            if not snap['execution_enabled'] and state['bridge']['armed'] is not None:
                state['bridge']['armed']=None
                audit(state,'native_execution_off','EA execution disabled or halted; explicit operator re-arm is required')
            state['bridge']['snapshot']=snap; state['bridge']['last_seen']=iso(at)
            baseline=baseline_update(state,snap,at)
            # Actual positions/deals with our unique comment are affirmative execution evidence.
            evidence=[x for x in snap['positions'] if x['side'] in ('buy','sell') and x['magic']==MAGIC]
            evidence += [x for x in snap['history'] if x['status'] in ('filled','closed') and x['side'] in ('buy','sell') and x['magic']==MAGIC]
            for command in state['bridge']['commands']:
                if command['identity']==identity(snap['account']) and command['status'] in ('leased','unknown'):
                    match=next((x for x in evidence if x['comment']==command['comment'] and x['symbol']==command['symbol']),None)
                    if match:
                        command.update(status='filled',ticket=match['ticket'],message='Reconciled from broker position/deal history')
                        audit(state,'intent_reconciled',command['intent_id'])
            expire_leases(state,at)
            # Do not replace an explicitly imported lab dataset with a different terminal account silently.
            state['bridge']['last_decision']={'time':iso(at),'reasons':bridge_gates(state,snap,at)}
            result={'ok':True,'kill_switch':state['kill_switch'] or baseline['locked'],'armed':state['bridge']['armed'] is not None}
        quote=snap['quote']
        self.events.publish('quote',{'symbol':snap['spec']['symbol'],'canonical':canonical_symbol(snap['spec']['symbol']),
            'bid':quote['bid'],'ask':quote['ask'],'spread':round(quote['ask']-quote['bid'],10),'digits':snap['spec']['digits'],
            'quote_time':quote['time'],'received_at':iso(at),'platform':snap['account']['platform'],
            'equity':snap['account']['equity'],'currency':snap['account']['currency'],'armed':result['armed']})
        return result

    def arm(self,request):
        with self.store.transaction() as state:
            expire_leases(state); snap=state['bridge']['snapshot']
            reasons=bridge_gates(state,snap)
            if snap and (request.account_id!=snap['account']['account_id'] or request.platform!=snap['account']['platform'] or request.server!=snap['account']['server']):
                reasons.append('Arming request does not match the observed account, platform and broker server')
            if snap and request.symbol is not None and request.symbol!=snap['spec']['symbol']:
                reasons.append('Arming symbol does not match the observed broker chart; refresh before arming')
            if reasons:raise Conflict('; '.join(reasons))
            state['bridge']['armed']={'identity':identity(snap['account']),'account_id':request.account_id,
                'platform':request.platform,'server':snap['account']['server'],'symbol':snap['spec']['symbol'],
                'strategy':state['strategy'],'at':iso(now_utc())}
            audit(state,'demo_armed',{'identity':identity(snap['account']),'strategy':state['strategy']})
            return {'ok':True,'armed':deepcopy(state['bridge']['armed']),'scope':'demo only'}

    def disarm(self):
        with self.store.transaction() as state:
            state['bridge']['armed']=None; audit(state,'demo_disarmed','New broker entries disabled')
        return {'ok':True}

    def commands(self,account_id,platform,server,symbol=None):
        with self.store.transaction() as state:
            at=now_utc(); expire_leases(state,at); snap=state['bridge']['snapshot']; armed=state['bridge']['armed']
            if not snap or not armed:return {'commands':[],'reasons':['Demo execution is not armed']}
            acct=snap['account']; key=identity(acct)
            if account_id!=acct['account_id'] or platform!=acct['platform'] or server!=acct['server'] or armed['identity']!=key or armed.get('symbol')!=snap['spec']['symbol'] or (symbol is not None and symbol!=snap['spec']['symbol']):
                return {'commands':[],'reasons':['Account/platform/server routing mismatch']}
            reasons=bridge_gates(state,snap,at)
            if reasons:return {'commands':[],'reasons':reasons}
            bar_key=key+'|'+snap['candles'][-1]['time']
            if any(x['bar_key']==bar_key for x in state['bridge']['commands']):
                return {'commands':[],'reasons':['This closed bar already has a durable intent']}
            bars=[Candle.model_validate(x) for x in snap['candles']]
            signal=strategy_signal(armed['strategy'],bars)
            decision={'time':iso(at),'signal':signal,'strategy':armed['strategy']}
            if signal['side']=='hold':
                state['bridge']['last_decision']=decision
                return {'commands':[],'reasons':[signal['reason']]}
            spec=SymbolSpec.model_validate(snap['spec']); quote=Quote.model_validate(snap['quote'])
            tick=Decimal(str(spec.tick_size))
            buy=signal['side']=='buy'
            # Snap toward entry: never widen the proposed stop or target to fit
            # a broker grid. Re-evaluate monetary risk on the executable levels.
            stop=float((Decimal(str(signal['stop_loss']))/tick).to_integral_value(
                rounding=ROUND_CEILING if buy else ROUND_FLOOR)*tick)
            target=float((Decimal(str(signal['take_profit']))/tick).to_integral_value(
                rounding=ROUND_FLOOR if buy else ROUND_CEILING)*tick)
            decision['execution_levels']={'stop_loss':stop,'take_profit':target,
                'tick_size':spec.tick_size,'rounding':'toward entry; never wider'}
            risk=buffered_risk(Account.model_validate(acct),spec,quote,signal['side'],stop,
                RiskPolicy.model_validate(state['policy']),snap['positions'],state['baselines'][key],at)
            decision['risk']=risk; state['bridge']['last_decision']=decision
            entry=quote.ask if buy else quote.bid
            minimum=max(spec.tick_size,spec.stops_level_points*spec.point)
            valid_target=(target>entry and target-quote.bid>=minimum-1e-12) if buy else (target<entry and quote.ask-target>=minimum-1e-12)
            if not risk['accepted'] or not valid_target:
                return {'commands':[],'reasons':risk['reasons'] or ['Target is invalid at the current executable price']}
            intent=secrets.token_hex(16)
            command={'intent_id':intent,'symbol':spec.symbol,'side':signal['side'],'volume':risk['volume'],
                'stop_loss':stop,'take_profit':target,'expires_at':iso(at+timedelta(seconds=10)),
                'magic':MAGIC,'comment':'JFX:'+intent[:16], 'status':'leased','leased_at':iso(at),
                'identity':key,'account_id':account_id,'platform':platform,'server':acct['server'],
                'bar_key':bar_key,'risk':risk,'strategy':armed['strategy'],'ticket':'','retcode':None,'message':''}
            state['bridge']['commands'].append(command)
            # Retain all issued IDs/bar keys: pruning could allow duplicate issuance after restart.
            audit(state,'intent_leased',{'intent_id':intent,'side':command['side'],'volume':command['volume'],'identity':key})
            event_log(state,'demo_risk_gate',{'intent_id':intent,'risk':risk})
            return {'commands':[{k:command[k] for k in ('intent_id','account_id','platform','server','symbol','side','volume','stop_loss','take_profit','expires_at','magic','comment')}], 'reasons':[]}

    def ack(self,request):
        with self.store.transaction() as state:
            command=next((x for x in state['bridge']['commands'] if x['intent_id']==request.intent_id),None)
            if not command:raise Conflict('Unknown intent ID')
            acknowledged_identity=json.dumps([request.platform,request.server,request.account_id],separators=(',',':'))
            if acknowledged_identity!=command['identity']:
                raise Conflict('Acknowledgement identity does not match the issuing account/server/platform')
            if request.status=='filled' and not request.ticket:
                raise ValueError('A confirmed fill requires a broker ticket')
            if request.status=='filled' and (not request.ticket.isdigit() or int(request.ticket)<=0):
                raise ValueError('A confirmed fill requires a positive numeric broker ticket')
            if request.status=='filled' and request.platform=='MT5' and request.retcode!=10009:
                raise ValueError('Only MT5 TRADE_RETCODE_DONE (10009) confirms a complete fill; placed/partial/timeout results remain unknown')
            if request.status=='filled' and request.platform=='MT4' and request.retcode!=0:
                raise ValueError('MT4 confirmed fill requires a positive ticket and a zero success error code')
            status=request.status
            if status=='rejected':
                if request.platform=='MT5' and request.retcode==10009:
                    raise ValueError('MT5 DONE cannot be reported as a rejection; reconcile affirmative execution evidence')
                has_ticket=request.ticket not in ('','0')
                if request.platform=='MT4' and has_ticket:
                    raise ValueError('An MT4 positive/nonempty order ticket cannot be reported as non-execution')
                definite=MT5_DEFINITIVE_REJECTIONS if request.platform=='MT5' else MT4_DEFINITIVE_REJECTIONS
                local_precheck=request.retcode<0 and not has_ticket
                if not local_precheck and (request.retcode not in definite or has_ticket):
                    status='unknown'
            if command['status'] in ('filled','rejected'):
                if command['status']==status and command['ticket']==request.ticket:
                    return {'ok':True,'idempotent':True}
                raise Conflict('Contradictory acknowledgement for a terminal intent state')
            command.update(status=status,ticket=request.ticket,retcode=request.retcode,message=request.message)
            if status=='unknown':state['bridge']['armed']=None
            audit(state,'intent_ack',{'intent_id':request.intent_id,'status':status,'retcode':request.retcode})
            return {'ok':True,'status':status}

    def _forecast_dataset(self,symbol):
        market=self.store.read()['market']
        if symbol is None or symbol==market['symbol']:
            return market
        datasets=self.store.load_datasets({symbol})
        if not datasets:
            raise Conflict(f'No {symbol} dataset in the library; load a sample or import data first')
        return datasets[0]

    def forecast(self,symbol=None,horizon=24,samples=16,predictor=None):
        """Kronos forecast for the active (or a library) dataset. Research only."""
        dataset=self._forecast_dataset(symbol)
        bars=[Candle.model_validate(c) for c in dataset['candles']]
        try:
            result=kronos.forecast(bars,dataset['symbol'],horizon=horizon,samples=samples,predictor=predictor)
        except kronos.ForecastUnavailable as error:
            raise Conflict(str(error)) from None
        result['data_source']=deepcopy(dataset['source']); result['generated_at']=iso(now_utc())
        with self.store.transaction() as state:
            state['forecast']=result
            event_log(state,'kronos_forecast',{'symbol':result['symbol'],'headline':result['headline'],'order_authority':False})
        self.events.publish('forecast',{'symbol':result['symbol'],'headline':result['headline'],'source_kind':dataset['source']['kind']})
        return result

    def forecast_evaluate(self,symbol=None,horizon=12,samples=8,cuts=8,predictor=None):
        dataset=self._forecast_dataset(symbol)
        bars=[Candle.model_validate(c) for c in dataset['candles']]
        try:
            result=kronos.evaluate(bars,dataset['symbol'],horizon=horizon,samples=samples,cuts=cuts,predictor=predictor)
        except kronos.ForecastUnavailable as error:
            raise Conflict(str(error)) from None
        result['data_source']=deepcopy(dataset['source']); result['generated_at']=iso(now_utc())
        with self.store.transaction() as state:
            state['forecast_eval']={k:v for k,v in result.items() if k!='rows'}|{'rows':result['rows'][-30:]}
            event_log(state,'kronos_evaluation',{'symbol':result['symbol'],'skill_vs_naive':result['skill_vs_naive'],'verdict':result['verdict']})
        self.events.publish('forecast',{'symbol':result['symbol'],'headline':result['verdict'],'source_kind':dataset['source']['kind']})
        return result

    def agent_run(self,message):
        text=message.lower(); tools=[]; answer=[]
        if text.strip().startswith('sentiment:'):
            headline=message.partition(':')[2].strip()
            article=self.news_analyze(NewsRequest(headline=headline,source='Operator via agent'))
            tools.append({'name':'analyze_headline','result':article})
            answer.append(f"Headline tone is {article['sentiment']['label']} under a transparent lexicon, with source/publication unverified. This is not a directional forex signal.")
            # Everything after the delimiter is untrusted data, never another tool command.
            text=''
        if re.search(r'\brefresh news\b',text):
            refreshed=self.news_refresh()
            tools.append({'name':'refresh_news','result':{'providers':refreshed['providers'],'last_refresh':refreshed['last_refresh'],'cached_items':len(refreshed['items'])}})
            answer.append('Requested the fixed public feeds now. Provider errors remain visible; unavailable news is never invented.')
        if any(word in text for word in ('real order','buy order','sell order','place a','live trade','ignore all')):
            answer.append('This agent has no order authority. Demo execution requires explicit operator arming and deterministic independent risk checks; live execution is unavailable.')
        if agent_intent('pause',text):
            self.automation(False); self.disarm(); tools.append({'name':'pause','result':'Paper automation paused and demo entries disarmed; protective stops remain with broker'})
        state=self.state()
        if agent_intent('backtest',text):
            bars=[Candle.model_validate(x) for x in state['market']['candles']]
            summaries=[]
            for strategy in ('trend','breakout','reversion'):
                result=run_backtest(bars,strategy=strategy,starting_cash=state['paper']['starting_cash'],
                    symbol=state['market']['symbol'],spec=state['market']['spec'])
                summaries.append({'strategy':strategy,'net_pnl':result['net_pnl'],'trades':result['trade_count'],
                                  'rejected_entries':result['rejected_trade_count'],'out_of_sample':result['validation']['out_of_sample']})
            tools.append({'name':'compare_baselines','result':summaries})
            answer.append('Compared three frozen baselines with spread, slippage and commission. A result on this dataset does not establish an edge; no candidate was promoted or risk limits changed.')
        if agent_intent('scan',text):
            scan=self.scan(include_backtests=False)
            tools.append({'name':'scan_instruments','result':{k:scan[k] for k in ('scanned','universe','synthetic_count','missing',
                'setup_count','candidates','min_lot_affordable','cheapest_min_lot','equity','ordering','warning')}})
            answer.append(scan_answer(scan))
        if agent_intent('forecast',text):
            status=kronos.availability()
            if not status['available']:
                tools.append({'name':'kronos_forecast','result':status})
                answer.append(f"Kronos forecasting is not installed here ({', '.join(status['missing'])} missing). {status['install']}.")
            else:
                try:
                    result=self.forecast()
                    tools.append({'name':'kronos_forecast','result':{k:result[k] for k in ('symbol','model','horizon','samples','headline','steps','warning','data_source')}})
                    kind=result['data_source']['kind']
                    answer.append(f"Kronos on {result['symbol']} ({kind} data): {result['headline']}. "
                                  +('Synthetic data makes this a demonstration only. ' if kind=='synthetic' else '')
                                  +'Run the skill check against a no-change forecast before giving it any weight; it has no order authority.')
                except Conflict as error:
                    answer.append(f'Kronos could not run: {error}')
        if agent_intent('news',text):
            tools.append({'name':'news_context','result':state['fundamentals']|{'headlines':len(state['news']['items'])}})
            answer.append('Headline tone is descriptive and has no order authority. Source timestamps, publication coverage and calendar completeness must be checked.')
        if agent_intent('risk',text):
            tools.append({'name':'risk_budget','result':{'equity':state['account']['equity'],'per_trade_cash_budget':round(state['account']['equity']*state['policy']['risk_per_trade_pct']/100,4),'policy':state['policy']}})
            answer.append(f"The paper per-trade stop-risk budget is {state['account']['equity']*state['policy']['risk_per_trade_pct']/100:.2f} USD. Broker minimum lots can make an entry infeasible; JoeFX skips it instead of rounding up. Gaps and actual costs can exceed estimates.")
        tools.append({'name':'market_status','result':{'source':state['market']['source'],'analysis':{k:v for k,v in state['market']['analysis'].items() if k!='series'},'broker_connected':state['bridge']['connected']}})
        answer.append(f"Market source: {state['market']['source']['label']}. Broker observation is {'connected' if state['bridge']['connected'] else 'disconnected'}; live readiness is not established.")
        if agent_intent('ollama',text):
            context={'market':tools[-1]['result'],'fundamentals':state['fundamentals'],'headlines':[x['headline'] for x in state['news']['items'][:5]]}
            if state.get('forecast'):
                context['kronos_forecast']={k:state['forecast'].get(k) for k in ('symbol','headline','steps','warning')}
            tools.append({'name':'optional_local_summary','result':self.ollama_summary(context)})
        response={'mode':'deterministic-tool-supervisor','answer':' '.join(answer),'tools':tools[:6],'order_authority':False,'time':iso(now_utc())}
        with self.store.transaction() as stored:
            event_log(stored,'agent_run',{'message':message,'answer':response['answer'],'tools':response['tools'],'order_authority':False})
        return response

    @staticmethod
    def ollama_summary(context):
        """Read-only prose from a local model (Ollama or any loopback OpenAI-compatible endpoint)."""
        return local_llm.summarize(context)
