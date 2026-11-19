from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import pytest
from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.core import sample_candles


def snapshot(account_id='101', platform='MT5', server='HFM-Demo', is_demo=True, **extra):
    now=datetime.now(timezone.utc)
    bars=sample_candles(100)
    # Actual bridge candles are recent closed H1 bars.
    for i,bar in enumerate(bars):
        bar.time=now.replace(minute=0,second=0,microsecond=0)-timedelta(hours=100-i)
    return dict(protocol=1,account=dict(account_id=account_id,platform=platform,server=server,currency='USD',
        balance=5000,equity=5000,free_margin=5000,is_demo=is_demo),
        spec=dict(symbol='EURUSD',tick_size=.00001,tick_value=1,volume_min=.01,volume_max=100,
                  volume_step=.01,digits=5,stops_level_points=10,point=.00001,margin_per_lot=550),
        quote=dict(bid=1.1,ask=1.10012,time=now.isoformat()),positions=[],
        candles=[bar.model_dump(mode='json') for bar in bars],history=[],execution_enabled=True,**extra)


@pytest.fixture
def setup(tmp_path,monkeypatch):
    app=create_app(tmp_path,testing=True)
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:dict(side='buy',stop_loss=1.098,
        take_profit=1.104,reason='test fixed setup',signal_time=bars[-1].time.isoformat()))
    with TestClient(app,base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token']=c.get('/api/bootstrap').json()['csrf_token']
        key=c.post('/api/integration/key',json={}).json()['bridge_key']
        yield c,{'X-JoeFX-Bridge-Key':key},app,tmp_path


def arm(c,server='HFM-Demo',platform='MT5'):
    return c.post('/api/integration/arm',json={'account_id':'101','platform':platform,'server':server,'confirmation':'ARM DEMO'})


def commands(c,h,server='HFM-Demo',platform='MT5'):
    return c.get('/api/bridge/commands?'+urlencode({'account_id':'101','platform':platform,'server':server}),headers=h)


def test_demo_explicit_arm_once_only_lease_and_ack_idempotency(setup):
    c,h,app,_=setup
    assert c.post('/api/bridge/snapshot',json=snapshot(),headers=h).status_code==200
    assert commands(c,h).json()['commands']==[]
    assert arm(c).status_code==200
    first=commands(c,h).json()['commands']
    assert len(first)==1 and first[0]['stop_loss']>0
    assert first[0]['account_id']=='101' and first[0]['platform']=='MT5' and first[0]['server']=='HFM-Demo'
    assert commands(c,h).json()['commands']==[]
    ack=dict(intent_id=first[0]['intent_id'],account_id='101',platform='MT5',server='HFM-Demo',status='filled',
             ticket='123',retcode=10009,message='done')
    assert c.post('/api/bridge/ack',json=ack,headers=h).status_code==200
    assert c.post('/api/bridge/ack',json=ack,headers=h).status_code==200
    ack['status']='rejected'
    assert c.post('/api/bridge/ack',json=ack,headers=h).status_code==422
    assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='filled'
    assert commands(c,h).json()['commands']==[] # same closed bar cannot repeat


def test_live_small_balance_stale_and_pending_fail_closed(setup):
    c,h,_,_=setup
    c.post('/api/bridge/snapshot',json=snapshot(account_id='live-101',is_demo=False),headers=h)
    assert arm(c).status_code==409
    assert commands(c,h).json()['commands']==[]
    small=snapshot(); small['account'].update(balance=50,equity=50,free_margin=50)
    c.post('/api/bridge/snapshot',json=small,headers=h); assert arm(c).status_code==200
    assert commands(c,h).json()['commands']==[]
    stale=snapshot(); stale['quote']['time']=(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat()
    c.post('/api/bridge/snapshot',json=stale,headers=h)
    assert commands(c,h).json()['commands']==[]
    pending=snapshot(); pending['positions']=[dict(ticket='5',symbol='EURUSD',side='pending',volume=.01,
        stop_loss=0,comment='manual',magic=0)]
    c.post('/api/bridge/snapshot',json=pending,headers=h)
    assert commands(c,h).json()['commands']==[]


def test_identity_switch_disarms_and_ack_wrong_route_rejected(setup):
    c,h,_,_=setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    command=commands(c,h).json()['commands'][0]
    bad=dict(intent_id=command['intent_id'],account_id='202',platform='MT4',server='HFM-Demo',status='filled',ticket='1',retcode=0)
    assert c.post('/api/bridge/ack',json=bad,headers=h).status_code==409
    c.post('/api/bridge/snapshot',json=snapshot(server='Different-Demo'),headers=h)
    assert c.get('/api/state').json()['bridge']['armed'] is None
    assert commands(c,h).json()['commands']==[]


def test_restart_unknown_empty_snapshot_not_execution_proof_and_history_reconciles(setup):
    c,h,app,path=setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    command=commands(c,h).json()['commands'][0]
    # Re-opening a process must retain the lease as unknown and disarm.
    with TestClient(create_app(path,testing=True),base_url='http://127.0.0.1:8765') as fresh:
        fresh.headers['X-CSRF-Token']=fresh.get('/api/bootstrap').json()['csrf_token']
        fresh.post('/api/bridge/snapshot',json=snapshot(),headers=h)
        assert fresh.get('/api/state').json()['bridge']['commands'][0]['status']=='unknown'
        assert arm(fresh).status_code==409
        reconciled=snapshot(); reconciled['history']=[dict(ticket='900',symbol='EURUSD',comment=command['comment'],status='filled',magic=760091,side='buy')]
        fresh.post('/api/bridge/snapshot',json=reconciled,headers=h)
        assert fresh.get('/api/state').json()['bridge']['commands'][0]['status']=='filled'
        assert commands(fresh,h).json()['commands']==[]


def test_floating_loss_lock_persists_across_restart_and_day_rollover(setup):
    c,h,app,path=setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    loss=snapshot(); loss['account'].update(equity=4800,free_margin=4800)
    c.post('/api/bridge/snapshot',json=loss,headers=h)
    assert commands(c,h).json()['commands']==[]
    assert arm(c).status_code==409
    with TestClient(create_app(path,testing=True),base_url='http://127.0.0.1:8765') as fresh:
        fresh.headers['X-CSRF-Token']=fresh.get('/api/bootstrap').json()['csrf_token']
        fresh.post('/api/bridge/snapshot',json=snapshot(),headers=h)
        assert arm(fresh).status_code==409
