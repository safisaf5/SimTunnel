# Probe — data plane (SIM tunnel)

The SIM tunnel itself (ISO 7816 T=0 emulation on the Pi side, PC/SC reader on the
Mac side) is handled by **MobileAtlas**. SimTunnel does not rewrite it: it
installs it, steers it with the right modem profile, and drives it through the
API/dashboard.

## What SimTunnel adds to MobileAtlas

| Need | SimTunnel contribution |
|---|---|
| Recognize the SIM7600 (SIMCom) | `apply_sim7600_support.py` adds the SIMCom VID:PIDs |
| Pick the right modem's clock | profile registry (`backend/simtunnel/profiles.py`) |
| Unknown clock (SIM7600G-H) | `calibrate_clock.py` converts a measurement into a profile |
| Drive it without the command line | REST API + dashboard |
| SMS / USSD / calls | control plane module (ModemManager) |

## Wiring (reminder, see the audit report)

No soldering on the HAT. An adapter takes the SIM's place and brings back:

| SIM contact | To the Pi | Physical pin | Note |
|---|---|---|---|
| I/O (C7) | UART2 via Schottky diode | 27 (TX) / 28 (RX) | diode anode on the I/O+RX side, cathode on the TX side |
| RST (C2) | GPIO5 (input) | 29 | pull-down, the code expects 2 rising edges |
| GND (C5) | GND | 6 / 9 / … | common ground recommended |

**Never connect VCC, CLK or VPP to the Pi.** Diode reversed = 3.3 V on the I/O.

## Installation on the Pi

```bash
# 1. Get MobileAtlas
git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas

# 2. Add SIM7600 support (idempotent)
python3 ~/simtunnel/probe/apply_sim7600_support.py ~/mobile-atlas/mobileatlas/probe

# 3. UART2: see sdcard/ (dtoverlay=uart2 -> /dev/ttyAMA2)

# 4. Probe dependencies: follow mobileatlas/setup/ (Python 3.11, pySim fork, etc.)
```

## Launching the tunnel

SimTunnel runs the command defined in `store['tunnel']['command']`
(filled in by `deploy/install.sh`). Example underlying command:

```bash
python3 -m mobileatlas.probe.probe \
    --modem simcom --modem-adapter usb \
    --sim-provider <mac-tailscale-host>:7000
```

- `--modem simcom`: 3.842 MHz clock. **For the SIM7600G-H, measure it first**
  (`calibrate_clock.py`). If the measurement deviates by >4%, create a dedicated
  profile.
- `--modem-adapter usb`: power cut via `uhubctl` (no power GPIO on the Waveshare
  HAT, see the audit).

## Recommended validation steps

1. `AT+CPIN?` and `AT+COPS?` without the tunnel (modem + real local SIM) → the modem works.
2. Measure the SIM clock → lock in the profile.
3. First tunnel with an ATR **without PPS** (slow rate, more robust).
4. Enable PPS once the ATR is stable.
