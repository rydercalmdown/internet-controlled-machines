import asyncio
import time

from . import config

FEEDS = ("people", "objects", "poses")


class CoordinateStore:
    """Holds only the latest coordinate snapshot in memory — never images or video."""

    def __init__(self):
        self._lock = asyncio.Lock()
        self._latest = {"timestamp": 0.0, **{feed: [] for feed in FEEDS}}
        self._subscribers: set[asyncio.Queue] = set()

    async def publish(self, payload: dict):
        async with self._lock:
            self._latest = payload
        for queue in list(self._subscribers):
            queue.put_nowait(payload)

    async def latest(self) -> dict:
        async with self._lock:
            snapshot = dict(self._latest)

        stale = time.time() - snapshot["timestamp"] > config.STALE_AFTER_SECONDS
        return {
            "timestamp": snapshot["timestamp"],
            **{feed: [] if stale else snapshot.get(feed, []) for feed in FEEDS},
            "stale": stale,
        }

    def subscribe(self) -> asyncio.Queue:
        queue: asyncio.Queue = asyncio.Queue()
        self._subscribers.add(queue)
        return queue

    def unsubscribe(self, queue: asyncio.Queue):
        self._subscribers.discard(queue)


store = CoordinateStore()
