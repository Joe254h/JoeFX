"""Optional Kronos K-line forecasts. Research only: no order authority.

Kronos (MIT, https://github.com/shiyu-coder/Kronos) is an open-weights
foundation model for OHLCV candles. JoeFX vendors its model code in
``joefx/vendor/kronos`` and downloads weights from Hugging Face on first use
(Kronos-mini + tokenizer, about 32 MB, cached by huggingface_hub). It needs
PyTorch and runs on CPU.

What this module returns is a *distribution*: N independent sampled paths
summarised as percentiles, the share of paths ending above the last close,
and the median move in ATR units. ``evaluate`` compares the model's median
with a naive "no change" forecast at past cut points, because a forecast
that does not beat "no change" is noise however confident it looks.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import importlib.util
import os
import threading

from .core import Candle, INSTRUMENTS, _series, canonical_symbol, iso

MODELS = {
    # name: (model repo, tokenizer repo, context length)
    'mini': ('NeoQuasar/Kronos-mini', 'NeoQuasar/Kronos-Tokenizer-2k', 2048),
    'small': ('NeoQuasar/Kronos-small', 'NeoQuasar/Kronos-Tokenizer-base', 512),
}
REQUIRED_MODULES = ('torch', 'numpy', 'pandas', 'einops', 'safetensors', 'huggingface_hub')
MAX_LOOKBACK = 400        # bars of context fed to the model (CPU-friendly)
MIN_BARS = 64
KEY_STEPS = (1, 4, 12, 24, 48)
WARNING = ('Kronos output is a sampled model forecast, not a signal. It was pretrained on exchange '
           'K-lines (largely crypto and equities); its skill on your FX data is unknown until '
           'the skill check shows it beats a naive no-change forecast. Synthetic data makes it meaningless.')


class ForecastUnavailable(RuntimeError):
    pass


def model_name() -> str:
    name = os.environ.get('JOEFX_KRONOS_MODEL', 'mini')
    return name if name in MODELS else 'mini'


def availability() -> dict:
    """Cheap check (no torch import) for the UI and agent."""
    missing = [m for m in REQUIRED_MODULES if importlib.util.find_spec(m) is None]
    name = model_name()
    return {'available': not missing, 'missing': missing, 'model': name,
            'weights': {'model': MODELS[name][0], 'tokenizer': MODELS[name][1]},
            'install': 'pip install -r requirements-forecast.txt (weights, about 32 MB for mini, download on first use)',
            'authority': 'read-only research forecast'}


def trading_hours_after(last: datetime, count: int) -> list[datetime]:
    """Next H1 bar open times in the approximate FX week (Sun 21:00 to Fri 21:00 UTC)."""
    times, t = [], last + timedelta(hours=1)
    while len(times) < count:
        weekday, hour = t.weekday(), t.hour  # Monday=0 ... Sunday=6
        closed = weekday == 5 or (weekday == 4 and hour >= 21) or (weekday == 6 and hour < 21)
        if not closed:
            times.append(t)
        t += timedelta(hours=1)
    return times


class _Engine:
    """Loads one predictor per model name, lazily and thread-safely."""

    def __init__(self):
        self._lock = threading.Lock()
        self._predictors = {}

    def predictor(self, name: str):
        with self._lock:
            if name not in self._predictors:
                state = availability()
                if not state['available']:
                    raise ForecastUnavailable(f"Kronos needs {', '.join(state['missing'])}; {state['install']}")
                from .vendor.kronos import Kronos, KronosPredictor, KronosTokenizer
                model_id, tokenizer_id, context = MODELS[name]
                revision = os.environ.get('JOEFX_KRONOS_REVISION') or None
                try:
                    tokenizer = KronosTokenizer.from_pretrained(tokenizer_id, revision=revision)
                    model = Kronos.from_pretrained(model_id, revision=revision)
                except Exception as error:  # network, cache or format problems
                    raise ForecastUnavailable(f'Could not load Kronos weights ({type(error).__name__}); '
                                              'connect once to Hugging Face or pre-populate its cache') from None
                tokenizer.eval(); model.eval()
                self._predictors[name] = KronosPredictor(model, tokenizer, device=os.environ.get('JOEFX_KRONOS_DEVICE') or None,
                                                         max_context=min(context, 512))
            return self._predictors[name]


ENGINE = _Engine()


def sample_paths(predictor, candles: list[Candle], horizon: int, samples: int, seed: int):
    """Return (closes, highs, lows) arrays of shape [samples, horizon]."""
    import numpy as np
    import pandas as pd

    history = candles[-MAX_LOOKBACK:]
    frame = pd.DataFrame({'open': [c.open for c in history], 'high': [c.high for c in history],
                          'low': [c.low for c in history], 'close': [c.close for c in history],
                          'volume': [c.volume for c in history]})
    x_time = pd.Series(pd.to_datetime([c.time for c in history], utc=True))
    y_time = pd.Series(pd.to_datetime(trading_hours_after(history[-1].time, horizon), utc=True))
    if importlib.util.find_spec('torch') is not None:
        import torch
        torch.manual_seed(seed)
    np.random.seed(seed)
    # predict() averages its paths into one line; predict_batch over copies keeps every path.
    preds = predictor.predict_batch([frame] * samples, [x_time] * samples, [y_time] * samples,
                                    pred_len=horizon, T=1.0, top_p=0.9, sample_count=1, verbose=False)
    pick = lambda column: np.stack([p[column].to_numpy(dtype=float) for p in preds])
    return pick('close'), pick('high'), pick('low'), [t.to_pydatetime() for t in y_time]


def _require_numeric():
    """Raise ForecastUnavailable (a clean 409) before any optional import can fail."""
    missing = [m for m in ('numpy', 'pandas') if importlib.util.find_spec(m) is None]
    if missing:
        raise ForecastUnavailable(f"Kronos needs {', '.join(missing)}; {availability()['install']}")


def _validated(candles, horizon, samples):
    if not isinstance(horizon, int) or not 1 <= horizon <= 48:
        raise ValueError('horizon must be 1..48 H1 bars')
    if not isinstance(samples, int) or not 2 <= samples <= 64:
        raise ValueError('samples must be 2..64 paths')
    if len(candles) < MIN_BARS:
        raise ValueError(f'At least {MIN_BARS} closed bars are required for a forecast')


def summarize(closes, highs, lows, times, last_close: float, atr: float | None, digits: int) -> dict:
    import numpy as np
    p10, p50, p90 = (np.percentile(closes, q, axis=0) for q in (10, 50, 90))
    steps = []
    for step in KEY_STEPS:
        if step <= closes.shape[1]:
            i = step - 1
            move = float(p50[i] - last_close)
            steps.append({'bars_ahead': step, 'time': iso(times[i]), 'p10': round(float(p10[i]), digits),
                          'median': round(float(p50[i]), digits), 'p90': round(float(p90[i]), digits),
                          'prob_above_last_close': round(float(np.mean(closes[:, i] > last_close)), 3),
                          'median_move': round(move, digits + 1),
                          'median_move_atr': round(move / atr, 3) if atr else None})
    final = steps[-1] if steps else None
    return {'last_close': last_close, 'steps': steps,
            'path': [{'time': iso(t), 'p10': float(a), 'median': float(b), 'p90': float(c)}
                     for t, a, b, c in zip(times, p10, p50, p90)],
            'range_high_p90': round(float(np.percentile(highs.max(axis=1), 90)), digits),
            'range_low_p10': round(float(np.percentile(lows.min(axis=1), 10)), digits),
            'headline': (f"{final['bars_ahead']}h median {final['median']} ({final['median_move_atr']:+.2f} ATR); "
                         f"{final['prob_above_last_close']:.0%} of paths above the last close; "
                         f"80% band {final['p10']}–{final['p90']}") if final and final['median_move_atr'] is not None else None}


def forecast(candles: list[Candle], symbol: str, horizon: int = 24, samples: int = 16, seed: int = 7,
             predictor=None) -> dict:
    _validated(candles, horizon, samples)
    _require_numeric()
    name = canonical_symbol(symbol) or symbol
    digits = INSTRUMENTS[name]['digits'] if name in INSTRUMENTS else 5
    predictor = predictor or ENGINE.predictor(model_name())
    closes, highs, lows, times = sample_paths(predictor, candles, horizon, samples, seed)
    atr = _series(candles[-MAX_LOOKBACK:])[-1]['atr14']
    return {'symbol': name, 'model': model_name(), 'horizon': horizon, 'samples': samples, 'seed': seed,
            'context_bars': min(len(candles), MAX_LOOKBACK), 'last_time': iso(candles[-1].time), 'atr14': atr,
            **summarize(closes, highs, lows, times, candles[-1].close, atr, digits),
            'method': ('Kronos autoregressive sampling (T=1.0, top_p=0.9) of independent paths from the last '
                       f'{min(len(candles), MAX_LOOKBACK)} closed H1 bars; percentiles across paths; next bars '
                       'follow an approximate Sun 21:00–Fri 21:00 UTC FX week'),
            'warning': WARNING, 'order_authority': False}


def evaluate(candles: list[Candle], symbol: str, horizon: int = 12, samples: int = 8, cuts: int = 8,
             seed: int = 11, predictor=None) -> dict:
    """Walk back through the dataset: forecast from past cut points, score against what happened."""
    _validated(candles, horizon, samples)
    _require_numeric()
    predictor = predictor or ENGINE.predictor(model_name())
    import numpy as np
    if not 2 <= cuts <= 30:
        raise ValueError('cuts must be 2..30')
    latest_cut = len(candles) - horizon
    earliest_cut = max(MIN_BARS, latest_cut - cuts * horizon)
    points = sorted({int(x) for x in np.linspace(earliest_cut, latest_cut, cuts)})
    if len(points) < 2 or earliest_cut >= latest_cut:
        raise ValueError(f'Need at least {MIN_BARS + 2 * horizon} bars to evaluate')
    rows = []
    for k, cut in enumerate(points):
        history = candles[:cut]
        closes, _, _, _ = sample_paths(predictor, history, horizon, samples, seed + k)
        median = float(np.median(closes[:, -1]))
        p10, p90 = (float(np.percentile(closes[:, -1], q)) for q in (10, 90))
        last, actual = history[-1].close, candles[cut + horizon - 1].close
        rows.append({'cut_time': iso(history[-1].time), 'last': last, 'actual': actual, 'median': median,
                     'error_model': abs(median - actual), 'error_naive': abs(last - actual),
                     'direction_hit': None if actual == last or median == last else (median > last) == (actual > last),
                     'inside_80pct_band': p10 <= actual <= p90})
    hits = [r['direction_hit'] for r in rows if r['direction_hit'] is not None]
    mae_model = float(np.mean([r['error_model'] for r in rows]))
    mae_naive = float(np.mean([r['error_naive'] for r in rows]))
    skill = 1 - mae_model / mae_naive if mae_naive else None
    coverage = float(np.mean([r['inside_80pct_band'] for r in rows]))
    verdict = ('beats' if skill is not None and skill > .05 else 'does not beat') + ' a naive no-change forecast on these cut points'
    return {'symbol': canonical_symbol(symbol) or symbol, 'model': model_name(), 'horizon': horizon, 'samples': samples,
            'cuts': len(rows), 'direction_hit_rate': round(sum(hits) / len(hits), 3) if hits else None,
            'mae_model': mae_model, 'mae_naive': mae_naive, 'skill_vs_naive': round(skill, 3) if skill is not None else None,
            'band_coverage_80': round(coverage, 3), 'verdict': f'Kronos {verdict}', 'rows': rows,
            'method': ('Forecasts from evenly spaced past cut points, each scored at +horizon bars. Skill = 1 - '
                       'MAE(model median) / MAE(no change). A well-calibrated 80% band covers about 0.8.'),
            'warning': ('Few cut points make these numbers noisy. On real data the pretrained model may have seen '
                        'these periods, so this is a sanity check, not clean out-of-sample evidence.'),
            'order_authority': False}
