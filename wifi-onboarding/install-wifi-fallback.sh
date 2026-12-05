#!/usr/bin/env bash
# Installe le service de secours Wi-Fi (point d'accès + portail). À lancer sur le
# Pi, nécessite sudo. Idempotent.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/simtunnel-wifi-fallback.service"
DST="/etc/systemd/system/simtunnel-wifi-fallback.service"

command -v nmcli >/dev/null || { echo "NetworkManager (nmcli) requis."; exit 1; }
chmod +x "$HERE/wifi-fallback.sh" "$HERE/wifi_portal.py"

tmp="$(mktemp)"
sed "s#__HERE__#$HERE#g" "$SRC" > "$tmp"
sudo cp "$tmp" "$DST"
rm -f "$tmp"
sudo systemctl daemon-reload
sudo systemctl enable simtunnel-wifi-fallback.service
echo "Service installé et activé. Il se déclenchera au prochain démarrage si"
echo "aucun réseau Wi-Fi connu n'est trouvé."
echo "Test immédiat : sudo systemctl start simtunnel-wifi-fallback.service"
