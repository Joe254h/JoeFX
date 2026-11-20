"""Terminal data: watchlist summaries and the read-only position-size tool.

The watchlist lists every registry instrument with its provenance beside the
price, so a synthetic sample never looks like a live quote. The size tool runs
the same evaluate_risk path as paper replay and the scanner, takes risk % only
from the saved policy, never rounds a lot up and writes nothing.
"""
import math

import pytest
from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.core import INSTRUMENTS
from joefx.service import Conflict, Service


@pytest.fixture
def service(tmp_path):
    return Service(tmp_path)


def test_watchlist_lists_every_instrument_with_provenance(service):
    rows = {row['symbol']: row for row in service.state()['watchlist']}
    assert set(rows) == set(INSTRUMENTS)
    eurusd, gbpusd = rows['EURUSD'], rows['GBPUSD']
    assert eurusd['kind'] == 'synthetic' and eurusd['bars'] > 100 and len(eurusd['spark']) == 48
    assert eurusd['last'] == service.state()['market']['candles'][-1]['close']
    assert math.isclose(eurusd['change_pct'], (eurusd['last'] / eurusd['prev'] - 1) * 100, rel_tol=1e-9)
    assert eurusd['demo_execution'] is True and rows['GBPJPY']['demo_execution'] is False
    assert gbpusd['kind'] is None and gbpusd['last'] is None and gbpusd['spark'] == []  # no data: said, not invented


def test_watchlist_summary_follows_a_reimported_dataset(service):
    service.load_all_samples()
    before = {row['symbol']: row for row in service.state()['watchlist']}['GBPUSD']
    csv = 'time,open,high,low,close,volume\n' + '\n'.join(
        f'2026-01-{1 + i // 24:02d}T{i % 24:02d}:00:00Z,{c:.4f},{c + .001:.4f},{c - .001:.4f},{c:.4f},10'
        for i, c in ((i, 1.2 + i / 10000) for i in range(120)))
    service.market_import(__import__('joefx.models', fromlist=['MarketImport']).MarketImport(csv=csv, symbol='GBPUSD'))
    after = {row['symbol']: row for row in service.state()['watchlist']}['GBPUSD']
    assert after['kind'] == 'csv' and after['bars'] == 120 and after['last'] == pytest.approx(1.2119)
    assert after['last'] != before['last']


def test_size_at_50_dollars_says_no_trade_and_what_equity_would_fit(service):
    result = service.size('EURUSD', equity=50)
    assert result['accepted'] is False and result['volume'] == 0
    assert any('below the broker minimum' in reason for reason in result['reasons'])
    assert result['risk_budget'] == pytest.approx(0.25)
    assert result['equity_for_min_lot'] > 50
    # The stated equity really is enough for one minimum lot, and a bit less is not.
    assert service.size('EURUSD', equity=result['equity_for_min_lot'] * 1.001)['volume'] == pytest.approx(result['volume_min'])
    assert service.size('EURUSD', equity=result['equity_for_min_lot'] * 0.99)['accepted'] is False


@pytest.mark.parametrize('symbol', ['EURUSD', 'USDJPY', 'XAUUSD'])
def test_size_never_exceeds_the_budget_and_never_rounds_up(service, symbol):
    service.load_all_samples()
    result = service.size(symbol, equity=25_000, stop_atr=1.5)
    assert result['accepted'] is True
    assert result['volume'] * result['per_lot_risk'] <= result['risk_budget'] + 1e-9
    step = result['volume_step']
    assert (result['volume'] + step) * result['per_lot_risk'] > result['risk_budget']  # the largest size that fits
    assert math.isclose(round(result['volume'] / step) * step, result['volume'], abs_tol=1e-9)


def test_size_uses_the_saved_policy_and_writes_nothing(service):
    revision = service.store.revision
    baseline = service.size('EURUSD', equity=10_000)
    assert service.store.revision == revision  # read-only
    service.risk({'risk_per_trade_pct': 1.0})
    doubled = service.size('EURUSD', equity=10_000)
    assert doubled['risk_pct'] == 1.0 and doubled['risk_budget'] == pytest.approx(2 * baseline['risk_budget'])


def test_size_stop_sits_on_the_losing_side(service):
    buy, sell = service.size('EURUSD', equity=10_000, side='buy'), service.size('EURUSD', equity=10_000, side='sell')
    assert buy['stop_loss'] < buy['entry'] and sell['stop_loss'] > sell['entry']


def test_size_needs_a_dataset(service):
    with pytest.raises(Conflict, match='No GBPUSD dataset'):
        service.size('GBPUSD', equity=1000)


@pytest.mark.parametrize('body', [{'stop_atr': 0}, {'equity': -5}, {'side': 'long'}, {'symbol': 'BTCUSD'},
                                  {'equity': 'nan'}, {'stop_atr': 11}])
def test_size_endpoint_rejects_bad_input(tmp_path, body):
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.get('/api/bootstrap')
        assert c.get('/api/size', params=body).status_code == 422


def test_size_endpoint_defaults_to_the_active_dataset_and_paper_equity(tmp_path):
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        assert c.get('/api/size').status_code == 401  # still needs a browser session
        c.get('/api/bootstrap')
        result = c.get('/api/size').json()
        assert result['symbol'] == 'EURUSD' and result['equity'] == 50 and result['stop_atr'] == 2
        assert 'no order' in result['note']


def test_size_reports_the_binding_limit_when_daily_loss_is_tighter(service):
    """For a fresh account evaluate_risk's budget is the lowest of per-entry, aggregate,
    daily-loss and drawdown limits; the size tool used only the first two."""
    service.risk({'daily_loss_pct': 0.3})  # tighter than the 0.5% per-entry risk
    result = service.size('EURUSD', equity=10_000)
    assert result['risk_pct'] == 0.3 and result['risk_budget'] == pytest.approx(30)
    fits = service.size('EURUSD', equity=result['equity_for_min_lot'] * 1.001)
    assert fits['volume'] == pytest.approx(result['volume_min'])


def test_scanner_affordability_uses_the_binding_limit(service):
    service.risk({'max_drawdown_pct': 0.2})
    row = service.scan(equity=10_000, include_backtests=False, symbols=['EURUSD'])['results'][0]
    assert row['risk_budget_usd'] == pytest.approx(20)
