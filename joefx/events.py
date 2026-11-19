"""In-process event hub and Server-Sent Events (SSE) streaming.

Producers are synchronous service methods running in FastAPI's thread
pool; consumers are async SSE responses on the event loop. ``publish`` is
thread-safe and never blocks a producer: each subscriber has a bounded
queue, and a slow browser loses its oldest events rather than stalling
trading logic. Every event carries a sequence id; a client that misses
events simply refetches /api/state on the next ``state`` event.

Events are notifications, never commands: nothing received over the
stream can arm a terminal, change risk or place an order.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
import threading
import time

from .core import iso

HEARTBEAT_SECONDS = 15
STREAM_MAX_SECONDS = 1800  # reconnect periodically so the session check reruns
RETRY_MILLISECONDS = 3000


def _offer(queue: asyncio.Queue, event):
    if queue.full():
        try:
            queue.get_nowait()  # drop the oldest; the client resyncs via /api/state
        except asyncio.QueueEmpty:
            pass
    queue.put_nowait(event)


class EventHub:
    def __init__(self, maxsize: int = 200):
        self._lock = threading.Lock()
        self._subscribers: dict[asyncio.Queue, asyncio.AbstractEventLoop] = {}
        self._sequence = 0
        self._maxsize = maxsize
        self.closed = False

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)

    @property
    def sequence(self) -> int:
        with self._lock:
            return self._sequence

    def subscribe(self) -> asyncio.Queue:
        """Register a queue on the current event loop (call from async code)."""
        queue: asyncio.Queue = asyncio.Queue(self._maxsize)
        with self._lock:
            self._subscribers[queue] = asyncio.get_running_loop()
        return queue

    def unsubscribe(self, queue: asyncio.Queue) -> None:
        with self._lock:
            self._subscribers.pop(queue, None)

    def publish(self, kind: str, data: dict) -> dict:
        with self._lock:
            self._sequence += 1
            event = {'id': self._sequence, 'type': kind, 'time': iso(datetime.now(timezone.utc)), 'data': data}
            targets = list(self._subscribers.items())
        for queue, loop in targets:
            try:
                loop.call_soon_threadsafe(_offer, queue, event)
            except RuntimeError:  # loop already closed
                self.unsubscribe(queue)
        return event

    def close(self) -> None:
        """Wake every stream with a sentinel so server shutdown is not held open."""
        with self._lock:
            self.closed = True
            targets = list(self._subscribers.items())
        for queue, loop in targets:
            try:
                loop.call_soon_threadsafe(_offer, queue, None)
            except RuntimeError:
                pass


def format_sse(event: dict) -> str:
    return f"id: {event['id']}\nevent: {event['type']}\ndata: {json.dumps(event, separators=(',', ':'))}\n\n"


async def stream_events(hub: EventHub, queue: asyncio.Queue, hello: dict, *, max_events: int = 0,
                        heartbeat: float = HEARTBEAT_SECONDS, max_seconds: float = STREAM_MAX_SECONDS):
    """Yield SSE text: a hello event, then hub events, with comment heartbeats."""
    started = time.monotonic()
    try:
        yield f'retry: {RETRY_MILLISECONDS}\n' + format_sse({'id': hub.sequence, 'type': 'hello', 'time': iso(datetime.now(timezone.utc)), 'data': hello})
        sent = 1
        while not hub.closed and (not max_events or sent < max_events):
            remaining = max_seconds - (time.monotonic() - started)
            if remaining <= 0:
                break
            try:
                event = await asyncio.wait_for(queue.get(), timeout=min(heartbeat, remaining))
            except asyncio.TimeoutError:
                yield ': keep-alive\n\n'
                continue
            if event is None:
                break
            yield format_sse(event)
            sent += 1
    finally:
        hub.unsubscribe(queue)
