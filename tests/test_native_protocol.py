"""Native wire-format/installation contracts; these do not execute MQL code."""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
import io
from pathlib import Path
import zipfile

import pytest
from fastapi.testclient import TestClient
from joefx.app import create_app
from joefx.core import sample_candles
from joefx.models import Snapshot


def native_snapshot(platform):
    now = datetime.now(timezone.utc)
    candles = sample_candles(100)
    for i, bar in enumerate(candles):
        bar.time = now.replace(minute=0, second=0, microsecond=0)-timedelta(hours=100-i)
    return dict(protocol=1, account=dict(account_id='90001',platform=platform,server='HFM Demo & Test',
        currency='USD',balance=5000,equity=5000,free_margin=5000,is_demo=True),
        spec=dict(symbol='EURUSD',tick_size=.00001,tick_value=1,volume_min=.01,volume_max=100,
                  volume_step=.01,digits=5,stops_level_points=10,point=.00001,margin_per_lot=550),
        quote=dict(bid=1.1,ask=1.10012,time=now.isoformat()), positions=[],
        candles=[bar.model_dump(mode='json') for bar in candles],history=[],execution_enabled=True)


@pytest.mark.parametrize('platform,extension',[('MT4','mq4'),('MT5','mq5')])
def test_actual_adapter_download_contains_complete_original_sources(tmp_path,platform,extension):
    with TestClient(create_app(tmp_path,testing=True),base_url='http://127.0.0.1:8765') as client:
        client.headers['X-CSRF-Token']=client.get('/api/bootstrap').json()['csrf_token']
        response=client.get('/api/integration/download',params={'platform':platform})
        assert response.status_code==200
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            names=archive.namelist()
            assert f'JoeFX/{platform.lower()}/JoeFXBridge.{extension}' in names
            assert 'JoeFX/common/JoeFXCommon.mqh' in names
            assert 'JoeFX/README.md' in names
            assert not any('bridge.key' in name or '.runtime' in name for name in names)


@pytest.mark.parametrize('platform',['MT4','MT5'])
def test_native_wire_roundtrip_preserves_identity_and_uncertainty(tmp_path,monkeypatch,platform):
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:dict(side='buy',stop_loss=1.098,
        take_profit=1.104,reason='fixed protocol test'))
    data=native_snapshot(platform)
    Snapshot.model_validate(data)
    app=create_app(tmp_path,testing=True)
    with TestClient(app,base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token']=c.get('/api/bootstrap').json()['csrf_token']
        header={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
        assert c.post('/api/bridge/snapshot',json=data,headers=header).status_code==200
        route={'account_id':'90001','platform':platform,'server':'HFM Demo & Test'}
        assert c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'}).status_code==200
        command=c.get('/api/bridge/commands',params=route,headers=header).json()['commands'][0]
        assert all(command[key]==value for key,value in route.items())
        assert command['comment']=='JFX:'+command['intent_id'][:16]
        assert c.get('/api/bridge/commands',params=route,headers=header).json()['commands']==[]
        ack=route|dict(intent_id=command['intent_id'],status='unknown',ticket='',
                       retcode=10012 if platform=='MT5' else 128,message='simulated lost outcome')
        assert c.post('/api/bridge/ack',json=ack,headers=header).json()['status']=='unknown'
        data['positions']=[dict(ticket='123',symbol='EURUSD',side='pending',volume=.01,
            stop_loss=1.098,comment=command['comment'],magic=760091)]
        c.post('/api/bridge/snapshot',json=data,headers=header)
        assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='unknown'
        data['positions']=[]
        data['history']=[dict(ticket='123',symbol='EURUSD',side='buy',comment=command['comment'],
                              magic=760091,status='closed')]
        c.post('/api/bridge/snapshot',json=data,headers=header)
        assert c.get('/api/state').json()['bridge']['commands'][0]['status']=='filled'


@pytest.mark.parametrize('platform',['MT4','MT5'])
@pytest.mark.parametrize('side,sl,tp,expected_sl,expected_tp',[
    ('buy',1.0980032,1.104007,1.09801,1.10400),
    ('sell',1.102009,1.096001,1.10200,1.09601),
])
def test_atr_levels_snap_toward_entry_before_native_risk_check(tmp_path,monkeypatch,platform,side,sl,tp,expected_sl,expected_tp):
    monkeypatch.setattr('joefx.service.strategy_signal',lambda strategy,bars:dict(side=side,stop_loss=sl,
        take_profit=tp,reason='raw ATR-derived level regression'))
    app=create_app(tmp_path,testing=True)
    with TestClient(app,base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token']=c.get('/api/bootstrap').json()['csrf_token']
        h={'X-JoeFX-Bridge-Key':c.post('/api/integration/key',json={}).json()['bridge_key']}
        data=native_snapshot(platform)
        c.post('/api/bridge/snapshot',json=data,headers=h)
        route={'account_id':'90001','platform':platform,'server':'HFM Demo & Test'}
        c.post('/api/integration/arm',json=route|{'confirmation':'ARM DEMO'})
        command=c.get('/api/bridge/commands',params=route,headers=h).json()['commands'][0]
        assert command['stop_loss']==expected_sl and command['take_profit']==expected_tp
        assert Decimal(str(command['stop_loss']))%Decimal('.00001')==0
        assert Decimal(str(command['take_profit']))%Decimal('.00001')==0
        risk=c.get('/api/state').json()['bridge']['commands'][0]['risk']
        executable=data['quote']['ask'] if side=='buy' else data['quote']['bid']
        assert risk['risk_cash']==pytest.approx(abs(executable-expected_sl)/.00001*command['volume'])
        assert risk['estimated_total_risk']<=25
