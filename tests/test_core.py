import json
from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from joefx.core import (
    Account, Candle, Quote, RiskPolicy, SymbolSpec, analyze_candles,
    evaluate_risk, parse_csv, run_backtest, sample_candles, strategy_signal,
)


NOW = datetime(2026, 1, 8, 12, tzinfo=timezone.utc)


def account(equity=1000, **kw):
    return Account(account_id="demo-1", platform="MT5", server="Broker-Demo",
                   currency="USD", balance=equity, equity=equity,
                   free_margin=equity, is_demo=True, **kw)


def spec(**kw):
    values = dict(symbol="EURUSD", tick_size=.00001, tick_value=1,
                  volume_min=.01, volume_max=100, volume_step=.01,
                  digits=5, stops_level_points=10, point=.00001, margin_per_lot=550)
    return SymbolSpec(**(values | kw))


def risk(equity=1000, **kw):
    values = dict(account=account(equity), spec=spec(),
                  quote=Quote(bid=1.1, ask=1.10012, time=NOW), side="buy",
                  stop_loss=1.09812, policy=RiskPolicy(), positions=[],
                  day_start_equity=equity, peak_equity=equity, now=NOW)
    return evaluate_risk(**(values | kw))


def test_reject_nonfinite_and_invalid_candle_ranges():
    with pytest.raises(ValidationError):
        Candle(time=NOW, open=1, high=1.1, low=.9, close=float("nan"))
    with pytest.raises(ValidationError):
        Candle(time=NOW, open=1, high=.95, low=.9, close=1)
    with pytest.raises(ValidationError):
        Quote(bid=1.1, ask=1, time=NOW)
    with pytest.raises(ValidationError):
        SymbolSpec(**(spec().model_dump() | {"tick_value": 0}))
    with pytest.raises(ValidationError):
        Candle(time=NOW, open=1e308, high=1e308, low=1e308, close=1e308)


def test_small_account_does_not_round_up_to_broker_minimum():
    result = risk(50)
    assert not result["accepted"]
    assert result["volume"] == 0
    assert any("minimum" in x.lower() for x in result["reasons"])


def test_volume_rounds_down_and_never_exceeds_budget():
    result = risk(1111)
    assert result["accepted"]
    assert result["volume"] == .02
    assert result["risk_cash"] <= 1111 * .005
    assert result["risk_cash"] == pytest.approx(4)


@pytest.mark.parametrize("changes", [
    {"quote": Quote(bid=1.1, ask=1.10012, time=NOW-timedelta(seconds=16))},
    {"quote": Quote(bid=1.1, ask=1.10012, time=NOW+timedelta(seconds=10))},
    {"quote": Quote(bid=1.1, ask=1.101, time=NOW)},
    {"stop_loss": 1.101},
    {"day_start_equity": 1100},
    {"peak_equity": 1200},
    {"positions": [{"symbol": "EURUSD", "volume": .01, "stop_loss": 0}]},
    {"account": Account(account_id="x", platform="MT5", server="s", currency="USD",
                        balance=1000, equity=1000, free_margin=.1, is_demo=True)},
    {"spec": spec(tick_value_currency="EUR")},
])
def test_risk_fails_closed_for_dangerous_or_unknown_conditions(changes):
    assert not risk(**changes)["accepted"]


def test_unknown_existing_exposure_rejected_even_with_multiple_positions_allowed():
    result = risk(policy=RiskPolicy(max_positions=3),
                  positions=[{"symbol": "XAUUSD", "side": "buy", "volume": .01, "stop_loss": 2500}])
    assert not result["accepted"]
    assert any("exposure" in x.lower() for x in result["reasons"])


@pytest.mark.parametrize("side,stop", [("buy", 1.101), ("sell", 1.099),
                                        ("buy", 1.1), ("sell", 1.10012)])
@pytest.mark.parametrize("supplied_risk", [False, True])
def test_breached_existing_stop_never_releases_risk_budget(side, stop, supplied_risk):
    position = {"symbol": "EURUSD", "side": side, "volume": 1, "stop_loss": stop}
    if supplied_risk:
        position["risk_cash"] = 0
    result = risk(policy=RiskPolicy(max_positions=3), positions=[position])
    assert not result["accepted"]
    assert any("exposure" in reason.lower() for reason in result["reasons"])


def test_existing_risk_reduces_new_trade_budget():
    result = risk(policy=RiskPolicy(max_positions=3, max_total_risk_pct=.6),
                  positions=[{"symbol": "EURUSD", "side": "buy", "volume": .02,
                              "stop_loss": 1.098, "entry_price": 1.1}])
    assert result["accepted"]
    assert result["volume"] == .01
    assert result["existing_risk_cash"] == pytest.approx(4)
    assert result["risk_cash"] + result["existing_risk_cash"] <= 6.0000001


def test_csv_requires_unique_ordered_bars_and_valid_ranges():
    header = "time,open,high,low,close,volume\n"
    row = "2025-01-01T00:00:00Z,1.1,1.2,1,1.15,4\n"
    assert len(parse_csv(header + row)) == 1
    with pytest.raises(ValueError, match="strictly"):
        parse_csv(header + row + row)
    with pytest.raises(ValueError):
        parse_csv(header + "2025-01-01T00:00:00Z,1.1,1.0,1,1.15,4\n")
    with pytest.raises(ValueError, match="header"):
        parse_csv("time,time,open,high,low,close,volume\n"
                  "1999-01-01T00:00:00Z,2025-01-01T00:00:00Z,1.1,1.2,1,1.15,4\n")


def test_rsi14_seed_uses_fourteen_price_changes_not_thirteen():
    prices = [100] + [101, 100] * 6 + [101, 110]
    candles = [Candle(time=NOW+timedelta(hours=i), open=p, high=p, low=p, close=p)
               for i, p in enumerate(prices)]
    series = analyze_candles(candles)["series"]
    assert series[13]["rsi14"] is None
    assert series[14]["rsi14"] == pytest.approx(100 * 16 / 22)


def test_flat_series_has_finite_indicators_and_no_invented_edge():
    candles = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1, low=1.1, close=1.1)
               for i in range(80)]
    result = analyze_candles(candles)
    assert result["ema20"] == pytest.approx(1.1)
    assert result["atr14"] == 0
    assert result["rsi14"] == 50
    assert result["adx14"] == 0
    json.dumps(result, allow_nan=False)
    for strategy in ("trend", "breakout", "reversion"):
        assert strategy_signal(strategy, candles)["side"] == "hold"


def test_indicator_series_is_causal_and_sample_reproducible():
    candles = sample_candles(200)
    assert candles == sample_candles(200)
    before = analyze_candles(candles[:120])["series"][-1]
    after = analyze_candles(candles)["series"][119]
    assert before == after
    assert before["ema20"] is not None


def test_backtest_has_explicit_costs_validation_and_json_safe_output():
    result = run_backtest(sample_candles(), starting_cash=5000)
    assert result["data_source"] == "provided OHLC; provenance must be supplied by caller"
    assert result["assumptions"]["execution"] == "closed-bar signal; next-bar open"
    assert result["assumptions"]["same_bar_priority"] == "stop_loss"
    assert result["validation"]["out_of_sample"]["bars"] > 0
    assert len(result["validation"]["walk_forward"]) > 0
    assert result["monte_carlo"]["seed"] == 29
    json.dumps(result, allow_nan=False)
    for trade in result["trades"]:
        assert trade["entry_time"] > trade["signal_time"]
        assert trade["commission"] > 0
        assert trade["volume"] >= .01


def test_cost_increase_cannot_improve_same_fixed_zero_signal_series():
    bars = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1, low=1.1, close=1.1)
            for i in range(150)]
    a = run_backtest(bars, starting_cash=50)
    b = run_backtest(bars, starting_cash=50, spread_pips=10, slippage_pips=10)
    assert a["ending_cash"] == b["ending_cash"] == 50
    assert a["trade_count"] == 0


def test_backtest_small_account_skips_infeasible_lots():
    result = run_backtest(sample_candles(600), starting_cash=50)
    assert result["rejected_trade_count"] > 0
    assert all(trade["volume"] >= .01 for trade in result["trades"])


def test_backtest_validates_inputs():
    with pytest.raises(ValueError):
        run_backtest(sample_candles(100), starting_cash=float("inf"))
    with pytest.raises(ValueError):
        run_backtest(sample_candles(100), strategy="secret-winning-algo")
    with pytest.raises(ValueError):
        run_backtest(list(reversed(sample_candles(100))))


def test_same_bar_ambiguity_takes_stop_and_charges_full_round_trip(monkeypatch):
    import joefx.core as core
    bars = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1002, low=1.0998, close=1.1)
            for i in range(100)]
    bars[61] = Candle(time=bars[61].time, open=1.1, high=1.103, low=1.098, close=1.1)

    def fixed_setup(strategy, candles, rows, index):
        return {"side": "buy" if index == 60 else "hold", "stop_loss": 1.099,
                "take_profit": 1.102, "signal_time": core.iso(candles[index].time)}

    monkeypatch.setattr(core, "_signal", fixed_setup)
    result = run_backtest(bars, starting_cash=5000)
    assert result["trade_count"] == 1
    trade = result["trades"][0]
    assert trade["exit_reason"] == "stop_loss"
    assert trade["exit_price"] == pytest.approx(1.09897)
    assert trade["entry_price"] == pytest.approx(1.10015)
    assert trade["commission"] == pytest.approx(trade["volume"] * 7)
    assert result["ending_cash"] == pytest.approx(5000 + trade["pnl"])


def test_gap_through_stop_uses_worse_open_and_no_impossible_stop_fill(monkeypatch):
    import joefx.core as core
    bars = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1002, low=1.0998, close=1.1)
            for i in range(100)]
    bars[62] = Candle(time=bars[62].time, open=1.095, high=1.096, low=1.094, close=1.095)

    def fixed_setup(strategy, candles, rows, index):
        return {"side": "buy" if index == 60 else "hold", "stop_loss": 1.099,
                "take_profit": 1.102, "signal_time": core.iso(candles[index].time)}

    monkeypatch.setattr(core, "_signal", fixed_setup)
    trade = run_backtest(bars, starting_cash=5000)["trades"][0]
    assert trade["exit_price"] == pytest.approx(1.09497)
    assert trade["exit_price"] < trade["stop_loss"]


def test_observed_spread_gate_does_not_misclassify_slippage_as_spread(monkeypatch):
    import joefx.core as core
    bars = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1002, low=1.0998, close=1.1)
            for i in range(100)]
    bars[61] = Candle(time=bars[61].time, open=1.1, high=1.103, low=1.0998, close=1.102)

    def fixed_setup(strategy, candles, rows, index):
        return {"side": "buy" if index == 60 else "hold", "stop_loss": 1.099,
                "take_profit": 1.102, "signal_time": core.iso(candles[index].time)}

    monkeypatch.setattr(core, "_signal", fixed_setup)
    normal = run_backtest(bars, starting_cash=5000, spread_pips=1.2, slippage_pips=.3)
    stressed = run_backtest(bars, starting_cash=5000, spread_pips=2, slippage_pips=.3)
    assert normal["trade_count"] == stressed["trade_count"] == 1
    a, b = normal["trades"][0], stressed["trades"][0]
    assert b["entry_price"] - a["entry_price"] == pytest.approx(.00008)
    assert a["entry_time"] > a["signal_time"]
    assert b["entry_time"] > b["signal_time"]
    assert b["pnl"] / b["volume"] < a["pnl"] / a["volume"]
    assert b["risk_cash"] <= 25
    assert stressed["ending_cash"] < normal["ending_cash"]


def test_observed_spread_above_fixed_gate_is_explicitly_rejected(monkeypatch):
    import joefx.core as core
    bars = [Candle(time=NOW+timedelta(hours=i), open=1.1, high=1.1002, low=1.0998, close=1.1)
            for i in range(100)]

    def fixed_setup(strategy, candles, rows, index):
        return {"side": "buy" if index == 60 else "hold", "stop_loss": 1.099,
                "take_profit": 1.102, "signal_time": core.iso(candles[index].time)}

    monkeypatch.setattr(core, "_signal", fixed_setup)
    result = run_backtest(bars, starting_cash=5000, spread_pips=2.6, slippage_pips=0)
    assert result["trade_count"] == 0
    assert result["rejected_trade_count"] == 1
    assert result["assumptions"]["max_observed_spread_points"] == 25
