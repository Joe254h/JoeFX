"""Causal reference analytics and fail-closed monetary risk checks.

The reference backtester uses EURUSD/XAUUSD bid OHLC, explicit price costs and
USD tick metadata. It is not a tick-level or broker execution model.
"""

from __future__ import annotations

import csv
import io
import math
import random
import re
import statistics
import zlib
from datetime import datetime, timedelta, timezone
from decimal import Decimal, ROUND_FLOOR
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, StrictBool, ValidationError, field_validator, model_validator

UTC = timezone.utc
STRATEGIES = ("trend", "breakout", "reversion")
MAX_BARS = 20_000
WARMUP_BARS = 51  # closed bars needed before the first strategy signal


def utc_time(value):
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except (ValueError, OverflowError):
            raise ValueError("time must be a valid ISO8601 UTC timestamp") from None
    if not isinstance(value, datetime):
        raise ValueError("time must be an ISO8601 UTC timestamp")
    if value.tzinfo is None:
        raise ValueError("time must include a UTC offset")
    return value.astimezone(UTC)


def iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


class FiniteModel(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False, validate_assignment=True, extra="forbid")


class Candle(FiniteModel):
    time: datetime
    open: float = Field(gt=0, le=1e9)
    high: float = Field(gt=0, le=1e9)
    low: float = Field(gt=0, le=1e9)
    close: float = Field(gt=0, le=1e9)
    volume: float = Field(default=0, ge=0, le=1e15)

    _utc = field_validator("time", mode="before")(utc_time)

    @model_validator(mode="after")
    def valid_range(self):
        if self.high < max(self.open, self.close, self.low) or self.low > min(self.open, self.close):
            raise ValueError("OHLC prices must lie within low and high")
        return self


class SymbolSpec(FiniteModel):
    symbol: str = Field(min_length=1, max_length=32)
    tick_size: float = Field(ge=1e-12, le=1e9)
    tick_value: float = Field(ge=1e-12, le=1e12)
    volume_min: float = Field(gt=0, le=1e9)
    volume_max: float = Field(gt=0, le=1e9)
    volume_step: float = Field(ge=1e-12, le=1e9)
    digits: int = Field(ge=0, le=10)
    stops_level_points: int = Field(ge=0)
    point: float = Field(ge=1e-12, le=1e9)
    margin_per_lot: float = Field(gt=0, le=1e12)
    tick_value_currency: str = "ACCOUNT"
    # Units of base currency (or ounces) per lot. Optional: terminals do not
    # send it; research uses it to convert USD-base pairs' P/L at each price.
    contract_size: float | None = Field(default=None, gt=0, le=1e12)

    @model_validator(mode="after")
    def valid_sizes(self):
        if self.volume_min > self.volume_max or self.volume_step > self.volume_max:
            raise ValueError("inconsistent broker volume limits")
        return self


class Quote(FiniteModel):
    bid: float = Field(gt=0, le=1e9)
    ask: float = Field(gt=0, le=1e9)
    time: datetime

    _utc = field_validator("time", mode="before")(utc_time)

    @model_validator(mode="after")
    def valid_spread(self):
        if self.ask < self.bid:
            raise ValueError("ask must be at least bid")
        return self


class Account(FiniteModel):
    account_id: str = Field(min_length=1, max_length=100)
    platform: Literal["MT4", "MT5", "PAPER"]
    server: str = Field(min_length=1, max_length=120)
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    balance: float = Field(ge=0, le=1e12)
    equity: float = Field(ge=0, le=1e12)
    free_margin: float = Field(ge=-1e12, le=1e12)
    is_demo: StrictBool


class RiskPolicy(FiniteModel):
    risk_per_trade_pct: float = Field(default=.5, gt=0, le=2)
    daily_loss_pct: float = Field(default=2, gt=0, le=10)
    max_drawdown_pct: float = Field(default=8, gt=0, le=30)
    max_spread_points: float = Field(default=25, gt=0, le=1000)
    gold_max_spread_price: float = Field(default=.60, gt=0, le=10)
    max_positions: int = Field(default=1, ge=1, le=10)
    max_quote_age_seconds: int = Field(default=15, ge=1, le=60)
    max_total_risk_pct: float = Field(default=1, gt=0, le=5)
    silver_max_spread_price: float = Field(default=.06, gt=0, le=5)


# ---------------------------------------------------------------------------
# Instrument registry
#
# All 28 pairs of the eight major currencies plus spot gold and silver. The
# reference prices, spreads and margins are ILLUSTRATIVE research inputs, not
# broker quotes; an imported terminal contract always takes precedence.
# ---------------------------------------------------------------------------
MAJOR_CURRENCIES = ('EUR', 'GBP', 'AUD', 'NZD', 'USD', 'CAD', 'CHF', 'JPY')  # market quoting priority
CURRENCY_NAMES = {'EUR': 'Euro', 'GBP': 'British pound', 'AUD': 'Australian dollar', 'NZD': 'New Zealand dollar',
                  'USD': 'US dollar', 'CAD': 'Canadian dollar', 'CHF': 'Swiss franc', 'JPY': 'Japanese yen',
                  'XAU': 'Gold', 'XAG': 'Silver'}
# USD value of one unit, used only to derive reference prices, tick values and margin.
REFERENCE_USD_RATE = {'EUR': 1.10, 'GBP': 1.27, 'AUD': .66, 'NZD': .60, 'USD': 1.0,
                      'CAD': 1 / 1.36, 'CHF': 1 / .88, 'JPY': 1 / 150}
REFERENCE_LEVERAGE = 200
# Illustrative typical spreads in pips; anything above the 25-point policy cap
# (2.5 pips) is gated, which is the honest outcome for wide crosses.
REFERENCE_SPREAD_PIPS = {'EURUSD': 1.2, 'GBPUSD': 1.4, 'USDJPY': 1.3, 'AUDUSD': 1.3, 'NZDUSD': 1.6,
                         'USDCAD': 1.6, 'USDCHF': 1.6, 'EURGBP': 1.5, 'EURJPY': 1.8, 'EURCHF': 1.8,
                         'GBPJPY': 2.4, 'AUDJPY': 1.9, 'GBPAUD': 2.8, 'GBPNZD': 3.5, 'EURNZD': 3.0}
DEFAULT_CROSS_SPREAD_PIPS = 2.2
EXECUTION_SYMBOLS = ('EURUSD', 'XAUUSD')  # validated native demo routes; everything else is research-only


def _build_registry() -> dict:
    registry = {}
    for i, base in enumerate(MAJOR_CURRENCIES):
        for quote in MAJOR_CURRENCIES[i + 1:]:
            symbol, jpy = base + quote, quote == 'JPY'
            registry[symbol] = {
                'symbol': symbol, 'kind': 'forex', 'base': base, 'quote': quote,
                'group': 'major' if 'USD' in (base, quote) else 'cross',
                'name': f'{CURRENCY_NAMES[base]} / {CURRENCY_NAMES[quote]}',
                'price_unit': f'{quote} per {base}', 'cost_basis': 'pips',
                'tick_size': .001 if jpy else .00001, 'digits': 3 if jpy else 5,
                'pip_size': .01 if jpy else .0001, 'contract_size': 100_000, 'volume_max': 100,
                'reference_price': REFERENCE_USD_RATE[base] / REFERENCE_USD_RATE[quote],
                'margin_per_lot': round(100_000 * REFERENCE_USD_RATE[base] / REFERENCE_LEVERAGE, 2),
                'spread_pips': REFERENCE_SPREAD_PIPS.get(symbol, DEFAULT_CROSS_SPREAD_PIPS), 'slippage_pips': .3,
            }
    metals = {
        # Gold keeps the previously reviewed 100-ounce reference contract.
        'XAUUSD': dict(name='Gold / US dollar', tick_size=.01, digits=2, contract_size=100, volume_max=60,
                       reference_price=3000, margin_per_lot=1500, spread_price=.4, slippage_price=.05),
        'XAGUSD': dict(name='Silver / US dollar', tick_size=.001, digits=3, contract_size=5000, volume_max=50,
                       reference_price=35, margin_per_lot=875, spread_price=.03, slippage_price=.005),
    }
    for symbol, values in metals.items():
        registry[symbol] = values | {'symbol': symbol, 'kind': 'metal', 'base': symbol[:3], 'quote': 'USD',
                                     'group': 'metal', 'price_unit': 'USD per troy ounce', 'cost_basis': 'price',
                                     'pip_size': None}
    return registry


INSTRUMENTS = _build_registry()
_SYMBOL_PATTERN = re.compile(r'(%s)(?:[._-]?[A-Z0-9]{1,8})?' % '|'.join(sorted(INSTRUMENTS, key=len, reverse=True)))


def canonical_symbol(symbol: str) -> str | None:
    """Map a broker symbol (with optional suffix) to a registry instrument.

    XAUUSD247 is a distinct 24/7 product and stays excluded.
    """
    if not isinstance(symbol, str) or symbol.upper().startswith('XAUUSD247'):
        return None
    match = _SYMBOL_PATTERN.fullmatch(symbol.upper())
    return match.group(1) if match else None


def instrument(symbol: str) -> dict:
    name = canonical_symbol(symbol)
    if name is None:
        raise ValueError(f'Unsupported research instrument; choose one of {len(INSTRUMENTS)} registry symbols '
                         '(XAUUSD247 is excluded)')
    return INSTRUMENTS[name]


def execution_symbol(symbol: str) -> str | None:
    """Canonical name only when the native demo bridge has been validated for it."""
    name = canonical_symbol(symbol)
    return name if name in EXECUTION_SYMBOLS else None


def pnl_conversion(symbol: str) -> str:
    """How quote-currency P/L becomes USD for a USD research ledger."""
    spec = instrument(symbol)
    if spec['quote'] == 'USD':
        return 'fixed'      # P/L is already USD
    if spec['base'] == 'USD':
        return 'inverse'    # convert at the realised price
    return 'static'         # needs a third rate series; uses the contract's tick value


def reference_spec(symbol='EURUSD') -> SymbolSpec:
    meta = instrument(symbol)
    quote_usd = 1.0 if meta['quote'] == 'USD' else REFERENCE_USD_RATE[meta['quote']]
    return SymbolSpec(symbol=symbol, tick_size=meta['tick_size'],
                      tick_value=round(meta['tick_size'] * meta['contract_size'] * quote_usd, 10),
                      volume_min=.01, volume_max=meta['volume_max'], volume_step=.01,
                      digits=meta['digits'], stops_level_points=0, point=meta['tick_size'],
                      margin_per_lot=meta['margin_per_lot'], contract_size=meta['contract_size'])


def reference_costs(symbol='EURUSD') -> dict:
    meta = instrument(symbol)
    if meta['cost_basis'] == 'price':
        return {'spread_price': meta['spread_price'], 'slippage_price': meta['slippage_price'], 'commission_per_lot': 7}
    pip = meta['pip_size']
    return {'spread_price': round(meta['spread_pips'] * pip, 10), 'slippage_price': round(meta['slippage_pips'] * pip, 10),
            'commission_per_lot': 7, 'spread_pips': meta['spread_pips'], 'slippage_pips': meta['slippage_pips']}


def instrument_options() -> list[dict]:
    order = {'major': 0, 'cross': 1, 'metal': 2}
    return [{'id': name, 'name': meta['name'], 'group': meta['group'], 'kind': meta['kind'],
             'base': meta['base'], 'quote': meta['quote'], 'price_unit': meta['price_unit'],
             'cost_basis': meta['cost_basis'], 'pip_size': meta['pip_size'],
             'pnl_conversion': pnl_conversion(name),
             'demo_execution': name in EXECUTION_SYMBOLS,
             'reference_spec': reference_spec(name).model_dump(), 'default_costs': reference_costs(name),
             'metadata_basis': 'Illustrative research contract and static margin; terminal conditions take precedence'}
            for name, meta in sorted(INSTRUMENTS.items(), key=lambda item: (order[item[1]['group']], item[0] != 'EURUSD', item[0]))]


def usd_per_price_unit(spec: SymbolSpec, price: float, reference_close: float | None = None) -> float:
    """USD P/L per 1.0 price move per lot at ``price`` for a USD research ledger.

    USD-quoted instruments are linear. USD-base pairs (USDJPY, USDCHF, USDCAD)
    convert quote-currency P/L at the realised price, so a constant tick value
    misstates P/L whenever the price moves. Crosses have no conversion series
    in a single-instrument dataset and keep the contract's static tick value.
    """
    linear = spec.tick_value / spec.tick_size
    if pnl_conversion(spec.symbol) != 'inverse':
        return linear
    contract = spec.contract_size
    if contract is None:
        # Terminal/CSV metadata: the tick value was observed near the latest close.
        contract = linear * (reference_close or price)
    return contract / price


def _validated(candles: list[Candle], minimum=1) -> list[Candle]:
    if not minimum <= len(candles) <= MAX_BARS:
        raise ValueError(f"between {minimum} and {MAX_BARS} bars are required")
    if any(not isinstance(c, Candle) for c in candles):
        raise ValueError("candles must contain validated Candle models")
    if any(a.time >= b.time for a, b in zip(candles, candles[1:])):
        raise ValueError("bar times must be strictly increasing without duplicates")
    return candles


def sample_candles(count=600, seed=7, symbol='EURUSD') -> list[Candle]:
    if not isinstance(count, int) or not 1 <= count <= MAX_BARS:
        raise ValueError(f"count must be between 1 and {MAX_BARS}")
    rng = random.Random(seed)
    start = datetime(2025, 1, 6, tzinfo=UTC)
    previous = 1.085
    result = []
    for i in range(count):
        # Deliberately varied synthetic regimes, not historical prices or evidence of returns.
        drift = .00013 * math.sin(i / 45) + .00007 * math.sin(i / 13)
        close = max(.2, previous + drift + rng.gauss(0, .00032))
        wick = abs(rng.gauss(.00022, .00012))
        result.append(Candle(time=start + timedelta(hours=i), open=previous,
                             high=max(previous, close) + wick, low=min(previous, close) - wick,
                             close=close, volume=rng.randint(100, 2000)))
        previous = close
    name = canonical_symbol(symbol)
    if name is None:
        raise ValueError('Unsupported synthetic instrument')
    if name == 'EURUSD':
        return result
    if name not in ('XAUUSD',):
        # Other instruments get their own deterministic path so a multi-symbol
        # scan is not 30 copies of one series. EURUSD/XAUUSD keep seed 7.
        return _rescaled(sample_candles(count, seed + zlib.crc32(name.encode()) % 10_000, 'EURUSD'), name)
    # A deterministic demonstration scale, not a gold quote or historical series.
    return [Candle(time=c.time, volume=c.volume,
                   **{k: 3000 + (getattr(c, k) - 1.085) * 10000
                      for k in ('open', 'high', 'low', 'close')}) for c in result]


def _rescaled(candles: list[Candle], name: str) -> list[Candle]:
    """Map the EURUSD-shaped synthetic path onto another instrument's price level."""
    meta = INSTRUMENTS[name]
    if meta['kind'] == 'metal':
        # Same percentage volatility as the gold sample (~3x EURUSD), not a quote.
        scale = lambda x: meta['reference_price'] * (1 + (x - 1.085) * 10000 / 3000)
    else:
        scale = lambda x: meta['reference_price'] * x / 1.085
    return [Candle(time=c.time, volume=c.volume, **{k: scale(getattr(c, k)) for k in ('open', 'high', 'low', 'close')})
            for c in candles]


def parse_csv(text: str) -> list[Candle]:
    if not isinstance(text, str) or len(text.encode("utf-8")) > 4_000_000:
        raise ValueError("CSV must be text and at most 4 MB")
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    required = {"time", "open", "high", "low", "close", "volume"}
    if reader.fieldnames is None or len(reader.fieldnames) != len(required) or set(reader.fieldnames) != required:
        raise ValueError("CSV header must contain time,open,high,low,close,volume exactly")
    bars = []
    for line, row in enumerate(reader, 2):
        if len(bars) >= MAX_BARS:
            raise ValueError(f"CSV exceeds {MAX_BARS} bars")
        try:
            bars.append(Candle.model_validate(row))
        except (ValueError, TypeError) as exc:
            fields = sorted({str(issue['loc'][0]) for issue in exc.errors()
                             if issue['loc'] and issue['loc'][0] in required}) if isinstance(exc, ValidationError) else []
            detail = ', '.join(fields) if fields else 'time and OHLC/volume fields'
            raise ValueError(f"invalid candle at CSV line {line}; check {detail}") from None
    return _validated(bars)


def _ema(values, period):
    out = []
    state = values[0]
    alpha = 2 / (period + 1)
    for i, value in enumerate(values):
        state += alpha * (value - state)
        out.append(state if i >= period - 1 else None)
    return out


def _wilder(values, period):
    """Wilder smoothing, seeded by the first full arithmetic mean."""
    out = [None] * len(values)
    if len(values) < period:
        return out
    state = sum(values[:period]) / period
    out[period - 1] = state
    for i in range(period, len(values)):
        state = (state * (period - 1) + values[i]) / period
        out[i] = state
    return out


def _series(candles):
    close = [c.close for c in candles]
    e20, e50 = _ema(close, 20), _ema(close, 50)
    tr, gain, loss, plus, minus = [], [], [], [], []
    for i, c in enumerate(candles):
        prior = candles[max(0, i - 1)]
        change = c.close - prior.close if i else 0
        tr.append(max(c.high - c.low, abs(c.high - prior.close), abs(c.low - prior.close)))
        gain.append(max(change, 0))
        loss.append(max(-change, 0))
        up, down = c.high - prior.high, prior.low - c.low
        plus.append(up if i and up > down and up > 0 else 0)
        minus.append(down if i and down > up and down > 0 else 0)
    atr = _wilder(tr, 14)
    # Fourteen actual close-to-close changes need fifteen closes. The dummy
    # first-bar change must not dilute the initial Wilder averages.
    av_gain = [None] + _wilder(gain[1:], 14)
    av_loss = [None] + _wilder(loss[1:], 14)
    plus_sm, minus_sm = _wilder(plus, 14), _wilder(minus, 14)
    rsi, dx, rows = [], [], []
    for i, c in enumerate(candles):
        if av_gain[i] is None:
            rsi.append(None)
        elif av_gain[i] == av_loss[i] == 0:
            rsi.append(50.0)
        elif av_loss[i] == 0:
            rsi.append(100.0)
        else:
            rsi.append(100 - 100 / (1 + av_gain[i] / av_loss[i]))
        if atr[i] is None:
            dx.append(None)
        else:
            denom = plus_sm[i] + minus_sm[i]
            dx.append(100 * abs(plus_sm[i] - minus_sm[i]) / denom if denom else 0.0)
    valid_dx = [x for x in dx if x is not None]
    smooth_dx = _wilder(valid_dx, 14)
    adx = [None] * (len(candles) - len(valid_dx)) + smooth_dx
    for i, c in enumerate(candles):
        window = close[max(0, i - 19):i + 1]
        mean = statistics.fmean(window) if i >= 19 else None
        std = statistics.pstdev(window) if mean is not None else None
        prior20 = candles[max(0, i - 20):i]
        regime = "warming_up"
        if e50[i] is not None and adx[i] is not None:
            regime = "trending" if adx[i] >= 25 else "ranging" if adx[i] < 20 else "transition"
        rows.append({"time": iso(c.time), "open": c.open, "high": c.high, "low": c.low,
                     "close": c.close, "volume": c.volume, "ema20": e20[i], "ema50": e50[i],
                     "atr14": atr[i], "rsi14": rsi[i], "adx14": adx[i],
                     "bollinger_mid": mean,
                     "bollinger_upper": mean + 2 * std if mean is not None else None,
                     "bollinger_lower": mean - 2 * std if mean is not None else None,
                     # Donchian excludes the current candle so a causal breakout is possible.
                     "donchian_high": max(x.high for x in prior20) if i >= 20 else None,
                     "donchian_low": min(x.low for x in prior20) if i >= 20 else None,
                     "regime": regime})
    return rows


def analyze_candles(candles: list[Candle]) -> dict:
    _validated(candles)
    rows = _series(candles)
    latest = rows[-1]
    return {**{k: latest[k] for k in ("ema20", "ema50", "atr14", "rsi14", "adx14",
                                     "bollinger_mid", "bollinger_upper", "bollinger_lower",
                                     "donchian_high", "donchian_low", "regime")},
            "bars": len(candles), "last_time": latest["time"], "series": rows[-300:],
            "method": "causal closed bars; EMA seeded from first close; Wilder RSI seeded from 14 actual changes; ATR first TR=high-low; directional movement first bar=0; ADX smooths 14 valid DX values",
            "warning": "Indicators describe supplied prices; they do not establish a profitable edge."}


def _signal(strategy, candles, rows, index):
    c, x = candles[index], rows[index]
    hold = {"side": "hold", "stop_loss": None, "take_profit": None,
            "reason": "No qualifying closed-bar setup", "strategy": strategy,
            "signal_time": iso(c.time)}
    if index < 50 or not x["atr14"] or x["adx14"] is None:
        return hold | {"reason": "At least 51 closed bars and nonzero ATR are required"}
    side = "hold"
    if strategy == "trend":
        # A bounded continuation setup; ADX is a descriptive filter, not a prediction.
        if x["adx14"] >= 20 and x["ema20"] > x["ema50"] and c.close > x["ema20"] and 50 <= x["rsi14"] <= 72:
            side = "buy"
        elif x["adx14"] >= 20 and x["ema20"] < x["ema50"] and c.close < x["ema20"] and 28 <= x["rsi14"] <= 50:
            side = "sell"
    elif strategy == "breakout":
        if c.close > x["donchian_high"] and x["adx14"] >= 18:
            side = "buy"
        elif c.close < x["donchian_low"] and x["adx14"] >= 18:
            side = "sell"
    elif strategy == "reversion":
        if x["adx14"] < 25 and c.close < x["bollinger_lower"] and x["rsi14"] < 35:
            side = "buy"
        elif x["adx14"] < 25 and c.close > x["bollinger_upper"] and x["rsi14"] > 65:
            side = "sell"
    if side == "hold":
        return hold
    direction = 1 if side == "buy" else -1
    distance = 2 * x["atr14"]
    return hold | {"side": side, "stop_loss": c.close - direction * distance,
                   "take_profit": c.close + direction * distance * 1.5,
                   "reason": f"{strategy.title()} baseline qualified on a closed bar; ATR stop and 1.5R target"}


def strategy_signal(strategy: str, candles: list[Candle]) -> dict:
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {', '.join(STRATEGIES)}")
    _validated(candles)
    return _signal(strategy, candles, _series(candles), len(candles) - 1)


def _floor_volume(value, step):
    return float((Decimal(str(value)) / Decimal(str(step))).quantize(Decimal("1"), rounding=ROUND_FLOOR)
                 * Decimal(str(step)))


def spread_gate(spec: SymbolSpec, policy: RiskPolicy) -> float:
    """Maximum observed bid/ask spread, in price units."""
    name = canonical_symbol(spec.symbol)
    if name == 'XAUUSD':
        return policy.gold_max_spread_price
    if name == 'XAGUSD':
        return policy.silver_max_spread_price
    return policy.max_spread_points * spec.point


def evaluate_risk(account: Account, spec: SymbolSpec, quote: Quote, side: str,
                  stop_loss: float, policy: RiskPolicy, positions: list[dict],
                  day_start_equity: float, peak_equity: float, now=None) -> dict:
    """Authorize size only. Caller must recheck broker conditions before execution.

    Tick value and margin are account-currency estimates supplied by the terminal.
    Position risk measures remaining loss from current liquidation price to stop,
    because current equity already includes floating P/L. An explicit risk_cash
    is accepted only when finite/nonnegative and metadata currency matches.
    Same-symbol stops must still be on the unbreached side of the current quote.
    Returned risk_cash is stop-price risk, excluding fees, slippage and gap risk;
    the execution layer must reserve cost/slippage buffers independently.
    """
    reasons = []
    out = {"accepted": False, "volume": 0.0, "risk_cash": 0.0,
           "existing_risk_cash": 0.0, "risk_budget": 0.0, "reasons": reasons}
    now = utc_time(now or datetime.now(UTC))
    age = (now - quote.time).total_seconds()
    if age < -2 or age > policy.max_quote_age_seconds:
        reasons.append("Quote is stale or from the future")
    if side not in ("buy", "sell"):
        reasons.append("Trade side must be buy or sell")
    if not isinstance(stop_loss, (int, float)) or not math.isfinite(stop_loss) or stop_loss <= 0:
        reasons.append("A finite positive protective stop is required")
        return out
    if spec.tick_value_currency not in ("ACCOUNT", account.currency):
        reasons.append("Tick-value currency does not match account currency")
    spread_limit = spread_gate(spec, policy)
    if quote.ask - quote.bid > spread_limit + max(1e-12, spec.point * 1e-8):
        reasons.append("Spread exceeds the configured maximum")
    min_distance = max(spec.stops_level_points * spec.point, spec.tick_size)
    if side == "buy" and quote.bid - stop_loss < min_distance - 1e-12:
        reasons.append("Buy stop must be below bid and satisfy the broker stop distance")
    if side == "sell" and stop_loss - quote.ask < min_distance - 1e-12:
        reasons.append("Sell stop must be above ask and satisfy the broker stop distance")
    if len(positions) >= policy.max_positions:
        reasons.append("Maximum account-wide position count reached")
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0
               for v in (day_start_equity, peak_equity, account.equity)):
        reasons.append("Valid positive daily and peak equity baselines are required")
        return out
    daily_remaining = account.equity - day_start_equity * (1 - policy.daily_loss_pct / 100)
    dd_remaining = account.equity - peak_equity * (1 - policy.max_drawdown_pct / 100)
    if daily_remaining <= 0:
        reasons.append("Daily equity loss limit reached, including floating P/L")
    if dd_remaining <= 0:
        reasons.append("Peak equity drawdown limit reached, including floating P/L")
    existing = 0.0
    for p in positions:
        try:
            volume, stop = float(p["volume"]), float(p["stop_loss"])
            if not math.isfinite(volume) or not math.isfinite(stop) or volume <= 0 or stop <= 0:
                raise ValueError("unprotected")
            if p.get("risk_currency", account.currency) != account.currency:
                raise ValueError("unknown currency")
            if p.get("side") not in ("buy", "sell"):
                raise ValueError("unknown side")
            same_symbol = p.get("symbol") == spec.symbol
            if same_symbol:
                liquidation = quote.bid if p["side"] == "buy" else quote.ask
                distance = liquidation - stop if p["side"] == "buy" else stop - liquidation
                if distance <= 0:
                    raise ValueError("existing stop is breached or inconsistent with current quote")
            if "risk_cash" in p:
                remaining = float(p["risk_cash"])
                if not math.isfinite(remaining) or remaining < 0:
                    raise ValueError("unknown risk")
            elif same_symbol:
                remaining = float(Decimal(str(distance)) / Decimal(str(spec.tick_size))
                                  * Decimal(str(spec.tick_value)) * Decimal(str(volume)))
            else:
                raise ValueError("unknown symbol")
            if not math.isfinite(remaining) or not math.isfinite(existing + remaining):
                raise ValueError("unbounded exposure")
            existing += remaining
        except (ValueError, TypeError, KeyError, OverflowError):
            reasons.append("Existing exposure is unknown or lacks a valid protective stop")
    out["existing_risk_cash"] = round(existing, 8)
    existing = round(existing, 8)
    budget = round(min(account.equity * policy.risk_per_trade_pct / 100,
                       account.equity * policy.max_total_risk_pct / 100 - existing,
                       daily_remaining - existing, dd_remaining - existing), 8)
    out["risk_budget"] = max(0, round(budget, 8))
    if budget <= 0:
        reasons.append("No account-wide monetary risk budget remains")
    if reasons:
        return out
    entry = quote.ask if side == "buy" else quote.bid
    per_lot = float(abs(Decimal(str(entry)) - Decimal(str(stop_loss)))
                    / Decimal(str(spec.tick_size)) * Decimal(str(spec.tick_value)))
    volume = _floor_volume(min(budget / per_lot, spec.volume_max), spec.volume_step)
    # Decimal quotient prevents float artifacts from ever rounding a size upward.
    while volume > 0 and volume * per_lot > budget + 1e-10:
        volume = _floor_volume(max(0, volume - spec.volume_step), spec.volume_step)
    if volume + 1e-12 < spec.volume_min:
        reasons.append("Risk-compliant volume is below the broker minimum; trade skipped")
        return out
    if spec.margin_per_lot * volume > account.free_margin * .95:
        reasons.append("Insufficient free margin with a 5% reserve")
        return out
    return out | {"accepted": True, "volume": volume,
                  "risk_cash": round(volume * per_lot, 8)}


def _summary(trades, curve, cash, starting_cash, rejected, equity_observations=None):
    pnls = [x["pnl"] for x in trades]
    wins = sum(x for x in pnls if x > 0)
    losses = -sum(x for x in pnls if x < 0)
    peak, dd = starting_cash, 0
    observations = equity_observations if equity_observations is not None else [p['equity'] for p in curve]
    for equity in observations:
        peak = max(peak, equity)
        dd = max(dd, (peak - equity) / peak * 100 if peak else 0)
    return {"starting_cash": round(starting_cash, 8), "ending_cash": round(cash, 8),
            "net_pnl": round(cash - starting_cash, 8),
            "return_pct": round((cash / starting_cash - 1) * 100, 4),
            "trade_count": len(trades), "win_rate_pct": round(sum(x > 0 for x in pnls) / len(pnls) * 100, 3) if pnls else 0,
            "profit_factor": round(wins / losses, 6) if losses else None,
            "max_drawdown_pct": round(dd, 4), "rejected_trade_count": rejected}


def _simulate(candles, rows, strategy, starting_cash, spread, slip, commission, risk_pct, spec,
              start=51, end=None):
    end = end or len(candles)
    cash, position, trades, curve, rejected = starting_cash, None, [], [], 0
    equity_observations = []
    day, daily_start, peak = None, starting_cash, starting_cash
    reference_close = candles[-1].close
    inverse = pnl_conversion(spec.symbol) == 'inverse'

    def cash_per_price(price):
        return usd_per_price_unit(spec, price, reference_close)
    # The observed broker spread gate is fixed. Modeled adverse slippage is a
    # separate execution cost, not extra quoted spread and not permission to
    # widen the gate when testing higher costs.
    policy = RiskPolicy(risk_per_trade_pct=risk_pct, max_spread_points=25)

    def mark(price):
        if not position:
            return cash
        exit_price = price if position["side"] == "buy" else price + spread
        direction = 1 if position["side"] == "buy" else -1
        return cash + direction * (exit_price - position["entry_price"]) * cash_per_price(exit_price) * position["volume"]

    def close(price, bar, reason):
        nonlocal cash, position
        direction = 1 if position["side"] == "buy" else -1
        gross = direction * (price - position["entry_price"]) * cash_per_price(price) * position["volume"]
        fee = commission * position["volume"]
        cash += gross - fee / 2
        trades.append(position | {"exit_time": iso(bar.time), "exit_price": price,
                                  "gross_pnl": round(gross, 8), "commission": round(fee, 8),
                                  "pnl": round(gross - fee, 8), "exit_reason": reason})
        position = None

    for i in range(start, end):
        bar = candles[i]
        open_equity = mark(bar.open)
        equity_observations.append(open_equity)
        peak = max(peak, open_equity)
        if bar.time.date() != day:
            day, daily_start = bar.time.date(), open_equity
        had_position = position is not None
        if not had_position:
            signal = _signal(strategy, candles, rows, i - 1)
            if signal["side"] != "hold" and cash > 0:
                side = signal["side"]
                quote = Quote(bid=bar.open, ask=bar.open + spread, time=bar.time)
                acct = Account(account_id="reference", platform="PAPER", server="synthetic-reference",
                               currency="USD", balance=max(0, cash), equity=max(0, cash), free_margin=cash, is_demo=True)
                # Gate using the observable quote and original protective stop.
                # Model adverse entry/exit slippage and fees separately in fills
                # and the stricter cost-inclusive size cap below.
                adjusted = Quote(bid=max(spec.tick_size, bar.open - slip), ask=bar.open + spread + slip, time=bar.time)
                adjusted_stop = signal["stop_loss"] - slip if side == "buy" else signal["stop_loss"] + slip
                # USD-base pairs: value the stop distance at the lower of entry
                # and stop, where each price unit is worth the most USD.
                sizing_spec = (spec.model_copy(update={'tick_value': cash_per_price(min(bar.open, signal["stop_loss"])) * spec.tick_size})
                               if inverse else spec)
                risk = evaluate_risk(acct, sizing_spec, quote, side, signal["stop_loss"], policy, [],
                                     daily_start, peak, now=bar.time)
                entry = adjusted.ask if side == "buy" else adjusted.bid
                per_lot = abs(entry - adjusted_stop) * cash_per_price(min(entry, adjusted_stop)) + commission
                volume = _floor_volume(min(risk["volume"], risk["risk_budget"] / per_lot if per_lot else 0), spec.volume_step)
                target = signal["take_profit"]
                valid_target = target > entry if side == "buy" else target < entry
                if risk["accepted"] and volume + 1e-12 >= spec.volume_min and valid_target:
                    position = {"side": side, "volume": volume, "entry_time": iso(bar.time),
                                "signal_time": signal["signal_time"], "entry_price": entry,
                                "stop_loss": signal["stop_loss"], "take_profit": target,
                                "risk_cash": round(volume * per_lot, 8)}
                    cash -= commission * volume / 2
                else:
                    rejected += 1
        if position:
            p = position
            if p["side"] == "buy":
                if bar.low <= p["stop_loss"]:
                    close(min(bar.open, p["stop_loss"]) - slip, bar, "stop_loss")
                elif bar.high >= p["take_profit"]:
                    close(p["take_profit"] - slip, bar, "take_profit")
            else:
                if bar.high + spread >= p["stop_loss"]:
                    close(max(bar.open + spread, p["stop_loss"]) + slip, bar, "stop_loss")
                elif bar.low + spread <= p["take_profit"]:
                    close(p["take_profit"] + slip, bar, "take_profit")
        equity = mark(bar.close)
        equity_observations.append(equity)
        peak = max(peak, equity)
        curve.append({"time": iso(bar.time), "equity": round(equity, 8), "balance": round(cash, 8)})
    if position:
        bar = candles[end - 1]
        close(bar.close - slip if position["side"] == "buy" else bar.close + spread + slip,
              bar, "end_of_window")
        equity_observations.append(cash)
        curve[-1] = {"time": iso(bar.time), "equity": round(cash, 8), "balance": round(cash, 8)}
    return _summary(trades, curve, cash, starting_cash, rejected, equity_observations) | {"trades": trades, "equity_curve": curve}


def _monte_carlo(trades, starting_cash):
    rng = random.Random(29)
    pnls = [x["pnl"] for x in trades]
    result = {"seed": 29, "paths": 300, "method": "IID resampling of realized cash P/L, fixed trade sizes",
              "warning": "Diagnostic only: ignores serial dependence, changing sizes, and unseen market regimes; not a forecast."}
    if len(pnls) < 5:
        return result | {"available": False, "reason": "At least five realized trades are required", "ending_cash_p05": None,
                         "ending_cash_p50": None, "ending_cash_p95": None, "drawdown_p95_pct": None}
    endings, drawdowns = [], []
    for _ in range(300):
        equity = peak = starting_cash
        dd = 0
        for _ in pnls:
            equity += rng.choice(pnls)
            peak = max(peak, equity)
            dd = max(dd, (peak - equity) / peak * 100)
        endings.append(equity)
        drawdowns.append(dd)
    endings.sort()
    drawdowns.sort()
    return result | {"available": True, "ending_cash_p05": round(endings[14], 8),
                     "ending_cash_p50": round(endings[149], 8), "ending_cash_p95": round(endings[284], 8),
                     "drawdown_p95_pct": round(drawdowns[284], 4)}


def run_backtest(candles: list[Candle], strategy="trend", starting_cash=50,
                 spread_pips=None, slippage_pips=None, commission_per_lot=7, risk_pct=.5,
                 symbol='EURUSD', spec=None, spread_price=None, slippage_price=None) -> dict:
    _validated(candles, minimum=100)
    if strategy not in STRATEGIES:
        raise ValueError(f"strategy must be one of {', '.join(STRATEGIES)}")
    name = canonical_symbol(symbol)
    if name is None:
        raise ValueError(f'Supported research instruments are the {len(INSTRUMENTS)} registry symbols; XAUUSD247 is excluded')
    meta = INSTRUMENTS[name]
    spec = SymbolSpec.model_validate(spec) if spec is not None else reference_spec(symbol)
    if canonical_symbol(spec.symbol) != name or spec.tick_value_currency not in ('ACCOUNT', 'USD'):
        raise ValueError('Research contract must match the instrument and use USD tick values')
    if meta['cost_basis'] == 'price' and (spread_pips is not None or slippage_pips is not None):
        raise ValueError(f"{CURRENCY_NAMES[meta['base']]} costs use spread_price/slippage_price in USD per ounce, not forex pips")
    if (spread_price is not None and spread_pips is not None) or (slippage_price is not None and slippage_pips is not None):
        raise ValueError('Choose price-cost fields or forex pip fields, not both')
    defaults = reference_costs(name)
    pip = meta['pip_size']
    if meta['cost_basis'] == 'pips':
        if spread_price is None:
            spread_price = (defaults['spread_pips'] if spread_pips is None else spread_pips) * pip
        if slippage_price is None:
            slippage_price = (defaults['slippage_pips'] if slippage_pips is None else slippage_pips) * pip
        spread_pips, slippage_pips = spread_price / pip, slippage_price / pip
    else:
        spread_price = defaults['spread_price'] if spread_price is None else spread_price
        slippage_price = defaults['slippage_price'] if slippage_price is None else slippage_price
    values = (starting_cash, spread_price, slippage_price, commission_per_lot, risk_pct)
    if not all(isinstance(x, (float, int)) and math.isfinite(x) for x in values):
        raise ValueError("backtest parameters must be finite numbers")
    if not 1 <= starting_cash <= 100_000_000 or not 0 < risk_pct <= 2:
        raise ValueError("cash must be 1..100000000 and risk 0..2 percent")
    max_cost = 50 * pip if pip else meta['reference_price'] / 30  # 50 pips; gold 100, silver ~1.17
    if not 0 <= spread_price <= max_cost or not 0 <= slippage_price <= max_cost or not 0 <= commission_per_lot <= 100:
        raise ValueError("invalid cost assumptions")
    rows = _series(candles)
    spread, slip = spread_price, slippage_price
    kwargs = dict(candles=candles, rows=rows, strategy=strategy, starting_cash=starting_cash,
                  spread=spread, slip=slip, commission=commission_per_lot, risk_pct=risk_pct, spec=spec)
    result = _simulate(**kwargs)
    split = max(60, int(len(candles) * .7))
    insample = _simulate(**kwargs, start=WARMUP_BARS, end=split)
    holdout = _simulate(**kwargs, start=split)
    windows = []
    # No fitting/optimization occurs. Each forward segment starts flat with
    # the same initial cash; prior bars are indicator warmup only.
    remaining = len(candles) - split
    segments = min(3, max(1, remaining // 20))
    for i in range(segments):
        a = split + remaining * i // segments
        b = split + remaining * (i + 1) // segments
        summary = _simulate(**kwargs, start=a, end=b)
        windows.append({k: v for k, v in summary.items() if k not in ("trades", "equity_curve")} |
                       {"start": iso(candles[a].time), "end": iso(candles[b - 1].time), "bars": b - a})
    conversion = pnl_conversion(name)
    linear = spec.tick_value / spec.tick_size
    contract_size = spec.contract_size or (linear if conversion == 'fixed' else linear * candles[-1].close if conversion == 'inverse' else None)
    conversion_note = {
        'fixed': 'P/L is quoted in USD; linear tick value',
        'inverse': 'USD-base pair: quote-currency P/L converted to USD at each realised price (contract / price)',
        'static': (f"Cross: {meta['quote']} P/L converted at the contract's static tick value; no {meta['quote']}/USD "
                   'series is available, so results are approximate when that rate moved'),
    }[conversion]
    gate = spread_gate(spec, RiskPolicy())
    validation = {
        "method": "Chronological 70/30 holdout plus three non-overlapping forward reporting windows; fixed parameters, no tuning",
        # Simulated bars only; the first 51 bars are indicator warm-up, matching
        # how out_of_sample and walk_forward windows count their bars.
        "in_sample": {k: v for k, v in insample.items() if k not in ("trades", "equity_curve")}
                     | {"bars": split - WARMUP_BARS, "warmup_bars": WARMUP_BARS},
        "out_of_sample": {k: v for k, v in holdout.items() if k not in ("trades", "equity_curve")} | {"bars": len(candles) - split},
        "walk_forward": windows,
        "warning": "Not independent out-of-sample evidence if you selected parameters after viewing this dataset. Synthetic data cannot validate an edge.",
    }
    return result | {
        "strategy": strategy, "symbol": name, "currency": "USD", "bars": len(candles),
        "spec": spec.model_dump(),
        "data_source": "provided OHLC; provenance must be supplied by caller",
        "assumptions": {"execution": "closed-bar signal; next-bar open", "price_basis": "bid OHLC",
                        "same_bar_priority": "stop_loss", "spread_pips": spread_pips,
                        "slippage_pips": slippage_pips, "commission_per_lot": commission_per_lot,
                        "spread_price": spread_price, "slippage_price": slippage_price,
                        "price_unit": meta['price_unit'],
                        "commission_basis": "USD round trip per standard lot", "risk_pct": risk_pct,
                        "pip_size": pip,
                        "tick_size": spec.tick_size, "tick_value": spec.tick_value,
                        "contract_size": contract_size, "minimum_lot": spec.volume_min,
                        "pnl_conversion": conversion, "pnl_conversion_note": conversion_note,
                        "margin_per_lot": spec.margin_per_lot, "leverage_reference": "Static supplied/reference margin; not historical broker margin",
                        "daily_loss_pct": 2, "max_drawdown_pct": 8, "max_total_risk_pct": 1,
                        "max_observed_spread_points": 25,
                        "gold_max_spread_price": .60, "silver_max_spread_price": RiskPolicy().silver_max_spread_price,
                        "spread_gate": (f"fixed {gate:g} USD/oz observed spread" if meta['kind'] == 'metal'
                                        else "fixed 25-point observed bid/ask spread; modeled slippage is a separate cost"),
                        "equity_sampling": "max drawdown uses ordered bar opens/closes and final liquidation; no intra-bar tick extrema",
                        "equity_curve_sampling": "one closing equity point per bar; final point includes liquidation costs",
                        "gap_stops": "adverse open plus slippage", "financing": "excluded; supply swap-aware data/model before production",
                        "trading_calendar": "supplied bars only; no exchange calendar or news calendar simulation"},
        "validation": validation, "monte_carlo": _monte_carlo(result["trades"], starting_cash),
        "diagnostics": ["Original baseline strategies, not an asserted most-profitable algorithm.",
                        "OHLC cannot reconstruct tick order, spread spikes, liquidity, execution latency or rejected fills.",
                        "Floating equity drives loss limits; minimum lots round down and infeasible entries are skipped.",
                        conversion_note + ".",
                        "The 1% aggregate risk cap can bind when requested per-trade risk exceeds 1%; drawdowns use bar samples and can miss intra-bar extremes.",
                        "Historical data quality, broker demo forward tests, costs and independent validation remain necessary."],
    }
