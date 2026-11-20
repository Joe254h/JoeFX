"""Multi-instrument scanner over the local dataset library.

Pure functions: no I/O, no order authority. The scanner answers three
questions per instrument, in this order of honesty:

1. Is the data real (CSV/terminal) or synthetic, and how stale is it?
2. Does any frozen baseline strategy have a closed-bar setup right now?
3. Could that setup be sized inside the risk budget at the given equity,
   or does the broker minimum lot already exceed it?

Backtest figures are shown for context only. Ranking by them would be
selection on the same data, so the candidate order puts real data first
and labels any backtest-based ordering as a convenience, not an edge.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .core import (INSTRUMENTS, STRATEGIES, Account, Candle, Quote, RiskPolicy, SymbolSpec, _series, _signal,
                   analyze_candles, evaluate_risk, execution_symbol, iso, pnl_conversion, reference_costs,
                   run_backtest, usd_per_price_unit)

SCAN_BARS = 2_000  # tail used per instrument; plenty for H1 indicators and a holdout
UTC = timezone.utc


def fresh_account_risk_pct(policy: RiskPolicy) -> float:
    """Budget % evaluate_risk allows a flat account at its day-start and peak equity:
    the lowest of the per-entry, aggregate, daily-loss and drawdown limits."""
    return min(policy.risk_per_trade_pct, policy.max_total_risk_pct, policy.daily_loss_pct, policy.max_drawdown_pct)


def _account(equity: float) -> Account:
    return Account(account_id='scanner', platform='PAPER', server='JoeFX scanner', currency='USD',
                   balance=equity, equity=equity, free_margin=equity, is_demo=True)


def _sizing_spec(spec: SymbolSpec, close: float, stop: float, reference_close: float) -> SymbolSpec:
    """USD-base pairs: tick value depends on price, so size at the less favourable of close and stop."""
    if pnl_conversion(spec.symbol) == 'inverse':
        return spec.model_copy(update={'tick_value': usd_per_price_unit(spec, min(close, stop), reference_close) * spec.tick_size})
    return spec


def _sized(spec: SymbolSpec, close: float, reference_close: float, signal: dict, costs: dict,
           equity: float, policy: RiskPolicy, at: datetime) -> dict:
    """Size a hypothetical next-open entry with the same vetoes as paper replay."""
    quote = Quote(bid=close, ask=close + costs['spread_price'], time=at)
    sizing = _sizing_spec(spec, close, signal['stop_loss'], reference_close)
    risk = evaluate_risk(_account(equity), sizing, quote, signal['side'], signal['stop_loss'], policy, [],
                         equity, equity, now=at)
    return {k: risk[k] for k in ('accepted', 'volume', 'risk_cash', 'risk_budget', 'reasons')}


def size_position(dataset: dict, *, equity: float, policy: RiskPolicy, stop_atr: float, side: str) -> dict:
    """Read-only position size for a next-open entry with a stop of stop_atr x ATR(14).

    Uses evaluate_risk exactly as paper replay and the scanner do: risk % comes
    from the saved policy, sizes are floored to the broker step and an entry
    whose minimum lot exceeds the budget is refused, never rounded up. Also
    reports the equity at which one minimum lot would fit. Creates no intent.
    """
    symbol = dataset['symbol']
    bars = [Candle.model_validate(c) for c in dataset['candles'][-SCAN_BARS:]]
    spec = SymbolSpec.model_validate(dataset['spec'])
    atr = analyze_candles(bars)['atr14']
    if not atr:
        raise ValueError('At least 15 candles are needed for an ATR stop')
    close, reference_close = bars[-1].close, dataset['candles'][-1]['close']
    spread = reference_costs(symbol)['spread_price']
    at = bars[-1].time + timedelta(hours=1)
    entry = close + spread if side == 'buy' else close
    distance = stop_atr * atr
    stop = close - distance if side == 'buy' else entry + distance
    sizing = _sizing_spec(spec, close, stop, reference_close)
    risk = evaluate_risk(_account(equity), sizing, Quote(bid=close, ask=close + spread, time=at), side, stop, policy, [],
                         equity, equity, now=at)
    # Same formula evaluate_risk sizes with: price distance in ticks x tick value.
    per_lot = abs(entry - stop) / sizing.tick_size * sizing.tick_value
    min_lot_risk = per_lot * spec.volume_min
    pct = fresh_account_risk_pct(policy)
    return {'symbol': symbol, 'side': side, 'equity': equity, 'risk_pct': pct, 'risk_budget': risk['risk_budget'],
            'close': close, 'entry': entry, 'stop_loss': stop, 'stop_atr': stop_atr, 'atr14': atr,
            'stop_distance': abs(entry - stop), 'spread': spread, 'per_lot_risk': round(per_lot, 6),
            'volume_min': spec.volume_min, 'volume_step': spec.volume_step, 'min_lot_risk': round(min_lot_risk, 6),
            'equity_for_min_lot': round(min_lot_risk / (pct / 100), 2),
            'accepted': risk['accepted'], 'volume': risk['volume'], 'risk_cash': risk['risk_cash'], 'reasons': risk['reasons'],
            'source_kind': dataset['source']['kind'], 'demo_execution': execution_symbol(symbol) is not None,
            'note': 'Research sizing only; no order or intent is created. Costs, gaps and slippage can exceed the stop risk.'}


def _backtest_summary(bars: list[Candle], strategy: str, symbol: str, spec: dict, equity: float, risk_pct: float):
    result = run_backtest(bars, strategy=strategy, starting_cash=equity, symbol=symbol, spec=spec, risk_pct=risk_pct)
    oos = result['validation']['out_of_sample']
    return {'net_pnl': result['net_pnl'], 'return_pct': result['return_pct'], 'trades': result['trade_count'],
            'skipped': result['rejected_trade_count'], 'profit_factor': result['profit_factor'],
            'max_drawdown_pct': result['max_drawdown_pct'],
            'out_of_sample': {'return_pct': oos['return_pct'], 'trades': oos['trade_count'],
                              'profit_factor': oos['profit_factor']}}


def scan_instrument(dataset: dict, *, equity: float, policy: RiskPolicy, include_backtests: bool, now: datetime) -> dict:
    symbol = dataset['symbol']
    meta = INSTRUMENTS[symbol]
    bars = [Candle.model_validate(c) for c in dataset['candles'][-SCAN_BARS:]]
    spec = SymbolSpec.model_validate(dataset['spec'])
    costs = reference_costs(symbol)
    analysis = {k: v for k, v in analyze_candles(bars).items() if k not in ('series', 'method', 'warning')}
    last, close, reference_close = bars[-1], bars[-1].close, dataset['candles'][-1]['close']
    next_open = last.time + timedelta(hours=1)
    budget = equity * fresh_account_risk_pct(policy) / 100
    # Cheapest possible trade: minimum lot with a 2xATR stop (the baselines' stop).
    min_lot_risk = None
    if analysis['atr14']:
        stop_distance = 2 * analysis['atr14']
        min_lot_risk = round(stop_distance * usd_per_price_unit(spec, close - stop_distance, reference_close)
                             * spec.volume_min, 4)
    rows = _series(bars) if len(bars) >= 51 else None
    setups = []
    for strategy in STRATEGIES:
        signal = _signal(strategy, bars, rows, len(bars) - 1) if rows else {'side': 'hold', 'reason': 'Fewer than 51 bars'}
        if signal['side'] == 'hold':
            continue
        setups.append({'strategy': strategy, 'side': signal['side'], 'stop_loss': signal['stop_loss'],
                       'take_profit': signal['take_profit'], 'reason': signal['reason'],
                       'risk': _sized(spec, close, reference_close, signal, costs, equity, policy, next_open)})
    backtests = {}
    if include_backtests and len(bars) >= 100:
        for strategy in STRATEGIES:
            backtests[strategy] = _backtest_summary(bars, strategy, symbol, dataset['spec'], equity,
                                                    policy.risk_per_trade_pct)
    source = dataset['source']
    return {'symbol': symbol, 'name': meta['name'], 'group': meta['group'],
            'demo_execution': execution_symbol(symbol) is not None, 'pnl_conversion': pnl_conversion(symbol),
            'source_kind': source['kind'], 'source_label': source['label'], 'bars': len(dataset['candles']),
            'last_time': iso(last.time), 'data_age_hours': round((now - next_open).total_seconds() / 3600, 1),
            'close': close, 'regime': analysis['regime'], 'rsi14': analysis['rsi14'], 'adx14': analysis['adx14'],
            'atr14': analysis['atr14'], 'atr_pct': round(analysis['atr14'] / close * 100, 4) if analysis['atr14'] else None,
            'risk_budget_usd': round(budget, 4), 'min_lot_stop_risk_usd': min_lot_risk,
            'min_lot_affordable': min_lot_risk is not None and min_lot_risk <= budget,
            'setups': setups, 'backtests': backtests}


def _candidate_key(candidate: dict):
    oos = candidate['out_of_sample_return_pct']
    return (candidate['source_kind'] == 'synthetic', -(oos if oos is not None else float('-inf')), candidate['symbol'])


def scan_datasets(datasets: list[dict], *, equity: float, policy: RiskPolicy, include_backtests: bool = True,
                  now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    results, errors = [], []
    for dataset in datasets:
        try:
            results.append(scan_instrument(dataset, equity=equity, policy=policy,
                                           include_backtests=include_backtests, now=now))
        except (ValueError, KeyError, TypeError) as error:
            errors.append({'symbol': dataset.get('symbol'), 'error': f'{type(error).__name__}: dataset could not be scanned'})
    candidates = []
    for row in results:
        for setup in row['setups']:
            if setup['risk']['accepted']:
                oos = row['backtests'].get(setup['strategy'], {}).get('out_of_sample', {}).get('return_pct')
                candidates.append({'symbol': row['symbol'], 'strategy': setup['strategy'], 'side': setup['side'],
                                   'volume': setup['risk']['volume'], 'risk_cash': setup['risk']['risk_cash'],
                                   'stop_loss': setup['stop_loss'], 'take_profit': setup['take_profit'],
                                   'source_kind': row['source_kind'], 'data_age_hours': row['data_age_hours'],
                                   'demo_execution': row['demo_execution'], 'out_of_sample_return_pct': oos})
    candidates.sort(key=_candidate_key)
    setups = sum(len(row['setups']) for row in results)
    affordable = [row['symbol'] for row in results if row['min_lot_affordable']]
    cheapest = min((row for row in results if row['min_lot_stop_risk_usd'] is not None),
                   key=lambda row: row['min_lot_stop_risk_usd'], default=None)
    synthetic = sum(row['source_kind'] == 'synthetic' for row in results)
    return {
        'generated_at': iso(now), 'equity': equity, 'risk_per_trade_pct': policy.risk_per_trade_pct,
        'universe': len(INSTRUMENTS), 'scanned': len(results), 'synthetic_count': synthetic,
        'missing': sorted(set(INSTRUMENTS) - {row['symbol'] for row in results}),
        'setup_count': setups, 'candidates': candidates, 'min_lot_affordable': affordable,
        'cheapest_min_lot': ({'symbol': cheapest['symbol'], 'risk_usd': cheapest['min_lot_stop_risk_usd']}
                             if cheapest else None),
        'results': sorted(results, key=lambda row: (not row['setups'], row['symbol'])), 'errors': errors,
        'method': ('Latest closed H1 bar per dataset; frozen baselines (trend, breakout, reversion); next-open '
                   'entry sized with the same risk vetoes as paper replay at the given equity; 2xATR minimum-lot '
                   'stop risk shows whether the account can trade the instrument at all.'),
        'ordering': ('Candidates: non-synthetic data first, then the same strategy\'s out-of-sample return on '
                     'that dataset. A convenience ordering on already-seen data, not a forecast or an edge.'),
        'warning': ('Synthetic datasets only demonstrate the mechanics; their setups are not market signals. '
                    'Setups are closed-bar conditions, not orders; nothing here has order authority.'),
    }
