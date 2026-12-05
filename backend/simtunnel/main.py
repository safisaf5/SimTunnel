"""API REST SimTunnel + service du dashboard.

Toutes les routes ``/api`` exigent l'authentification (libre via Tailscale/
loopback, sinon jeton Bearer). Le dashboard statique est servi à la racine.
"""

from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from . import __version__, modem, sms, ussd, voice, sims as sims_mod
from .auth import client_is_trusted, require_auth
from .config import settings, load_store, update_store
from .events import broker
from .mm import MMError, primary_modem_index
from .profiles import profiles_payload
from .tunnel import manager

app = FastAPI(title="SimTunnel", version=__version__)


@app.on_event("startup")
async def _startup() -> None:
    broker.set_loop(asyncio.get_running_loop())


def _modem_idx() -> int:
    try:
        return primary_modem_index()
    except MMError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


def _guard(fn):
    try:
        return fn()
    except MMError as exc:
        raise HTTPException(status_code=503, detail=str(exc))


# --------------------------------------------------------------------------- #
# Modèles de requête
# --------------------------------------------------------------------------- #

class ProfileSelect(BaseModel):
    profile: Optional[str] = None
    adapter: Optional[str] = None


class ATCommand(BaseModel):
    command: str
    port: Optional[str] = None


class SMSSend(BaseModel):
    number: str
    text: str


class USSDInit(BaseModel):
    code: str


class USSDRespond(BaseModel):
    reply: str


class CallDial(BaseModel):
    number: str


class SimIn(BaseModel):
    name: str
    host: str
    port: int
    iccid: str = ""
    note: str = ""


class SimPatch(BaseModel):
    name: Optional[str] = None
    host: Optional[str] = None
    port: Optional[int] = None
    iccid: Optional[str] = None
    note: Optional[str] = None


class TunnelStart(BaseModel):
    command: Optional[str] = None  # sinon on prend store['tunnel']['command']
    sim_id: Optional[str] = None


# --------------------------------------------------------------------------- #
# Routes publiques
# --------------------------------------------------------------------------- #

@app.get("/api/health")
def health(request: Request) -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "trusted_client": client_is_trusted(request),
    }


# --------------------------------------------------------------------------- #
# Routes protégées
# --------------------------------------------------------------------------- #

from fastapi import APIRouter  # noqa: E402

api = APIRouter(prefix="/api", dependencies=[Depends(require_auth)])


@api.get("/token")
def get_token(request: Request) -> dict:
    """Révèle le jeton d'API, uniquement aux clients de confiance (Tailscale),
    pour pouvoir ensuite accéder à l'API depuis l'extérieur."""
    if not client_is_trusted(request):
        raise HTTPException(status_code=403, detail="Jeton visible seulement via Tailscale.")
    return {"token": settings.token}


# ---- Profils ----
@api.get("/profiles")
def profiles() -> dict:
    store = load_store()
    payload = profiles_payload()
    payload["selected"] = {"profile": store.get("profile"), "adapter": store.get("adapter")}
    return payload


@api.post("/profiles/select")
def select_profile(body: ProfileSelect) -> dict:
    changes = {}
    if body.profile is not None:
        changes["profile"] = body.profile
    if body.adapter is not None:
        changes["adapter"] = body.adapter
    store = update_store(**changes)
    return {"profile": store.get("profile"), "adapter": store.get("adapter")}


# ---- Modem ----
@api.get("/modem")
def modem_status() -> dict:
    return _guard(modem.get_status)


@api.get("/modem/ports")
def modem_ports() -> dict:
    return {"ports": modem.list_serial_ports(), "default": settings.at_port or None}


@api.post("/modem/at")
def modem_at(body: ATCommand) -> dict:
    port = body.port or settings.at_port or next(iter(modem.list_serial_ports()), "")
    if not port:
        raise HTTPException(status_code=400, detail="Aucun port série AT disponible.")
    try:
        resp = modem.run_at(body.command, port, allow_write=settings.at_allow_write)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc))
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))
    return {"command": body.command, "port": port, "response": resp}


# ---- SMS ----
@api.get("/sms")
def sms_list() -> dict:
    return {"messages": _guard(lambda: sms.list_sms(_modem_idx()))}


@api.post("/sms")
def sms_send(body: SMSSend) -> dict:
    return _guard(lambda: sms.send_sms(_modem_idx(), body.number, body.text))


@api.delete("/sms/{sms_id}")
def sms_delete(sms_id: str) -> dict:
    return _guard(lambda: sms.delete_sms(_modem_idx(), sms_id))


# ---- USSD ----
@api.post("/ussd/initiate")
def ussd_initiate(body: USSDInit) -> dict:
    return _guard(lambda: ussd.initiate(_modem_idx(), body.code))


@api.post("/ussd/respond")
def ussd_respond(body: USSDRespond) -> dict:
    return _guard(lambda: ussd.respond(_modem_idx(), body.reply))


@api.get("/ussd/status")
def ussd_status() -> dict:
    return _guard(lambda: ussd.status(_modem_idx()))


@api.post("/ussd/cancel")
def ussd_cancel() -> dict:
    return _guard(lambda: ussd.cancel(_modem_idx()))


# ---- Appels ----
@api.get("/calls")
def calls_list() -> dict:
    return {"calls": _guard(lambda: voice.list_calls(_modem_idx()))}


@api.post("/calls")
def calls_dial(body: CallDial) -> dict:
    return _guard(lambda: voice.dial(_modem_idx(), body.number))


@api.post("/calls/{call_id}/hangup")
def calls_hangup(call_id: str) -> dict:
    return _guard(lambda: voice.hangup(_modem_idx(), call_id))


@api.post("/calls/{call_id}/answer")
def calls_answer(call_id: str) -> dict:
    return _guard(lambda: voice.answer(_modem_idx(), call_id))


# ---- SIM distantes ----
@api.get("/sims")
def sims_list() -> dict:
    return {"sims": sims_mod.list_sims()}


@api.post("/sims")
def sims_add(body: SimIn) -> dict:
    return sims_mod.add_sim(body.name, body.host, body.port, body.iccid, body.note)


@api.patch("/sims/{sim_id}")
def sims_update(sim_id: str, body: SimPatch) -> dict:
    try:
        return sims_mod.update_sim(sim_id, **body.model_dump())
    except KeyError:
        raise HTTPException(status_code=404, detail="SIM inconnue.")


@api.delete("/sims/{sim_id}")
def sims_delete(sim_id: str) -> dict:
    try:
        sims_mod.delete_sim(sim_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="SIM inconnue.")
    return {"id": sim_id, "deleted": True}


@api.post("/sims/{sim_id}/check")
async def sims_check(sim_id: str) -> dict:
    try:
        return await sims_mod.check_sim(sim_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="SIM inconnue.")


# ---- Tunnel ----
@api.get("/tunnel")
def tunnel_status() -> dict:
    return manager.status()


@api.post("/tunnel/start")
def tunnel_start(body: TunnelStart) -> dict:
    store = load_store()
    tun = store.get("tunnel", {})
    command = body.command or tun.get("command", "")
    env = dict(tun.get("env", {}))
    if body.sim_id:
        env["SIMTUNNEL_SIM_ID"] = body.sim_id
    try:
        return manager.start(command, cwd=tun.get("cwd", ""), env=env)
    except (RuntimeError, ValueError) as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@api.post("/tunnel/stop")
def tunnel_stop() -> dict:
    return manager.stop()


# ---- Flux de logs (SSE) ----
@api.get("/logs/stream")
async def logs_stream():
    async def gen():
        async for event in broker.subscribe():
            yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")


app.include_router(api)

# Dashboard statique à la racine (ajouté en dernier pour ne pas masquer /api).
if settings.frontend_dir.is_dir():
    app.mount("/", StaticFiles(directory=str(settings.frontend_dir), html=True), name="frontend")
