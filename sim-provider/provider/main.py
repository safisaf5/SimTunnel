"""App SIM provider : API locale + interface web.

Tourne sur l'ordinateur où la SIM est branchée en USB (le Mac). Permet de
détecter la carte et de la partager vers le Pi en un clic. Écoute par défaut sur
127.0.0.1 (usage local) ; le partage lui-même (data plane) écoute sur son propre
port, joignable via Tailscale par le Pi.
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__, card
from .sharing import broker, manager

app = FastAPI(title="SimTunnel · SIM provider", version=__version__)
WEB_DIR = Path(os.environ.get("SIMPROVIDER_WEB_DIR", str(Path(__file__).resolve().parents[1] / "web")))


@app.on_event("startup")
async def _startup() -> None:
    broker.set_loop(asyncio.get_running_loop())


class ShareStart(BaseModel):
    reader: str
    port: int = 7000
    command: Optional[str] = None


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": __version__}


@app.get("/api/readers")
def readers() -> dict:
    try:
        return {"readers": card.list_readers()}
    except card.CardError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/api/card")
def card_info(reader: Optional[str] = None) -> dict:
    try:
        return card.card_info(reader)
    except card.CardError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


@app.get("/api/share")
def share_status() -> dict:
    return manager.status()


@app.post("/api/share/start")
def share_start(body: ShareStart) -> dict:
    try:
        return manager.start(body.reader, body.port, body.command or "")
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@app.post("/api/share/stop")
def share_stop() -> dict:
    return manager.stop()


@app.get("/api/logs/stream")
async def logs_stream():
    async def gen():
        async for event in broker.subscribe():
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


if WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
