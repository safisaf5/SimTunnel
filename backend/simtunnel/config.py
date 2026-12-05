"""Configuration et stockage d'état de SimTunnel.

- Les réglages statiques viennent des variables d'environnement (préfixe
  ``SIMTUNNEL_``) avec des valeurs par défaut raisonnables.
- Le jeton d'API est généré au premier lancement et persisté dans le dossier de
  données, avec des droits restreints.
- L'état mutable (profil de modem choisi, SIM distantes, réglages du tunnel) est
  persisté en JSON dans ``<data_dir>/store.json``.
"""

from __future__ import annotations

import json
import os
import secrets
import threading
from pathlib import Path
from typing import Any


def _env(name: str, default: str) -> str:
    return os.environ.get(f"SIMTUNNEL_{name}", default)


class Settings:
    def __init__(self) -> None:
        self.host: str = _env("HOST", "0.0.0.0")
        self.port: int = int(_env("PORT", "8080"))
        self.data_dir: Path = Path(_env("DATA_DIR", str(Path.home() / ".local/share/simtunnel")))
        self.mmcli: str = _env("MMCLI", "mmcli")
        # Réseaux de confiance : accès SANS jeton. Par défaut loopback + plage
        # Tailscale (CGNAT 100.64.0.0/10). Un client dans l'un de ces réseaux
        # n'a pas besoin de clé d'API ; tout autre client (LAN, exposition
        # publique) doit présenter le jeton Bearer.
        self.trusted_cidrs: list[str] = [
            c.strip()
            for c in _env(
                "TRUSTED_CIDRS", "127.0.0.0/8,::1/128,100.64.0.0/10,fd7a:115c:a1e0::/48"
            ).split(",")
            if c.strip()
        ]
        # Par défaut, la console AT n'autorise QUE les commandes en lecture.
        self.at_allow_write: bool = _env("AT_ALLOW_WRITE", "0") == "1"
        # Port série AT de repli (si ModemManager est absent). Souvent ttyUSB2.
        self.at_port: str = _env("AT_PORT", "")
        self.frontend_dir: Path = Path(
            _env("FRONTEND_DIR", str(Path(__file__).resolve().parents[2] / "frontend"))
        )
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._token_file = self.data_dir / "api.token"
        self.token: str = self._load_or_create_token()

    def _load_or_create_token(self) -> str:
        override = os.environ.get("SIMTUNNEL_TOKEN")
        if override:
            return override
        if self._token_file.exists():
            return self._token_file.read_text().strip()
        token = secrets.token_urlsafe(32)
        self._token_file.write_text(token)
        try:
            os.chmod(self._token_file, 0o600)
        except OSError:
            pass
        return token


settings = Settings()


# --------------------------------------------------------------------------- #
# Magasin d'état mutable
# --------------------------------------------------------------------------- #

_STORE_LOCK = threading.Lock()
_STORE_PATH = settings.data_dir / "store.json"

_DEFAULT_STORE: dict[str, Any] = {
    "profile": "simcom-sim7600g",
    "adapter": "standard-flex",
    "sims": [],  # SIM distantes : {id, name, host, port, iccid, note}
    "tunnel": {
        # Commande lançant le data plane (probe MobileAtlas). Adaptée par
        # deploy/install.sh selon l'emplacement réel de l'installation.
        "command": "",
        "cwd": "",
        "env": {},
    },
}


def load_store() -> dict[str, Any]:
    with _STORE_LOCK:
        if _STORE_PATH.exists():
            try:
                data = json.loads(_STORE_PATH.read_text())
            except (json.JSONDecodeError, OSError):
                data = {}
        else:
            data = {}
        merged = {**_DEFAULT_STORE, **data}
        return merged


def save_store(data: dict[str, Any]) -> None:
    with _STORE_LOCK:
        tmp = _STORE_PATH.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False))
        tmp.replace(_STORE_PATH)


def update_store(**changes: Any) -> dict[str, Any]:
    data = load_store()
    data.update(changes)
    save_store(data)
    return data
