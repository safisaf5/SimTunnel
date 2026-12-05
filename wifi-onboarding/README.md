# Secours Wi-Fi (onboarding sans écran)

Si le Pi démarre et ne trouve **aucun réseau Wi-Fi connu**, il émet son propre
point d'accès et ouvre un **portail captif** pour saisir le réseau auquel se
connecter. Idéal quand on déplace le Pi (nouveau lieu, nouveau Wi-Fi) sans
clavier ni écran.

## Fonctionnement

1. Au démarrage, le service attend ~45 s que NetworkManager tente les réseaux
   connus.
2. Si aucun n'est connecté, il lance un point d'accès **`SimTunnel-Setup`**
   (mot de passe par défaut `simtunnelsetup`).
3. Tu rejoins ce réseau depuis ton téléphone/ordinateur et ouvres
   **http://10.42.0.1/**.
4. Tu choisis ton réseau Wi-Fi et saisis le mot de passe.
5. Le Pi s'y connecte, mémorise le réseau et coupe le point d'accès. Il est
   ensuite joignable normalement (et via Tailscale).

## Prérequis

- Raspberry Pi OS **Bookworm** (NetworkManager par défaut). Sur une version plus
  ancienne, activer NetworkManager (`raspi-config` → Advanced → Network config).

## Installation

```bash
bash ~/simtunnel/wifi-onboarding/install-wifi-fallback.sh
```

Le service s'active au boot. Test immédiat (coupe le Wi-Fi courant) :

```bash
sudo systemctl start simtunnel-wifi-fallback.service
```

## Réglages

Dans le service (`/etc/systemd/system/simtunnel-wifi-fallback.service`), via des
lignes `Environment=` :

| Variable | Défaut | Rôle |
|---|---|---|
| `AP_SSID` | `SimTunnel-Setup` | nom du point d'accès |
| `AP_PASS` | `simtunnelsetup` | mot de passe (≥ 8 caractères) |
| `GRACE` | `45` | délai avant bascule en point d'accès (s) |
| `WIFI_IFACE` | `wlan0` | interface Wi-Fi |

> Change `AP_PASS` pour quelque chose de personnel.

## Et le Bluetooth ?

Le point d'accès Wi-Fi + portail est la méthode la plus fiable et la plus
universelle (tout téléphone sait s'y connecter). Le provisioning **Bluetooth**
(BlueZ, profil série, ou BLE GATT) est possible mais nettement plus fragile
selon les téléphones et demande une app dédiée côté client. Il n'est donc pas
implémenté ici ; le point d'accès couvre le même besoin sans app. Si tu y tiens,
la piste serait un service BlueZ exposant une caractéristique GATT « SSID+mot de
passe » qui appelle les mêmes commandes `nmcli` que le portail.
