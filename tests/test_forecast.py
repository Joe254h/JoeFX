"""Kronos forecast integration. Optional dependencies: skipped where absent."""
from datetime import datetime, timezone

import pytest

np = pytest.importorskip('numpy')
pd = pytest.importorskip('pandas')

from fastapi.testclient import TestClient  # noqa: E402

from joefx import forecast as fc  # noqa: E402
from joefx.app import create_app  # noqa: E402
from joefx.core import sample_candles  # noqa: E402
from joefx.service import Service  # noqa: E402


class DriftPredictor:
    """Stands in for KronosPredictor.predict_batch: each path drifts by its index."""

    def __init__(self):
        self.calls = []

    def predict_batch(self, df_list, x_timestamp_list, y_timestamp_list, pred_len, **kwargs):
        self.calls.append({'paths': len(df_list), 'pred_len': pred_len, 'kwargs': kwargs,
                           'context': len(df_list[0]), 'future': list(y_timestamp_list[0])})
        out = []
        for i, df in enumerate(df_list):
            last = df['close'].iloc[-1]
            closes = last + (i - len(df_list) / 2) * 1e-4 * np.arange(1, pred_len + 1)
            out.append(pd.DataFrame({'open': closes, 'high': closes + 1e-4, 'low': closes - 1e-4, 'close': closes,
                                     'volume': 0.0, 'amount': 0.0}, index=y_timestamp_list[0]))
        return out


def test_future_bars_skip_the_fx_weekend():
    friday = datetime(2025, 1, 31, 19, tzinfo=timezone.utc)
    times = fc.trading_hours_after(friday, 4)
    assert [t.isoformat() for t in times] == ['2025-01-31T20:00:00+00:00', '2025-02-02T21:00:00+00:00',
                                              '2025-02-02T22:00:00+00:00', '2025-02-02T23:00:00+00:00']


def test_forecast_summarises_independent_paths():
    predictor = DriftPredictor()
    result = fc.forecast(sample_candles(600, symbol='EURUSD'), 'EURUSD', horizon=24, samples=10, predictor=predictor)
    call = predictor.calls[0]
    assert call['paths'] == 10 and call['pred_len'] == 24 and call['context'] == fc.MAX_LOOKBACK
    assert call['kwargs']['sample_count'] == 1  # one draw per copy keeps every path distinct
    assert [s['bars_ahead'] for s in result['steps']] == [1, 4, 12, 24]
    final = result['steps'][-1]
    assert final['p10'] < final['median'] < final['p90']
    assert 0.0 <= final['prob_above_last_close'] <= 1.0
    assert len(result['path']) == 24 and result['order_authority'] is False
    assert 'not a signal' in result['warning']


def test_evaluate_scores_against_a_naive_forecast():
    result = fc.evaluate(sample_candles(600, symbol='GBPUSD'), 'GBPUSD', horizon=12, samples=6, cuts=5,
                         predictor=DriftPredictor())
    assert result['cuts'] == 5 and len(result['rows']) == 5
    assert result['mae_naive'] > 0 and result['skill_vs_naive'] == pytest.approx(1 - result['mae_model'] / result['mae_naive'], abs=1e-3)
    assert 'no-change' in result['verdict']


@pytest.mark.parametrize('kwargs', [{'horizon': 0}, {'horizon': 49}, {'samples': 1}, {'samples': 65}])
def test_forecast_rejects_out_of_range_requests(kwargs):
    with pytest.raises(ValueError):
        fc.forecast(sample_candles(200), 'EURUSD', predictor=DriftPredictor(), **({'horizon': 24, 'samples': 8} | kwargs))


def test_service_stores_forecast_and_publishes_event(tmp_path):
    service = Service(tmp_path)
    seen = []
    service.events.publish = lambda kind, data: seen.append((kind, data))
    result = service.forecast(horizon=12, samples=8, predictor=DriftPredictor())
    assert result['data_source']['kind'] == 'synthetic'
    state = service.state()
    assert state['forecast']['symbol'] == 'EURUSD' and state['forecast']['horizon'] == 12
    assert ('forecast' in [kind for kind, _ in seen])
    service.forecast_evaluate(horizon=6, samples=4, cuts=3, predictor=DriftPredictor())
    assert service.state()['forecast_eval']['cuts'] == 3


def test_api_reports_missing_dependencies_cleanly(tmp_path, monkeypatch):
    monkeypatch.setattr(fc, 'availability', lambda: {'available': False, 'missing': ['torch'], 'model': 'mini',
                                                      'install': 'pip install -r requirements-forecast.txt'})
    monkeypatch.setattr(fc.ENGINE, 'predictor', lambda name: (_ for _ in ()).throw(fc.ForecastUnavailable('Kronos needs torch')))
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        assert c.get('/api/state').json()['forecast_status']['available'] is False
        response = c.post('/api/forecast', json={'horizon': 12})
        assert response.status_code == 409 and 'torch' in response.json()['detail']
        assert c.post('/api/forecast', json={'horizon': 99}).status_code == 422
        answer = c.post('/api/agent/run', json={'message': 'Give me a Kronos forecast'}).json()
        assert 'not installed' in answer['answer'] and answer['order_authority'] is False


def test_real_kronos_architecture_runs_end_to_end():
    """Random weights with Kronos-mini's published config: exercises the vendored model code."""
    torch = pytest.importorskip('torch')
    pytest.importorskip('einops')
    from joefx.vendor.kronos import Kronos, KronosPredictor, KronosTokenizer
    torch.manual_seed(0)
    tokenizer = KronosTokenizer(d_in=6, d_model=256, n_heads=4, ff_dim=512, n_enc_layers=4, n_dec_layers=4,
                                ffn_dropout_p=0.0, attn_dropout_p=0.0, resid_dropout_p=0.0, s1_bits=10, s2_bits=10,
                                beta=0.05, gamma0=1.0, gamma=1.1, zeta=0.05, group_size=5).eval()
    model = Kronos(s1_bits=10, s2_bits=10, n_layers=4, d_model=256, n_heads=4, ff_dim=512, ffn_dropout_p=0.2,
                   attn_dropout_p=0.0, resid_dropout_p=0.2, token_dropout_p=0.0, learn_te=True).eval()
    assert sum(p.numel() for p in model.parameters()) == 4_108_032  # Hugging Face lists Kronos-mini at 4.1M
    predictor = KronosPredictor(model, tokenizer, device='cpu', max_context=512)
    candles = sample_candles(300, symbol='USDJPY')
    first = fc.forecast(candles, 'USDJPY', horizon=6, samples=4, predictor=predictor)
    second = fc.forecast(candles, 'USDJPY', horizon=6, samples=4, predictor=predictor)
    assert first['steps'] == second['steps'] and len(first['path']) == 6
    report = fc.evaluate(candles, 'USDJPY', horizon=4, samples=3, cuts=3, predictor=predictor)
    # Untrained weights must not look skilful: the honesty check should say so.
    assert report['cuts'] == 3 and 'does not beat' in report['verdict']


def test_weight_download_failure_is_a_clean_409_not_a_crash(monkeypatch):
    """First run offline (or Hugging Face blocked): the engine must explain, not crash."""
    pytest.importorskip('torch')
    pytest.importorskip('einops')
    from joefx.vendor import kronos as vendored
    monkeypatch.setattr(fc, 'ENGINE', fc._Engine())

    def offline(*args, **kwargs):
        raise OSError('network unreachable')

    monkeypatch.setattr(vendored.KronosTokenizer, 'from_pretrained', classmethod(lambda cls, *a, **k: offline()))
    with pytest.raises(fc.ForecastUnavailable, match='Could not load Kronos weights'):
        fc.ENGINE.predictor('mini')


def test_engine_loads_saved_weights_through_from_pretrained(tmp_path, monkeypatch):
    """Exercise the real loading path (safetensors + config) offline: save, then load by path."""
    torch = pytest.importorskip('torch')
    pytest.importorskip('einops')
    from joefx.vendor.kronos import Kronos, KronosTokenizer
    torch.manual_seed(1)
    KronosTokenizer(d_in=6, d_model=64, n_heads=4, ff_dim=128, n_enc_layers=1, n_dec_layers=1, ffn_dropout_p=0.0,
                    attn_dropout_p=0.0, resid_dropout_p=0.0, s1_bits=4, s2_bits=4, beta=0.05, gamma0=1.0, gamma=1.1,
                    zeta=0.05, group_size=4).save_pretrained(tmp_path / 'tok')
    Kronos(s1_bits=4, s2_bits=4, n_layers=1, d_model=64, n_heads=4, ff_dim=128, ffn_dropout_p=0.0, attn_dropout_p=0.0,
           resid_dropout_p=0.0, token_dropout_p=0.0, learn_te=True).save_pretrained(tmp_path / 'model')
    monkeypatch.setitem(fc.MODELS, 'mini', (str(tmp_path / 'model'), str(tmp_path / 'tok'), 512))
    monkeypatch.setattr(fc, 'ENGINE', fc._Engine())
    result = fc.forecast(sample_candles(200, symbol='EURUSD'), 'EURUSD', horizon=3, samples=2)
    assert len(result['path']) == 3 and fc.ENGINE.predictor('mini') is fc.ENGINE.predictor('mini')  # cached
