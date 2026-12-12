# SimTunnel

[![License: PolyForm Noncommercial 1.0.0](https://img.shields.io/badge/License-PolyForm%20Noncommercial%201.0.0-blue.svg)](LICENSE)
[![Python 3.11](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Raspberry Pi 4](https://img.shields.io/badge/Raspberry%20Pi%204-A22846?logo=raspberrypi&logoColor=white)](https://www.raspberrypi.com/)
[![Tailscale](https://img.shields.io/badge/Tailscale-242424?logo=tailscale&logoColor=white)](https://tailscale.com/)
[![Built on MobileAtlas](https://img.shields.io/badge/built%20on-MobileAtlas-1f6feb)](https://github.com/sbaresearch/mobile-atlas)
[![Status: experimental](https://img.shields.io/badge/status-experimental-orange)](#security-and-limitations)

SIM card remoting platform (SIM tunneling) for the Raspberry Pi, built on top of
[MobileAtlas](https://github.com/sbaresearch/mobile-atlas) and extended with:

- an extensible **modem/adapter profile registry** (SIM7600E-H, SIM7600G-H,
  Quectel EG25-G, RM520N-GL, Huawei, Telit, generic SIMCom… plus a
  "generic + clock calibration" profile to add more);
- a **REST API** (FastAPI) to drive the modem, the remote SIMs, the tunnel and
  to read the logs;
- a **web dashboard** to manage everything from the browser, reachable from
  anywhere through Tailscale;
- **SMS, USSD and calls** from the interface (via ModemManager);
- a **SIM provider app with a web interface** to run on the computer where the
  real SIM is plugged in over USB (card detection, one-click sharing);
- a **Wi-Fi fallback**: if the Pi finds no known network, it broadcasts an
  access point with a captive portal to connect it to Wi-Fi;
- an **SD card preparation kit** (SSH, Wi-Fi, UART, first-boot provisioning).

> Status: foundation ready to deploy, **not yet validated on real hardware**.
> The SIM7600G-H SIM clock frequency is unknown and must be measured
> (calibration tool provided). See `docs/ARCHITECTURE.md` and the audit report
> at the root of the parent project.

## Two-plane architecture

```
MAC (SIM provider)                     RASPBERRY PI 4 (probe + platform)
┌────────────────────┐                ┌──────────────────────────────────────┐
│ PC/SC reader       │                │ modem (USB) ── UART + Schottky diode   │
│ + real SIM         │                │                                        │
│ sim-provider/      │◄─ Tailscale ──►│ data plane: SIM tunnel (MobileAtlas)   │
│ (TLS)              │   (encrypted)  │ control plane: backend/ (REST API)     │
└────────────────────┘                │                 frontend/ (dashboard)  │
                                      │ Tailscale ──► browser access anywhere  │
                                      └──────────────────────────────────────┘
```

- **Data plane** (the tunnel itself): handled by MobileAtlas (ISO 7816 T=0 SIM
  emulation on the probe side, PC/SC reader on the provider side). We do not
  rewrite it, we steer it with the right modem profiles — see `probe/`.
- **Control plane** (the new part): `backend/` + `frontend/`. It never touches
  the SIM lines; it reads modem state (ModemManager / read-only AT), lists the
  remote SIMs, starts/stops the tunnel and streams the logs.

## Layout

| Folder | Role |
|---|---|
| `backend/` | FastAPI REST API + modem/SMS/USSD/calls/tunnel control (on the Pi) |
| `frontend/` | Static web dashboard served by the backend |
| `probe/` | Modem profiles + MobileAtlas integration/patches + clock calibration |
| `sim-provider/` | App (web interface + API) to share the real SIM from the Mac |
| `wifi-onboarding/` | Wi-Fi fallback: access point + captive portal |
| `deploy/` | systemd services + install script for the Pi |
| `sdcard/` | Files to drop on the SD card boot partition |
| `docs/` | Architecture and API reference |

## Quick start

1. **SD card**: see [`sdcard/README.md`](sdcard/README.md) (SSH, Wi-Fi, UART,
   provisioning).
2. **On the Pi**: `bash deploy/install.sh` installs the backend and the service.
   Optional: `bash wifi-onboarding/install-wifi-fallback.sh` for the Wi-Fi
   fallback.
3. **On the Mac**: `bash sim-provider/run.sh` opens the provider app at
   `http://127.0.0.1:8765` (plug in the reader + the real SIM).
4. **Pi dashboard**: `http://<pi-tailscale-name>:8080` (no token via Tailscale).
5. **Profile**: in the dashboard → Profiles, pick the modem (SIM7600G-H) and the
   adapter. **Measure the SIM clock** before the first tunnel
   (`probe/calibrate_clock.py`).

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/API.md`](docs/API.md).

## Security and limitations

- No soldering, no modem modification is driven by the platform.
- Default AT commands are **read-only** (allowlist).
- The API requires a token (`Authorization: Bearer …`), generated on first run.
- SIM tunneling remains experimental: only use it with SIMs you are allowed to
  use, and in accordance with your carrier's terms.

## License

SimTunnel is distributed under **[PolyForm Noncommercial 1.0.0](LICENSE)**.

- **Free for noncommercial use**: you may use, modify, improve and share it
  freely as long as it is not for profit.
- **Attribution required**: keep the notice
  `Copyright 2026 Safwan (https://github.com/safisaf5)` in every copy.
- **Commercial use**: any use for profit requires a separate license. Open an
  issue on [github.com/safisaf5](https://github.com/safisaf5) to request one.

> The data plane remains [MobileAtlas](https://github.com/sbaresearch/mobile-atlas)
> (under **GPL-3.0**), run as a separate program and **not redistributed** here.
> If you redistribute MobileAtlas (modified or not), its own GPL-3.0 terms apply
> to that part.
