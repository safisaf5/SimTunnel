"""Gestion du partage de la SIM (data plane côté provider).

Comme sur le Pi, on ne réimplémente pas le protocole : on lance et surveille le
SIM provider de MobileAtlas, en lui passant le lecteur et le port choisis, et on
diffuse sa sortie à l'interface web.
"""

from __future__ import annotations

import asyncio
import os
import shlex
import subprocess
import threading
import time
from collections import deque
from typing import Any, AsyncIterator, Optional

# Commande par défaut pour lancer le provider MobileAtlas. Les gabarits {reader}
# et {port} sont remplacés au démarrage. Surchargeable via SIMPROVIDER_COMMAND.
DEFAULT_COMMAND = os.environ.get(
    "SIMPROVIDER_COMMAND",
    "python3 -m mobileatlas.simprovider.sim --reader {reader} --port {port}",
)


class _Broker:
    def __init__(self, history: int = 400) -> None:
        self.buffer: deque[dict] = deque(maxlen=history)
        self.subs: set[asyncio.Queue] = set()
        self.loop: Optional[asyncio.AbstractEventLoop] = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self.loop = loop

    def publish(self, message: str) -> None:
        event = {"ts": time.time(), "message": message}
        self.buffer.append(event)
        if self.loop:
            for q in list(self.subs):
                try:
                    self.loop.call_soon_threadsafe(q.put_nowait, event)
                except RuntimeError:
                    pass

    async def subscribe(self) -> AsyncIterator[dict]:
        q: asyncio.Queue = asyncio.Queue()
        self.subs.add(q)
        try:
            for e in list(self.buffer):
                yield e
            while True:
                yield await q.get()
        finally:
            self.subs.discard(q)


broker = _Broker()


class ShareManager:
    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None
        self._started: Optional[float] = None
        self._reader: str = ""
        self._port: int = 0
        self._lock = threading.Lock()

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def status(self) -> dict[str, Any]:
        running = self.is_running()
        return {
            "sharing": running,
            "reader": self._reader if running else None,
            "port": self._port if running else None,
            "pid": self._proc.pid if running and self._proc else None,
            "uptime_s": (time.time() - self._started) if running and self._started else None,
        }

    def start(self, reader: str, port: int, command: str = "") -> dict[str, Any]:
        with self._lock:
            if self.is_running():
                raise RuntimeError("Un partage est déjà actif.")
            tmpl = command or DEFAULT_COMMAND
            cmd = tmpl.format(reader=shlex.quote(reader), port=port)
            self._reader, self._port = reader, port
            broker.publish(f"$ {cmd}")
            self._proc = subprocess.Popen(
                shlex.split(cmd),
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1,
            )
            self._started = time.time()
            threading.Thread(target=self._reader_thread, args=(self._proc,), daemon=True).start()
            return self.status()

    def _reader_thread(self, proc: subprocess.Popen) -> None:
        if proc.stdout:
            for line in proc.stdout:
                broker.publish(line.rstrip("\n"))
        rc = proc.wait()
        broker.publish(f"[partage terminé, code {rc}]")

    def stop(self, timeout: float = 8.0) -> dict[str, Any]:
        with self._lock:
            if not self.is_running() or self._proc is None:
                return self.status()
            broker.publish("[arrêt du partage demandé]")
            self._proc.terminate()
            try:
                self._proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            return self.status()


manager = ShareManager()
