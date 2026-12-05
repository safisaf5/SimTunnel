"""Accès bas niveau à ModemManager via ``mmcli``.

Toutes les fonctions sont synchrones et tolérantes : si ``mmcli`` est absent ou
renvoie une erreur, elles lèvent ``MMError`` avec un message exploitable par
l'API plutôt que de planter.
"""

from __future__ import annotations

import json
import subprocess
from typing import Any

from .config import settings


class MMError(RuntimeError):
    pass


def _run(args: list[str], timeout: float = 20.0) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            [settings.mmcli, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except FileNotFoundError as exc:
        raise MMError(
            "mmcli introuvable : ModemManager n'est pas installé sur cet hôte."
        ) from exc
    except subprocess.TimeoutExpired as exc:
        raise MMError(f"mmcli a dépassé le délai sur : {' '.join(args)}") from exc


def run_json(args: list[str], timeout: float = 20.0) -> dict[str, Any]:
    proc = _run([*args, "-J"], timeout=timeout)
    if proc.returncode != 0:
        raise MMError(proc.stderr.strip() or f"mmcli a échoué : {' '.join(args)}")
    try:
        return json.loads(proc.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise MMError("Réponse mmcli illisible (JSON invalide).") from exc


def run_text(args: list[str], timeout: float = 20.0) -> str:
    proc = _run(args, timeout=timeout)
    if proc.returncode != 0:
        raise MMError(proc.stderr.strip() or f"mmcli a échoué : {' '.join(args)}")
    return proc.stdout.strip()


def primary_modem_index() -> int:
    """Index du premier modem exposé par ModemManager."""
    data = run_json(["-L"])
    modems = data.get("modem-list") or []
    if not modems:
        raise MMError(
            "Aucun modem détecté par ModemManager. Vérifier le branchement USB, "
            "`lsusb`, et que ModemManager tourne."
        )
    # Chemin de la forme /org/freedesktop/ModemManager1/Modem/<N>
    return int(str(modems[0]).rsplit("/", 1)[-1])


def path_index(path: str) -> str:
    """Extrait l'index/identifiant terminal d'un chemin D-Bus mmcli."""
    return str(path).rsplit("/", 1)[-1]
