"""USSD via ModemManager (``mmcli --3gpp-ussd-*``).

Un échange USSD est une session : ``initiate`` ouvre la session et renvoie la
première réponse du réseau ; ``respond`` envoie un choix de menu ; ``cancel``
ferme la session.
"""

from __future__ import annotations

import re
from typing import Any

from . import mm

_RESP = re.compile(r"response:\s*'?(.*?)'?\s*$", re.IGNORECASE | re.MULTILINE)


def _extract(text: str) -> str:
    m = _RESP.search(text)
    return (m.group(1).strip() if m else text).strip()


def initiate(idx: int, code: str) -> dict[str, Any]:
    text = mm.run_text(["-m", str(idx), f"--3gpp-ussd-initiate={code}"], timeout=60)
    return {"code": code, "response": _extract(text), "raw": text}


def respond(idx: int, reply: str) -> dict[str, Any]:
    text = mm.run_text(["-m", str(idx), f"--3gpp-ussd-respond={reply}"], timeout=60)
    return {"reply": reply, "response": _extract(text), "raw": text}


def status(idx: int) -> dict[str, Any]:
    text = mm.run_text(["-m", str(idx), "--3gpp-ussd-status"])
    return {"raw": text}


def cancel(idx: int) -> dict[str, Any]:
    text = mm.run_text(["-m", str(idx), "--3gpp-ussd-cancel"])
    return {"cancelled": True, "raw": text}
