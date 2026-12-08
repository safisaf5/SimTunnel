# SD card preparation

Goal: an SD card that boots a Pi 4 ready for SimTunnel — SSH enabled, Wi-Fi
configured, UART2 enabled, reachable via Tailscale.

## 1. Flash the OS

1. Install **Raspberry Pi Imager**.
2. OS: **Raspberry Pi OS Lite (64-bit)** (no desktop, enough).
3. Before writing, click **⚙️ / Edit settings** (OS customisation):
   - **Hostname**: e.g. `simtunnel`.
   - **Enable SSH** → *password authentication* or *public key*
     (key recommended).
   - **Username / password**: write them down.
   - **Wi-Fi**: SSID, password, country (or plan for Ethernet).
   - **Localisation**: time zone, keyboard.
4. Write the card.

> The Imager handles SSH + Wi-Fi + user reliably (it writes its own
> `firstrun.sh`). Leave that alone to avoid conflicts.

## 2. Add UART2 (before the first boot)

The flashed card reappears with a **bootfs** partition. Open `config.txt` on it
and **append** the contents of [`config.txt.append`](config.txt.append) at the end:

```
enable_uart=1
dtoverlay=uart2
```

This creates `/dev/ttyAMA2` (pins 27/28), used by the SIM tunnel.

## 3. First boot

1. Insert the card, power the Pi with its **official 5.1 V / 3 A power supply**
   (not from the Mac: the modem draws too much current).
2. Find the Pi: `ping simtunnel.local`, or via the router, or Tailscale.
3. SSH: `ssh <username>@simtunnel.local`.

## 4. Install SimTunnel

Copy the `simtunnel/` folder onto the Pi (scp, USB stick, or `git clone` of your
repo), then:

```bash
bash ~/simtunnel/sdcard/firstboot-setup.sh ~/simtunnel
sudo tailscale up        # follow the authentication link
```

Check `/dev/ttyAMA2`; if missing, re-check step 2 and reboot.

## 5. Access

- **Via Tailscale** (recommended): `http://simtunnel:8080` from anywhere,
  without a token.
- **Outside Tailscale**: same URL on the LAN, with the API token
  (`cat ~/.local/share/simtunnel/api.token`).

## Audit checklist (read-only) before the tunnel

```bash
bash ~/simtunnel/../audit_pi_lecture_seule.sh > audit.txt 2>&1   # if present
lsusb          # the SIM7600 must appear (1e0e:…)
mmcli -L       # ModemManager must see a modem
ls /dev/ttyAMA2
```
