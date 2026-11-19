"""Gold regressions: cash scale, price-cost units and instrument isolation."""
from datetime import datetime, timedelta, timezone
import csv
import io

import pytest
from fastapi.testclient import TestClient

from joefx.core import Account, Candle, Quote, RiskPolicy, SymbolSpec, evaluate_risk, run_backtest, sample_candles
from joefx.app import create_app
from test_native_protocol import native_snapshot

NOW = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)


def gold_spec(digits=2, tick_value=1):
    return SymbolSpec(symbol='XAUUSD', tick_size=.01, tick_value=tick_value,
        volume_min=.01, volume_max=60, volume_step=.01, digits=digits,
        stops_level_points=0, point=10**-digits, margin_per_lot=1500*tick_value)


@pytest.mark.parametrize('digits', [2, 3])
def test_gold_risk_uses_price_spread_and_actual_tick_value(digits):
    account=Account(account_id='paper',platform='PAPER',server='reference',currency='USD',
        balance=5000,equity=5000,free_margin=5000,is_demo=True)
    kwargs=dict(account=account,spec=gold_spec(digits),quote=Quote(bid=3000,ask=3000.4,time=NOW),
        side='buy',stop_loss=2995,policy=RiskPolicy(),positions=[],day_start_equity=5000,peak_equity=5000,now=NOW)
    result=evaluate_risk(**kwargs)
    assert result['accepted'] and result['volume']==.04
    assert result['risk_cash']==pytest.approx(21.6)
    too_wide=evaluate_risk(**(kwargs|{'quote':Quote(bid=3000,ask=3000.61,time=NOW)}))
    assert not too_wide['accepted'] and 'spread' in ' '.join(too_wide['reasons']).lower()
    tiny=account.model_copy(update={'balance':50,'equity':50,'free_margin':50})
    result=evaluate_risk(**(kwargs|{'account':tiny,'day_start_equity':50,'peak_equity':50}))
    assert not result['accepted'] and result['volume']==0


@pytest.mark.parametrize('side', ['buy', 'sell'])
@pytest.mark.parametrize('tick_value', [1, 2, .01])
def test_gold_backtest_cash_is_tick_based_and_costs_are_price_units(monkeypatch, side, tick_value):
    import joefx.core as core
    bars=[Candle(time=NOW+timedelta(hours=i),open=3000,high=3001,low=2999,close=3000) for i in range(100)]
    bars[61]=Candle(time=bars[61].time,open=3000,high=3012,low=2988,close=3000)
    def fixed(strategy, candles, rows, index):
        return {'side':side if index==60 else 'hold','stop_loss':2995 if side=='buy' else 3005,
            'take_profit':3010 if side=='buy' else 2990,'signal_time':core.iso(candles[index].time)}
    monkeypatch.setattr(core,'_signal',fixed)
    result=run_backtest(bars,starting_cash=5000,symbol='XAUUSD',spec=gold_spec(tick_value=tick_value),
        spread_price=.4,slippage_price=.05)
    assert result['symbol']=='XAUUSD' and result['trade_count']==1
    trade=result['trades'][0]
    expected_entry=3000.45 if side=='buy' else 2999.95
    expected_exit=2994.95 if side=='buy' else 3005.05
    assert trade['entry_price']==pytest.approx(expected_entry)
    assert trade['exit_price']==pytest.approx(expected_exit)
    gross=(expected_exit-expected_entry)*(1 if side=='buy' else -1)/.01*tick_value*trade['volume']
    expected=gross-7*trade['volume']
    assert trade['pnl']==pytest.approx(expected)
    assert result['ending_cash']==pytest.approx(5000+expected)
    assert trade['risk_cash']<=25
    assert result['assumptions']['price_unit']=='USD per troy ounce'


def test_gold_gap_stop_uses_adverse_open(monkeypatch):
    import joefx.core as core
    bars=[Candle(time=NOW+timedelta(hours=i),open=3000,high=3001,low=2999,close=3000) for i in range(100)]
    bars[62]=Candle(time=bars[62].time,open=2980,high=2982,low=2978,close=2981)
    monkeypatch.setattr(core,'_signal',lambda strategy,candles,rows,index:{'side':'buy' if index==60 else 'hold',
        'stop_loss':2995,'take_profit':3010,'signal_time':core.iso(candles[index].time)})
    trade=run_backtest(bars,starting_cash=5000,symbol='XAUUSD',spec=gold_spec(),spread_price=.4,slippage_price=.05)['trades'][0]
    assert trade['exit_price']==pytest.approx(2979.95)
    assert trade['pnl'] < -trade['risk_cash'] # Gaps can exceed a modeled stop budget.


@pytest.fixture
def client(tmp_path):
    app=create_app(tmp_path,testing=True)
    with TestClient(app,base_url='http://127.0.0.1:8765') as client:
        client.headers['X-CSRF-Token']=client.get('/api/bootstrap').json()['csrf_token']
        yield client,app


def test_gold_sample_reset_import_export_and_price_cost_api(client):
    c,app=client
    r=c.post('/api/market/sample',json={'symbol':'XAUUSD'})
    assert r.status_code==200
    state=c.get('/api/state').json()
    assert state['market']['symbol']=='XAUUSD' and state['market']['source']['kind']=='synthetic'
    assert state['market']['spec']['tick_size']==.01
    assert state['market']['candles'][0]['close']>2000
    assert {'EURUSD','XAUUSD'} <= {x['id'] for x in state['instrument_options']}
    assert state['paper']['costs']['spread_price']==.4
    assert c.post('/api/backtest',json={'starting_cash':5000,'spread_price':.4,'slippage_price':.05}).status_code==200
    assert c.get('/api/state').json()['backtest']['symbol']=='XAUUSD'
    # Explicit forex pip overrides must not silently become dollars per ounce.
    assert c.post('/api/backtest',json={'spread_pips':2}).status_code==422
    c.post('/api/paper/reset',json={'equity':5000})
    assert c.post('/api/paper/step',json={}).status_code==200
    assert c.get('/api/export').json()['market']['spec']['tick_value']==1
    assert c.get('/api/state').json()['paper']['costs']['spread_price']==.4
    assert c.post('/api/market/sample',json={'symbol':'EURUSD'}).status_code==200
    state=c.get('/api/state').json()
    assert state['paper']['cursor']==100 and state['paper']['trades']==[]
    assert state['market']['spec']['tick_size']==.00001
    assert c.post('/api/market/sample',json={'symbol':'XAUUSD247'}).status_code==422


@pytest.mark.parametrize('platform',['MT4','MT5'])
def test_gold_native_route_rounding_costs_terminal_import_and_off_disarm(client,monkeypatch,platform):
    c,app=client
    data=native_snapshot(platform)
    data['spec']=gold_spec(digits=3).model_dump()
    data['spec']['symbol']='XAUUSD.pro'
    data['quote'].update(bid=3000,ask=3000.4)
    for bar in data['candles']:
        for key in ('open','high','low','close'):bar[key]=3000+(bar[key]-1.085)*10000
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:{'side':'buy','stop_loss':2995.003,
        'take_profit':3010.007,'reason':'raw gold ATR levels'})
    key=c.post('/api/integration/key',json={}).json()['bridge_key']; h={'X-JoeFX-Bridge-Key':key}
    assert c.post('/api/bridge/snapshot',json=data,headers=h).status_code==200
    route={k:data['account'][k] for k in ('account_id','platform','server')}
    assert c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'}).status_code==200
    cmd=c.get('/api/bridge/commands',params=route,headers=h).json()['commands'][0]
    assert cmd['symbol']=='XAUUSD.pro' and cmd['stop_loss']==2995.01 and cmd['take_profit']==3010
    assert cmd['volume']==.04
    decision=c.get('/api/state').json()['bridge']['commands'][0]['risk']
    assert decision['estimated_total_risk']<=25
    assert decision['estimated_cost_reserve']==pytest.approx(.68) # 7 + .10/.01 =17 per lot; independent of point digits.
    # No new entry intent is needed to prove the off switch clears arming.
    data['execution_enabled']=False
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.get('/api/state').json()['bridge']['armed'] is None
    assert c.post('/api/market/use-terminal',json={}).status_code==200
    state=c.get('/api/state').json()
    assert state['market']['symbol']=='XAUUSD' and state['market']['spec']['point']==.001
    assert state['market']['source']['broker_symbol']=='XAUUSD.pro'


def test_gold_headline_relevance_and_usd_blackout(client):
    c,_=client
    c.post('/api/market/sample',json={'symbol':'XAUUSD'})
    item=c.post('/api/news/analyze',json={'headline':'Gold rallies as Fed cuts interest rates','source':'Operator'}).json()
    assert 'XAU' in item['currencies'] and 'USD' in item['currencies'] and item['order_authority'] is False
    when=datetime.now(timezone.utc).isoformat()
    c.post('/api/calendar/import',json={'events':[{'name':'USD release','time':when,'currency':'USD','impact':'high',
        'source_url':'https://www.bls.gov/schedule/'}]})
    f=c.get('/api/state').json()['fundamentals']
    assert f['blackout'] and f['instrument']=='XAUUSD'


@pytest.mark.parametrize('side',['buy','sell'])
def test_gold_paper_cash_matches_actual_contract_units(client,monkeypatch,side):
    c,app=client
    c.post('/api/market/sample',json={'symbol':'XAUUSD'})
    c.post('/api/paper/reset',json={'equity':5000})
    bars=[Candle(time=NOW+timedelta(hours=i),open=3000,high=3001,low=2999,close=3000) for i in range(150)]
    bars[100]=Candle(time=bars[100].time,open=3000,high=3012,low=2988,close=3000)
    with app.state.service.store.transaction() as state:
        state['market']['candles']=[b.model_dump(mode='json') for b in bars]
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,closed:{'side':side,'stop_loss':2995 if side=='buy' else 3005,
        'take_profit':3010 if side=='buy' else 2990,'reason':'fixed prior-close gold signal'})
    r=c.post('/api/paper/step',json={})
    assert r.status_code==200
    state=c.get('/api/state').json(); trade=state['paper']['trades'][0]
    entry=3000.45 if side=='buy' else 2999.95
    exit=2994.95 if side=='buy' else 3005.05
    expected=(exit-entry)*(1 if side=='buy' else -1)*100*trade['volume']-7*trade['volume']
    assert trade['symbol']=='XAUUSD' and trade['pnl']==pytest.approx(expected)
    assert state['account']['equity']==pytest.approx(5000+expected)
    assert r.json()['decision']['risk']['estimated_total_risk']<=25


def test_legacy_payload_migrates_without_wiping_news_loss_or_unknown(tmp_path):
    first=create_app(tmp_path,testing=True)
    store=first.state.service.store
    bridge_key=store.bridge_key
    with store.transaction() as state:
        state['market'].pop('spec'); state['market'].pop('spec_basis')
        state['paper'].pop('spec'); state['paper'].pop('symbol')
        state['paper']['costs'].pop('spread_price'); state['paper']['costs'].pop('slippage_price')
        state['policy'].pop('gold_max_spread_price')
        state['news']['items']=[{'id':'legacy','headline':'Old operator record','published_at':None,'currencies':[],
            'sentiment':{'score':0,'label':'neutral'}}]
        state['baselines']['legacy']={'locked':True,'peak_equity':5000,'day_start_equity':5000,'day':'2026-11-09'}
        state['bridge']['commands']=[{'intent_id':'a'*32,'status':'unknown','message':'unresolved prior outcome'}]
    second=create_app(tmp_path,testing=True)
    assert second.state.service.store.bridge_key==bridge_key
    with second.state.service.store.transaction() as migrated:
        assert migrated['market']['spec']['tick_size']==.00001
        assert migrated['paper']['costs']['spread_price']==.00012
        assert migrated['news']['items'][0]['id']=='legacy'
        assert migrated['baselines']['legacy']['locked'] is True
        assert migrated['bridge']['commands'][0]['status']=='unknown'
        assert migrated['policy']['gold_max_spread_price']==.6


def test_csv_actual_gold_spec_and_symbol_switch_disarm(client,monkeypatch):
    c,app=client
    bars=sample_candles(120,symbol='XAUUSD')
    text=io.StringIO(); w=csv.writer(text); w.writerow(['time','open','high','low','close','volume'])
    for b in bars:w.writerow([b.time.isoformat(),b.open,b.high,b.low,b.close,b.volume])
    spec=gold_spec(tick_value=2)
    r=c.post('/api/market/import',json={'symbol':'XAUUSD','csv':text.getvalue(),'spec':spec.model_dump()})
    assert r.status_code==200
    c.post('/api/paper/reset',json={'equity':5000})
    assert c.get('/api/state').json()['paper']['spec']['tick_value']==2
    # A different contract's metadata may not be assigned to the gold dataset.
    bad=spec.model_dump()|{'symbol':'EURUSD'}
    assert c.post('/api/market/import',json={'symbol':'XAUUSD','csv':text.getvalue(),'spec':bad}).status_code==422
    data=native_snapshot('MT5'); h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
    c.post('/api/bridge/snapshot',json=data,headers=h)
    route={k:data['account'][k] for k in ('account_id','platform','server')}
    assert c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'}).status_code==200
    data['spec']=gold_spec().model_dump(); data['quote'].update(bid=3000,ask=3000.4)
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.get('/api/state').json()['bridge']['armed'] is None


def test_gold_small_demo_cannot_round_up_and_recovery_requires_new_arm(client,monkeypatch):
    c,app=client
    data=native_snapshot('MT5'); data['spec']=gold_spec().model_dump()
    data['quote'].update(bid=3000,ask=3000.4)
    data['account'].update(balance=50,equity=50,free_margin=50)
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:{'side':'buy','stop_loss':2995,
        'take_profit':3010,'reason':'fixed gold setup'})
    h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
    route={k:data['account'][k] for k in ('account_id','platform','server')}
    assert c.post('/api/bridge/snapshot',json=data,headers=h).status_code==200
    assert c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'}).status_code==200
    result=c.get('/api/bridge/commands',params=route,headers=h).json()
    assert result['commands']==[] and 'minimum' in ' '.join(result['reasons']).lower()
    # Model an EA that must force an off report after an interrupted acknowledgement.
    data['execution_enabled']=False
    off=c.post('/api/bridge/snapshot',json=data,headers=h)
    assert off.status_code==200 and off.json()['armed'] is False
    data['execution_enabled']=True
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.get('/api/bridge/commands',params=route,headers=h).json()['commands']==[]
    assert c.get('/api/state').json()['bridge']['armed'] is None


def test_same_account_stale_symbol_arm_and_poll_are_fenced(client,monkeypatch):
    c,app=client
    data=native_snapshot('MT5'); h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
    route={k:data['account'][k] for k in ('account_id','platform','server')}
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.post('/api/integration/arm',json=route|{'symbol':'EURUSD','confirmation':'ARM DEMO'}).status_code==200
    data['spec']=gold_spec().model_dump(); data['quote'].update(bid=3000,ask=3000.4)
    for bar in data['candles']:
        for key in ('open','high','low','close'):bar[key]=3000+(bar[key]-1.085)*10000
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.get('/api/state').json()['bridge']['armed'] is None
    assert c.post('/api/integration/arm',json=route|{'symbol':'EURUSD','confirmation':'ARM DEMO'}).status_code==409
    assert c.post('/api/integration/arm',json=route|{'symbol':'XAUUSD','confirmation':'ARM DEMO'}).status_code==200
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:{'side':'buy','stop_loss':2995,
        'take_profit':3010,'reason':'new gold setup'})
    wrong=c.get('/api/bridge/commands',params=route|{'symbol':'EURUSD'},headers=h).json()
    assert wrong['commands']==[]
    assert c.get('/api/state').json()['bridge']['commands']==[]
    right=c.get('/api/bridge/commands',params=route|{'symbol':'XAUUSD'},headers=h).json()
    assert len(right['commands'])==1 and right['commands'][0]['symbol']=='XAUUSD'


def test_gold_switch_preserves_account_loss_latch_and_247_is_observation_only(client):
    c,app=client
    data=native_snapshot('MT5'); h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
    route={k:data['account'][k] for k in ('account_id','platform','server')}
    c.post('/api/bridge/snapshot',json=data,headers=h)
    data['account'].update(equity=4700,free_margin=4700)
    c.post('/api/bridge/snapshot',json=data,headers=h)
    data['spec']=gold_spec().model_dump(); data['quote'].update(bid=3000,ask=3000.4)
    data['account'].update(equity=5000,free_margin=5000)
    c.post('/api/bridge/snapshot',json=data,headers=h)
    assert c.get('/api/state').json()['bridge']['baseline']['locked'] is True
    assert c.post('/api/integration/arm',json=route|{'symbol':'XAUUSD','confirmation':'ARM DEMO'}).status_code==409
    # A distinct unfenced 24/7 product may be observed, never treated as an ordinary suffix.
    data['account']['account_id']='new-fixture'; data['spec']['symbol']='XAUUSD247.pro'
    route['account_id']='new-fixture'
    assert c.post('/api/bridge/snapshot',json=data,headers=h).status_code==200
    result=c.post('/api/integration/arm',json=route|{'symbol':'XAUUSD247.pro','confirmation':'ARM DEMO'})
    assert result.status_code==409 and 'XAUUSD247' in result.json()['detail']


def test_repeated_native_off_reports_always_clear_prior_arm(client):
    c,app=client
    data=native_snapshot('MT5'); h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
    route={k:data['account'][k] for k in ('account_id','platform','server')}|{'symbol':'EURUSD'}
    for _ in range(2):
        data['execution_enabled']=True
        assert c.post('/api/bridge/snapshot',json=data,headers=h).status_code==200
        assert c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'}).status_code==200
        # Every reinitialization is required to start its handshake with an off report.
        data['execution_enabled']=False
        off=c.post('/api/bridge/snapshot',json=data,headers=h)
        assert off.status_code==200 and off.json()['armed'] is False
        data['execution_enabled']=True
        c.post('/api/bridge/snapshot',json=data,headers=h)
        assert c.get('/api/state').json()['bridge']['armed'] is None


def test_drawdown_keeps_opening_dip_even_when_bar_recovers(monkeypatch):
    import joefx.core as core
    bars=[Candle(time=NOW+timedelta(hours=i),open=3000,high=3001,low=2999,close=3000) for i in range(100)]
    bars[62]=Candle(time=bars[62].time,open=2991,high=3001,low=2990.5,close=3000)
    monkeypatch.setattr(core,'_signal',lambda strategy,candles,rows,index:{'side':'buy' if index==60 else 'hold',
        'stop_loss':2990,'take_profit':3020,'signal_time':core.iso(candles[index].time)})
    result=run_backtest(bars,starting_cash=5000,symbol='XAUUSD',spread_price=.4,slippage_price=.05)
    trade=result['trades'][0]
    opening_equity=5000-7*trade['volume']/2+(2991-trade['entry_price'])*100*trade['volume']
    expected_dd=(5000-opening_equity)/5000*100
    assert result['max_drawdown_pct']==pytest.approx(expected_dd,abs=.00005)
    assert result['max_drawdown_pct']==pytest.approx(.3794)
    assert len({point['time'] for point in result['equity_curve']})==len(result['equity_curve'])
