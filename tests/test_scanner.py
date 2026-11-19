"""Instrument scanner and dataset library."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.core import INSTRUMENTS, RiskPolicy, reference_spec, sample_candles
from joefx.scanner import scan_datasets
from joefx.service import Service

NOW = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)


def dataset(symbol, kind='synthetic', count=600):
    return {'symbol': symbol, 'spec': reference_spec(symbol).model_dump(), 'spec_basis': 'illustrative reference',
            'candles': [c.model_dump(mode='json') for c in sample_candles(count, symbol=symbol)],
            'source': {'kind': kind, 'label': f'{kind} {symbol}', 'updated_at': '2026-11-19T00:00:00Z'}}


def test_scan_reports_data_quality_setups_and_affordability():
    result = scan_datasets([dataset('EURUSD'), dataset('USDJPY', 'csv'), dataset('XAGUSD')],
                           equity=5000, policy=RiskPolicy(), now=NOW)
    assert result['scanned'] == 3 and result['synthetic_count'] == 2 and len(result['missing']) == 27
    row = next(r for r in result['results'] if r['symbol'] == 'USDJPY')
    assert row['pnl_conversion'] == 'inverse' and row['min_lot_stop_risk_usd'] > 0
    assert set(row['backtests']) == {'trend', 'breakout', 'reversion'}
    assert 'not a forecast' in result['ordering']
    for candidate in result['candidates']:
        assert candidate['risk_cash'] <= 5000 * .005 + 1e-9
    # Real data is listed before synthetic data.
    kinds = [c['source_kind'] for c in result['candidates']]
    assert kinds == sorted(kinds, key=lambda kind: kind == 'synthetic')


def test_small_account_scan_says_nothing_is_affordable():
    result = scan_datasets([dataset(s) for s in ('EURUSD', 'GBPUSD', 'XAUUSD')], equity=50,
                           policy=RiskPolicy(), include_backtests=False, now=NOW)
    assert result['candidates'] == [] and result['min_lot_affordable'] == []
    assert result['cheapest_min_lot']['risk_usd'] > 50 * .005


def test_library_fill_never_overwrites_real_data_and_scan_covers_all(tmp_path):
    service = Service(tmp_path)
    service.store.save_dataset(dataset('GBPUSD', 'csv'))
    added = service.load_all_samples()
    assert added['added'] == len(INSTRUMENTS) - 1 and added['kept_real'] == ['GBPUSD']
    index = {row['symbol']: row['kind'] for row in service.store.dataset_index()}
    assert len(index) == len(INSTRUMENTS) and index['GBPUSD'] == 'csv'
    result = service.scan(equity=10000, include_backtests=False)
    assert result['scanned'] == len(INSTRUMENTS) and result['missing'] == []
    # Activating a library dataset swaps the lab dataset and resets paper.
    assert service.activate_dataset('GBPUSD')['source'] == 'csv'
    assert service.state()['market']['symbol'] == 'GBPUSD'


def test_market_actions_store_datasets_in_library(tmp_path):
    service = Service(tmp_path)
    assert [row['symbol'] for row in service.store.dataset_index()] == ['EURUSD']
    service.market_sample('CADJPY')
    assert {row['symbol'] for row in service.state()['library']} == {'EURUSD', 'CADJPY'}


@pytest.mark.parametrize('message', ['scan all pairs', 'any setups?', 'show me opportunities across more currencies'])
def test_agent_scan_intent(tmp_path, message):
    service = Service(tmp_path)
    service.load_all_samples()
    response = service.agent_run(message)
    tool = next(t for t in response['tools'] if t['name'] == 'scan_instruments')
    assert tool['result']['scanned'] == len(INSTRUMENTS)
    assert 'synthetic' in response['answer'] and response['order_authority'] is False


def test_scan_api(tmp_path):
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        assert c.post('/api/market/sample-all', json={}).json()['added'] == len(INSTRUMENTS)
        result = c.post('/api/scan', json={'equity': 2000, 'symbols': ['EURUSD', 'AUDCAD'], 'include_backtests': False})
        assert result.status_code == 200 and result.json()['scanned'] == 2
        assert c.post('/api/scan', json={'symbols': ['BTCUSD']}).status_code == 422
        assert c.post('/api/market/activate', json={'symbol': 'AUDCAD'}).status_code == 200
        assert c.get('/api/state').json()['market']['symbol'] == 'AUDCAD'
