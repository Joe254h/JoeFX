"""Optional SDK protocol and fixed-loopback transport tests; no paid provider."""
import json

import anyio
import httpx
import pytest

pytest.importorskip('mcp')
from mcp import Client
from joefx import mcp_server as adapter
from joefx.service import Service


def test_protocol_lists_only_read_tools_and_rejects_arming(tmp_path, monkeypatch):
    state = Service(tmp_path).state()
    state['bridge']['account'] = {'account_id': 'DO-NOT-EXPOSE'}
    monkeypatch.setattr(adapter, 'read_state', lambda: state)

    async def exercise():
        async with Client(adapter.mcp) as client:
            tools = (await client.list_tools()).tools
            assert {tool.name for tool in tools} == {
                'joefx_market_context', 'joefx_readiness',
                'joefx_news_context', 'joefx_research_results'}
            for tool in tools:
                annotations = tool.annotations.model_dump(by_alias=True)
                assert annotations['readOnlyHint'] is True
                assert annotations['destructiveHint'] is False
                result = await client.call_tool(tool.name, {})
                assert not result.is_error
                assert 'DO-NOT-EXPOSE' not in json.dumps(result.structured_content)
            refused = await client.call_tool('arm_demo', {})
            assert refused.is_error
    anyio.run(exercise)


def test_http_transport_only_gets_fixed_loopback_paths(monkeypatch):
    requests = []
    def handle(request):
        requests.append((request.method, str(request.url)))
        if request.url.path == '/api/bootstrap':
            return httpx.Response(200, headers={'set-cookie': 'joefx_session=test; Path=/'}, json={})
        assert request.headers['cookie'] == 'joefx_session=test'
        return httpx.Response(200, json={'market': 'test'})
    original = httpx.Client
    def client(**kwargs):
        assert kwargs['trust_env'] is False
        assert kwargs['follow_redirects'] is False
        return original(transport=httpx.MockTransport(handle), **kwargs)
    monkeypatch.setattr(adapter.httpx, 'Client', client)
    assert adapter.read_state() == {'market': 'test'}
    assert requests == [('GET', adapter.BASE_URL + '/api/bootstrap'),
                        ('GET', adapter.BASE_URL + '/api/state')]


@pytest.mark.parametrize('status', [302, 401, 500])
def test_http_errors_do_not_expose_response_bodies(monkeypatch, status):
    original = httpx.Client
    monkeypatch.setattr(adapter.httpx, 'Client', lambda **kwargs: original(
        transport=httpx.MockTransport(lambda request: httpx.Response(status, text='PRIVATE-KEY')),
        **kwargs))
    with pytest.raises(RuntimeError, match='Start the local app') as error:
        adapter.read_state()
    assert 'PRIVATE-KEY' not in str(error.value)
