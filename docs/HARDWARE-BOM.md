# Matériel à acheter — bridge SIM distante

Liste du matériel pour le **bridge SIM** de SimTunnel : la vraie SIM reste dans un
lecteur branché au Mac, et le modem du Pi l'utilise à travers le tunnel (voir
[`ARCHITECTURE.md`](ARCHITECTURE.md) et [`../probe/README.md`](../probe/README.md)).

La SIM **ne va pas** dans le slot du HAT. Un adaptateur (rallonge SIM) prend sa
place dans le modem et ramène 3 contacts vers le GPIO du Pi.

## Panier — un seul site (Digitec/Galaxus)

Tout tient en **une commande** chez Digitec/Galaxus (même groupe, livraison souvent
le lendemain en Suisse).

| # | Pièce | Lien | ~Prix |
|---|---|---|---|
| 1 | Lecteur carte à puce USB-C PC/SC — Identiv uTrust SCR3500 C | https://www.digitec.ch/en/s1/product/identiv-utrust-smartfold-scr3500-c-usb-c-card-readers-44091210 | ~50–60 CHF |
| 2 | Rallonge SIM Nano — Alfa Network SIMCONV-NANO | https://www.digitec.ch/en/s1/product/alfa-network-simconv-nano-sim-extension-cable-23cm-nano-network-adapters-49370188 | ~15 CHF |
| 3 | Diode Schottky — Velleman 1N5822 (3 A / 40 V) | https://www.digitec.ch/en/s1/product/velleman-schottky-diode-3a-40v-diode-22411735 | ~2 CHF |
| 4 | Fils Dupont femelle-femelle — Purecrea 40 pièces | https://www.galaxus.ch/en/s1/product/purecrea-jumper-cable-dupont-set-30cm-ff-40-pieces-cords-electronics-supplies-casing-36133365 | ~6 CHF |
| 5 | Câble USB-A ↔ micro-USB (pour le modem) — souvent déjà en stock à la maison | recherche « micro USB Kabel » | ~5 CHF |

**Total ≈ 75–85 CHF.**

### Points à vérifier au moment de commander
- **Stock de la rallonge SIM (#2)** : article le plus à risque (vu à 1 pièce,
  parfois épuisé). Si épuisé → seul article qui forcerait un 2ᵉ site, ou
  AliExpress (« nano SIM extension flex cable », mais ~2–3 semaines).
- **Adaptateur SIM** : le SCR3500 lit les cartes grand format (ID-1). Remettre la
  Nano-SIM dans son cadre plastique d'origine pour qu'elle tienne dans le lecteur.
  Rien à acheter.

### Pas besoin d'acheter
- **Résistance pull-down** sur RST : on utilise le **pull-down interne du GPIO du
  Pi** (réglé en logiciel), pas de résistance physique.
- **Fer à souder** : déjà possédé.
- **Antenne LTE** : normalement livrée avec le HAT — juste vérifier qu'elle est
  vissée.
- **Nano-SIM dans le HAT** : inutile pour le bridge. Une vieille Nano-SIM reste
  utile seulement pour le test modem local (voir ci-dessous).

## Câblage (rappel — détail dans `../probe/README.md`)

Sur la rallonge SIM, souder **3 fils** vers le Pi. **Ne jamais relier VCC, CLK ni
VPP au Pi.**

| Contact SIM | Vers le Pi | Broche physique | Note |
|---|---|---|---|
| I/O (C7) | UART2 via diode Schottky | 27 (TX) / 28 (RX) | anode de la diode côté I/O+RX, cathode côté TX |
| RST (C2) | GPIO5 (entrée) | 29 | pull-down (interne), le code attend 2 fronts montants |
| GND (C5) | GND | 6 / 9 | masse commune recommandée |

La connexion **modem** reste séparée : câble USB-A ↔ micro-USB sur le port
« USB TO UART » du HAT, **jumper sur C**.

## Ordre de montage conseillé

1. Faire voir le **modem** au Pi (câble USB + jumper C) → vérifier `/dev/ttyUSB*`.
2. **Test modem local** avec une Nano-SIM dans le HAT (`AT+CPIN?`, `AT+COPS?`) →
   prouve que le matériel modem fonctionne.
3. Monter le **bridge** : lecteur PC/SC + rallonge SIM soudée (diode / UART2 / GPIO5).

## Côté Mac (SIM provider)

Le lecteur (#1) accueille la vraie SIM. Logiciel : voir
[`../sim-provider/README.md`](../sim-provider/README.md). macOS a `pcscd` intégré,
rien à installer côté service.
