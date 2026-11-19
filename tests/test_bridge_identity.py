"""Regression scenarios for interleaved terminals and ambiguous broker results."""
from urllib.parse import urlencode

import pytest

from test_bridge import setup as bridge_setup, snapshot, arm, commands


def test_full_server_identity_required_before_a_command_can_be_consumed(bridge_setup):
    c,h,_,_=bridge_setup
    server='HFM Demo / A & 01'
    c.post('/api/bridge/snapshot',json=snapshot(server=server),headers=h)
    assert arm(c,server=server).status_code==200
    assert c.get('/api/bridge/commands?account_id=101&platform=MT5',headers=h).status_code==422
    assert commands(c,h,server='HFM Demo / B & 01').json()['commands']==[]
    assert c.get('/api/state').json()['bridge']['commands']==[]
    command=commands(c,h,server=server).json()['commands'][0]
    assert (command['account_id'],command['platform'],command['server'])==('101','MT5',server)


def test_stale_ui_cannot_arm_another_server_with_the_same_login(bridge_setup):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(server='Server-A'),headers=h)
    c.post('/api/bridge/snapshot',json=snapshot(server='Server-B'),headers=h)
    assert arm(c,server='Server-A').status_code==409
    assert arm(c,server='Server-B').status_code==200


def test_ack_routes_to_issuing_server_even_after_other_terminal_uploads(bridge_setup):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(server='Server-A'),headers=h)
    arm(c,server='Server-A')
    command=commands(c,h,server='Server-A').json()['commands'][0]
    c.post('/api/bridge/snapshot',json=snapshot(server='Server-B'),headers=h)
    ack={'intent_id':command['intent_id'],'account_id':'101','platform':'MT5','server':'Server-B',
         'status':'filled','ticket':'123','retcode':10009}
    assert c.post('/api/bridge/ack',json=ack,headers=h).status_code==409
    ack['server']='Server-A'
    assert c.post('/api/bridge/ack',json=ack,headers=h).status_code==200


def test_only_matching_magic_actual_position_or_market_deal_reconciles(bridge_setup):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    command=commands(c,h).json()['commands'][0]
    base={'ticket':'777','symbol':'EURUSD','side':'pending','volume':.01,
          'stop_loss':0,'comment':command['comment'],'magic':760091}
    pending=snapshot(); pending['positions']=[base]
    assert c.post('/api/bridge/snapshot',json=pending,headers=h).status_code==200
    assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='leased'
    wrong_magic=snapshot(); wrong_magic['positions']=[base|{'side':'buy','stop_loss':1.098,'magic':0}]
    c.post('/api/bridge/snapshot',json=wrong_magic,headers=h)
    assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='leased'
    for side,magic,symbol in [('pending',760091,'EURUSD'),('buy',0,'EURUSD'),('buy',760091,'GBPUSD')]:
        history=snapshot(); history['history']=[{'ticket':'888','symbol':symbol,'comment':command['comment'],'status':'closed','side':side,'magic':magic}]
        assert c.post('/api/bridge/snapshot',json=history,headers=h).status_code==200
        assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='leased'
    real=snapshot(); real['history']=[{'ticket':'999','symbol':'EURUSD','comment':command['comment'],'status':'filled','side':'buy','magic':760091}]
    assert c.post('/api/bridge/snapshot',json=real,headers=h).status_code==200
    assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='filled'


@pytest.mark.parametrize('retcode',[10008,10009,10010,10011,10012,10031,123456])
def test_mt5_ambiguous_or_success_code_cannot_be_definitively_rejected(bridge_setup,retcode):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    command=commands(c,h).json()['commands'][0]
    ack={'intent_id':command['intent_id'],'account_id':'101','platform':'MT5','server':'HFM-Demo',
         'status':'rejected','ticket':'123' if retcode==10009 else '', 'retcode':retcode}
    response=c.post('/api/bridge/ack',json=ack,headers=h)
    assert response.status_code in (200,422)
    state=c.get('/api/state').json()
    assert state['bridge']['commands'][0]['status'] in ('leased','unknown')
    assert commands(c,h).json()['commands']==[]


@pytest.mark.parametrize('retcode',[10006,-1])
def test_definitive_rejection_or_native_precheck_failure_is_accepted(bridge_setup,retcode):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h); arm(c)
    command=commands(c,h).json()['commands'][0]
    response=c.post('/api/bridge/ack',json={'intent_id':command['intent_id'],'account_id':'101','platform':'MT5',
        'server':'HFM-Demo','status':'rejected','ticket':'','retcode':retcode},headers=h)
    assert response.status_code==200 and response.json()['status']=='rejected'


@pytest.mark.parametrize('status,ticket,retcode',[('filled','123',128),('rejected','123',0),('rejected','',128),('rejected','',123456)])
def test_mt4_success_timeout_and_unknown_results_preserve_uncertainty(bridge_setup,status,ticket,retcode):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(platform='MT4'),headers=h); arm(c,platform='MT4')
    command=commands(c,h,platform='MT4').json()['commands'][0]
    response=c.post('/api/bridge/ack',json={'intent_id':command['intent_id'],'account_id':'101','platform':'MT4',
        'server':'HFM-Demo','status':status,'ticket':ticket,'retcode':retcode},headers=h)
    assert response.status_code in (200,422)
    assert c.get('/api/state').json()['bridge']['commands'][0]['status'] in ('leased','unknown')


def test_prefunding_zero_equity_is_observation_only_then_initializes(bridge_setup):
    c,h,_,_=bridge_setup
    zero=snapshot(); zero['account'].update(balance=0,equity=0,free_margin=0)
    assert c.post('/api/bridge/snapshot',json=zero,headers=h).status_code==200
    baseline=c.get('/api/state').json()['bridge']['baseline']
    assert baseline['initialized'] is False and baseline['locked'] is False
    assert arm(c).status_code==409
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    baseline=c.get('/api/state').json()['bridge']['baseline']
    assert baseline['initialized'] is True and baseline['locked'] is False
    assert baseline['day_start_equity']==5000 and baseline['peak_equity']==5000
    assert arm(c).status_code==200


def test_positive_equity_dropping_to_zero_keeps_real_loss_lock_after_refunding(bridge_setup):
    c,h,_,_=bridge_setup
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    zero=snapshot(); zero['account'].update(balance=0,equity=0,free_margin=0)
    c.post('/api/bridge/snapshot',json=zero,headers=h)
    assert c.get('/api/state').json()['bridge']['baseline']['locked'] is True
    c.post('/api/bridge/snapshot',json=snapshot(),headers=h)
    baseline=c.get('/api/state').json()['bridge']['baseline']
    assert baseline['initialized'] is True and baseline['locked'] is True
    assert arm(c).status_code==409
