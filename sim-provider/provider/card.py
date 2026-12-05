"""Accès à la carte SIM via PC/SC (pyscard).

Lecture non destructive : liste des lecteurs, ATR, et ICCID (identifiant de la
carte) via les APDU standard ISO 7816 / 3GPP. Ne modifie jamais la carte.
"""

from __future__ import annotations

from typing import Any


class CardError(RuntimeError):
    pass


def _readers():
    try:
        from smartcard.System import readers
    except ImportError as exc:  # pragma: no cover
        raise CardError("pyscard n'est pas installé (pip install pyscard).") from exc
    return readers()


def list_readers() -> list[str]:
    return [str(r) for r in _readers()]


def _decode_iccid(data: list[int]) -> str:
    """EF_ICCID : BCD à quartets inversés, 'F' de bourrage ignoré."""
    digits = []
    for byte in data:
        lo, hi = byte & 0x0F, byte >> 4
        for nib in (lo, hi):
            if nib != 0x0F:
                digits.append(str(nib))
    return "".join(digits)


def _read_iccid(conn) -> str | None:
    # Essaie classe 0x00 (USIM) puis 0xA0 (SIM 2G).
    for cla in (0x00, 0xA0):
        try:
            # SELECT MF (3F00)
            conn.transmit([cla, 0xA4, 0x00, 0x00, 0x02, 0x3F, 0x00])
            # SELECT EF_ICCID (2FE2)
            _, sw1, _ = conn.transmit([cla, 0xA4, 0x00, 0x00, 0x02, 0x2F, 0xE2])
            if sw1 not in (0x90, 0x61, 0x9F):
                continue
            # READ BINARY, 10 octets
            data, sw1, sw2 = conn.transmit([cla, 0xB0, 0x00, 0x00, 0x0A])
            if sw1 == 0x90 and data:
                iccid = _decode_iccid(data)
                if iccid:
                    return iccid
        except Exception:  # noqa: BLE001
            continue
    return None


def card_info(reader_name: str | None = None) -> dict[str, Any]:
    from smartcard.util import toHexString

    rlist = _readers()
    if not rlist:
        raise CardError("Aucun lecteur PC/SC détecté.")
    reader = None
    if reader_name:
        reader = next((r for r in rlist if str(r) == reader_name), None)
    reader = reader or rlist[0]

    info: dict[str, Any] = {"reader": str(reader), "present": False,
                            "atr": None, "iccid": None}
    try:
        conn = reader.createConnection()
        conn.connect()
        info["present"] = True
        info["atr"] = toHexString(conn.getATR())
        info["iccid"] = _read_iccid(conn)
        conn.disconnect()
    except Exception as exc:  # noqa: BLE001
        info["error"] = f"pas de carte ou lecture impossible : {exc}"
    return info
