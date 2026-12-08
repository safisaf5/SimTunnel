# API reference

## Authentication (Pi API)

- **Via Tailscale / loopback**: no header required.
- **Otherwise**: `Authorization: Bearer <token>`.
  - Token on the Pi: `cat ~/.local/share/simtunnel/api.token`.
  - Or, from a trusted client: `GET /api/token`.

Base: `http://<pi>:8080`. Bodies and responses in JSON.

## Pi API (control plane)

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | service status (public) |
| GET | `/api/token` | reveals the token (trusted clients only) |
| GET | `/api/profiles` | modems + adapters + current selection |
| POST | `/api/profiles/select` | `{profile?, adapter?}` |
| GET | `/api/modem` | modem status (ModemManager) |
| GET | `/api/modem/ports` | AT serial ports |
| POST | `/api/modem/at` | `{command, port?}` — read-only by default |
| GET | `/api/sms` | list SMS |
| POST | `/api/sms` | `{number, text}` — send |
| DELETE | `/api/sms/{id}` | delete |
| POST | `/api/ussd/initiate` | `{code}` e.g. `*100#` |
| POST | `/api/ussd/respond` | `{reply}` |
| GET | `/api/ussd/status` | session status |
| POST | `/api/ussd/cancel` | cancel |
| GET | `/api/calls` | ongoing calls |
| POST | `/api/calls` | `{number}` — dial |
| POST | `/api/calls/{id}/hangup` | hang up |
| POST | `/api/calls/{id}/answer` | answer |
| GET | `/api/sims` | registered remote SIMs |
| POST | `/api/sims` | `{name, host, port, iccid?, note?}` |
| PATCH | `/api/sims/{id}` | edit |
| DELETE | `/api/sims/{id}` | delete |
| POST | `/api/sims/{id}/check` | TCP reachability test |
| GET | `/api/tunnel` | tunnel status |
| POST | `/api/tunnel/start` | `{command?, sim_id?}` |
| POST | `/api/tunnel/stop` | stop |
| GET | `/api/logs/stream` | SSE log stream |

### Examples

```bash
# Via Tailscale (no token)
curl http://simtunnel:8080/api/modem

# Outside Tailscale
TOKEN=$(ssh pi@simtunnel 'cat ~/.local/share/simtunnel/api.token')
curl -H "Authorization: Bearer $TOKEN" http://192.168.0.50:8080/api/modem

# Send an SMS
curl -X POST http://simtunnel:8080/api/sms \
  -H 'Content-Type: application/json' \
  -d '{"number":"+41790000000","text":"Hello"}'

# USSD balance
curl -X POST http://simtunnel:8080/api/ussd/initiate \
  -H 'Content-Type: application/json' -d '{"code":"*130#"}'
```

## Provider app API (Mac)

Base: `http://127.0.0.1:8765` (local). No token (local listener).

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | status |
| GET | `/api/readers` | PC/SC readers |
| GET | `/api/card?reader=` | card ATR + ICCID |
| GET | `/api/share` | sharing status |
| POST | `/api/share/start` | `{reader, port, command?}` |
| POST | `/api/share/stop` | stop |
| GET | `/api/logs/stream` | SSE stream |
