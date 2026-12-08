# Step-by-step install note

To follow the day you have the Pi + the HAT + the modem on hand. Commands
prefixed `pi$` are typed **on the Raspberry Pi** (over SSH); those prefixed
`mac$` **on the Mac**. Order matters: we run the read-only audit **before** any
SIM wiring.

---

## 0. Hardware to prepare

- Raspberry Pi 4 + SD card (≥ 16 GB).
- Waveshare SIM7600X 4G HAT (B) with SIM7600G-H, connected to the Pi over USB.
- **Official 5.1 V / 3 A power supply** (do not power the Pi+modem from the Mac).
- A USB PC/SC smart-card reader + a real SIM (for later).
- For the SIM wiring (step 9): SIM adapter/extender, a Schottky diode BAT41
  (or 1N4148), 3-4 Dupont wires, and ideally a logic analyzer.

---

## 1. Flash the SD card

With **Raspberry Pi Imager**:

1. OS: **Raspberry Pi OS Lite (64-bit)**.
2. Before writing → **⚙️ Edit settings**:
   - Hostname: `simtunnel`
   - Enable **SSH** (public key preferred)
   - Username + password (write them down)
   - Wi-Fi: SSID + password + country (or plan for Ethernet)
   - Time zone/keyboard
3. Write.

## 2. Enable UART2 (before the first boot)

When the **bootfs** partition reappears, open its `config.txt` and add to the
end (contents of `sdcard/config.txt.append`):

```
enable_uart=1
dtoverlay=uart2
```

This creates `/dev/ttyAMA2` (pins 27/28), used by the tunnel.

## 3. First boot

1. Card in the Pi, **official power supply**, HAT + modem in place.
2. Find the Pi: `mac$ ping simtunnel.local` (or via the router).
3. Connect: `mac$ ssh <username>@simtunnel.local`.

## 4. Copy SimTunnel to the Pi

From the Mac, in the project folder:

```
mac$ scp -r "simtunnel" <username>@simtunnel.local:~/simtunnel
```

(or `git clone` your repo once pushed.)

## 5. Install the platform + Tailscale

```
pi$ bash ~/simtunnel/sdcard/firstboot-setup.sh ~/simtunnel
pi$ sudo tailscale up        # follow the authentication link
```

The script installs the packages, the venv, the `simtunnel-api` service, and
ModemManager. Verify:

```
pi$ systemctl status simtunnel-api        # must be "active (running)"
pi$ ls /dev/ttyAMA2                        # must exist (otherwise revisit step 2)
```

Dashboard: `http://simtunnel:8080` from anywhere via Tailscale (without a
token). Token for access outside Tailscale:

```
pi$ cat ~/.local/share/simtunnel/api.token
```

## 6. (Optional) Wi-Fi fallback

So the Pi broadcasts an access point when it finds no known Wi-Fi:

```
pi$ bash ~/simtunnel/wifi-onboarding/install-wifi-fallback.sh
```

If needed, immediate test: `pi$ sudo systemctl start simtunnel-wifi-fallback`
(cuts the current Wi-Fi; join `SimTunnel-Setup`, then http://10.42.0.1/).

---

## 7. Read-only audit (BEFORE any SIM wiring)

Goal: confirm the modem is seen, answers AT, and registers — with the real SIM
inserted **normally** in the SIM holder (no adapter yet).

```
pi$ lsusb                 # a 1e0e:… device must appear
pi$ mmcli -L              # ModemManager must list a modem
```

In the dashboard → **Modem** tab: manufacturer, model, operator, signal,
registration, ICCID. Then **AT console** tab: `AT`, `AT+CPIN?`, `AT+CSQ`,
`AT+COPS?`, `AT+CEREG?`. Everything must answer `OK` / consistent values.

> If the modem does not appear: check the USB cable (data, not charge only),
> the power supply, and `dmesg | grep -i usb`.

At this stage you can already **send an SMS / USSD / call** from the dashboard
(dedicated tabs), with the real SIM in the holder. This is the right test of the
functions before moving to the tunnel.

---

## 8. On the Mac: SIM provider app

```
mac$ cd "<…>/simtunnel/sim-provider"
mac$ bash run.sh          # opens http://127.0.0.1:8765
```

Plug in the PC/SC reader + the real SIM. In the interface: the reader, the ATR
and the ICCID must show up. (The "Share" button launches the MobileAtlas
provider — see step 10 for MobileAtlas.)

---

## 9. Measure the SIM clock (the point to validate)

The SIM7600G-H has never been characterized by MobileAtlas: its SIM clock is
unknown. To be measured **without connecting anything to the Pi**:

1. Insert the SIM adapter in the holder, real SIM on top.
2. Logic analyzer probe on **CLK (contact C3)** and **GND (C5)**.
3. Power on, trigger an init (`AT+CPIN?`), read the frequency during the ATR.
4. Convert:

```
pi$ python3 ~/simtunnel/probe/calibrate_clock.py --measured <measured_Hz>
```

The script tells which `--modem` profile to use (and, if the deviation exceeds
~4%, that a dedicated clock profile is needed). Without an oscilloscope: start
with the `simcom` profile (3.842 MHz) as a hypothesis, knowing it may not hold.

---

## 10. Install MobileAtlas + configure the tunnel command

```
pi$ git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas
pi$ python3 ~/simtunnel/probe/apply_sim7600_support.py ~/mobile-atlas/mobileatlas/probe
```

Then follow `mobileatlas/setup/` for the probe dependencies (Python 3.11, pySim
fork, etc.). Finally, set the tunnel command in the SimTunnel store:

```
pi$ nano ~/.local/share/simtunnel/store.json
```

Put something like this in `tunnel.command`:

```
python3 -m mobileatlas.probe.probe --modem simcom --modem-adapter usb \
  --sim-provider <mac-tailscale-name>:7000
```

(replace `simcom` with the profile from step 9).

---

## 11. SIM adapter wiring (safety)

Pi **off**. No soldering on the HAT. The adapter brings back:

| SIM contact | To the Pi | Pin | Note |
|---|---|---|---|
| I/O (C7) | UART2 via **Schottky diode** | 27 (TX) / 28 (RX) | anode on the I/O+RX side, cathode on the TX side |
| RST (C2) | GPIO5 (input) | 29 | — |
| GND (C5) | GND | 6 / 9 | common ground |

**Never connect VCC, CLK, VPP to the Pi. Never 5 V on those lines.** Diode
reversed = 3.3 V on the I/O → risk for the modem. Check with a multimeter before
powering back on.

---

## 12. First tunnel

1. Mac: provider app → **Share this SIM** (port 7000).
2. Pi dashboard → **Remote SIMs**: add the Mac (Tailscale host, 7000),
   **Test** button → must be reachable.
3. **Tunnel** tab → pick the SIM → **Start**.
4. Follow the **Logs** tab: waiting for RESET, ATR, (PPS), card init, "established".
5. Check on the modem side: `AT+CPIN?` = READY, `AT+COPS?` = operator of the
   **remote** SIM.

> Tip: on the first attempt, an ATR **without PPS** (slow rate) is more robust;
> enable PPS afterward.

---

## Access and troubleshooting

| Need | Command / location |
|---|---|
| Dashboard | `http://simtunnel:8080` (Tailscale) |
| API token (outside Tailscale) | `cat ~/.local/share/simtunnel/api.token` |
| Service status | `systemctl status simtunnel-api` |
| Service logs | `journalctl -u simtunnel-api -f` |
| Tunnel logs | `~/.local/share/simtunnel/tunnel.log` |
| Modem missing | `lsusb`, `dmesg | grep usb`, `mmcli -L` |
| `/dev/ttyAMA2` missing | revisit `config.txt` (step 2), reboot |

Reference: `docs/ARCHITECTURE.md`, `docs/API.md`, `probe/README.md`, and the
audit report `../RAPPORT_AUDIT_MobileAtlas.md`.
