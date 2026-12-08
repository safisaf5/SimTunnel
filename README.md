# SimTunnel

Plateforme de déport de carte SIM (SIM tunneling) pour Raspberry Pi, construite
au-dessus de [MobileAtlas](https://github.com/sbaresearch/mobile-atlas) et
étendue avec :

- un **registre de profils de modems/adaptateurs** extensible (SIM7600E-H,
  SIM7600G-H, Quectel EG25-G, RM520N-GL, Huawei, Telit, SIMCom générique… et un
  profil « générique + calibration d'horloge » pour en ajouter d'autres) ;
- une **API REST** (FastAPI) pour piloter le modem, les SIM distantes, le tunnel
  et lire les logs ;
- un **dashboard web** pour tout gérer depuis le navigateur, accessible de
  partout via Tailscale ;
- **SMS, USSD et appels** depuis l'interface (via ModemManager) ;
- une **app SIM provider avec interface web** à lancer sur l'ordinateur où la
  vraie SIM est branchée en USB (détection de la carte, partage en un clic) ;
- un **secours Wi-Fi** : si le Pi ne trouve aucun réseau connu, il émet un point
  d'accès avec portail captif pour le connecter à un Wi-Fi ;
- un **kit de préparation de carte SD** (SSH, Wi-Fi, UART, provisioning au
  premier démarrage).

> État : socle prêt à déployer, **non encore validé sur le matériel réel**. La
> fréquence d'horloge SIM du SIM7600G-H est inconnue et doit être mesurée
> (outil de calibration fourni). Voir `docs/ARCHITECTURE.md` et le rapport
> d'audit à la racine du projet parent.

## Architecture en deux plans

```
MAC (SIM provider)                     RASPBERRY PI 4 (probe + plateforme)
┌────────────────────┐                ┌──────────────────────────────────────┐
│ lecteur PC/SC      │                │ modem (USB) ── UART + diode Schottky   │
│ + vraie SIM        │                │                                        │
│ sim-provider/      │◄─ Tailscale ──►│ data plane : tunnel SIM (MobileAtlas)  │
│ (TLS)              │   (chiffré)    │ control plane : backend/ (API REST)    │
└────────────────────┘                │                 frontend/ (dashboard)  │
                                      │ Tailscale ──► accès navigateur partout │
                                      └──────────────────────────────────────┘
```

- **Data plane** (le tunnel lui-même) : assuré par MobileAtlas (émulation SIM
  ISO 7816 T=0 côté probe, lecteur PC/SC côté provider). On ne le réécrit pas,
  on l'oriente avec les bons profils de modem — voir `probe/`.
- **Control plane** (la nouveauté) : `backend/` + `frontend/`. Ne touche jamais
  aux lignes SIM ; il lit l'état du modem (ModemManager / AT en lecture seule),
  liste les SIM distantes, démarre/arrête le tunnel et diffuse les logs.

## Arborescence

| Dossier | Rôle |
|---|---|
| `backend/` | API REST FastAPI + contrôle modem/SMS/USSD/appels/tunnel (sur le Pi) |
| `frontend/` | Dashboard web statique servi par le backend |
| `probe/` | Profils de modems + intégration/patches MobileAtlas + calibration horloge |
| `sim-provider/` | App (interface web + API) pour partager la vraie SIM depuis le Mac |
| `wifi-onboarding/` | Secours Wi-Fi : point d'accès + portail captif |
| `deploy/` | Services systemd + script d'installation sur le Pi |
| `sdcard/` | Fichiers à déposer sur la partition de boot de la carte SD |
| `docs/` | Architecture et référence d'API |

## Démarrage rapide

1. **Carte SD** : voir [`sdcard/README.md`](sdcard/README.md) (SSH, Wi-Fi, UART,
   provisioning).
2. **Sur le Pi** : `bash deploy/install.sh` installe le backend et le service.
   Optionnel : `bash wifi-onboarding/install-wifi-fallback.sh` pour le secours
   Wi-Fi.
3. **Sur le Mac** : `bash sim-provider/run.sh` ouvre l'app provider sur
   `http://127.0.0.1:8765` (brancher le lecteur + la vraie SIM).
4. **Dashboard du Pi** : `http://<nom-tailscale-du-pi>:8080` (sans jeton via
   Tailscale).
5. **Profil** : dans le dashboard → Profils, choisir le modem (SIM7600G-H) et
   l'adaptateur. **Mesurer l'horloge SIM** avant le premier tunnel
   (`probe/calibrate_clock.py`).

Voir [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) et [`docs/API.md`](docs/API.md).

## Sécurité et limites

- Aucune soudure, aucune modification du modem n'est pilotée par la plateforme.
- Les commandes AT par défaut sont en **lecture seule** (liste blanche).
- L'API exige un jeton (`Authorization: Bearer …`), généré au premier lancement.
- Le tunnel SIM reste expérimental : à n'utiliser qu'avec des SIM dont tu as le
  droit d'usage, et dans le respect des conditions de ton opérateur.

## Licence

SimTunnel est distribué sous **[PolyForm Noncommercial 1.0.0](LICENSE)**.

- **Usage non commercial libre** : tu peux l'utiliser, le modifier, l'améliorer
  et le partager librement tant que ce n'est pas à but lucratif.
- **Attribution obligatoire** : conserver la mention
  `Copyright 2026 Safwan (https://github.com/safisaf5)` dans toute copie.
- **Usage commercial** : toute utilisation à des fins lucratives nécessite une
  licence séparée. Ouvrir une issue sur
  [github.com/safisaf5](https://github.com/safisaf5) pour en faire la demande.

> Le data plane reste [MobileAtlas](https://github.com/sbaresearch/mobile-atlas)
> (sous **GPL-3.0**), lancé comme programme séparé et **non redistribué** ici.
> Si tu redistribues MobileAtlas (modifié ou non), ses propres termes GPL-3.0
> s'appliquent à cette partie.
