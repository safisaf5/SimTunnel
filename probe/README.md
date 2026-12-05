# Probe — data plane (tunnel SIM)

Le tunnel SIM lui-même (émulation ISO 7816 T=0 côté Pi, lecteur PC/SC côté Mac)
est assuré par **MobileAtlas**. SimTunnel ne le réécrit pas : il l'installe,
l'oriente avec le bon profil de modem, et le pilote via l'API/dashboard.

## Ce que SimTunnel ajoute à MobileAtlas

| Besoin | Apport SimTunnel |
|---|---|
| Reconnaître le SIM7600 (SIMCom) | `apply_sim7600_support.py` ajoute les VID:PID SIMCom |
| Choisir l'horloge du bon modem | registre de profils (`backend/simtunnel/profiles.py`) |
| Horloge inconnue (SIM7600G-H) | `calibrate_clock.py` convertit une mesure en profil |
| Piloter sans ligne de commande | API REST + dashboard |
| SMS / USSD / appels | module control plane (ModemManager) |

## Câblage (rappel, voir le rapport d'audit)

Aucune soudure sur le HAT. Un adaptateur prend la place de la SIM et ramène :

| Contact SIM | Vers le Pi | Broche physique | Note |
|---|---|---|---|
| I/O (C7) | UART2 via diode Schottky | 27 (TX) / 28 (RX) | anode diode côté I/O+RX, cathode côté TX |
| RST (C2) | GPIO5 (entrée) | 29 | pull-down, le code attend 2 fronts montants |
| GND (C5) | GND | 6 / 9 / … | masse commune conseillée |

**Ne jamais relier VCC, CLK ni VPP au Pi.** Diode à l'envers = 3,3 V sur l'I/O.

## Installation sur le Pi

```bash
# 1. Récupérer MobileAtlas
git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas

# 2. Ajouter le support SIM7600 (idempotent)
python3 ~/simtunnel/probe/apply_sim7600_support.py ~/mobile-atlas/mobileatlas/probe

# 3. UART2 : voir sdcard/ (dtoverlay=uart2 -> /dev/ttyAMA2)

# 4. Dépendances probe : suivre mobileatlas/setup/ (Python 3.11, fork pySim, etc.)
```

## Lancement du tunnel

SimTunnel lance la commande définie dans `store['tunnel']['command']`
(renseignée par `deploy/install.sh`). Exemple de commande sous-jacente :

```bash
python3 -m mobileatlas.probe.probe \
    --modem simcom --modem-adapter usb \
    --sim-provider <hôte-mac-tailscale>:7000
```

- `--modem simcom` : horloge 3,842 MHz. **Pour le SIM7600G-H, mesurer d'abord**
  (`calibrate_clock.py`). Si la mesure s'écarte de >4 %, créer un profil dédié.
- `--modem-adapter usb` : coupure d'alimentation par `uhubctl` (pas de GPIO
  d'alim sur le HAT Waveshare, voir l'audit).

## Étapes de validation recommandées

1. `AT+CPIN?` et `AT+COPS?` sans tunnel (modem + vraie SIM locale) → le modem marche.
2. Mesurer l'horloge SIM → figer le profil.
3. Premier tunnel en ATR **sans PPS** (débit lent, plus robuste).
4. Activer le PPS une fois l'ATR stable.
