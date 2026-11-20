"""Hosted (Vercel) research demo: no terminal, no execution, same-origin only.

Every Vercel deployment of this repository failed (FASTAPI_ENTRYPOINT_NOT_FOUND:
the only candidate Vercel found was a test fixture), and the local app would
have answered 400 to any Vercel host had it built. Hosted mode is entered only
from the Vercel entrypoint module (main.py); these tests pin that it refuses
every terminal, execution, automation and long-lived path, that a link opened
from another site still loads the page, and that local mode is unchanged.
"""
import importlib
from pathlib import Path
import sys

import pytest
from fastapi.testclient import TestClient

from joefx.app import HOSTED_REFUSED, create_app

ROOT = Path(__file__).resolve().parent.parent
HOST = 'joe-fx-test.vercel.app'
ORIGIN = f'https://{HOST}'


@pytest.fixture
def hosted(tmp_path):
    with TestClient(create_app(tmp_path, hosted=True), base_url=ORIGIN) as c:
        c.boot = c.get('/api/bootstrap')
        c.headers.update({'X-CSRF-Token': c.boot.json()['csrf_token'], 'Origin': ORIGIN})
        yield c


def test_hosted_bootstrap_reports_the_mode_and_sets_a_secure_cookie(hosted):
    assert hosted.boot.json()['hosted'] is True
    cookie = hosted.boot.headers['set-cookie'].lower()
    assert '; secure' in cookie and '; httponly' in cookie and 'samesite=strict' in cookie
    assert hosted.get('/api/health').json()['hosted'] is True


def test_hosted_research_works_from_the_deployment_origin(hosted):
    # TestClient's client address is not loopback: hosted mode must not apply the local-client rule.
    assert hosted.get('/api/state').status_code == 200
    assert hosted.post('/api/paper/step', json={}).json()['advanced'] is True
    assert hosted.post('/api/backtest', json={'strategy': 'trend', 'starting_cash': 5000}).status_code == 200
    assert hosted.post('/api/emergency-stop', json={}).status_code == 200


@pytest.mark.parametrize('method,path', [
    ('post', '/api/integration/key'), ('post', '/api/integration/arm'), ('post', '/api/integration/disarm'),
    ('get', '/api/integration/download'), ('post', '/api/bridge/snapshot'), ('get', '/api/bridge/commands'),
    ('post', '/api/bridge/ack'), ('post', '/api/market/use-terminal'), ('post', '/api/automation'),
    ('get', '/api/stream')])
def test_hosted_refuses_terminal_execution_automation_and_streaming(hosted, method, path):
    key = hosted.app.state.service.store.bridge_key  # even a valid bridge key gets nowhere
    kwargs = {'headers': {'X-JoeFX-Bridge-Key': key}}
    if method == 'post':
        kwargs['json'] = {'enabled': True} if path == '/api/automation' else {}
    response = getattr(hosted, method)(path, **kwargs)
    assert response.status_code == 403
    assert 'hosted research demo' in response.json()['detail']


def test_every_terminal_or_long_lived_route_is_covered_by_the_refusal_list(hosted):
    risky = ('bridge', 'integration', 'terminal', 'automation', 'stream')
    paths = {route.path for route in hosted.app.routes if route.path.startswith('/api/')}
    uncovered = [p for p in paths if any(word in p for word in risky) and not p.startswith(HOSTED_REFUSED)]
    assert not uncovered


def test_a_link_from_another_site_opens_the_page_but_never_the_api(hosted):
    """Links from chat or GitHub, and the bounce back from Vercel's login, are cross-site
    top-level navigations; refusing them showed a JSON error instead of the app."""
    del hosted.headers['Origin']
    cross = {'Sec-Fetch-Site': 'cross-site'}
    assert hosted.get('/', headers=cross).status_code == 200
    assert hosted.get('/api/state', headers=cross).status_code == 403
    assert hosted.post('/api/paper/step', json={}, headers=cross).status_code == 403


def test_hosted_rejects_other_origins(hosted):
    for origin in ('https://evil.example', 'https://joe-fx-other.vercel.app', f'https://{HOST}.evil.example'):
        assert hosted.post('/api/paper/step', json={}, headers={'Origin': origin}).status_code == 403


def test_hosted_runs_no_background_automation(tmp_path):
    app = create_app(tmp_path / 'hosted', hosted=True)
    with TestClient(app, base_url=ORIGIN):
        assert app.state.automation_task is None
    local = create_app(tmp_path / 'local')
    with TestClient(local, base_url='http://127.0.0.1:8765'):
        assert local.state.automation_task is not None


def test_local_mode_still_trusts_only_loopback(tmp_path):
    with TestClient(create_app(tmp_path / 'a'), base_url='http://127.0.0.1:8765') as c:
        assert c.get('/api/health').status_code == 403  # TestClient's address is not loopback
    with TestClient(create_app(tmp_path / 'b', testing=True), base_url=ORIGIN) as c:
        assert c.get('/api/health').status_code == 400  # a Vercel host is foreign to the local app
    with TestClient(create_app(tmp_path / 'c', testing=True), base_url='http://127.0.0.1:8765') as c:
        assert c.get('/', headers={'Sec-Fetch-Site': 'cross-site'}).status_code == 403
        boot = c.get('/api/bootstrap')
        assert boot.json()['hosted'] is False and '; secure' not in boot.headers['set-cookie'].lower()
        token = {'X-CSRF-Token': boot.json()['csrf_token']}
        assert c.post('/api/integration/key', json={}, headers=token).status_code == 200


def test_vercel_entrypoint_builds_the_hosted_app(tmp_path, monkeypatch):
    monkeypatch.setenv('JOEFX_DATA_DIR', str(tmp_path))
    monkeypatch.syspath_prepend(str(ROOT))
    monkeypatch.delitem(sys.modules, 'main', raising=False)
    module = importlib.import_module('main')
    assert module.app.state.hosted is True
    assert module.app.state.service.store.directory == tmp_path
    watchlist = module.app.state.service.state()['watchlist']
    assert {row['kind'] for row in watchlist} == {'synthetic'}  # every instrument has a labelled sample


def test_hosted_size_tool_is_research_and_allowed(hosted):
    result = hosted.get('/api/size', params={'equity': 50}).json()
    assert result['accepted'] is False and 'no order' in result['note']
