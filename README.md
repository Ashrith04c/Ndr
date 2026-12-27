# Dellivery NDR Rescue

## Where to edit the dashboard

All servers use the same dashboard files in `public-demo/`. Edit `app.js` for behavior, `style.css` for styling and `index.html` for layout. The simulator and evaluation panels on port 3182 use `ui/lab.ts` and `ui/lab.css`. Generated bundles in `public-demo/dist/` are rebuilt by `npm run build`. For Docker, run `docker compose -p ndr_graph up -d --build desk` after changes.

## Start the upgraded desk

Open this folder in VS Code. Use Node.js 24 and Python 3.13 or 3.14. On Windows run the following from the project root in PowerShell.

```powershell
.\start.cmd
```

Open [the upgraded desk](http://127.0.0.1:3182). The first run installs dependencies, builds the TypeScript lab and Node demo, and creates a local .env only if missing. Stop with Ctrl+C. Keep port 3181 available for the original demo backend. A previous compatible demo on 3181 can also be reused. The original standalone pilot on 3180 is separate. Use **3182** for the LangGraph workflows, Meta integration, simulator and Evaluation Lab.

The default Windows path stores graph sessions in agent.sqlite and the dashboard in reference.sqlite. No paid model or external credentials are needed for synthetic replay. PostgreSQL and Redis are available with Compose.

### Try the workflows

1. Open Chat Simulator. Pick a shipment, edit its reason and language and press Start conversation. The buttons come from current graph state.
2. Send a request, change one field, then confirm. The state pane shows extracted fields and simulated write status. Advance clock twice on a fresh silent conversation to see reminder and handoff. STOP suppresses all replies including manual ones.
3. Choose any sample and load it. Replay step by step or in full. Compare becomes available after the last turn or timeout. Reset starts an independent session. Sample dates use a fixed Monday in IST.
4. Open Evaluation Lab. Run offline, inspect the matrix and expand any row. Download JSON or CSV. Run with AI is optional and calls the configured free provider for eligible inputs. The provider usage counter excludes local computation. Reported USD is provider cost only.
5. Live Conversations on port 3182 shows TMS conversations when a sandbox key is configured. Use Demo chats for local practice. Chat Simulator's separate WhatsApp operations section is for real consented contacts. Use the setup guide before enabling it.

### PostgreSQL and Redis

```powershell
if (!(Test-Path .env)) { Copy-Item .env.example .env }
docker compose -p ndr_graph up --build -d
```

Stop the Windows desk first to avoid a port collision. The Compose app is available on 127.0.0.1:3182. Stop with `docker compose -p ndr_graph down`. Named volumes retain records. Replace the local-only default database password before provisioning a shared environment. Use a URL-safe password. To run only the database services use `docker compose -p ndr_graph up -d postgres redis` and set DATABASE_URL to postgresql://rescue:local-demo-only@127.0.0.1:55439/rescue and REDIS_URL to redis://127.0.0.1:56389/0 in the Windows .env. Keep the desk private and bind to loopback.

### TMS and evaluation contract

Use a key for https://em6eedf3kv.ap-south-1.awsapprunner.com, not a key for the old CloudFront tenant. Set ENABLE_EVAL=true in .env and restart the upgraded desk. POST JSON to the following endpoints on 3182. The examples use placeholders.

```text
POST /api/eval/conversations
{"awb":"shipment_awb","tms_api_key":"sandbox_api_key"}
=> {"conversation_id":"generated_id","messages":[{"text":"..."}]}

POST /api/eval/conversations/{id}/messages
{"text":"Kal shaam ko bhej do"}
=> {"messages":[{"text":"..."}]}

{"text":"STOP"}
=> {"messages":[]}
```

These endpoints make real sandbox writes after confirmation or opt-out. A per-session TMS credential stays in memory and is never returned. Sessions must be authenticated again after a restart. Only the evaluation harness reads gold. The runtime receives no evaluation labels or conversation IDs for classification. Live dispatch uses TMS_KEY separately from credentials submitted to the evaluation endpoints. Never expose these endpoints to the public.

### Testing

Run `.\test.cmd` with Chrome installed and ports 3181 and 3182 free. Set BROWSER_CHANNEL=msedge if needed. The browser test uses an ephemeral database. The optional persistence test runs when TEST_DATABASE_URL and TEST_REDIS_URL point to **test-only** stores. For repeatable individual tests from the virtual environment run `python -m pytest tests -q`, `python -m rescue.evaluation`, `npm run build` and `npm run test:browser`. Use `python -m rescue.evaluation --ai` only with your configured OpenRouter key. The optional sandbox_check.py creates a synthetic NDR and writes a reattempt using .tms-graph-key in a dedicated test tenant. It is excluded from automatic test runs.

- [Architecture and data boundaries](docs/architecture.md)
- [WhatsApp setup and opt-in rules](docs/whatsapp.md)
- [Verification and limitations](docs/results.md)
- [Deterministic evaluation](reports/offline.json) and [AI-assisted evaluation](reports/ai.json)
- [Nine desktop views](reports/visual.png)

## Preserved standalone Node commands

The following notes refer to the earlier independent Node servers. They do not load the Python graph or external delivery channel.


Use Node 24. No package installation required.

## Start the screenshot dashboard

From PowerShell in this folder, run `npm run dev`. This builds the frontend and starts the backend together. Open http://127.0.0.1:3181 and keep the terminal open. Press Ctrl+C in that terminal before restarting. The SQLite experimental warning is informational.

If the port is already in use, open the URL first. A second server cannot use the same port.

## Multilingual replies

Set AGENT_API_KEY and AI_MODEL in .env and restart the local server. Keep secrets out of browser code. Only openrouter/free and model IDs ending in :free are accepted.

Run npm run dev, open Live Conversations, choose an AI Active chat and use the Customer input. Try "I was busy at work", "मैं घर पर नहीं था", or "నేను ఇంట్లో లేను". Replies marked OpenRouter came from the model. Other responses are local, including slot confirmations and fallback after 3.5 seconds. The message appears immediately while a response is prepared. This is a simulator and does not send real WhatsApp messages.

Run npm run test:agent for offline tests or npm run check:ai for three synthetic prompts against the configured provider. Both run with in-memory test data.

## Original pilot and tests

- Run `node server.js` and open http://127.0.0.1:3180 for the local demo.
- Run `node --test test.js` for labeled intent and field extraction, reminder timing, and IST scheduling checks.
- Run `node smoke.js` against a running demo to exercise the frontend functions with a minimal DOM stub and update two waiting sample conversations.
- Stop the demo before running `node server.js --sandbox`. This uses TMS_KEY or the local .tms-key file. Sandbox and demo use separate SQLite files. Never share the key or databases. Keep this prototype on localhost.

Open Live Conversations, choose AI Active, select Schedule Re-attempt and request a slot. Simulate a reply of Yes. Other examples include “Send a UPI link”, “Cancel it”, “STOP”, and “Flat 302, Sector 21, near SBI ATM, pincode 110016”. Use Take over to pause automation and reply manually.

## Scope

Chat is simulated in both modes. The sandbox mode polls open NDRs and writes confirmed actions to the training TMS. STOP blocks further outbound messages immediately, without a farewell. The server retries temporary failures with stable idempotency keys. Check failed writes before manually retrying. The demo validates pincodes against seed data. Historical sample chats and dates are simulated, and untouched demo rows stay frozen. In sandbox mode or after a demo customer reply, one reminder is due after 30 minutes and agent handoff after another 30 minutes.

Local language rules cover the pilot examples. Unrecognized input can require human review. Agent message keyword filtering is best effort. The dashboard estimates message cost at ₹0.50 and counts accepted fixes as rescues. Delivery confirmation, actual spend, chat transport, authentication, and production monitoring remain outside this local demo. Do not expose this service publicly.


## Dashboard

Demo carrier names and the operator profile are illustrative. No third-party courier account is connected. Rescued COD value and estimated avoided freight (INR 185 per rescue) are projections. Scheduled reports save a daily snapshot locally while this browser remains open. The phone field in Settings is informational. Delay affects new sandbox imports. Select eligible rows in NDR Management to start queued outreach or send one overdue reminder.

## Automatic TMS synchronization

Set TMS_KEY in the private .env and restart the desk on port 3182. NDR Management and Shipments open the same TMS sandbox snapshot. The first scan reads open and closed events across all dates. Use the calendar for a narrower range, New for open events first detected in the past 24 hours after the initial baseline, and Closed for shipment outcomes. Switch to Demo data to use simulated conversations. Importing a shipment never initiates outreach or changes a delivery. Customer confirmations in TMS chats can change sandbox shipments. WhatsApp operations use separate consent and configuration.

A scan runs at startup and again TMS_SYNC_SECONDS after each completed or failed scan (default 60 seconds, minimum 15). Sync TMS requests an immediate scan when idle. A scan of 2,000 events needs at least 80 seconds under the sandbox rate limit, plus retries and status lookups. The desktop browser refreshes approximately every 15 seconds while active and idle. The server continues scanning while the browser is closed.

The server validates page order, event counts and repeated IDs before saving a tenant-specific snapshot in PostgreSQL or SQLite. For repeated AWBs the latest attempt time, attempt number and event ID determine the displayed record. A failed import retains the last complete snapshot. Removed records are not counted as rescued. A closed NDR is distinct from a successful delivery. Up to eight closed shipment statuses are read per scan, rotating least recently checked records first. Partial means some details await verification. The previous status is marked stale if a lookup fails.

The local snapshot includes customer name, preferred language, AWB, NDR ID, brand, city, reason, attempt, payment details and timestamps. Phone numbers and street addresses are excluded. Keep dashboard routes private. Use one desk process per tenant. The sync scheduler is local to the process.

Run the failure and recovery tests with `.venv\Scripts\python.exe -m pytest tests/test_feed.py -q`.

## Test a TMS-backed conversation

1. Open NDR Management on port 3182, choose Open and select Trigger AI Outreach beside an eligible sandbox AWB. The desk checks the current shipment status and opens one persistent conversation per NDR event. View Chat reopens it.
2. In Live Conversations, use Customer to type a request such as "tomorrow afternoon". The opening and customer responses are local and no WhatsApp message is sent. Take Over from AI lets the operator reply as Agent. Resume automation returns control to the graph.
3. Review the proposed details. Choose Change to revise them. Confirm or an explicit affirmative customer reply submits the action to the sandbox. STOP is an immediate opt-out and does not need confirmation. Use Chat Simulator for an entirely local practice session.
4. Check TMS write and Read-back in Shipment Context. Use Shipment timeline for workflow events, API attempts and the returned TMS event names and timestamps. Check TMS status repeats the read only. An unverified write needs manual review. Avoid entering a second delivery request to retry.
5. Return to NDR Management and look under Closed after a confirmed reattempt. Other actions may leave an NDR open according to the TMS. Browser chats and separate WhatsApp sessions are independent. Use test shipments only.

## Verification and recovery

Choose Timeline beside an AWB in NDR Management or Shipments, or Shipment timeline inside a TMS chat. The desk fetches the latest carrier history, merges it with saved messages, workflow transitions and recorded API attempts, then orders it by time in IST. If TMS cannot be reached the panel marks cached history as stale. API events include the operation, attempt, response code and result. They omit headers, response bodies and customer data. The desk shows chat text locally to the operator. API attempt history starts when this version is installed.

Every dashboard confirmation saves a pending verification checkpoint before writing. The TMS client reuses the same idempotency key on transport retries and checks for committed changes after a lost response. The desk checks the actual date and slot, all four address components, payment mode and link event, return status or opt-out flag as appropriate. PREPAID_PENDING means the payment link was sent and payment remains outstanding. An address update, pending payment or opt-out can leave the shipment in NDR.

The desk keeps uncertain writes in review and automatically rechecks state after about 45 seconds, then after 60, 120 and 240 seconds if still uncertain. Restarting the desk resumes due checks. These checks do not submit another booking. STOP blocks messaging immediately and has a separate idempotent retry for the opt-out. If automatic verification cannot resolve a write, use Check TMS status in the conversation and inspect the timeline before acting. A carrier rejection or outage before submission can require manual intervention.

## Operations reporting on port 3182

With a TMS key, Overview, Analytics & Reports and AI Agent Performance use the current tenant's saved feed and actual conversation history. The Demo data switch explicitly selects simulated data. All dates is the default. Select a date range to filter by the failed delivery attempt in India time. Active chat and synchronization indicators are global. The browser polls every 15 seconds while visible and preserves drafts and open forms. TMS scans are slower and the last complete snapshot remains visible during each scan. The header shows Syncing, Synced, Partial, Failed or Offline. Hover to see the last import time.

The local API is `GET /tms/metrics`. Optional `start` and `end` use YYYY-MM-DD. The response contains aggregates by brand, city, failure reason and language. CSV exports use the selected range. Daily reports use all dates and are saved locally while the browser is open.

- Each AWB contributes at most one current NDR. A new attempt supersedes older attempts. Reports describe the current snapshot, not an immutable historical ledger.
- Customers contacted counts distinct WhatsApp numbers with delivery/read evidence or an inbound reply. Accepted sends alone do not qualify. Sandbox outreach and simulated replies are separate shipment counts.
- Resolved includes verified rescues and confirmed returns. Rescues include recorded reattempts, corrected addresses, successful prepaid switches and deliveries. A pending payment link, STOP or a write awaiting review does not qualify. Rescue percentage uses all selected NDR shipments as its denominator.
- Resolution time starts at the failed delivery timestamp. The first qualifying TMS event supplies the end time, falling back to a successful desk write timestamp if needed. The median excludes missing or negative intervals and shows the count of timed records.
- Protected COD value sums the COD amount attached to rescued shipments. It is not proof of payment or final delivery. Estimated avoided freight uses the rescued count times RTO_COST_INR, default 185. True net savings require return invoices, delivery and settlement records plus a baseline for returns without intervention.

## M6 safety checks

Run the synthetic provider, injection, multilingual and opt-out tests in PowerShell.

```powershell
.\.venv\Scripts\python.exe -X utf8 -m pytest tests/test_safety.py -q
```

With the local Compose desk running, the following check creates a disposable, randomly named PostgreSQL schema, tests a fresh connection against it and removes only that schema. It uses the current Redis service with synthetic session IDs. External messaging and model calls are disabled and TMS is mocked.

```powershell
Get-Content -Raw -Encoding utf8 tests/verify_safety_storage.py | docker compose -p ndr_graph exec -T desk python -
```

The model receives a language code and fixed delivery concepts only. The graph uses structured provider suggestions, local response templates and a separate confirmation step. Raw provider wording is not displayed. Diagnostic logs omit request URLs, message bodies, provider exception text and credentials. The timeline retains message timestamps and roles. Operators can still read the original conversations and the delivery fields in the private desk. The local application database contains operational personal information. The address must reach TMS for an address update and a recipient number is required by WhatsApp for an authorized send. Test fixtures and evaluation reports are synthetic. Keep the project private and avoid enabling external request tracing or reverse proxy query logging.

STOP takes priority over all other replies. The desk records suppression before attempting the opt-out update. New desk sessions use a fingerprint of the normalized phone number, with AWB suppression as a fallback. Existing phone-based blocks are also checked. Older desk sessions that never stored a phone or fingerprint cannot retroactively be matched to another AWB using only their saved data. The isolated simulator supports STOP within each session.
#   N d r  
 