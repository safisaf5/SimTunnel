"""Registre des SIM distantes (SIM providers) et vérification d'accès.

Chaque entrée décrit une vraie SIM partagée depuis une machine distante (le Mac
avec son lecteur PC/SC) : nom, hôte/port du provider, ICCID, note.
"""

from __future__ import annotations

import secrets
from typing import Any

from .config import load_store, save_store


def list_sims() -> list[dict[str, Any]]:
    return load_store().get("sims", [])


def add_sim(name: str, host: str, port: int, iccid: str = "", note: str = "") -> dict[str, Any]:
    store = load_store()
    sim = {
        "id": secrets.token_hex(4),
        "name": name,
        "host": host,
        "port": int(port),
        "iccid": iccid,
        "note": note,
    }
    store.setdefault("sims", []).append(sim)
    save_store(store)
    return sim


def update_sim(sim_id: str, **changes: Any) -> dict[str, Any]:
    store = load_store()
    for sim in store.get("sims", []):
        if sim["id"] == sim_id:
            for k in ("name", "host", "port", "iccid", "note"):
                if k in changes and changes[k] is not None:
                    sim[k] = changes[k]
            save_store(store)
            return sim
    raise KeyError(sim_id)


def delete_sim(sim_id: str) -> None:
    store = load_store()
    before = len(store.get("sims", []))
    store["sims"] = [s for s in store.get("sims", []) if s["id"] != sim_id]
    if len(store["sims"]) == before:
        raise KeyError(sim_id)
    save_store(store)


async def check_sim(sim_id: str) -> dict[str, Any]:
    """Teste l'accessibilité TCP du provider (connexion, sans toucher à la SIM)."""
    import asyncio

    sim = next((s for s in list_sims() if s["id"] == sim_id), None)
    if sim is None:
        raise KeyError(sim_id)
    host, port = sim["host"], int(sim["port"])
    try:
        fut = asyncio.open_connection(host, port)
        reader, writer = await asyncio.wait_for(fut, timeout=4.0)
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass
        return {"id": sim_id, "reachable": True, "host": host, "port": port}
    except Exception as exc:  # noqa: BLE001
        return {"id": sim_id, "reachable": False, "host": host, "port": port, "error": str(exc)}
