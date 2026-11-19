"""Exercise examples/claude_supervisor.py against a mocked Anthropic API (no key, no cost).

Skipped unless the optional `anthropic` SDK (2.x, httpx2-based) is installed.
"""
import importlib.util
import json
from pathlib import Path

import pytest

anthropic = pytest.importorskip('anthropic')
httpx2 = pytest.importorskip('httpx2')

from joefx.service import Service  # noqa: E402

EXAMPLE = Path(__file__).resolve().parent.parent / 'examples' / 'claude_supervisor.py'


def load_example():
    spec = importlib.util.spec_from_file_location('claude_supervisor', EXAMPLE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_tool_runner_executes_joefx_tools_locally(tmp_path):
    example = load_example()
    service = Service(tmp_path)
    service.load_all_samples()
    requests = []

    def handler(request):
        body = json.loads(request.content)
        requests.append((request.headers, body))
        if len(requests) == 1:
            content, stop = [{'type': 'tool_use', 'id': 'toolu_1', 'name': 'scan_instruments',
                              'input': {'equity': 5000}}], 'tool_use'
        else:
            content, stop = [{'type': 'text', 'text': 'All datasets are synthetic.'}], 'end_turn'
        return httpx2.Response(200, json={'id': f'msg_{len(requests)}', 'type': 'message', 'role': 'assistant',
                                          'model': 'claude-opus-5-5', 'content': content, 'stop_reason': stop,
                                          'stop_sequence': None, 'usage': {'input_tokens': 1, 'output_tokens': 1}})

    client = anthropic.Anthropic(api_key='sk-test', http_client=httpx2.Client(transport=httpx2.MockTransport(handler)))
    assert example.ask_claude(service, 'scan all pairs', client) == 'All datasets are synthetic.'
    headers, first = requests[0]
    assert first['model'] == 'claude-opus-5-5' and first['fallbacks'] == 'default'
    assert 'server-side-fallback-2026-07-01' in headers['anthropic-beta']
    assert {tool['name'] for tool in first['tools']} == {'scan_instruments', 'market_state', 'news_context'}
    result = requests[1][1]['messages'][-1]['content'][0]
    payload = result['content'][0]['text'] if isinstance(result['content'], list) else result['content']
    assert result['type'] == 'tool_result' and json.loads(payload)['scanned'] == 30
