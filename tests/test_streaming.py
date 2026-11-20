"""Server-Sent Events streaming: hub, generator, endpoint and producers."""
import asyncio
import json
import threading

from fastapi.testclient import TestClient

from joefx.app import create_app
from joefx.events import EventHub, format_sse, stream_events
from joefx.service import Service


def parse(chunk):
    fields = dict(line.split(': ', 1) for line in chunk.strip().splitlines() if ': ' in line and not line.startswith(':'))
    return fields['event'], json.loads(fields['data'])


def test_hub_delivers_events_published_from_other_threads():
    async def scenario():
        hub = EventHub()
        queue = hub.subscribe()
        worker = threading.Thread(target=lambda: [hub.publish('state', {'revision': i}) for i in range(3)])
        worker.start(); worker.join()
        events = [await asyncio.wait_for(queue.get(), 1) for _ in range(3)]
        hub.unsubscribe(queue)
        return events, hub.subscriber_count
    events, remaining = asyncio.run(scenario())
    assert [e['data']['revision'] for e in events] == [0, 1, 2] and [e['id'] for e in events] == [1, 2, 3]
    assert remaining == 0


def test_slow_subscriber_drops_oldest_instead_of_blocking():
    async def scenario():
        hub = EventHub(maxsize=2)
        queue = hub.subscribe()
        for i in range(5):
            hub.publish('state', {'revision': i})
        await asyncio.sleep(0)
        return [queue.get_nowait()['data']['revision'] for _ in range(queue.qsize())]
    assert asyncio.run(scenario()) == [3, 4]


def test_stream_generator_sends_hello_events_heartbeat_and_stops_on_close():
    async def scenario():
        hub = EventHub()
        queue = hub.subscribe()
        chunks = []
        async def consume():
            async for chunk in stream_events(hub, queue, {'revision': 7}, heartbeat=.05):
                chunks.append(chunk)
        task = asyncio.create_task(consume())
        await asyncio.sleep(.01)
        hub.publish('quote', {'bid': 1.1})
        await asyncio.sleep(.12)  # at least one heartbeat
        hub.close()
        await asyncio.wait_for(task, 1)
        return chunks, hub.subscriber_count
    chunks, remaining = asyncio.run(scenario())
    assert chunks[0].startswith('retry: 3000') and parse(chunks[0].split('\n', 1)[1])[0] == 'hello'
    assert parse(chunks[1]) [0] == 'quote' and parse(chunks[1])[1]['data']['bid'] == 1.1
    assert any(chunk.startswith(': keep-alive') for chunk in chunks)
    assert remaining == 0


def test_format_sse_is_single_data_line():
    text = format_sse({'id': 4, 'type': 'state', 'time': 't', 'data': {'note': 'multi\nline'}})
    assert text.count('\ndata: ') == 1 and text.endswith('\n\n')


def test_stream_endpoint_requires_session_and_sends_hello(tmp_path):
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        assert c.get('/api/stream').status_code == 401
        c.get('/api/bootstrap')
        response = c.get('/api/stream', params={'max_events': 1})
        assert response.status_code == 200
        assert response.headers['content-type'].startswith('text/event-stream')
        event, payload = parse(response.text.split('\n', 1)[1])
        assert event == 'hello' and payload['data']['authority'].startswith('notifications only')


def test_service_actions_publish_state_replay_and_scan_events(tmp_path):
    service = Service(tmp_path)
    seen = []
    service.events.publish = lambda kind, data: seen.append((kind, data))
    service.state()
    assert seen == []  # read-only polls publish nothing
    service.paper_step()
    kinds = [kind for kind, _ in seen]
    assert 'state' in kinds and 'replay' in kinds
    replay = next(data for kind, data in seen if kind == 'replay')
    assert replay['cursor'] == 101 and set(replay['candle']) >= {'open', 'high', 'low', 'close'}
    service.scan(include_backtests=False)
    assert seen[-1][0] == 'scan'


def test_bridge_snapshot_streams_the_live_quote(tmp_path):
    from test_bridge import snapshot
    with TestClient(create_app(tmp_path, testing=True), base_url='http://127.0.0.1:8765') as c:
        c.headers['X-CSRF-Token'] = c.get('/api/bootstrap').json()['csrf_token']
        key = c.post('/api/integration/key', json={}).json()['bridge_key']
        seen = []
        c.app.state.service.events.publish = lambda kind, data: seen.append((kind, data))
        assert c.post('/api/bridge/snapshot', json=snapshot(), headers={'X-JoeFX-Bridge-Key': key}).status_code == 200
        quote = next(data for kind, data in seen if kind == 'quote')
        assert quote['bid'] > 0 and quote['ask'] >= quote['bid'] and quote['platform'] == 'MT5'


def test_a_failing_commit_listener_never_fails_the_write(tmp_path, caplog):
    """A recorded write (e.g. a broker acknowledgement) must not be reported as failed
    because the stream notification raised; the EA would halt on a write that succeeded."""
    from joefx.storage import Store
    store = Store(tmp_path)

    def broken(revision):
        raise RuntimeError('event loop closed')

    store.on_commit = broken
    with store.transaction() as state:
        state['ack'] = 'recorded'
    assert store.read()['ack'] == 'recorded' and store.revision == 1
    assert 'write itself succeeded' in caplog.text


def test_publish_survives_a_subscriber_whose_event_loop_closed():
    hub = EventHub()

    async def subscribe_and_leave():
        return hub.subscribe()

    asyncio.run(subscribe_and_leave())  # that loop is now closed, its queue orphaned
    event = hub.publish('state', {'revision': 1})  # must not raise
    assert event['id'] == 1 and hub.subscriber_count == 0  # the dead subscriber was dropped
    hub.close()  # also safe with no live loops


def test_stream_ends_at_its_maximum_duration():
    async def scenario():
        hub = EventHub()
        chunks = [chunk async for chunk in stream_events(hub, hub.subscribe(), {}, heartbeat=.05, max_seconds=.12)]
        return chunks, hub.subscriber_count
    chunks, remaining = asyncio.run(scenario())
    assert chunks[0].startswith('retry:') and remaining == 0
