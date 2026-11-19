"""Multi-currency registry: 28 major/minor FX pairs plus spot gold and silver."""
from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.core import (EXECUTION_SYMBOLS, INSTRUMENTS, Candle, canonical_symbol, execution_symbol,
                        instrument_options, pnl_conversion, reference_costs, reference_spec, run_backtest,
                        sample_candles, usd_per_price_unit)

NOW = datetime(2026, 11, 19, 12, tzinfo=timezone.utc)


def test_registry_covers_all_28_major_pairs_and_two_metals():
    forex = [s for s, m in INSTRUMENTS.items() if m['kind'] == 'forex']
    assert len(forex) == 28 and set(INSTRUMENTS) - set(forex) == {'XAUUSD', 'XAGUSD'}
    for symbol in ('EURUSD', 'GBPJPY', 'AUDNZD', 'USDCAD', 'CHFJPY', 'NZDCHF'):
        assert symbol in INSTRUMENTS
    assert {o['id'] for o in instrument_options()} == set(INSTRUMENTS)
    assert instrument_options()[0]['id'] == 'EURUSD'


@pytest.mark.parametrize('raw,expected', [
    ('GBPUSD.pro', 'GBPUSD'), ('usdjpy-m', 'USDJPY'), ('XAGUSD', 'XAGUSD'), ('EURGBPi', 'EURGBP'),
    ('XAUUSD247', None), ('XAUUSD247.pro', None), ('BTCUSD', None), ('USDTRY', None),
])
def test_broker_symbols_map_to_registry(raw, expected):
    assert canonical_symbol(raw) == expected


def test_demo_execution_stays_limited_to_validated_routes():
    assert EXECUTION_SYMBOLS == ('EURUSD', 'XAUUSD')
    assert execution_symbol('EURUSD.pro') == 'EURUSD'
    assert execution_symbol('GBPUSD') is None and execution_symbol('XAGUSD') is None


def test_reference_contracts_preserve_existing_eurusd_and_gold_values():
    eur, gold = reference_spec('EURUSD'), reference_spec('XAUUSD')
    assert (eur.tick_value, eur.margin_per_lot, eur.volume_max) == (1.0, 550, 100)
    assert (gold.tick_value, gold.margin_per_lot, gold.volume_max) == (1.0, 1500, 60)
    assert reference_costs('EURUSD') == {'spread_price': .00012, 'slippage_price': .00003, 'commission_per_lot': 7,
                                         'spread_pips': 1.2, 'slippage_pips': .3}


@pytest.mark.parametrize('symbol', sorted(INSTRUMENTS))
def test_every_instrument_has_valid_reference_data_and_backtests(symbol):
    spec, costs = reference_spec(symbol), reference_costs(symbol)
    meta = INSTRUMENTS[symbol]
    assert spec.tick_value > 0 and spec.contract_size > 0 and costs['commission_per_lot'] == 7
    candles = sample_candles(200, symbol=symbol)
    assert abs(candles[-1].close / meta['reference_price'] - 1) < .2
    result = run_backtest(candles, strategy='breakout', starting_cash=5000, symbol=symbol)
    assert result['symbol'] == symbol and result['assumptions']['pnl_conversion'] == pnl_conversion(symbol)


def test_samples_differ_between_instruments_but_are_deterministic():
    a, b = sample_candles(120, symbol='GBPUSD'), sample_candles(120, symbol='AUDUSD')
    assert [c.close / a[0].close for c in a] != [c.close / b[0].close for c in b]
    assert sample_candles(120, symbol='GBPUSD') == a


def test_jpy_pairs_use_hundredth_pips():
    assert reference_costs('USDJPY')['spread_price'] == pytest.approx(.013)
    assert reference_spec('USDJPY').digits == 3 and INSTRUMENTS['EURJPY']['pip_size'] == .01


def test_usd_base_pair_value_per_price_unit_depends_on_price():
    spec = reference_spec('USDJPY')
    assert usd_per_price_unit(spec, 150) == pytest.approx(100_000 / 150)
    assert usd_per_price_unit(spec, 100) == pytest.approx(1000)
    # Terminal metadata has no contract size; it is inferred from the latest close.
    terminal = spec.model_copy(update={'contract_size': None})
    assert usd_per_price_unit(terminal, 100, reference_close=150) == pytest.approx(1000)
    assert pnl_conversion('EURUSD') == 'fixed' and pnl_conversion('GBPJPY') == 'static'


@pytest.mark.parametrize('side', ['buy', 'sell'])
def test_usdjpy_backtest_converts_pnl_at_the_exit_price(monkeypatch, side):
    import joefx.core as core
    bars = [Candle(time=NOW + timedelta(hours=i), open=150, high=150.1, low=149.9, close=150) for i in range(100)]
    bars[61] = Candle(time=bars[61].time, open=150, high=151.5, low=148.5, close=150)
    monkeypatch.setattr(core, '_signal', lambda strategy, candles, rows, index: {
        'side': side if index == 60 else 'hold', 'stop_loss': 149 if side == 'buy' else 151,
        'take_profit': 151.2 if side == 'buy' else 148.8, 'signal_time': core.iso(candles[index].time)})
    result = run_backtest(bars, starting_cash=5000, symbol='USDJPY', spread_pips=1, slippage_pips=0)
    trade = result['trades'][0]
    assert trade['exit_reason'] == 'stop_loss'
    expected_gross = (trade['exit_price'] - trade['entry_price']) * (1 if side == 'buy' else -1) \
        * 100_000 / trade['exit_price'] * trade['volume']
    assert trade['pnl'] == pytest.approx(expected_gross - 7 * trade['volume'])
    # Stop-price risk (USD) stays within the 0.5% budget at the realised conversion.
    assert -trade['pnl'] <= 5000 * .005 + 7 * trade['volume'] + 1e-6


def test_api_accepts_new_instruments_and_keeps_execution_closed(tmp_path):
    from test_bridge import snapshot
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        key = c.post('/api/integration/key', json={}).json()['bridge_key']
        assert c.post('/api/market/sample', json={'symbol': 'GBPJPY'}).status_code == 200
        state = c.get('/api/state').json()
        assert state['market']['symbol'] == 'GBPJPY' and len(state['instrument_options']) == 30
        assert state['fundamentals']['affected_currencies'] == ['GBP', 'JPY']
        result = c.post('/api/backtest', json={'strategy': 'trend', 'symbol': 'GBPJPY', 'starting_cash': 5000,
                                               'spread_pips': 2, 'slippage_pips': .3})
        assert result.status_code == 200 and result.json()['assumptions']['pip_size'] == .01
        assert c.post('/api/market/sample', json={'symbol': 'BTCUSD'}).status_code == 422
        observed = snapshot()
        observed['spec']['symbol'] = 'GBPUSD'
        assert c.post('/api/bridge/snapshot', json=observed, headers={'X-JoeFX-Bridge-Key': key}).status_code == 200
        blockers = c.get('/api/state').json()['bridge']['blockers']
        assert any('Only EURUSD' in reason for reason in blockers)


def test_silver_has_its_own_spread_gate():
    from joefx.core import Account, Quote, RiskPolicy, evaluate_risk
    account = Account(account_id='p', platform='PAPER', server='r', currency='USD', balance=20000,
                      equity=20000, free_margin=20000, is_demo=True)
    kwargs = dict(account=account, spec=reference_spec('XAGUSD'), side='buy', stop_loss=34.5,
                  policy=RiskPolicy(), positions=[], day_start_equity=20000, peak_equity=20000, now=NOW)
    assert evaluate_risk(quote=Quote(bid=35, ask=35.03, time=NOW), **kwargs)['accepted']
    wide = evaluate_risk(quote=Quote(bid=35, ask=35.08, time=NOW), **kwargs)
    assert not wide['accepted'] and any('Spread' in r for r in wide['reasons'])
