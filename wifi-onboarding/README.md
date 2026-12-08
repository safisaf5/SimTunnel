# Wi-Fi fallback (headless onboarding)

If the Pi boots and finds **no known Wi-Fi network**, it broadcasts its own
access point and opens a **captive portal** to enter the network to connect to.
Ideal when moving the Pi (new location, new Wi-Fi) without keyboard or screen.

## How it works

1. On boot, the service waits ~45 s for NetworkManager to try the known
   networks.
2. If none connects, it launches an access point **`SimTunnel-Setup`**
   (default password `simtunnelsetup`).
3. You join this network from your phone/computer and open
   **http://10.42.0.1/**.
4. You pick your Wi-Fi network and enter the password.
5. The Pi connects to it, remembers the network and shuts down the access point.
   It is then reachable normally (and via Tailscale).

## Requirements

- Raspberry Pi OS **Bookworm** (NetworkManager by default). On an older version,
  enable NetworkManager (`raspi-config` → Advanced → Network config).

## Installation

```bash
bash ~/simtunnel/wifi-onboarding/install-wifi-fallback.sh
```

The service enables itself at boot. Immediate test (cuts the current Wi-Fi):

```bash
sudo systemctl start simtunnel-wifi-fallback.service
```

## Settings

In the service (`/etc/systemd/system/simtunnel-wifi-fallback.service`), via
`Environment=` lines:

| Variable | Default | Role |
|---|---|---|
| `AP_SSID` | `SimTunnel-Setup` | access point name |
| `AP_PASS` | `simtunnelsetup` | password (≥ 8 characters) |
| `GRACE` | `45` | delay before switching to access point (s) |
| `WIFI_IFACE` | `wlan0` | Wi-Fi interface |

> Change `AP_PASS` to something of your own.

## What about Bluetooth?

The Wi-Fi access point + portal is the most reliable and most universal method
(every phone knows how to connect to it). **Bluetooth** provisioning (BlueZ,
serial profile, or BLE GATT) is possible but noticeably more fragile across
phones and requires a dedicated client app. It is therefore not implemented
here; the access point covers the same need without an app. If you really want
it, the lead would be a BlueZ service exposing an "SSID+password" GATT
characteristic that calls the same `nmcli` commands as the portal.
