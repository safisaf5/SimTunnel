#!/usr/bin/env python3
"""Portail captif minimal pour connecter le Pi à un Wi-Fi (via NetworkManager).

Lancé par wifi-fallback.sh lorsque le Pi n'a trouvé aucun réseau connu et a
basculé en point d'accès. L'utilisateur rejoint le point d'accès puis ouvre
http://10.42.0.1/ , choisit son réseau et saisit le mot de passe. Le Pi se
connecte alors et coupe le point d'accès.

Stdlib uniquement (doit tourner tôt au boot, sans venv). À exécuter en root.
"""

from __future__ import annotations

import html
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs

IFACE = "wlan0"
HOTSPOT_NAME = "Hotspot"
STATUS = {"state": "idle", "msg": ""}


def scan_ssids() -> list[str]:
    try:
        out = subprocess.run(
            ["nmcli", "-t", "-f", "SSID,SIGNAL", "device", "wifi", "list", "--rescan", "no"],
            capture_output=True, text=True, timeout=15,
        ).stdout
    except Exception:
        return []
    seen, result = set(), []
    for line in out.splitlines():
        ssid = line.rsplit(":", 1)[0].strip()
        if ssid and ssid != HOTSPOT_NAME and ssid not in seen:
            seen.add(ssid)
            result.append(ssid)
    return result


def connect(ssid: str, password: str) -> None:
    STATUS.update(state="connecting", msg=f"Connexion à {ssid}…")
    time.sleep(1.5)  # laisse la réponse HTTP partir avant de couper l'AP
    subprocess.run(["nmcli", "connection", "down", HOTSPOT_NAME],
                   capture_output=True, text=True)
    args = ["nmcli", "device", "wifi", "connect", ssid, "ifname", IFACE]
    if password:
        args += ["password", password]
    res = subprocess.run(args, capture_output=True, text=True, timeout=60)
    if res.returncode == 0:
        STATUS.update(state="connected", msg=f"Connecté à {ssid}.")
    else:
        STATUS.update(state="error", msg=res.stderr.strip() or "Échec de connexion.")
        # Relance le point d'accès pour réessayer.
        subprocess.run(["nmcli", "connection", "up", HOTSPOT_NAME], capture_output=True, text=True)


PAGE = """<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>SimTunnel · Wi-Fi</title>
<style>body{{font-family:system-ui,sans-serif;background:#0e1116;color:#e6edf3;margin:0;padding:24px}}
.c{{max-width:420px;margin:0 auto}}h1{{font-size:20px}}span{{color:#4f9cf9}}
label{{display:block;margin:14px 0 4px;color:#9aa7b4;font-size:14px}}
input,select{{width:100%;padding:11px;border-radius:8px;border:1px solid #2a323d;background:#1f2630;color:#e6edf3;font-size:15px;box-sizing:border-box}}
button{{width:100%;margin-top:18px;padding:12px;border:none;border-radius:8px;background:#2d7dd2;color:#fff;font-size:16px}}
.msg{{margin-top:14px;padding:10px;border-radius:8px;background:#1f2630;border:1px solid #2a323d;font-size:14px}}</style>
</head><body><div class="c">
<h1>Sim<span>Tunnel</span> — connexion Wi-Fi</h1>
<p style="color:#9aa7b4">Choisis le réseau Wi-Fi auquel connecter le Raspberry Pi.</p>
<form method="POST" action="/connect">
<label>Réseau</label>
<input list="nets" name="ssid" placeholder="Nom du réseau (SSID)" required>
<datalist id="nets">{options}</datalist>
<label>Mot de passe</label>
<input type="password" name="password" placeholder="Mot de passe Wi-Fi">
<button type="submit">Connecter</button>
</form>
{status}
</div></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def _send(self, body: str, code: int = 200):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _render(self) -> str:
        opts = "".join(f"<option value='{html.escape(s)}'>" for s in scan_ssids())
        status = ""
        if STATUS["state"] != "idle":
            status = f"<div class='msg'>{html.escape(STATUS['msg'])}</div>"
        return PAGE.format(options=opts, status=status)

    def do_GET(self):  # noqa: N802
        # Réponses de détection de portail captif → on sert la page.
        self._send(self._render())

    def do_POST(self):  # noqa: N802
        length = int(self.headers.get("Content-Length", 0))
        form = parse_qs(self.rfile.read(length).decode())
        ssid = (form.get("ssid", [""])[0]).strip()
        password = form.get("password", [""])[0]
        if ssid:
            threading.Thread(target=connect, args=(ssid, password), daemon=True).start()
        STATUS.update(state="connecting", msg=f"Connexion à {ssid}… Le point d'accès va "
                      "se couper. Reconnecte-toi au Wi-Fi habituel ; le Pi sera joignable "
                      "via son réseau / Tailscale dans ~30 s.")
        self._send(self._render())

    def log_message(self, *args):  # silence
        pass


def main() -> None:
    srv = ThreadingHTTPServer(("0.0.0.0", 80), Handler)
    srv.serve_forever()


if __name__ == "__main__":
    main()
