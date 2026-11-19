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
