# ReDeliver AI · Dellivery NDR Rescue

[**Open the live dashboard**](https://redeliver-app.onrender.com/) · [Discovery note](docs/discovery.md) · [Run locally](#run-locally) · [Evaluation API](#evaluation-api) · [Test evidence](docs/results.md)

When a cash-on-delivery shipment fails, the courier records a non-delivery report (NDR). ReDeliver AI helps the customer choose a fix in their language, confirms the details, and checks what the transport management system (TMS) actually saved. An operator can take over at any point in an active chat.

**Five supported languages** · English, Hinglish, Hindi, Tamil and Telugu<br>
**Pilot data** · 2,000 sample NDRs and 300 scripted conversations<br>
**Offline replay** · [300 exact matches, zero incorrect or duplicate writes](reports/offline.json)

![A customer confirms a morning delivery in Live Conversations. Shipment Context shows the verified reattempt in the TMS.](docs/screenshots/booking.png)

*Illustrative booking using a fictional shipment. The customer supplied a date, the assistant repeated the morning slot, and the customer confirmed. The right panel shows the result read back from the carrier.*

> **For reviewers**<br>
> The public URL runs a shared training dashboard. Use synthetic data only. The web chat simulates the customer and can change sandbox records. The public service blocks the two automated evaluation routes. [Run the evaluation API locally](#evaluation-api) with your sandbox key. No WhatsApp account is required.

The shipment, chat and timeline screenshots use synthetic browser fixtures for privacy. Overview and Analytics show aggregate training data. See [sandbox verification results](docs/results.md) for recorded write-back tests.

## Start the demo

**Already have the code?** Open the project folder in VS Code, choose **Terminal → New Terminal** and use PowerShell. For a fresh checkout, follow [Run locally](#run-locally) first.

| What you want to show | Run from the project folder | Open |
|---|---|---|
| Public training dashboard | No installation | [Render demo](https://redeliver-app.onrender.com/) |
| Seven-screen demo with 2,000 sample records and no required API keys | `npm run dev` with Node.js 24 | [localhost · 3181](http://127.0.0.1:3181/) |
| Full Windows desk with Chat Simulator, Evaluation Lab and optional TMS sync | `.\start.cmd` with Node.js 24 and Python 3.13 | [localhost · 3182](http://127.0.0.1:3182/) |
| Full desk with PostgreSQL and Redis | [Docker Compose instructions](#run-locally) | [localhost · 3182](http://127.0.0.1:3182/) |

**For a presentation, start the full desk once.** It launches the internal Node server on 3181 automatically. Open **3182**. When a TMS feed is connected, choose **NDR Management → Demo data** to practice with simulated shipments. Choose **View TMS shipments** to return. In **Live Conversations**, use **Demo chats** or **TMS chats**. Without a TMS key, the sample dashboard opens by default.

For a quick, repeatable presentation, open **Chat Simulator → Load Sample Conversation → Replay full → Compare**. Then open **Evaluation Lab → Run offline** for all 300 cases. Neither action needs a courier write. See the [screen-by-screen demo guide](DEMO.md) for sample messages, troubleshooting and verification steps.

## Try the workflow

1. Open **NDR Management → Open**. The first import can take several minutes. **New** shows open cases detected after the initial import within the past 24 hours. An empty New tab can coexist with a healthy sync.
2. Choose **Timeline** to inspect a shipment without changing it. For a hands-on test, select **Trigger AI Outreach** on an open, unreachable-customer case. If the shared desk is read-only, use the local desk or **Chat Simulator**.
3. In **Live Conversations**, reply as the customer. Try `kal afternoon delivery kar do` or choose an available date and slot. Check the proposed details. Confirm only if you intend to update the sandbox.
4. Look for **TMS write → succeeded**, **Verification → verified**, and **Read-back → REATTEMPT_SCHEDULED**. Open **Shipment timeline** to inspect the carrier events and API attempts.
5. Try **Take Over from AI** on another active conversation. Send an operator reply, then **Resume automation**. Use **Evaluation Lab** to review the supplied cases without booking deliveries.

![NDR Management with the searchable shipment list, failure filters, sync status and outreach actions](docs/screenshots/ndr.png)

## Customer cases and expected outcomes

| Customer situation | Example message | Expected handling |
|---|---|---|
| Phone unreachable | “I was in a meeting. Tomorrow afternoon works.” | Check the date and slot, repeat them and wait for confirmation before booking. |
| Customer requests a later delivery | “कल सुबह डिलीवरी कर दीजिए।” | Reply in Hindi. Offer morning, afternoon or evening from today through three days ahead in India, excluding Sundays. |
| Wrong or incomplete address | “Flat 12, Lake Road, near the library.” | Collect the house number, street, landmark, city and PIN. Check serviceability, confirm the address and verify the saved fields. |
| Invalid PIN | “That pincode is wrong.” | Ask for a corrected PIN. Hold the address write until the check passes. |
| Cash unavailable | “இப்போது பணம் இல்லை. ஆன்லைனில் செலுத்தலாமா?” | Offer prepaid if enabled. On confirmation the TMS issues the link. Keep payment pending until payment is verified. |
| Refusal or disputed order | “I never ordered this.” | Clarify the request without pressure. Confirm a firm refusal before marking return to origin (RTO). |
| Change of mind | “Actually, evening instead.” | Revise the proposal. Require confirmation of the revised details. |
| Unclear response | “Maybe.” | Ask for clarification. Avoid committing a shipment change. |
| Language switch | “రేపు ఉదయం డెలివరీ చేయండి.” | Continue in Telugu and validate the requested morning slot. |
| No response | Customer stays silent | Send one reminder, then hand the case to the desk. |
| Abuse or unrelated request | “Give me a discount.” | Decline unauthorized promises, redirect to delivery help and close abusive exchanges politely. |
| Opt-out | `STOP` | Suppress further contact immediately and record the opt-out. No confirmation prompt. |

**Why a corrected address stays open.** Saving an address fixes one part of the problem. The TMS desk shows **Awaiting reattempt** until the customer separately chooses and confirms a slot. The standalone replay scores an address correction as its own outcome when the fixture requests only that change.

<details>
<summary><strong>See the Hindi reminder and operator takeover</strong></summary>

![Hindi opening message and follow-up with automation paused for an operator](docs/screenshots/chat.png)

The operator can read the shipment context, check the TMS or resume the assistant. The web chat sends no WhatsApp messages.

</details>

## How a confirmed change reaches the courier

```mermaid
flowchart LR
    T[TMS sandbox] -->|Poll open and closed NDRs| D[Operations desk]
    D -->|Start outreach| A[LangGraph agent]
    A <--> C[Customer web chat]
    C -->|Request help| H[Human operator]
    H --> D
    A -->|Confirmed action| W[Idempotent write]
    W --> T
    T -->|Read back shipment| V[Verify outcome]
    V --> D
    V --> R[Timeline and reports]
```

- **Import.** The poller reads 50 records per page, deduplicates by shipment and retains the latest attempt. Failed scans leave the last complete snapshot available. The default wait between scans is 60 seconds.
- **Decision.** LangGraph tracks language, missing fields, the proposed action and confirmation. Optional OpenRouter assistance uses limited signals. Deterministic checks control what the agent may write.
- **Recovery.** The TMS client limits traffic to 30 requests per minute per key and backs off on transient failures. Retries reuse the same idempotency key. If a response is lost, the desk checks carrier state before crediting a rescue. Unverified changes remain available for review.
- **Safety.** Model inputs exclude raw customer messages, phone numbers and addresses. The application limits diagnostic logging. The operational store still contains shipment and chat data. Use synthetic records and keep credentials out of Git.

![Shipment timeline showing an HTTP 429 on the first read, a successful second attempt and the scheduled shipment status](docs/screenshots/timeline.png)

*Illustrative timeline for the same fictional shipment. A rate-limited read returned HTTP 429. The next attempt succeeded, and the timeline retained both attempts.*

## Reading the results

![Overview showing 2,000 shipments, 22 resolved cases, nine simulated conversations and zero confirmed WhatsApp contacts](docs/screenshots/overview.png)

The screenshot shows **12 rescues + 10 returns = 22 resolved shipments**. The rescue rate is **12 ÷ 2,000 = 0.6%**. These are training records at capture time. The 300-case replay measures agreement with expected actions and answers a different question.

| Metric | How the desk calculates it |
|---|---|
| Contacted | Unique WhatsApp recipients with delivery, read or reply evidence. Simulated chats appear separately. |
| Rescued | Verified reattempts, completed prepaid conversions or deliveries. A scheduled attempt still needs courier delivery confirmation to measure final delivery success. |
| Resolution time | Median elapsed time from failure to a recorded resolution for rows with usable timestamps. |
| COD protected | COD value associated with rescued shipments. Actual collected revenue requires settlement data. |
| Estimated freight avoided | Rescue count multiplied by the configured return cost, ₹185 by default. |

<details>
<summary><strong>See Analytics & Reports</strong></summary>

![Analytics and Reports with COD protected, estimated freight avoided and recovery breakdowns](docs/screenshots/reports.png)

</details>

The [client discovery note](docs/discovery.md) defines four-week targets of **below 24% RTO**, **above 70% successful reattempts** and **under two hours median resolution**. The pilot needs final courier outcomes to establish business impact.

## Run locally

Clone the repo and create a private configuration file in PowerShell.

```powershell
git clone https://github.com/Ashrith04c/Ndr.git
cd Ndr
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Edit `.env` before starting. The [TMS sandbox documentation](https://d2fx6o52qv8n2b.cloudfront.net/) describes tenant creation with `POST /v1/sandbox/tenants`. Use a dedicated training tenant.

| Variable | Purpose |
|---|---|
| `TMS_KEY` | Enables the desk's sandbox feed and shipment actions. Leave blank to explore simulation only. |
| `ENABLE_EVAL` | Set to `true` locally to enable the two evaluator routes. |
| `AGENT_API_KEY` and `AI_MODEL` | Optional OpenRouter credentials and model. Leave the key empty for offline rules. |
| `TMS_SYNC_SECONDS` | Wait between imports. Defaults to 60 seconds. |
| `WHATSAPP_ENABLED` | Leave `false` for the web demo. See [WhatsApp setup](docs/whatsapp.md) for separate provider configuration. |

**Docker Compose** starts the desk, PostgreSQL and Redis.

```powershell
docker compose -p ndr_graph up --build -d
```

Open [the dashboard on port 3182](http://127.0.0.1:3182/). Stop the stack with `docker compose -p ndr_graph down`.

**Windows without Docker** requires Node.js 24 and Python 3.13. Run `.\start.cmd` from the repository root. Leave the terminal open. With database URLs unset, the local desk uses SQLite. Choose one launch method at a time. Port 3181 serves the internal Node process. Port 3182 serves the complete FastAPI dashboard.

## Evaluation API

Set `ENABLE_EVAL=true` in the local `.env` and start or recreate the desk. Both routes accept JSON. Keep the same server process running for the full conversation. The evaluator supplies the tenant key for the selected shipment.

| POST route | Request | Response |
|---|---|---|
| `/api/eval/conversations` | `{"awb":"…","tms_api_key":"…"}` | `{"conversation_id":"…","messages":[{"text":"…"}]}` |
| `/api/eval/conversations/{id}/messages` | `{"text":"…"}` | `{"messages":[{"text":"…"}]}` |

**PowerShell example** — use an open AWB from your own test tenant. The key prompt hides input and keeps the secret out of command history.

```powershell
$base = 'http://127.0.0.1:3182/api/eval/conversations'
$awb = Read-Host 'Open sandbox AWB'
$key = Read-Host 'Sandbox API key' -AsSecureString
$body = @{ awb = $awb; tms_api_key = [System.Net.NetworkCredential]::new('', $key).Password } | ConvertTo-Json
$chat = Invoke-RestMethod -Method Post -Uri $base -ContentType 'application/json' -Body $body
Remove-Variable body, key
$chat.messages.text
$turn = "$base/$($chat.conversation_id)/messages"
$reply = @{ text = 'Tomorrow afternoon' } | ConvertTo-Json
(Invoke-RestMethod -Method Post -Uri $turn -ContentType 'application/json' -Body $reply).messages.text
```

Read the proposal. If the date is invalid, provide an allowed date first. To approve the proposed sandbox write, send `{"text":"yes"}` to the same messages route. Inspect the shipment in that tenant afterward. The hosted Render configuration returns HTTP 404 for these evaluation paths.

## Reproduce the tests

From a Windows checkout after `.\setup.cmd`, run the following commands.

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m rescue.evaluation
npm test
npm run build
```

| Evidence | What it demonstrates |
|---|---|
| [Deterministic replay](reports/offline.json) · [CSV](reports/offline.csv) | 300 of 300 supplied conversations matched. No incorrect or duplicate simulated writes. |
| [AI-assisted replay](reports/ai.json) | 300 of 300 matched with fallback and caching. The recorded run used four provider requests. |
| [Sandbox and safety results](docs/results.md) | Reattempt, address, payment link, RTO and opt-out read-backs. Includes lost responses, repeated confirmations, takeover, masking and restart tests. |
| [Browser checks](tests/ops-check.js) | Run `node tests/ops-check.js` against a running local TMS desk with Chrome installed to check navigation, metrics, date filters and CSV export. |

These results cover the supplied examples and recorded tests. Hidden evaluation conversations and live delivery rates remain unmeasured.

## Scope and limitations

- The hosted demo uses shared sample data and temporary local storage. A service restart can reset chat history. Use Docker Compose for persistent local testing.
- TMS import is automatic while the service is running. Start web outreach manually. Saving an outreach delay in Settings does not schedule new web chats.
- Payment links come from the TMS. The project does not collect money, issue refunds or promise discounts.
- Provider usage is logged in the evaluation reports. End-to-end rupee cost per rescue, per-brand policies and outbound voice calls remain future work.

[Architecture](docs/architecture.md) · [Agent workflow](rescue/graph.py) · [TMS client](rescue/tms.py) · [Metrics](rescue/metrics.py) · [Dashboard](public-demo/app.js)

## Full video demo

**[▶ Watch ReDeliver AI in action](https://media.githubusercontent.com/media/Ashrith04c/Ndr/main/docs/ReDeliver-Full-Demo.mp4)** · 6 minutes · MP4 · 50.8 MiB

Follow a failed delivery through rescheduling, payment options and recovery reports. The second half covers the simulator, Evaluation Lab and sample dashboard.

[![Play the full ReDeliver AI walkthrough](docs/screenshots/booking.png)](https://media.githubusercontent.com/media/Ashrith04c/Ndr/main/docs/ReDeliver-Full-Demo.mp4)

[Download the MP4](https://github.com/Ashrith04c/Ndr/raw/refs/heads/main/docs/ReDeliver-Full-Demo.mp4?download=1) · [Follow the written walkthrough](DEMO.md)
