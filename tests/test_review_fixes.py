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
