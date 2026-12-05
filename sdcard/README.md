# Préparation de la carte SD

Objectif : une carte SD qui démarre un Pi 4 prêt pour SimTunnel — SSH actif,
Wi-Fi configuré, UART2 activé, accessible via Tailscale.

## 1. Flasher l'OS

1. Installer **Raspberry Pi Imager**.
2. OS : **Raspberry Pi OS Lite (64-bit)** (sans bureau, suffisant).
3. Avant d'écrire, cliquer sur **⚙️ / Modifier les réglages** (OS customisation) :
   - **Nom d'hôte** : p. ex. `simtunnel`.
   - **Activer SSH** → *authentification par mot de passe* ou *clé publique*
     (clé recommandée).
   - **Nom d'utilisateur / mot de passe** : les noter.
   - **Wi-Fi** : SSID, mot de passe, pays (ou prévoir l'Ethernet).
   - **Localisation** : fuseau, clavier.
4. Écrire la carte.

> C'est l'Imager qui gère SSH + Wi-Fi + utilisateur de façon fiable (il écrit son
> propre `firstrun.sh`). On n'y touche pas pour éviter les conflits.

## 2. Ajouter l'UART2 (avant le premier boot)

La carte flashée réapparaît avec une partition **bootfs**. Ouvrir `config.txt`
dessus et y **ajouter à la fin** le contenu de [`config.txt.append`](config.txt.append) :

```
enable_uart=1
dtoverlay=uart2
```

Cela crée `/dev/ttyAMA2` (broches 27/28), utilisé par le tunnel SIM.

## 3. Premier démarrage

1. Insérer la carte, alimenter le Pi avec son **alimentation officielle
   5,1 V / 3 A** (pas via le Mac : le modem tire trop de courant).
2. Trouver le Pi : `ping simtunnel.local`, ou via la box, ou Tailscale.
3. SSH : `ssh <utilisateur>@simtunnel.local`.

## 4. Installer SimTunnel

Copier le dossier `simtunnel/` sur le Pi (scp, clé USB, ou `git clone` de ton
dépôt), puis :

```bash
bash ~/simtunnel/sdcard/firstboot-setup.sh ~/simtunnel
sudo tailscale up        # suivre le lien d'authentification
```

Vérifier `/dev/ttyAMA2` ; si absent, re-contrôler l'étape 2 et redémarrer.

## 5. Accès

- **Via Tailscale** (recommandé) : `http://simtunnel:8080` depuis n'importe où,
  sans jeton.
- **Hors Tailscale** : même URL sur le LAN, avec le jeton d'API
  (`cat ~/.local/share/simtunnel/api.token`).

## Checklist audit (lecture seule) avant le tunnel

```bash
bash ~/simtunnel/../audit_pi_lecture_seule.sh > audit.txt 2>&1   # si présent
lsusb          # le SIM7600 doit apparaître (1e0e:…)
mmcli -L       # ModemManager doit voir un modem
ls /dev/ttyAMA2
```
