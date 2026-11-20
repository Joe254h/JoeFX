"""Heavy work must not hold the exclusive write lock.

A 45 s soak at 20,000 bars (paper automation, terminal snapshots, four UI
readers, library load, scan and backtests in parallel) produced seven
'database is locked' failures, including terminal snapshots, because
state(), paper steps and backtests computed indicators inside BEGIN
IMMEDIATE. These tests pin the fix: slow computation runs outside the lock,
and a dataset change during the computation is detected instead of written.
"""
import threading
import time

import pytest

import joefx.service as service_mod
from joefx.models import BacktestRequest
from joefx.service import Conflict, Service, market_fingerprint

SLOW = 1.2


def write_latency_while(service, slow_call):
    """Run slow_call in a thread and time a trivial write made while it is busy."""
    started = threading.Event()
    errors = []

    def run():
        try:
            slow_call()
        except Exception as error:  # surfaced by the assertion below
            errors.append(error)

    thread = threading.Thread(target=run)
    thread.start()
    time.sleep(0.3)  # slow_call is now inside its heavy computation
    begin = time.perf_counter()
    with service.store.transaction() as state:
        state['audit'].append({'time': 'test', 'event': 'probe', 'detail': 'write during heavy work'})
    latency = time.perf_counter() - begin
    thread.join()
    assert not errors, errors
    return latency


@pytest.fixture
def service(tmp_path):
    return Service(tmp_path)


def test_state_computes_analysis_without_the_write_lock(service, monkeypatch):
    real = service_mod.analyze_candles
    monkeypatch.setattr(service_mod, 'analyze_candles', lambda bars: (time.sleep(SLOW), real(bars))[1])
    assert write_latency_while(service, service.state) < 0.5


def test_backtest_simulates_without_the_write_lock(service, monkeypatch):
    real = service_mod.run_backtest
    monkeypatch.setattr(service_mod, 'run_backtest', lambda bars, **kw: (time.sleep(SLOW), real(bars, **kw))[1])
    request = BacktestRequest(strategy='trend', starting_cash=5000)
    assert write_latency_while(service, lambda: service.backtest(request)) < 0.5
    assert service.state()['backtest']['strategy'] == 'trend'


def test_paper_step_computes_signal_without_the_write_lock(service, monkeypatch):
    real = service_mod.strategy_signal
    monkeypatch.setattr(service_mod, 'strategy_signal', lambda strategy, bars: (time.sleep(SLOW), real(strategy, bars))[1])
    assert write_latency_while(service, service.paper_step) < 0.5
    assert service.state()['paper']['cursor'] == 101


def test_backtest_refuses_to_write_if_the_dataset_changed_meanwhile(service, monkeypatch):
    real = service_mod.run_backtest

    def racing(bars, **kw):
        result = real(bars, **kw)
        service.market_sample('GBPUSD')  # another request swaps the dataset mid-run
        return result

    monkeypatch.setattr(service_mod, 'run_backtest', racing)
    with pytest.raises(Conflict, match='changed while the backtest ran'):
        service.backtest(BacktestRequest(strategy='trend', starting_cash=5000))
    assert service.state()['backtest'] is None


def test_paper_step_retries_when_state_changes_between_snapshot_and_lock(service, monkeypatch):
    real = service_mod.strategy_signal
    calls = []

    def racing(strategy, bars):
        calls.append(strategy)
        if len(calls) == 1:  # a concurrent step advances the cursor first
            with service.store.transaction() as state:
                state['paper']['cursor'] += 1
        return real(strategy, bars)

    monkeypatch.setattr(service_mod, 'strategy_signal', racing)
    result = service.paper_step()
    assert len(calls) == 2 and result['advanced'] is True
    assert result['cursor'] == 102  # 100 -> 101 (concurrent) -> 102 (this step), never a double-applied bar


def test_market_cache_invalidates_when_any_price_changes(service):
    first = service.state()['market']['analysis']['ema20']
    with service.store.transaction() as state:
        state['market']['candles'][-1]['close'] = state['market']['candles'][-1]['high']
    assert service.state()['market']['analysis']['ema20'] != first


def test_fingerprint_covers_source_and_prices():
    market = {'symbol': 'EURUSD', 'source': {'kind': 'csv'},
              'candles': [{'time': 't0', 'open': 1, 'high': 2, 'low': .5, 'close': 1.5}]}
    edited = {**market, 'candles': [{**market['candles'][0], 'low': .6}]}
    resourced = {**market, 'source': {'kind': 'terminal'}}
    assert market_fingerprint(market) != market_fingerprint(edited) != market_fingerprint(resourced)


@pytest.mark.parametrize('automation,kill_switch', [(False, False), (True, True)])
def test_idle_background_ticks_do_no_indicator_work(service, monkeypatch, automation, kill_switch):
    """The automation loop calls paper_step(True) every 2 s forever; idle ticks must be cheap."""
    with service.store.transaction() as state:
        state['agent']['automation'] = automation
        state['kill_switch'] = kill_switch

    def must_not_run(*args):
        raise AssertionError('indicator work on an idle tick')

    monkeypatch.setattr(service_mod, 'strategy_signal', must_not_run)
    monkeypatch.setattr(service, '_market_view', must_not_run)
    assert service.paper_step(True) == {'ok': True, 'advanced': False}


def test_insolvent_or_finished_replay_skips_the_signal(service, monkeypatch):
    monkeypatch.setattr(service_mod, 'strategy_signal', lambda *a: (_ for _ in ()).throw(AssertionError('signal computed')))
    with service.store.transaction() as state:
        state['paper']['cursor'] = len(state['market']['candles'])
    assert service.paper_step()['complete'] is True
    with service.store.transaction() as state:
        state['paper']['cursor'] = 100; state['paper']['equity'] = 0
    assert 'insolvent' in service.paper_step()['reason']
