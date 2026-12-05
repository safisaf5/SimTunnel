"""Gestion du process du tunnel SIM (data plane).

La plateforme ne réimplémente pas le tunnel : elle lance et surveille le probe
(MobileAtlas, orienté par le profil de modem choisi), capture sa sortie et la
diffuse au dashboard. Le tunnel lui-même n'est jamais réécrit ici.
"""

from __future__ import annotations

import shlex
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Optional

from .config import settings
from .events import broker


class TunnelManager:
    def __init__(self) -> None:
        self._proc: Optional[subprocess.Popen] = None
        self._started_at: Optional[float] = None
        self._lock = threading.Lock()
        self._cmd: str = ""
        self._log_path = settings.data_dir / "tunnel.log"

    def is_running(self) -> bool:
        return self._proc is not None and self._proc.poll() is None

    def status(self) -> dict[str, Any]:
        running = self.is_running()
        return {
            "running": running,
            "pid": self._proc.pid if running and self._proc else None,
            "command": self._cmd,
            "started_at": self._started_at,
            "uptime_s": (time.time() - self._started_at) if running and self._started_at else None,
            "returncode": self._proc.returncode if self._proc and not running else None,
            "log_file": str(self._log_path),
        }

    def start(self, command: str, cwd: str = "", env: Optional[dict] = None) -> dict[str, Any]:
        with self._lock:
            if self.is_running():
                raise RuntimeError("Le tunnel tourne déjà.")
            if not command.strip():
                raise ValueError(
                    "Aucune commande de tunnel configurée. Renseigner "
                    "store['tunnel']['command'] (voir deploy/install.sh)."
                )
            self._cmd = command
            args = shlex.split(command)
            import os
            full_env = {**os.environ, **(env or {})}
            workdir = cwd or None
            broker.publish(f"$ {command}", kind="tunnel")
            self._proc = subprocess.Popen(
                args,
                cwd=workdir,
                env=full_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            self._started_at = time.time()
            threading.Thread(target=self._reader, args=(self._proc,), daemon=True).start()
            return self.status()

    def _reader(self, proc: subprocess.Popen) -> None:
        with open(self._log_path, "a") as logf:
            logf.write(f"\n--- démarrage {time.ctime()} ---\n")
            if proc.stdout:
                for line in proc.stdout:
                    line = line.rstrip("\n")
                    logf.write(line + "\n")
                    logf.flush()
                    broker.publish(line, kind="tunnel")
        rc = proc.wait()
        broker.publish(f"[tunnel terminé, code {rc}]", kind="tunnel")

    def stop(self, timeout: float = 8.0) -> dict[str, Any]:
        with self._lock:
            if not self.is_running() or self._proc is None:
                return self.status()
            broker.publish("[arrêt du tunnel demandé]", kind="tunnel")
            self._proc.terminate()
            try:
                self._proc.wait(timeout=timeout)
            except subprocess.TimeoutExpired:
                self._proc.kill()
            return self.status()


manager = TunnelManager()
