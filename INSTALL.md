# Note d'installation pas-à-pas

À suivre le jour où tu as le Pi + le HAT + le modem sous la main. Les commandes
préfixées `pi$` se tapent **sur le Raspberry Pi** (via SSH) ; celles préfixées
`mac$` **sur le Mac**. Ordre important : on fait l'audit en lecture seule
**avant** tout câblage SIM.

---

## 0. Matériel à préparer

- Raspberry Pi 4 + carte SD (≥ 16 Go).
- Waveshare SIM7600X 4G HAT (B) avec SIM7600G-H, relié au Pi en USB.
- **Alimentation officielle 5,1 V / 3 A** (ne pas alimenter le Pi+modem par le Mac).
- Un lecteur de carte à puce USB PC/SC + une vraie SIM (pour plus tard).
- Pour le câblage SIM (étape 9) : adaptateur/rallonge SIM, une diode Schottky
  BAT41 (ou 1N4148), 3-4 fils Dupont, et idéalement un analyseur logique.

---

## 1. Flasher la carte SD

Avec **Raspberry Pi Imager** :

1. OS : **Raspberry Pi OS Lite (64-bit)**.
2. Avant d'écrire → **⚙️ Modifier les réglages** :
   - Nom d'hôte : `simtunnel`
   - Activer **SSH** (clé publique de préférence)
   - Nom d'utilisateur + mot de passe (les noter)
   - Wi-Fi : SSID + mot de passe + pays (ou prévoir l'Ethernet)
   - Fuseau/clavier
3. Écrire.

## 2. Activer l'UART2 (avant le premier boot)

Quand la partition **bootfs** réapparaît, ouvrir son `config.txt` et ajouter à
la fin (contenu de `sdcard/config.txt.append`) :

```
enable_uart=1
dtoverlay=uart2
```

Cela crée `/dev/ttyAMA2` (broches 27/28), utilisé par le tunnel.

## 3. Premier démarrage

1. Carte dans le Pi, **alimentation officielle**, HAT + modem en place.
2. Trouver le Pi : `mac$ ping simtunnel.local` (ou via la box).
3. Se connecter : `mac$ ssh <utilisateur>@simtunnel.local`.

## 4. Copier SimTunnel sur le Pi

Depuis le Mac, dans le dossier du projet :

```
mac$ scp -r "simtunnel" <utilisateur>@simtunnel.local:~/simtunnel
```

(ou `git clone` de ton dépôt une fois poussé.)

## 5. Installer la plateforme + Tailscale

```
pi$ bash ~/simtunnel/sdcard/firstboot-setup.sh ~/simtunnel
pi$ sudo tailscale up        # suivre le lien d'authentification
```

Le script installe les paquets, le venv, le service `simtunnel-api`, et
ModemManager. Vérifier :

```
pi$ systemctl status simtunnel-api        # doit être "active (running)"
pi$ ls /dev/ttyAMA2                        # doit exister (sinon revoir l'étape 2)
```

Dashboard : `http://simtunnel:8080` depuis n'importe où via Tailscale (sans
jeton). Jeton pour un accès hors Tailscale :

```
pi$ cat ~/.local/share/simtunnel/api.token
```

## 6. (Option) Secours Wi-Fi

Pour que le Pi émette un point d'accès quand il ne trouve aucun Wi-Fi connu :

```
pi$ bash ~/simtunnel/wifi-onboarding/install-wifi-fallback.sh
```

Au besoin, test immédiat : `pi$ sudo systemctl start simtunnel-wifi-fallback`
(coupe le Wi-Fi courant ; rejoindre `SimTunnel-Setup`, puis http://10.42.0.1/).

---

## 7. Audit en lecture seule (AVANT tout câblage SIM)

Objectif : confirmer que le modem est vu, répond en AT, et s'enregistre — avec
la vraie SIM insérée **normalement** dans le porte-SIM (pas encore d'adaptateur).

```
pi$ lsusb                 # un périphérique 1e0e:… doit apparaître
pi$ mmcli -L              # ModemManager doit lister un modem
```

Dans le dashboard → onglet **Modem** : fabricant, modèle, opérateur, signal,
enregistrement, ICCID. Puis onglet **Console AT** : `AT`, `AT+CPIN?`, `AT+CSQ`,
`AT+COPS?`, `AT+CEREG?`. Tout doit répondre `OK` / valeurs cohérentes.

> Si le modem n'apparaît pas : vérifier le câble USB (données, pas charge seule),
> l'alimentation, et `dmesg | grep -i usb`.

À ce stade, tu peux déjà **envoyer un SMS / USSD / appel** depuis le dashboard
(onglets dédiés), avec la vraie SIM dans le porte-SIM. C'est le bon test des
fonctions avant de passer au tunnel.

---

## 8. Côté Mac : app SIM provider

```
mac$ cd "<…>/simtunnel/sim-provider"
mac$ bash run.sh          # ouvre http://127.0.0.1:8765
```

Brancher le lecteur PC/SC + la vraie SIM. Dans l'interface : le lecteur, l'ATR
et l'ICCID doivent s'afficher. (Le bouton « Partager » lance le provider
MobileAtlas — voir étape 10 pour MobileAtlas.)

---

## 9. Mesurer l'horloge SIM (le point à valider)

Le SIM7600G-H n'a jamais été caractérisé par MobileAtlas : son horloge SIM est
inconnue. À mesurer **sans rien connecter au Pi** :

1. Insérer l'adaptateur SIM dans le porte-SIM, vraie SIM dessus.
2. Sonde de l'analyseur logique sur **CLK (contact C3)** et **GND (C5)**.
3. Alimenter, déclencher une init (`AT+CPIN?`), relever la fréquence pendant l'ATR.
4. Convertir :

```
pi$ python3 ~/simtunnel/probe/calibrate_clock.py --measured <Hz_mesuré>
```

Le script dit quel profil `--modem` utiliser (et si l'écart dépasse ~4 %, qu'il
faut un profil d'horloge dédié). Sans oscilloscope : démarrer avec le profil
`simcom` (3,842 MHz) comme hypothèse, en sachant que ça peut ne pas tenir.

---

## 10. Installer MobileAtlas + configurer la commande du tunnel

```
pi$ git clone https://github.com/sbaresearch/mobile-atlas.git ~/mobile-atlas
pi$ python3 ~/simtunnel/probe/apply_sim7600_support.py ~/mobile-atlas/mobileatlas/probe
```

Puis suivre `mobileatlas/setup/` pour les dépendances du probe (Python 3.11,
fork pySim, etc.). Enfin, renseigner la commande du tunnel dans le store
SimTunnel :

```
pi$ nano ~/.local/share/simtunnel/store.json
```

Mettre dans `tunnel.command` quelque chose comme :

```
python3 -m mobileatlas.probe.probe --modem simcom --modem-adapter usb \
  --sim-provider <nom-tailscale-du-mac>:7000
```

(remplacer `simcom` par le profil issu de l'étape 9).

---

## 11. Câblage de l'adaptateur SIM (sécurité)

Pi **éteint**. Aucune soudure sur le HAT. L'adaptateur ramène :

| Contact SIM | Vers le Pi | Broche | Note |
|---|---|---|---|
| I/O (C7) | UART2 via **diode Schottky** | 27 (TX) / 28 (RX) | anode côté I/O+RX, cathode côté TX |
| RST (C2) | GPIO5 (entrée) | 29 | — |
| GND (C5) | GND | 6 / 9 | masse commune |

**Ne jamais relier VCC, CLK, VPP au Pi. Jamais 5 V sur ces lignes.** Diode à
l'envers = 3,3 V sur l'I/O → risque pour le modem. Contrôler au multimètre avant
de rallumer.

---

## 12. Premier tunnel

1. Mac : app provider → **Partager cette SIM** (port 7000).
2. Dashboard du Pi → **SIM distantes** : ajouter le Mac (hôte Tailscale, 7000),
   bouton **Tester** → doit être joignable.
3. Onglet **Tunnel** → choisir la SIM → **Démarrer**.
4. Suivre l'onglet **Logs** : attente RESET, ATR, (PPS), init carte, « établi ».
5. Vérifier côté modem : `AT+CPIN?` = READY, `AT+COPS?` = opérateur de la SIM
   **distante**.

> Conseil : au premier essai, un ATR **sans PPS** (débit lent) est plus robuste ;
> activer le PPS ensuite.

---

## Accès et dépannage

| Besoin | Commande / endroit |
|---|---|
| Dashboard | `http://simtunnel:8080` (Tailscale) |
| Jeton API (hors Tailscale) | `cat ~/.local/share/simtunnel/api.token` |
| État du service | `systemctl status simtunnel-api` |
| Logs du service | `journalctl -u simtunnel-api -f` |
| Logs du tunnel | `~/.local/share/simtunnel/tunnel.log` |
| Modem absent | `lsusb`, `dmesg | grep usb`, `mmcli -L` |
| `/dev/ttyAMA2` absent | revoir `config.txt` (étape 2), redémarrer |

Référence : `docs/ARCHITECTURE.md`, `docs/API.md`, `probe/README.md`, et le
rapport d'audit `../RAPPORT_AUDIT_MobileAtlas.md`.
