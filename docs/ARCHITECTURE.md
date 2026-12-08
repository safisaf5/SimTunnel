# SimTunnel architecture

## Overview

```
   COMPUTER WITH THE SIM (Mac)                  RASPBERRY PI 4 (probe)
 ┌──────────────────────────────┐          ┌────────────────────────────────┐
 │ PC/SC reader + real SIM       │          │ modem (SIM7600…) over USB       │
 │                               │          │   │                            │
 │ PROVIDER APP (sim-provider/)  │          │   └─ UART2 + diode ← SIM        │
 │  • local web interface        │          │        adapter (I/O, RST, GND) │
 │  • detects card (ATR, ICCID)  │   data   │                                │
 │  • launches the MobileAtlas   │◄─plane──►│ DATA PLANE: MobileAtlas tunnel  │
 │    provider (port 7000)       │ Tailscale│   (ISO 7816 T=0 SIM emulation)  │
 └──────────────────────────────┘   (TLS)  │                                │
                                            │ CONTROL PLANE: backend/ (API)   │
   BROWSER / API ──────────Tailscale──────►│   + frontend/ (dashboard)       │
                                            │   modem, SMS, USSD, calls       │
                                            │                                 │
                                            │ Onboarding: Wi-Fi fallback (AP) │
                                            └────────────────────────────────┘
```

## Two planes, everywhere

Each side separates the **data plane** (the SIM transport, handled by
MobileAtlas, not rewritten) and the **control plane** (our web interfaces + API
that drive it).

- **Pi**: `backend/` (FastAPI) drives the modem via ModemManager and launches
  the MobileAtlas probe (`tunnel.py`). The `frontend/` dashboard consumes the
  API.
- **Mac**: `sim-provider/` (FastAPI) detects the card via PC/SC and launches the
  MobileAtlas provider (`sharing.py`). The `web/` interface consumes its API.

Benefit: if the MobileAtlas transport evolves, the interface stays put; and our
additions (SMS/USSD/calls, profiles, onboarding) are independent of the tunnel.

## Components

| Component | Host | Role | Tech |
|---|---|---|---|
| backend | Pi | REST API + modem/tunnel control | FastAPI, mmcli, pyserial |
| frontend | Pi | dashboard | static HTML/CSS/JS |
| probe | Pi | profiles + calibration + MobileAtlas patch | Python |
| sim-provider | Mac | interface + SIM sharing | FastAPI, pyscard |
| wifi-onboarding | Pi | Wi-Fi fallback (AP + portal) | stdlib, nmcli |
| deploy / sdcard | Pi | installation, provisioning | bash, systemd |

## Security

| Surface | Protection |
|---|---|
| Pi API via Tailscale | encrypted/authenticated network → no token |
| Pi API outside Tailscale | mandatory Bearer token (trusted CIDR list) |
| AT console | read-only by default (allowlist), opt-in write |
| Provider app | listens on 127.0.0.1 by default (local) |
| SIM sharing | on the Tailscale interface only, never in cleartext |
| Wi-Fi portal | active only in onboarding access-point mode |

## Profile registry

`backend/simtunnel/profiles.py` is the source of truth for modems (SIM clock,
VID:PID, power, SMS/USSD/voice capabilities) and physical adapters. Adding a
modem = adding a `ModemProfile`. Unknown clock → `None` then
`probe/calibrate_clock.py`. Known clock values stay aligned with MobileAtlas's
`get_modem_clk()`.

## Known limitations

- Tunnel not validated on real hardware; SIM7600G-H SIM clock to be measured.
- The SSE log stream sends no header → handy via Tailscale; outside Tailscale,
  prefer polling `/api/tunnel` or the log file.
- Call audio is not routed by ModemManager (call control only).
