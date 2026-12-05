"""Diffuseur d'évènements/logs en mémoire pour le flux SSE du dashboard.

Le lecteur de sortie du tunnel tourne dans un thread ; la publication vers les
files asyncio des abonnés passe donc par ``loop.call_soon_threadsafe``.
"""

from __future__ import annotations

import asyncio
import time
from collections import deque
from typing import AsyncIterator, Optional


class EventBroker:
    def __init__(self, history: int = 500) -> None:
        self.buffer: deque[dict] = deque(maxlen=history)
        self.subscribers: set[asyncio.Queue] = set()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop

    def publish(self, message: str, kind: str = "log") -> None:
        event = {"ts": time.time(), "kind": kind, "message": message}
        self.buffer.append(event)
        if self.loop is None:
            return
        for q in list(self.subscribers):
            try:
                self.loop.call_soon_threadsafe(q.put_nowait, event)
            except RuntimeError:
                pass

    def snapshot(self) -> list[dict]:
        return list(self.buffer)

    async def subscribe(self) -> AsyncIterator[dict]:
        q: asyncio.Queue = asyncio.Queue()
        self.subscribers.add(q)
        try:
            # Rejoue l'historique récent d'abord.
            for event in self.snapshot():
                yield event
            while True:
                yield await q.get()
        finally:
            self.subscribers.discard(q)


broker = EventBroker()
