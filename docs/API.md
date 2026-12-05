# Référence d'API

## Authentification (API du Pi)

- **Via Tailscale / loopback** : aucun en-tête requis.
- **Sinon** : `Authorization: Bearer <token>`.
  - Jeton sur le Pi : `cat ~/.local/share/simtunnel/api.token`.
  - Ou, depuis un client de confiance : `GET /api/token`.

Base : `http://<pi>:8080`. Corps et réponses en JSON.

## API du Pi (control plane)

| Méthode | Chemin | Description |
|---|---|---|
| GET | `/api/health` | état du service (public) |
| GET | `/api/token` | révèle le jeton (clients de confiance seulement) |
| GET | `/api/profiles` | modems + adaptateurs + sélection courante |
| POST | `/api/profiles/select` | `{profile?, adapter?}` |
| GET | `/api/modem` | état du modem (ModemManager) |
| GET | `/api/modem/ports` | ports série AT |
| POST | `/api/modem/at` | `{command, port?}` — lecture seule par défaut |
| GET | `/api/sms` | liste des SMS |
| POST | `/api/sms` | `{number, text}` — envoyer |
| DELETE | `/api/sms/{id}` | supprimer |
| POST | `/api/ussd/initiate` | `{code}` p. ex. `*100#` |
| POST | `/api/ussd/respond` | `{reply}` |
| GET | `/api/ussd/status` | état de session |
| POST | `/api/ussd/cancel` | annuler |
| GET | `/api/calls` | appels en cours |
| POST | `/api/calls` | `{number}` — composer |
| POST | `/api/calls/{id}/hangup` | raccrocher |
| POST | `/api/calls/{id}/answer` | décrocher |
| GET | `/api/sims` | SIM distantes enregistrées |
| POST | `/api/sims` | `{name, host, port, iccid?, note?}` |
| PATCH | `/api/sims/{id}` | modifier |
| DELETE | `/api/sims/{id}` | supprimer |
| POST | `/api/sims/{id}/check` | test d'accessibilité TCP |
| GET | `/api/tunnel` | état du tunnel |
| POST | `/api/tunnel/start` | `{command?, sim_id?}` |
| POST | `/api/tunnel/stop` | arrêter |
| GET | `/api/logs/stream` | flux SSE des logs |

### Exemples

```bash
# Via Tailscale (sans jeton)
curl http://simtunnel:8080/api/modem

# Hors Tailscale
TOKEN=$(ssh pi@simtunnel 'cat ~/.local/share/simtunnel/api.token')
curl -H "Authorization: Bearer $TOKEN" http://192.168.0.50:8080/api/modem

# Envoyer un SMS
curl -X POST http://simtunnel:8080/api/sms \
  -H 'Content-Type: application/json' \
  -d '{"number":"+41790000000","text":"Bonjour"}'

# USSD solde
curl -X POST http://simtunnel:8080/api/ussd/initiate \
  -H 'Content-Type: application/json' -d '{"code":"*130#"}'
```

## API de l'app provider (Mac)

Base : `http://127.0.0.1:8765` (local). Pas de jeton (écoute locale).

| Méthode | Chemin | Description |
|---|---|---|
| GET | `/api/health` | état |
| GET | `/api/readers` | lecteurs PC/SC |
| GET | `/api/card?reader=` | ATR + ICCID de la carte |
| GET | `/api/share` | état du partage |
| POST | `/api/share/start` | `{reader, port, command?}` |
| POST | `/api/share/stop` | arrêter |
| GET | `/api/logs/stream` | flux SSE |
