# Architecture SimTunnel

## Vue d'ensemble

```
   ORDINATEUR AVEC LA SIM (Mac)                RASPBERRY PI 4 (probe)
 ┌──────────────────────────────┐          ┌────────────────────────────────┐
 │ lecteur PC/SC + vraie SIM     │          │ modem (SIM7600…) en USB         │
 │                               │          │   │                            │
 │ APP PROVIDER (sim-provider/)  │          │   └─ UART2 + diode ← adaptateur │
 │  • interface web locale       │          │        SIM (I/O, RST, GND)     │
 │  • détecte carte (ATR, ICCID) │   data   │                                │
 │  • lance le provider          │◄─plane──►│ DATA PLANE : tunnel MobileAtlas │
 │    MobileAtlas (port 7000)    │ Tailscale│   (émulation SIM ISO 7816 T=0)  │
 └──────────────────────────────┘   (TLS)  │                                │
                                            │ CONTROL PLANE : backend/ (API)  │
   NAVIGATEUR / API ────────Tailscale──────►│   + frontend/ (dashboard)       │
                                            │   modem, SMS, USSD, appels      │
                                            │                                 │
                                            │ Onboarding : secours Wi-Fi (AP) │
                                            └────────────────────────────────┘
```

## Deux plans, partout

Chaque côté sépare le **data plane** (le transport SIM, assuré par MobileAtlas,
non réécrit) et le **control plane** (nos interfaces web + API qui pilotent).

- **Pi** : `backend/` (FastAPI) pilote le modem via ModemManager et lance le
  probe MobileAtlas (`tunnel.py`). Le dashboard `frontend/` consomme l'API.
- **Mac** : `sim-provider/` (FastAPI) détecte la carte via PC/SC et lance le
  provider MobileAtlas (`sharing.py`). L'interface `web/` consomme son API.

Avantage : si le transport MobileAtlas évolue, l'interface ne bouge pas ; et nos
ajouts (SMS/USSD/appels, profils, onboarding) sont indépendants du tunnel.

## Composants

| Composant | Hôte | Rôle | Techno |
|---|---|---|---|
| backend | Pi | API REST + contrôle modem/tunnel | FastAPI, mmcli, pyserial |
| frontend | Pi | dashboard | HTML/CSS/JS statique |
| probe | Pi | profils + calibration + patch MobileAtlas | Python |
| sim-provider | Mac | interface + partage SIM | FastAPI, pyscard |
| wifi-onboarding | Pi | secours Wi-Fi (AP + portail) | stdlib, nmcli |
| deploy / sdcard | Pi | installation, provisioning | bash, systemd |

## Sécurité

| Surface | Protection |
|---|---|
| API du Pi via Tailscale | réseau chiffré/authentifié → sans jeton |
| API du Pi hors Tailscale | jeton Bearer obligatoire (liste de CIDR de confiance) |
| Console AT | lecture seule par défaut (liste blanche), écriture opt-in |
| App provider | écoute 127.0.0.1 par défaut (local) |
| Partage SIM | sur l'interface Tailscale uniquement, jamais en clair |
| Portail Wi-Fi | actif seulement en mode point d'accès d'onboarding |

## Registre de profils

`backend/simtunnel/profiles.py` est la source de vérité des modems (horloge SIM,
VID:PID, alimentation, capacités SMS/USSD/voix) et des adaptateurs physiques.
Ajouter un modem = ajouter un `ModemProfile`. Horloge inconnue → `None` puis
`probe/calibrate_clock.py`. Les valeurs d'horloge connues restent alignées avec
`get_modem_clk()` de MobileAtlas.

## Limites connues

- Tunnel non validé sur matériel réel ; horloge SIM du SIM7600G-H à mesurer.
- Le flux de logs SSE n'envoie pas d'en-tête → pratique via Tailscale ; hors
  Tailscale, préférer le polling de `/api/tunnel` ou le fichier de log.
- Audio des appels non routé par ModemManager (contrôle d'appel seul).
