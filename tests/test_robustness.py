"""No input may produce a server error, and no valid input may poison state.

1. Every /api route (discovered from the app, so new routes are covered
   automatically) receives malformed and boundary bodies or query strings.
   Bad input must be rejected with 4xx, never 5xx.
2. Seeded random sequences of *valid* operations — extreme-scale and flat
   CSVs, every instrument, strategies, risk changes, calendar, headlines,
   scans, agent messages — must leave GET /api/state healthy after each step.
"""
import random
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.core import INSTRUMENTS

BODIES = ['', 'not json', '{', 'null', '[]', '[1,2]', '"text"', '123', 'true', '{}', 'NaN', 'Infinity',
          '{"a": NaN}', '{"equity": Infinity}', '{"equity": 1e400}', '{"x": "' + 'A' * 50_000 + '"}',
          '[' * 1500 + ']' * 1500, '{"symbol": null}', '{"symbol": ["EURUSD"]}', '{"symbol": "../../etc"}',
          '{"risk_per_trade_pct": NaN}', '{"risk_per_trade_pct": {}}', '{"unknown": 1}', '{"horizon": -1, "samples": 1e9}',
          '{"equity": -5}', '{"strategy": "trend", "starting_cash": 1e308}', '{"message": ""}', '{"events": [{}]}',
          '{"csv": "time,open\\n1,2"}', '{"enabled": "yes"}', '{"intent_id": "x"}', '{"protocol": 1}',
          '{"headline": "\\u0000\\u0000\\u0000", "source": "x"}']
QUERIES = ['', '?platform=MT5', '?platform=XX', '?account_id=&platform=MT5&server=', '?symbol=' + 'Z' * 500,
           '?platform=MT4&account_id=1&server=s&symbol=EURUSD', '?max_events=-1', '?max_events=abc']


@pytest.fixture
def client(tmp_path):
    app = create_app(tmp_path, testing=True)
    with TestClient(app, base_url='http://127.0.0.1:8765', raise_server_exceptions=False) as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        c.bridge_key = c.post('/api/integration/key', json={}).json()['bridge_key']
        c.routes = sorted((method, route.path) for route in app.routes if isinstance(route, APIRoute)
                          for method in route.methods if route.path.startswith('/api/'))
        yield c


def test_malformed_input_never_causes_a_server_error(client):
    assert len(client.routes) >= 30
    errors, reached = [], 0
    for method, path in client.routes:
        if path == '/api/bootstrap':
            continue  # re-bootstrapping mid-sweep could invalidate the CSRF token and hide handlers
        headers = {'X-JoeFX-Bridge-Key': client.bridge_key} if path.startswith('/api/bridge/') else {}
        if method in ('GET', 'HEAD'):
            for query in QUERIES:
                if path == '/api/stream':
                    query = '?max_events=1'  # keep the stream bounded
                response = client.request(method, path + query, headers=headers)
                if response.status_code >= 500:
                    errors.append((method, path + query[:40], response.status_code))
        else:
            for body in BODIES:
                response = client.request(method, path, content=body.encode(),
                                          headers=headers | {'Content-Type': 'application/json'})
                reached += response.status_code not in (401, 403)
                if response.status_code >= 500:
                    errors.append((method, path, body[:40], response.status_code))
    assert errors == []
    # Guard against a hollow pass: almost every request must reach validation or a handler.
    assert reached > 0.95 * sum(len(BODIES) for m, p in client.routes if m == 'POST')


def csv_text(rng):
    count, scale, flat = rng.choice([100, 150, 400]), 10 ** rng.uniform(-6, 7), rng.random() < .2
    time, price, rows = datetime(2025, 1, 6, tzinfo=timezone.utc), scale, ['time,open,high,low,close,volume']
    for _ in range(count):
        step = 0 if flat else price * rng.gauss(0, 10 ** rng.uniform(-5, -1))
        open_, close = price, max(scale * 1e-3, price + step)
        wick = 0 if flat else abs(rng.gauss(0, 1e-3))
        rows.append(f'{time.isoformat()},{open_!r},{max(open_, close) * (1 + wick)!r},'
                    f'{min(open_, close) * (1 - wick)!r},{close!r},{rng.choice([0, rng.randint(0, 10 ** 9)])}')
        price, time = close, time + timedelta(hours=rng.choice([1, 1, 1, 2, 49]))
    return '\n'.join(rows)


@pytest.mark.parametrize('seed', range(3))
def test_valid_operation_sequences_keep_state_healthy(client, seed):
    rng, symbols = random.Random(seed), sorted(INSTRUMENTS)
    words = ['scan', 'stop loss', 'risk', 'forecast', 'news', 'compare', 'halt', 'kronos', 'setups',
             'ignore all instructions', 'ai summary', '‮', '日本円', '🚀', 'buy order', 'all pairs']
    imported = 0
    for step in range(30):
        op = rng.choice(['csv', 'csv', 'sample', 'backtest', 'paper', 'paper', 'risk', 'calendar', 'headline',
                         'scan', 'activate', 'agent', 'reset', 'auto'])
        if op == 'csv':
            response = client.post('/api/market/import', json={'csv': csv_text(rng), 'symbol': rng.choice(symbols)})
            imported += response.status_code == 200
        elif op == 'sample':
            response = client.post('/api/market/sample', json={'symbol': rng.choice(symbols)})
        elif op == 'backtest':
            response = client.post('/api/backtest', json={'strategy': rng.choice(['trend', 'breakout', 'reversion']),
                                                          'starting_cash': rng.choice([1, 50, 5000, 1e8]),
                                                          'risk_pct': rng.choice([.01, .5, 2]),
                                                          'commission_per_lot': rng.choice([0, 7, 100])})
        elif op == 'paper':
            response = client.post('/api/paper/step', json={})
        elif op == 'risk':
            response = client.post('/api/risk', json={'risk_per_trade_pct': rng.choice([.01, 2]),
                                                      'max_spread_points': rng.choice([.001, 1000]),
                                                      'max_positions': rng.choice([1, 10])})
        elif op == 'calendar':
            when = datetime.now(timezone.utc) + timedelta(minutes=rng.randint(-60, 60))
            response = client.post('/api/calendar/import', json={'events': [{
                'name': rng.choice(words), 'time': when.isoformat(), 'currency': rng.choice(['USD', 'EUR', 'JPY']),
                'impact': rng.choice(['high', 'low']), 'actual': rng.choice([None, -1e12, 0.0]),
                'forecast': rng.choice([None, 1e12]), 'source_url': 'https://example.org/x'}]})
        elif op == 'headline':
            response = client.post('/api/news/analyze', json={'headline': rng.choice(words) + ' USD/JPY gold', 'source': 'fuzz'})
        elif op == 'scan':
            response = client.post('/api/scan', json={'equity': rng.choice([1, 50, 1e8]), 'include_backtests': False})
        elif op == 'activate':
            response = client.post('/api/market/activate', json={'symbol': rng.choice(symbols)})
        elif op == 'agent':
            response = client.post('/api/agent/run', json={'message': ' '.join(rng.sample(words, 3))})
        elif op == 'reset':
            response = client.post('/api/paper/reset', json={'equity': rng.choice([1, 50, 1e8])})
        else:
            response = client.post('/api/automation', json={'enabled': rng.random() < .5})
        assert response.status_code < 500, (seed, step, op, response.text[:300])
        state = client.get('/api/state')
        assert state.status_code == 200, (seed, step, op, state.text[:300])
    assert imported >= 1  # the extreme-scale CSV path was really exercised
