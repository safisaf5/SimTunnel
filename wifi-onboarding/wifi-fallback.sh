#!/usr/bin/env bash
# Secours Wi-Fi : si aucun réseau connu n'est connecté après le démarrage, le Pi
# émet un point d'accès et lance un portail captif pour saisir un réseau Wi-Fi.
# Nécessite NetworkManager (défaut sur Raspberry Pi OS Bookworm). À lancer root.
set -u

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
IFACE="${WIFI_IFACE:-wlan0}"
AP_SSID="${AP_SSID:-SimTunnel-Setup}"
AP_PASS="${AP_PASS:-simtunnelsetup}"   # >= 8 caractères
GRACE="${GRACE:-45}"                   # délai avant de renoncer aux réseaux connus
HOTSPOT_NAME="Hotspot"

wifi_connected() {
  nmcli -t -f DEVICE,TYPE,STATE device status \
    | awk -F: -v i="$IFACE" '$1==i && $2=="wifi" && $3=="connected"{f=1} END{exit !f}'
}

connected_non_hotspot() {
  nmcli -t -f NAME,TYPE,DEVICE connection show --active \
    | awk -F: -v i="$IFACE" '$2 ~ /wireless/ && $1!="'"$HOTSPOT_NAME"'" && $3==i{f=1} END{exit !f}'
}

echo "[wifi-fallback] attente ${GRACE}s que NetworkManager tente les réseaux connus…"
sleep "$GRACE"

if wifi_connected; then
  echo "[wifi-fallback] Wi-Fi déjà connecté : rien à faire."
  exit 0
fi

echo "[wifi-fallback] aucun réseau connu → point d'accès « $AP_SSID »"
nmcli radio wifi on
if ! nmcli device wifi hotspot ifname "$IFACE" ssid "$AP_SSID" password "$AP_PASS"; then
  echo "[wifi-fallback] échec de création du point d'accès." >&2
  exit 1
fi
echo "[wifi-fallback] rejoins « $AP_SSID » (mot de passe : $AP_PASS) puis ouvre http://10.42.0.1/"

python3 "$HERE/wifi_portal.py" &
PORTAL=$!

cleanup() { kill "$PORTAL" 2>/dev/null; nmcli connection down "$HOTSPOT_NAME" 2>/dev/null; }
trap cleanup EXIT

while true; do
  sleep 8
  if connected_non_hotspot; then
    echo "[wifi-fallback] connecté à un réseau → arrêt du portail et du point d'accès."
    exit 0
  fi
done
