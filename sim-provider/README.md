# SIM provider (Mac)

Partage une **vraie carte SIM** insérée dans un lecteur PC/SC du Mac, pour que le
modem distant (sur le Pi) l'utilise à travers le tunnel.

```
[ vraie SIM ] → [ lecteur USB PC/SC ] → [ Mac : sim provider ] → Tailscale → [ Pi : tunnel → modem ]
```

## Matériel

- Un lecteur de carte à puce USB **PC/SC (CCID)**. Pour une SIM standard, un
  lecteur de carte SIM/smartcard au bon format (ou un adaptateur SIM→ID-1).

## Installation

```bash
python3 -m venv ~/simprovider-venv
source ~/simprovider-venv/bin/activate
pip install pyscard
```

Sur macOS, le démon PC/SC (`pcscd`) est intégré : aucun service à installer.

## Vérifier le lecteur et la SIM

```bash
python3 list_readers.py
```

Tu dois voir ton lecteur et l'**ATR** de la carte. Pas d'ATR = carte mal
insérée ou lecteur non compatible.

## Démarrer le partage

Le partage lui-même est assuré par le **SIM provider de MobileAtlas**
(`mobileatlas/simprovider`). Récupère MobileAtlas et lance le provider :

```bash
git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas
cd ~/mobile-atlas
# suivre mobileatlas/simprovider/README.md pour la commande exacte ;
# le provider écoute un port TCP (par défaut 7000 dans SimTunnel).
```

## Exposer via Tailscale (recommandé)

1. Tailscale installé et connecté sur le Mac **et** sur le Pi (même tailnet).
2. Noter le nom Tailscale du Mac (`tailscale status`), ex. `macbook.tailxxxx.ts.net`.
3. Dans le dashboard SimTunnel → **SIM distantes**, ajouter :
   - Hôte : le nom Tailscale du Mac
   - Port : celui du provider (7000 par défaut)
4. Bouton **Tester** : vérifie que le Pi joint le provider.

Comme le trafic passe par Tailscale, il est chiffré de bout en bout ; inutile
d'ouvrir un port sur Internet.

## Sécurité

- N'expose le provider **que** sur l'interface Tailscale, jamais en clair sur
  Internet. Une SIM partagée = accès à ta ligne et à ton numéro.
- N'utilise que des SIM dont tu as le droit d'usage.
