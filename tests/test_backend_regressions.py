from datetime import datetime, timedelta, timezone
import io
import zipfile
from urllib.parse import urlencode

from fastapi.testclient import TestClient
import pytest

from joefx.app import create_app
from joefx.core import Candle
from test_bridge import snapshot


@pytest.fixture
def local(tmp_path):
    app=create_app(tmp_path,testing=True)
    with TestClient(app,base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token']=c.get('/api/bootstrap').json()['csrf_token']
        key=c.post('/api/integration/key',json={}).json()['bridge_key']
        yield c,app,{'X-JoeFX-Bridge-Key':key}


def test_paper_causal_fill_conservative_path_and_costs(local,monkeypatch):
    c,app,_=local
    start=datetime(2025,1,6,tzinfo=timezone.utc)
    bars=[Candle(time=start+timedelta(hours=i),open=1.1,high=1.1002,low=1.0998,close=1.1) for i in range(150)]
    bars[100]=Candle(time=bars[100].time,open=1.1,high=1.103,low=1.098,close=1.1)
    with app.state.service.store.transaction() as state:
        state['market']['candles']=[b.model_dump(mode='json') for b in bars]
    def fixed(strategy,closed):
        assert len(closed)==100
        return {'side':'buy','stop_loss':1.099,'take_profit':1.102,'reason':'fixed closed-bar test'}
    monkeypatch.setattr('joefx.service.strategy_signal',fixed)
    c.post('/api/paper/reset',json={'equity':5000})
    result=c.post('/api/paper/step',json={})
    assert result.status_code==200
    state=c.get('/api/state').json(); trade=state['paper']['trades'][0]
    assert trade['entry_time']>trade['signal_time']
    assert trade['entry_price']==pytest.approx(1.10015)
    assert trade['exit_price']==pytest.approx(1.09897)
    expected=-(1.10015-1.09897)*100000*trade['volume']-7*trade['volume']
    assert trade['pnl']==pytest.approx(expected)
    assert state['account']['equity']==pytest.approx(5000+expected)
    assert result.json()['decision']['risk']['estimated_total_risk']<=25


@pytest.mark.parametrize('offset',[timedelta(hours=-8),timedelta(hours=2)])
def test_closed_candle_freshness_blocks_demo_with_fresh_quote(local,offset):
    c,_,h=local
    snap=snapshot()
    for bar in snap['candles']:
        bar['time']=(datetime.fromisoformat(bar['time'])+offset).isoformat()
    assert c.post('/api/bridge/snapshot',json=snap,headers=h).status_code==200
    response=c.post('/api/integration/arm',json={'account_id':'101','platform':'MT5','server':'HFM-Demo','confirmation':'ARM DEMO'})
    assert response.status_code==409
    assert 'H1' in response.json()['detail']


def test_validation_errors_do_not_echo_arbitrary_secrets(local):
    c,_,_=local
    response=c.post('/api/risk',json={'unexpected_secret':'DO_NOT_ECHO_THIS_SECRET'})
    assert response.status_code==422
    assert 'DO_NOT_ECHO_THIS_SECRET' not in response.text


def test_failed_feed_refresh_keeps_honest_provider_errors_and_key_not_exported(local,monkeypatch):
    c,_,h=local
    monkeypatch.setattr('joefx.service.refresh_feeds',lambda:[{'source':'ECB','status':'error','count':0,'items':[],
        'error':'Timeout; no news invented','checked_at':datetime.now(timezone.utc).isoformat()}])
    response=c.post('/api/news/refresh',json={})
    assert response.status_code==200 and response.json()['items']==[]
    assert response.json()['providers'][0]['status']=='error'
    assert h['X-JoeFX-Bridge-Key'] not in c.get('/api/export').text


def test_download_contains_only_selected_source_and_common_include(local,tmp_path,monkeypatch):
    c,_,_=local
    root=tmp_path/'package'; (root/'integrations'/'mt5').mkdir(parents=True)
    (root/'integrations'/'common').mkdir()
    (root/'integrations'/'mt5'/'JoeFXBridge.mq5').write_text('source')
    (root/'integrations'/'common'/'JoeFXCommon.mqh').write_text('common')
    (root/'integrations'/'bridge.key').write_text('NEVER_INCLUDE')
    monkeypatch.setattr('joefx.app.ROOT',root)
    response=c.get('/api/integration/download?platform=MT5')
    assert response.status_code==200
    with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
        assert set(archive.namelist())=={'JoeFX/mt5/JoeFXBridge.mq5','JoeFX/common/JoeFXCommon.mqh'}


def test_mt5_placed_or_timeout_cannot_be_reported_as_confirmed_fill(local,monkeypatch):
    c,_,h=local
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:{'side':'buy','stop_loss':1.098,'take_profit':1.104,'reason':'fixture'})
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    c.post('/api/integration/arm',json={'account_id':'101','platform':'MT5','server':'HFM-Demo','confirmation':'ARM DEMO'})
    command=c.get('/api/bridge/commands?'+urlencode({'account_id':'101','platform':'MT5','server':'HFM-Demo'}),headers=h).json()['commands'][0]
    response=c.post('/api/bridge/ack',json={'intent_id':command['intent_id'],'account_id':'101','platform':'MT5','server':'HFM-Demo',
                    'status':'filled','ticket':'1','retcode':10008},headers=h)
    assert response.status_code==422


def test_explicit_stop_reset_preserves_broker_lock_and_does_not_rearm(local):
    c,app,h=local
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    loss=snapshot(); loss['account'].update(equity=4800,free_margin=4800)
    c.post('/api/bridge/snapshot',json=loss,headers=h)
    c.post('/api/emergency-stop',json={})
    assert c.post('/api/emergency-reset',json={'confirmation':'wrong'}).status_code==422
    assert c.post('/api/emergency-reset',json={'confirmation':'RESET LOCAL STOP'}).status_code==200
    state=c.get('/api/state').json()
    assert state['kill_switch'] is False
    assert state['agent']['automation'] is False
    assert state['bridge']['armed'] is None
    assert state['bridge']['baseline']['locked'] is True
    assert c.post('/api/integration/arm',json={'account_id':'101','platform':'MT5','server':'HFM-Demo','confirmation':'ARM DEMO'}).status_code==409


def test_insolvent_paper_account_stops_with_visible_reason(local):
    c,app,_=local
    with app.state.service.store.transaction() as state:
        state['paper'].update(balance=-100,equity=-100)
        state['agent']['automation']=True
    response=c.post('/api/paper/step',json={})
    assert response.status_code==200 and response.json()['advanced'] is False
    state=c.get('/api/state').json()
    assert state['agent']['automation'] is False
    assert 'insolvent' in state['paper']['last_decision']['reason'].lower()


def test_terminal_history_requires_explicit_import_and_carries_provenance(local):
    c,_,h=local
    assert c.post('/api/market/use-terminal',json={}).status_code==409
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    assert c.get('/api/state').json()['market']['source']['kind']=='synthetic'
    response=c.post('/api/market/use-terminal',json={})
    assert response.status_code==200 and response.json()['bars']==100
    state=c.get('/api/state').json()
    assert state['market']['source']['kind']=='terminal'
    assert state['market']['source']['platform']=='MT5'
    assert state['market']['source']['server']=='HFM-Demo'
    assert state['agent']['automation'] is False and state['bridge']['armed'] is None


def test_agent_headline_analysis_and_explicit_news_refresh_tools(local,monkeypatch):
    c,_,_=local
    response=c.post('/api/agent/run',json={'message':'sentiment: Fed raises rates as inflation rises'}).json()
    tool=next(x for x in response['tools'] if x['name']=='analyze_headline')
    assert tool['result']['method']=='headline-lexicon-v1'
    assert tool['result']['source']=='Operator via agent'
    assert tool['result']['order_authority'] is False
    calls=[]
    def offline_refresh():
        calls.append(True)
        return [{'source':'ECB','status':'error','count':0,'items':[],'error':'fixture offline','checked_at':datetime.now(timezone.utc).isoformat()}]
    monkeypatch.setattr('joefx.service.refresh_feeds',offline_refresh)
    response=c.post('/api/agent/run',json={'message':'refresh news'}).json()
    assert calls==[True]
    assert any(x['name']=='refresh_news' for x in response['tools'])


def test_headline_payload_cannot_invoke_agent_control_tools(local,monkeypatch):
    c,_,_=local
    c.post('/api/automation',json={'enabled':True})
    def forbidden_refresh():
        pytest.fail('Headline data must not be interpreted as a refresh command')
    monkeypatch.setattr('joefx.service.refresh_feeds',forbidden_refresh)
    response=c.post('/api/agent/run',json={'message':'sentiment: Stocks stop rising as officials refresh news guidance'})
    assert response.status_code==200
    assert c.get('/api/state').json()['agent']['automation'] is True


def test_non_ascii_bridge_and_csrf_headers_are_rejected_without_server_error(local):
    c,_,_=local
    assert c.get('/api/bridge/commands?account_id=101&platform=MT5&server=HFM-Demo',headers={'X-JoeFX-Bridge-Key':b'\xff'}).status_code==401
    assert c.post('/api/paper/step',json={},headers={'X-CSRF-Token':b'\xff'}).status_code==403


def test_changing_candidate_pauses_and_resets_paper_experiment(local):
    c,_,_=local
    c.post('/api/paper/reset',json={'equity':5000})
    c.post('/api/paper/step',json={})
    c.post('/api/automation',json={'enabled':True})
    response=c.post('/api/backtest',json={'strategy':'breakout','starting_cash':5000})
    assert response.status_code==200 and response.json()['paper_experiment_reset'] is True
    state=c.get('/api/state').json()
    assert state['strategy']=='breakout'
    assert state['agent']['automation'] is False
    assert state['paper']['cursor']==100 and state['paper']['trades']==[]
    assert state['paper']['starting_cash']==5000 and state['account']['equity']==5000


@pytest.mark.parametrize('kind',['time','csv'])
def test_bad_timestamp_and_csv_cells_are_not_reflected_in_api_errors(local,kind):
    c,_,h=local
    secret='DO_NOT_ECHO_SECRET'
    if kind=='time':
        snap=snapshot(); snap['quote']['time']=secret
        response=c.post('/api/bridge/snapshot',json=snap,headers=h)
    else:
        csv='time,open,high,low,close,volume\n2025-01-06T00:00:00Z,'+secret+',1.2,1.0,1.1,100\n'
        response=c.post('/api/market/import',json={'symbol':'EURUSD','csv':csv})
    assert response.status_code==422 and secret not in response.text
    if kind=='csv':assert 'line 2' in response.json()['detail']
