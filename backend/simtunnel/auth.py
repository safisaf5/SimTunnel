"""Authentification de l'API.

Deux chemins d'accès :

- **Via Tailscale (ou loopback)** : le client est dans un réseau de confiance
  (plage CGNAT 100.64.0.0/10, ULA Tailscale, ou 127.0.0.0/8). Le réseau est déjà
  chiffré et authentifié par Tailscale → **aucun jeton requis**.
- **Hors Tailscale** (LAN, exposition publique, reverse proxy) : le client doit
  présenter ``Authorization: Bearer <token>``.

La confiance se décide sur l'adresse IP source réelle de la connexion. Comme la
plage 100.64.0.0/10 n'est routée que par l'interface ``tailscale0``, un paquet
portant une telle source ne peut pas arriver par un autre chemin.
"""

from __future__ import annotations

import hmac
import ipaddress

from fastapi import HTTPException, Request, status

from .config import settings


def _trusted_networks() -> list[ipaddress._BaseNetwork]:
    nets = []
    for cidr in settings.trusted_cidrs:
        try:
            nets.append(ipaddress.ip_network(cidr, strict=False))
        except ValueError:
            continue
    return nets


_TRUSTED = _trusted_networks()


def client_is_trusted(request: Request) -> bool:
    client = request.client
    if client is None:
        return False
    try:
        ip = ipaddress.ip_address(client.host)
    except ValueError:
        return False
    # IPv4 mappée en IPv6 (::ffff:a.b.c.d) → on ramène à l'IPv4.
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return any(ip in net for net in _TRUSTED)


def _token_ok(authorization: str) -> bool:
    prefix = "Bearer "
    presented = authorization[len(prefix):] if authorization.startswith(prefix) else ""
    return bool(presented) and hmac.compare_digest(presented, settings.token)


def require_auth(request: Request) -> None:
    """Dépendance FastAPI : laisse passer un client Tailscale/loopback, sinon
    exige le jeton Bearer."""
    if client_is_trusted(request):
        return
    if _token_ok(request.headers.get("authorization", "")):
        return
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=(
            "Accès hors réseau de confiance : jeton d'API requis "
            "(Authorization: Bearer …)."
        ),
        headers={"WWW-Authenticate": "Bearer"},
    )
