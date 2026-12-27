# Dellivery NDR Rescue

An agent that helps recover failed cash-on-delivery orders. It chats with the customer, agrees a fix, updates the transport system (TMS) and shows everything to the operations team.

**Why it matters:** each failed delivery that returns to the seller (RTO) costs the brand ₹150 to ₹200.

Read the [pilot discovery note](docs/discovery.md) for the current workflow, scope, four-week targets and risks.

## How it works

```text
TMS failed-delivery event → agent → web chat → customer confirms → TMS update → ops console
```

## Features

- Reschedule delivery, update an address, switch to prepaid, confirm a return, or opt out with `STOP`
- Replies in English, Hindi, Hinglish, Tamil and Telugu
- One reminder, then handoff to a human
- Ops console with filters, conversations, human takeover, shipment timeline and reports
- TMS retries, rate limiting and idempotency keys to avoid double bookings
- Chat simulator and evaluation lab for the sample conversations

WhatsApp is **simulated with a web chat**. Real WhatsApp needs separate setup (see `docs/whatsapp.md`).

## Address correction in the TMS desk

After the customer confirms a corrected address, the desk verifies the saved address and shows **Awaiting reattempt**. Open **View Chat**, choose a date and time, then confirm the proposed slot. The desk counts the rescue when the TMS confirms the booking and matching slot. An address change alone earns no rescue or protected COD credit. The standalone simulator still accepts address correction as a complete evaluation outcome.

## Quick start

Requirements: Docker Desktop. Without Docker: Node.js 24 and Python 3.13 or newer.

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose -p ndr_graph up --build -d
```

Open http://127.0.0.1:3182. To stop: `docker compose -p ndr_graph down`.

On Windows without Docker, run `.\start.cmd`.

## Settings (`.env`)

| Name | Purpose |
|---|---|
| `TMS_KEY` | TMS sandbox key |
| `AGENT_API_KEY` | OpenRouter key (optional) |
| `AI_MODEL` | For example `openrouter/free` |
| `ENABLE_EVAL` | `true` turns on the test endpoints |
| `DATABASE_URL`, `REDIS_URL` | PostgreSQL and Redis |

Never commit `.env` or keys.

## Test endpoints

```text
POST /api/eval/conversations                 {"awb": "...", "tms_api_key": "..."}
POST /api/eval/conversations/{id}/messages   {"text": "..."}
```

Confirmed requests write to the TMS sandbox.

## Try it

1. Open **NDR Management** and choose **Trigger AI Outreach** on an open shipment.
2. In **Live Conversations**, reply as the customer, for example `tomorrow afternoon`.
3. Confirm the details.
4. Check the write result and the shipment **Timeline**.

## Tests

```powershell
python -m pytest tests -q
python -m rescue.evaluation
npm run build
```

## Project layout

| Folder | Contents |
|---|---|
| `rescue/` | Python backend and agent |
| `public-demo/` | Dashboard files |
| `ui/` | Simulator and evaluation panels |
| `tests/` | Automated tests |
| `docs/` | Architecture, WhatsApp setup, results |

## Safety

- The agent asks for confirmation before changing a delivery. `STOP` takes effect immediately.
- The AI receives a language code and fixed delivery concepts, not raw customer messages.
- Diagnostic logs omit message text and credentials. The private database does hold personal data.

## Limitations

- WhatsApp delivery is not connected in the default setup.
- The dashboard has no login, so keep it private.
- "Rescued" means the fix was recorded, not that the parcel was delivered.
- Savings figures are estimates (₹185 per avoided return).
