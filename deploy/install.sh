#!/usr/bin/env bash
# Installe SimTunnel (control plane) sur le Raspberry Pi : venv, dépendances,
# service systemd. Idempotent. À lancer SUR LE PI.
#
#   bash deploy/install.sh
#
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKEND_DIR="$REPO_DIR/backend"
VENV="$REPO_DIR/.venv"
CONFIG_ENV="$REPO_DIR/deploy/config.env"
SERVICE_SRC="$REPO_DIR/deploy/simtunnel-api.service"
SERVICE_DST="/etc/systemd/system/simtunnel-api.service"
RUN_USER="${SUDO_USER:-$USER}"

echo "== SimTunnel : installation =="
echo "Dépôt     : $REPO_DIR"
echo "Utilisateur: $RUN_USER"

command -v python3 >/dev/null || { echo "python3 requis"; exit 1; }

# 1. venv + dépendances
if [ ! -d "$VENV" ]; then
  echo "-- création du venv"
  python3 -m venv "$VENV"
fi
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q -r "$BACKEND_DIR/requirements.txt"

# 2. fichier de config
if [ ! -f "$CONFIG_ENV" ]; then
  cp "$REPO_DIR/deploy/config.example.env" "$CONFIG_ENV"
  echo "-- config créée : $CONFIG_ENV"
fi

# 3. ModemManager (nécessaire au statut, SMS, USSD, appels)
if command -v systemctl >/dev/null; then
  if ! systemctl is-enabled ModemManager >/dev/null 2>&1; then
    echo "-- activation de ModemManager (sudo requis)"
    sudo systemctl enable --now ModemManager || echo "   (à activer manuellement : sudo apt install modemmanager)"
  fi
fi

# 4. service systemd
echo "-- installation du service systemd (sudo requis)"
tmp="$(mktemp)"
sed -e "s#__BACKEND_DIR__#$BACKEND_DIR#g" \
    -e "s#__VENV__#$VENV#g" \
    -e "s#__CONFIG_ENV__#$CONFIG_ENV#g" \
    -e "s#__USER__#$RUN_USER#g" \
    "$SERVICE_SRC" > "$tmp"
# host/port par défaut si non définis dans l'env
grep -q SIMTUNNEL_HOST "$CONFIG_ENV" || echo "SIMTUNNEL_HOST=0.0.0.0" >> "$CONFIG_ENV"
grep -q SIMTUNNEL_PORT "$CONFIG_ENV" || echo "SIMTUNNEL_PORT=8080" >> "$CONFIG_ENV"
sudo cp "$tmp" "$SERVICE_DST"
rm -f "$tmp"
sudo systemctl daemon-reload
sudo systemctl enable --now simtunnel-api.service

echo
echo "== Terminé =="
IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
echo "Dashboard : http://$(hostname):8080  (ou http://$IP:8080)"
echo "Via Tailscale : http://$(hostname):8080 depuis n'importe où (aucun jeton requis)."
echo
echo "Jeton d'API (pour accès HORS Tailscale), à récupérer sur le Pi :"
echo "   cat \"\${SIMTUNNEL_DATA_DIR:-\$HOME/.local/share/simtunnel}/api.token\""
echo "ou dans le dashboard via Tailscale : GET /api/token"
echo
echo "Pour configurer la commande du tunnel (data plane), éditer le store :"
echo "   \"\${SIMTUNNEL_DATA_DIR:-\$HOME/.local/share/simtunnel}/store.json\"  -> tunnel.command"
echo "Voir probe/README.md pour la commande MobileAtlas."
