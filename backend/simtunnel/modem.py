"""État du modem (via ModemManager) et console AT en lecture seule."""

from __future__ import annotations

import glob
import re
from typing import Any

from . import mm


# --------------------------------------------------------------------------- #
# État du modem
# --------------------------------------------------------------------------- #

def _get(d: dict, *path, default=None):
    cur: Any = d
    for key in path:
        if not isinstance(cur, dict):
            return default
        cur = cur.get(key)
        if cur is None:
            return default
    return cur


def get_status() -> dict[str, Any]:
    """État normalisé du modem principal. Lève mm.MMError si indisponible."""
    idx = mm.primary_modem_index()
    data = mm.run_json(["-m", str(idx)]).get("modem", {})

    sim_info: dict[str, Any] = {}
    sim_path = _get(data, "generic", "sim")
    if sim_path and sim_path != "--":
        try:
            sim = mm.run_json(["-i", mm.path_index(sim_path)]).get("sim", {})
            props = sim.get("properties", {})
            sim_info = {
                "iccid": props.get("iccid"),
                "imsi": props.get("imsi"),
                "operator_name": props.get("operator-name"),
                "operator_code": props.get("operator-code"),
                "active": sim.get("sim-type") or props.get("active"),
            }
        except mm.MMError:
            sim_info = {"error": "lecture SIM impossible"}

    return {
        "index": idx,
        "manufacturer": _get(data, "generic", "manufacturer"),
        "model": _get(data, "generic", "model"),
        "revision": _get(data, "generic", "revision"),
        "imei": _get(data, "generic", "equipment-identifier"),
        "state": _get(data, "generic", "state"),
        "failed_reason": _get(data, "generic", "state-failed-reason"),
        "power_state": _get(data, "generic", "power-state"),
        "signal_quality": _get(data, "generic", "signal-quality", "value"),
        "access_tech": _get(data, "generic", "access-technologies"),
        "operator_name": _get(data, "3gpp", "operator-name"),
        "operator_code": _get(data, "3gpp", "operator-code"),
        "registration": _get(data, "3gpp", "registration-state"),
        "own_numbers": _get(data, "generic", "own-numbers"),
        "sim": sim_info,
    }


# --------------------------------------------------------------------------- #
# Console AT (lecture seule par défaut)
# --------------------------------------------------------------------------- #

# Commandes AT en lecture seule explicitement autorisées (liste blanche).
READ_ONLY_AT = {
    "AT", "ATI", "AT+CGMI", "AT+CGMM", "AT+CGMR", "AT+CGSN", "AT+CIMI",
    "AT+CPIN?", "AT+CSQ", "AT+COPS?", "AT+CREG?", "AT+CGREG?", "AT+CEREG?",
    "AT+CGDCONT?", "AT+ICCID", "AT+CICCID", "AT+CNUM", "AT+CCLK?",
    "AT+CGATT?", "AT+CGPADDR", "AT+CPSI?", "AT+CNMP?", "AT+CBANDCFG?",
}

_AT_TERMINATORS = re.compile(r"\r?\n(OK|ERROR|\+CM[ES] ERROR:.*)\r?\n", re.IGNORECASE)


def is_at_allowed(cmd: str, allow_write: bool) -> bool:
    norm = cmd.strip().upper()
    if allow_write:
        return True
    if norm in READ_ONLY_AT:
        return True
    # Tolère les requêtes « AT+XXX? » (lecture) non listées explicitement.
    return bool(re.fullmatch(r"AT\+[A-Z0-9]+\?", norm))


def list_serial_ports() -> list[str]:
    ports = sorted(glob.glob("/dev/ttyUSB*") + glob.glob("/dev/ttyACM*"))
    return ports


def run_at(cmd: str, port: str, *, allow_write: bool, timeout: float = 5.0) -> str:
    """Envoie une commande AT sur un port série et renvoie la réponse brute.

    Refuse les commandes d'écriture tant que ``allow_write`` est faux.
    """
    if not is_at_allowed(cmd, allow_write):
        raise PermissionError(
            f"Commande AT refusée en mode lecture seule : {cmd!r}. "
            "Activer l'écriture (SIMTUNNEL_AT_ALLOW_WRITE=1) pour l'autoriser."
        )
    try:
        import serial  # pyserial
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("pyserial n'est pas installé.") from exc

    with serial.Serial(port, baudrate=115200, timeout=timeout) as ser:
        ser.reset_input_buffer()
        ser.write((cmd.strip() + "\r\n").encode())
        ser.flush()
        buf = b""
        deadline_reads = int(timeout * 20)
        for _ in range(deadline_reads):
            chunk = ser.read(256)
            if chunk:
                buf += chunk
                if _AT_TERMINATORS.search(buf.decode(errors="replace")):
                    break
        return buf.decode(errors="replace").strip()
