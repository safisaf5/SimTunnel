#!/usr/bin/env bash
# À lancer UNE FOIS sur le Pi après le premier démarrage et la première
# connexion SSH. Installe Tailscale, récupère/branche SimTunnel et démarre le
# service. Idempotent.
#
#   bash firstboot-setup.sh [chemin-du-depot-simtunnel]
#
set -euo pipefail

REPO="${1:-$HOME/simtunnel}"

echo "== SimTunnel : configuration initiale du Pi =="

# 1. Paquets de base
if command -v apt >/dev/null; then
  echo "-- paquets (sudo)"
  sudo apt update -y
  sudo apt install -y python3-venv python3-pip modemmanager usbutils git uhubctl || true
fi

# 2. Tailscale
if ! command -v tailscale >/dev/null; then
  echo "-- installation de Tailscale"
  curl -fsSL https://tailscale.com/install.sh | sh
fi
echo "-- connexion Tailscale : lance 'sudo tailscale up' et suis le lien d'auth."

# 3. Dépôt SimTunnel
if [ ! -d "$REPO" ]; then
  echo "SimTunnel introuvable dans $REPO."
  echo "Copie le dossier simtunnel/ ici, ou clone ton dépôt, puis relance."
  exit 1
fi

# 4. UART2 : vérifier la présence du device
if [ ! -e /dev/ttyAMA2 ]; then
  echo "!! /dev/ttyAMA2 absent : ajoute les lignes de sdcard/config.txt.append"
  echo "   à la config de boot et redémarre (voir sdcard/README.md)."
fi

# 5. Installer le control plane
bash "$REPO/deploy/install.sh"

echo
echo "== Fini. Dashboard : http://$(hostname):8080 (via Tailscale, sans jeton) =="
