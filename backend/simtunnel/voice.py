"""Contrôle d'appels voix via ModemManager (``mmcli --voice-*``).

ATTENTION — chemin audio : ModemManager établit et libère les appels, mais ne
transporte PAS la voix. Sur un SIM7600, l'audio passe par l'interface audio du
module (USB audio ou PCM/codec) et doit être configuré séparément
(p. ex. ``AT+CPCMREG``). Le contrôle d'appel ci-dessous (composer, raccrocher,
décrocher, lister) fonctionne sans cette configuration ; seul l'audio en dépend.
"""

from __future__ import annotations

import re
from typing import Any

from . import mm

_CALL_PATH = re.compile(r"(/org/freedesktop/ModemManager1/Call/\d+)")


def list_calls(idx: int) -> list[dict[str, Any]]:
    text = mm.run_text(["-m", str(idx), "--voice-list-calls"])
    out = []
    for p in _CALL_PATH.findall(text):
        cid = mm.path_index(p)
        try:
            data = mm.run_json(["-o", cid]).get("call", {})
            props = data.get("properties", {})
            out.append({
                "id": cid,
                "number": props.get("number"),
                "direction": props.get("direction"),
                "state": props.get("state"),
            })
        except mm.MMError:
            out.append({"id": cid})
    return out


def dial(idx: int, number: str) -> dict[str, Any]:
    create = mm.run_text(["-m", str(idx), f"--voice-create-call=number={number}"])
    m = _CALL_PATH.search(create)
    if not m:
        raise mm.MMError(f"Création de l'appel impossible : {create}")
    cid = mm.path_index(m.group(1))
    mm.run_text(["-o", cid, "--start"], timeout=60)
    return {"id": cid, "number": number, "dialing": True,
            "audio_note": "Contrôle d'appel OK. Audio non routé par défaut "
                          "(configurer l'audio du module)."}


def hangup(idx: int, call_id: str | int) -> dict[str, Any]:
    mm.run_text(["-o", str(call_id), "--hangup"])
    return {"id": str(call_id), "hungup": True}


def answer(idx: int, call_id: str | int) -> dict[str, Any]:
    mm.run_text(["-o", str(call_id), "--accept"])
    return {"id": str(call_id), "answered": True}
