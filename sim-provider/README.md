# SIM provider (Mac)

Shares a **real SIM card** inserted in a PC/SC reader on the Mac, so that the
remote modem (on the Pi) can use it through the tunnel.

```
[ real SIM ] → [ USB PC/SC reader ] → [ Mac: sim provider ] → Tailscale → [ Pi: tunnel → modem ]
```

## Hardware

- A USB **PC/SC (CCID)** smart-card reader. For a standard SIM, a SIM/smartcard
  reader in the right form factor (or a SIM→ID-1 adapter).

## Installation

```bash
python3 -m venv ~/simprovider-venv
source ~/simprovider-venv/bin/activate
pip install pyscard
```

On macOS, the PC/SC daemon (`pcscd`) is built in: no service to install.

## Check the reader and the SIM

```bash
python3 list_readers.py
```

You should see your reader and the card's **ATR**. No ATR = card not seated
properly or incompatible reader.

## Start sharing

Sharing itself is handled by the **MobileAtlas SIM provider**
(`mobileatlas/simprovider`). Get MobileAtlas and launch the provider:

```bash
git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas
cd ~/mobile-atlas
# follow mobileatlas/simprovider/README.md for the exact command;
# the provider listens on a TCP port (7000 by default in SimTunnel).
```

## Expose via Tailscale (recommended)

1. Tailscale installed and connected on the Mac **and** the Pi (same tailnet).
2. Note the Mac's Tailscale name (`tailscale status`), e.g. `macbook.tailxxxx.ts.net`.
3. In the SimTunnel dashboard → **Remote SIMs**, add:
   - Host: the Mac's Tailscale name
   - Port: the provider's (7000 by default)
4. **Test** button: verifies the Pi reaches the provider.

Since the traffic goes through Tailscale, it is encrypted end to end; no need to
open a port on the Internet.

## Security

- Expose the provider **only** on the Tailscale interface, never in cleartext on
  the Internet. A shared SIM = access to your line and your number.
- Only use SIMs you are allowed to use.
