"""Regenerate state_v1_7744837.json.gz: run the ORIGINAL JoeFX (commit 7744837).

    git worktree add --detach ../joefx-v1 7744837
    python tests/fixtures/build_state_v1.py ../joefx-v1 /tmp/v1-runtime

Then gzip the `state` row payload of /tmp/v1-runtime/joefx.sqlite3.
"""
import sys, json, sqlite3
from datetime import datetime, timedelta, timezone
old, out = sys.argv[1], sys.argv[2]
sys.path[:0] = [old, old + '/tests']
from fastapi.testclient import TestClient
import joefx.service as service_mod
from joefx.app import create_app
from test_bridge import snapshot
assert service_mod.__file__.startswith(old), service_mod.__file__
app = create_app(out, testing=True)
with TestClient(app, base_url='http://127.0.0.1:8765') as c:
    c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
    key = {'X-JoeFX-Bridge-Key': c.post('/api/integration/key', json={}).json()['bridge_key']}
    ok = lambda r: (r.status_code < 300) or sys.exit(f'{r.request.url} -> {r.status_code} {r.text[:200]}')
    ok(c.post('/api/backtest', json={'strategy': 'breakout', 'starting_cash': 5000}))
    ok(c.post('/api/paper/reset', json={'equity': 5000}))
    for _ in range(60): ok(c.post('/api/paper/step', json={}))
    ok(c.post('/api/market/sample', json={'symbol': 'XAUUSD'}))
    ok(c.post('/api/backtest', json={'strategy': 'trend', 'starting_cash': 5000, 'symbol': 'XAUUSD'}))
    for _ in range(20): ok(c.post('/api/paper/step', json={}))
    ok(c.post('/api/news/analyze', json={'headline': 'Fed signals patience as US inflation cools', 'source': 'manual'}))
    t = (datetime.now(timezone.utc) + timedelta(days=2)).replace(microsecond=0).isoformat()
    ok(c.post('/api/calendar/import', json={'events': [{'name': 'US CPI', 'time': t, 'currency': 'USD', 'impact': 'high',
        'actual': None, 'forecast': 3.1, 'previous': 3.2, 'source_url': 'https://www.bls.gov/schedule/news_release/cpi.htm'}]}))
    ok(c.post('/api/risk', json={'risk_per_trade_pct': .4}))
    ok(c.post('/api/bridge/snapshot', json=snapshot(), headers=key))
    ok(c.post('/api/integration/arm', json={'account_id': '101', 'platform': 'MT5', 'server': 'HFM-Demo', 'symbol': 'EURUSD', 'confirmation': 'ARM DEMO'}))
    service_mod.strategy_signal = lambda strategy, bars: dict(side='buy', stop_loss=1.098, take_profit=1.104, reason='fixture', signal_time=bars[-1].time.isoformat())
    cmds = c.get('/api/bridge/commands', params={'account_id': '101', 'platform': 'MT5', 'server': 'HFM-Demo', 'symbol': 'EURUSD'}, headers=key).json()
    intent = cmds['commands'][0]['intent_id']
    ok(c.post('/api/bridge/ack', json={'intent_id': intent, 'account_id': '101', 'platform': 'MT5', 'server': 'HFM-Demo', 'status': 'filled', 'ticket': '9001', 'retcode': 10009}, headers=key))
    ok(c.post('/api/emergency-stop', json={}))
    ok(c.post('/api/emergency-reset', json={'confirmation': 'RESET LOCAL STOP'}))
db = sqlite3.connect(out + '/joefx.sqlite3'); payload = db.execute('select payload from state').fetchone()[0]; db.close()
s = json.loads(payload)
print('old state keys:', sorted(s)); print('paper trades:', len(s['paper']['trades']), '| intents:', [x['status'] for x in s['bridge']['commands']], '| market:', s['market']['symbol'], len(s['market']['candles']), '| bytes:', len(payload))
