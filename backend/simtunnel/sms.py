"""SMS via ModemManager (``mmcli``)."""

from __future__ import annotations

import re
from typing import Any

from . import mm

_SMS_PATH = re.compile(r"(/org/freedesktop/ModemManager1/SMS/\d+)")


def list_sms(idx: int) -> list[dict[str, Any]]:
    text = mm.run_text(["-m", str(idx), "--messaging-list-sms"])
    paths = _SMS_PATH.findall(text)
    out = []
    for p in paths:
        sid = mm.path_index(p)
        try:
            out.append(read_sms(sid))
        except mm.MMError:
            out.append({"id": sid, "error": "lecture impossible"})
    return out


def read_sms(sms_id: str | int) -> dict[str, Any]:
    data = mm.run_json(["-s", str(sms_id)]).get("sms", {})
    content = data.get("content", {})
    props = data.get("properties", {})
    return {
        "id": str(sms_id),
        "number": content.get("number"),
        "text": content.get("text"),
        "timestamp": props.get("timestamp"),
        "state": props.get("state"),
        "pdu_type": props.get("pdu-type"),
    }


def send_sms(idx: int, number: str, text: str) -> dict[str, Any]:
    create = mm.run_text(
        ["-m", str(idx), f"--messaging-create-sms=number={number},text={text}"]
    )
    m = _SMS_PATH.search(create)
    if not m:
        raise mm.MMError(f"Création du SMS impossible : {create}")
    sid = mm.path_index(m.group(1))
    mm.run_text(["-s", sid, "--send"], timeout=60)
    return {"id": sid, "number": number, "text": text, "sent": True}


def delete_sms(idx: int, sms_id: str | int) -> dict[str, Any]:
    mm.run_text(["-m", str(idx), f"--messaging-delete-sms={sms_id}"])
    return {"id": str(sms_id), "deleted": True}
