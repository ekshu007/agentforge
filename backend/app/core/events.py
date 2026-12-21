import asyncio
from collections import defaultdict


class EventBus:
    """In-process pub/sub: one queue per WebSocket watching a run."""

    def __init__(self) -> None:
        self._subs: dict[str, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, run_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue()
        self._subs[run_id].add(q)
        return q

    def unsubscribe(self, run_id: str, q: asyncio.Queue) -> None:
        self._subs[run_id].discard(q)

    async def publish(self, run_id: str, event: dict) -> None:
        for q in list(self._subs[run_id]):
            q.put_nowait(event)


bus = EventBus()
