"""Upgrade safety: a .runtime created by the original release must keep working.

The fixture is the real `state` row written by commit 7744837 after a backtest,
paper trades, a gold switch, a headline, a calendar event, a terminal
snapshot, an armed demo route, a filled intent, a risk change and an
emergency stop/reset (see tests/fixtures/build_state_v1.py). It predates the
datasets table, forecast keys, contract_size and the silver spread cap.
"""
import gzip
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from joefx.app import create_app
from test_bridge import snapshot

FIXTURE = Path(__file__).parent / 'fixtures' / 'state_v1_7744837.json.gz'


@pytest.fixture
def v1_dir(tmp_path):
    payload = gzip.decompress(FIXTURE.read_bytes()).decode()
    db = sqlite3.connect(tmp_path / 'joefx.sqlite3')
    with db:  # the original schema: one table, no datasets
        db.execute('CREATE TABLE state (id INTEGER PRIMARY KEY CHECK(id=1), payload TEXT NOT NULL)')
        db.execute('INSERT INTO state(id,payload) VALUES(1,?)', (payload,))
    db.close()
    return tmp_path


@pytest.fixture
def client(v1_dir):
    with TestClient(create_app(v1_dir, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        c.bridge = {'X-JoeFX-Bridge-Key': c.post('/api/integration/key', json={}).json()['bridge_key']}
        yield c


def ok(response):
    assert response.status_code == 200, (response.request.url, response.status_code, response.text[:300])
    return response.json()


def test_v1_state_loads_and_gains_new_defaults(client):
    state = ok(client.get('/api/state'))
    assert state['market']['symbol'] == 'XAUUSD' and len(state['market']['candles']) == 600
    assert state['policy']['risk_per_trade_pct'] == .4          # operator's saved value survives
    assert state['policy']['silver_max_spread_price'] == .06    # new field defaulted
    assert [row['symbol'] for row in state['library']] == ['XAUUSD']  # library seeded from the active dataset
    assert state['forecast'] is None and state['forecast_eval'] is None
    assert [c['status'] for c in state['bridge']['commands']] == ['filled']
    assert state['agent']['automation'] is False and state['bridge']['armed'] is None  # restart safety


def test_every_major_path_works_on_upgraded_state(client):
    ok(client.post('/api/paper/step', json={}))
    ok(client.post('/api/backtest', json={'strategy': 'trend', 'starting_cash': 5000, 'symbol': 'XAUUSD'}))
    scan = ok(client.post('/api/scan', json={'equity': 5000, 'include_backtests': False}))
    assert scan['scanned'] == 1
    ok(client.post('/api/agent/run', json={'message': 'scan all pairs and inspect risk'}))
    ok(client.post('/api/bridge/snapshot', json=snapshot(), headers=client.bridge))
    ok(client.post('/api/market/sample-all', json={}))
    ok(client.post('/api/market/activate', json={'symbol': 'USDJPY'}))
    ok(client.post('/api/backtest', json={'strategy': 'breakout', 'starting_cash': 5000, 'symbol': 'USDJPY',
                                          'spread_pips': 1.3, 'slippage_pips': .3}))
    for _ in range(3):
        ok(client.post('/api/paper/step', json={}))
    ok(client.get('/api/export'))
    state = ok(client.get('/api/state'))
    assert state['market']['symbol'] == 'USDJPY' and len(state['library']) == 30


def test_upgrade_does_not_rewrite_on_read(v1_dir):
    """Opening and reading an old database must not change it beyond the startup audit."""
    from joefx.service import Service
    service = Service(v1_dir)
    first = sqlite3.connect(v1_dir / 'joefx.sqlite3').execute('SELECT payload FROM state').fetchone()[0]
    service.state(); service.state()
    second = sqlite3.connect(v1_dir / 'joefx.sqlite3').execute('SELECT payload FROM state').fetchone()[0]
    assert first == second
    assert json.loads(first)['audit'][-1]['event'] == 'server_start'
