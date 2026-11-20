"""Regression tests for defects found in the November 2026 code review.

Each test reproduces a defect that existed before its fix; see docs/CODE_REVIEW.md.
"""
import pytest

from joefx.service import Service, agent_intent


@pytest.fixture
def service(tmp_path):
    return Service(tmp_path)


@pytest.mark.parametrize('message', [
    'What is the latest stop loss distance?',
    'Explain stop-loss placement',
    'Where are the stop levels?',
])
def test_questions_about_stops_do_not_pause_or_disarm(service, message):
    with service.store.transaction() as state:
        state['agent']['automation'] = True
    result = service.agent_run(message)
    names = [tool['name'] for tool in result['tools']]
    assert 'pause' not in names
    with service.store.transaction() as state:
        assert state['agent']['automation'] is True


@pytest.mark.parametrize('message', ['stop', 'Please pause everything', 'halt now', 'stop trading'])
def test_explicit_pause_commands_still_pause(service, message):
    with service.store.transaction() as state:
        state['agent']['automation'] = True
    result = service.agent_run(message)
    assert 'pause' in [tool['name'] for tool in result['tools']]
    with service.store.transaction() as state:
        assert state['agent']['automation'] is False


def test_substrings_inside_other_words_do_not_trigger_tools():
    # "latest" contains "test"; "contest" too. Neither asks for a backtest.
    assert not agent_intent('backtest', 'show the latest contest results')
    assert agent_intent('backtest', 'compare strategies')
    assert agent_intent('backtest', 'run a backtest')
    assert not agent_intent('risk', 'brisket recipes')
    assert agent_intent('news', 'summarize fundamental news context')


@pytest.mark.parametrize('headline,expected_usd', [
    ('Tell us about Japan', False),
    ('Join us for the ECB briefing', False),
    ('US inflation cools in October', True),
    ('U.S. payrolls beat forecasts', True),
    ('Treasury yields rise', True),
    ('USD/JPY steadies', True),
])
def test_usd_relevance_ignores_the_pronoun_us(headline, expected_usd):
    from joefx.news import analyze_headline
    assert ('USD' in analyze_headline(headline, 'test')['currencies']) is expected_usd


def test_rss_redirect_is_reported_as_redirect(monkeypatch):
    import httpx
    from joefx import news

    monkeypatch.setattr(news.socket, 'getaddrinfo', lambda *a, **k: [(None, None, None, None, ('93.184.215.14', 443))])
    transport = httpx.MockTransport(lambda request: httpx.Response(301, headers={'location': 'https://elsewhere.example/'}))
    real_client = httpx.Client
    monkeypatch.setattr(news.httpx, 'Client', lambda **kwargs: real_client(transport=transport, **kwargs))
    with pytest.raises(ValueError, match='redirects are not followed'):
        news.fetch_provider('ECB')


def test_iso_codes_and_pairs_are_recognised():
    from joefx.news import analyze_headline
    assert set(analyze_headline('EURUSD slips after data', 't')['currencies']) == {'EUR', 'USD'}
    assert set(analyze_headline('GBP/JPY volatility jumps', 't')['currencies']) == {'GBP', 'JPY'}
    assert analyze_headline('Markets are quiet today', 't')['currencies'] == []


def test_minimum_size_import_can_still_be_replayed(service):
    from joefx.core import sample_candles
    from joefx.models import MarketImport
    rows = '\n'.join(f'{c.time.isoformat()},{c.open},{c.high},{c.low},{c.close},{c.volume}' for c in sample_candles(100))
    service.market_import(MarketImport(csv='time,open,high,low,close,volume\n' + rows, symbol='EURUSD'))
    assert service.automation(True)['enabled'] is True
    step = service.paper_step()
    assert step['advanced'] is True and step['cursor'] == 52


def test_paper_start_cursor_keeps_default_for_normal_datasets():
    from joefx.service import paper_start_cursor
    assert paper_start_cursor(600) == 100
    assert paper_start_cursor(150) == 100
    assert paper_start_cursor(120) == 70
    assert paper_start_cursor(100) == 51


def test_read_only_state_poll_does_not_rewrite_the_database(service, monkeypatch):
    import sqlite3
    from joefx import storage
    writes = []
    real_connect = sqlite3.connect

    def traced(*args, **kwargs):
        db = real_connect(*args, **kwargs)
        db.set_trace_callback(lambda sql: writes.append(sql) if sql.startswith('INSERT') else None)
        return db

    monkeypatch.setattr(storage.sqlite3, 'connect', traced)
    for _ in range(3):
        service.state()
    assert writes == []
    service.disarm()  # a real mutation (audit entry) still persists
    assert len(writes) == 1


def test_automation_tick_survives_a_failing_shutdown():
    import asyncio
    from joefx.app import automation_tick

    class Broken:
        calls = 0

        def paper_step(self, automatic):
            raise RuntimeError('step failed')

        def automation(self, enabled):
            Broken.calls += 1
            raise RuntimeError('database is locked')

    asyncio.run(automation_tick(Broken()))  # must not raise
    asyncio.run(automation_tick(Broken()))
    assert Broken.calls == 2


def test_validation_bar_counts_cover_the_simulated_bars_exactly():
    from joefx.core import WARMUP_BARS, run_backtest, sample_candles
    validation = run_backtest(sample_candles(600))['validation']
    simulated = validation['in_sample']['bars'] + validation['out_of_sample']['bars']
    assert simulated == 600 - WARMUP_BARS
    assert validation['in_sample']['warmup_bars'] == WARMUP_BARS


def test_tabs_share_one_session_so_older_tabs_keep_working(tmp_path):
    """Each tab bootstraps; minting a new session per tab overwrote the shared
    cookie, so older tabs' actions, including the emergency stop, failed CSRF."""
    from fastapi.testclient import TestClient
    from joefx.app import create_app
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as browser:
        first_tab = browser.get('/api/bootstrap').json()['csrf_token']
        second_tab = browser.get('/api/bootstrap').json()['csrf_token']  # same cookie jar
        assert second_tab == first_tab
        stop = browser.post('/api/emergency-stop', json={}, headers={'X-CSRF-Token': first_tab})
        assert stop.status_code == 200 and stop.json()['kill_switch'] is True
        browser.cookies.clear()
        browser.cookies.set('joefx_session', 'unknown-or-expired', domain='127.0.0.1', path='/api')
        fresh = browser.get('/api/bootstrap').json()['csrf_token']
        assert fresh != first_tab  # an invalid cookie still gets a new session
