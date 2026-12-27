# Verification record

All replay results below are from the supplied 300 scenarios. This is a regression set, not a held-out measure of real-customer performance.

| Check | Result |
|---|---|
| Original JavaScript suite | Passed from test.cmd |
| Python workflow, scheduler, API and transport suite | 44 passed with PostgreSQL and Redis enabled. The Windows default test.cmd run passed 43 and skipped the optional database integration case. |
| Production TypeScript and Node build | Passed |
| Browser | Playwright in headless Chrome passed all nine desktop views, a Hindi message in Live Conversations, simulator replay, result comparison, the full offline report and the mobile navigation check. See reports/visual.png, page-0 through page-8 and mobile.png. |
| TMS sandbox | Verified PIN 110016 independently. Created one synthetic NDR in a dedicated tenant, confirmed a reattempt, invoked duplicate protection and observed REATTEMPT_SCHEDULED and two timeline entries. See the subsequent dashboard verification below for all five actions. |
| WhatsApp | Webhook verification, signatures, duplicate ingestion, template, interactive reply and read receipt exercised with mock transport. No live WhatsApp messages sent. |
| PostgreSQL and Redis | Local compose services verified with insert, read, queue, restart, reminder, handoff and removal of scheduled work. |

## Replay results

| Measure | Offline | AI-assisted batch |
|---|---:|---:|
| Correct actions | 300/300 | 300/300 |
| Exact structured outcomes | 300/300 | 300/300 |
| Dates and slots | 97/97 | 97/97 |
| Addresses | 55/55 | 55/55 |
| Invalid PIN corrections | 11/11 | 11/11 |
| Opt-outs with no outgoing reply | 15/15 | 15/15 |
| Silent cases | 21/21 | 21/21 |
| Incorrect / duplicate simulated writes | 0 / 0 | 0 / 0 |
| Provider tokens | 0 | 1,599 |
| Provider-reported cost | USD 0 | USD 0 |

The model-assisted batch used four successful free-model calls and 93 cache hits. Generated wording was accepted in 31 turns. Other turns used the deterministic fallback. The model did not independently solve 300 cases. Timings in reports include local processing, simulated writes and cache hits. Real network latency and courier outcomes are separate. No operational cost savings or delivery completion claims are made.

Additional test coverage includes Sunday, past and out-of-range dates, slot-first conversations, multi-turn address corrections, refusal reversal, ambiguous confirmation, explicit opt-out mixed with abuse, language switching, and replay after a simulated restart. All five failure reasons were exercised in English, Hindi, Hinglish, Tamil and Telugu through confirmed simulated redelivery.

## TMS feed verification

The automatic feed was checked against the configured sandbox using read-only requests. At verification time the local desk showed 1,999 open and two closed shipments with 2,001 distinct AWBs. Both closed shipment statuses were read back. A second scan started automatically. Headless Chrome verified equal counts on NDR Management and Shipments, search by AWB, reason filtering, pagination, the Closed tab and switching to the demo and back.

The Python suite passed 56 tests with one optional PostgreSQL and Redis integration case skipped in this run. The running dashboard used PostgreSQL and Redis. The new feed tests in tests/test_feed.py simulate new attempts, repeated pages, truncated pages, inconsistent totals, invalid cursors, changed shipment states, database failures, throttling, timeouts, partial status checks, restart recovery and concurrent refresh requests. No production customer or shipment actions were performed.

## TMS dashboard conversation check

A synthetic sandbox NDR was created for Desk Workflow Test. Chrome selected the matching AWB, triggered outreach, took over and resumed automation, then entered an afternoon request. The dashboard showed no write before confirmation. After confirmation the shipment API returned REATTEMPT_SCHEDULED and a two-event TMS timeline. The closed record reopened the persisted conversation. This was a real training-sandbox update with simulated customer input. No message was sent through WhatsApp.

The expanded Python suite passed 63 tests, with one optional database integration test skipped. This earlier run checked address correction with PIN verification, prepaid conversion, RTO and opt-out with mock transports. The follow-up below used the live training sandbox. Tests also cover repeated outreach, stale confirmation, changed TMS state, cross-tenant isolation, operator takeover and blocking invalid PINs.

## Additional multilingual and ambiguous-response checks

The 80 independently authored tests in tests/test_conversations.py passed. They cover all 20 directional language pairs across English, Hinglish, Hindi, Tamil and Telugu, mixed-language changes, hesitation, questions, competing dates and slots, withdrawals, reversal of a return request, button language retention, and STOP. The cases are development regression tests, not the judges' hidden set. They run without model calls or external writes.

The full Python run passed 143 tests and skipped the optional database integration test. The 300 supplied offline samples still matched their expected structured outcomes. A separate check through the running simulator on port 3182 used all five languages. After a hesitation, an isolated Yes made no write. The corrected afternoon slot was recorded once as a simulated write after explicit confirmation.

Run just these cases using `.\.venv\Scripts\python.exe -m pytest tests/test_conversations.py -q`.

## Dashboard write-back and recovery verification

Four new synthetic shipments were confirmed through the running local desk API, with STOP immediate. The earlier browser reattempt was included in the subsequent read-back check. All five passed comparison against the training sandbox. Each returned two TMS events. No WhatsApp dispatch was enabled.

| Action | Sandbox evidence |
|---|---|
| Reattempt | REATTEMPT_SCHEDULED with matching date and slot |
| Address correction | ADDRESS_UPDATED with matching street, landmark, city and PIN. Shipment remained NDR. |
| Switch to prepaid | PAYMENT_LINK_SENT and PREPAID_PENDING. Payment collection was not tested. |
| Return | RTO_CONFIRMED |
| STOP | CUSTOMER_OPTED_OUT and opted_out true. Shipment remained NDR. |

Headless Chrome opened the prepaid shipment timeline from the NDR list and Live Conversations. Both showed the combined history. The test confirmed the pending payment label. API attempt history is available from installation onward.

The final isolated Python run passed 158 tests with the optional database test skipped. The JavaScript tests passed 3/3 and the frontend build passed. Mock transport tests exercised HTTP 403, 429, 503, lost acknowledgements, stale and incomplete data, mismatched AWBs, repeated and competing confirmations, restart after commit, bounded read retries, manual reconciliation and silent STOP. Live network outages were not induced. See tests/test_desk_chat.py and tests/test_graph.py.

## Operations console and TMS metrics

The current sandbox was checked through the metrics API and headless Chrome. The final snapshot had 2,006 distinct shipments, 8 resolved (6 rescues and 2 returns), 0.30% rescued, 8 timed outcomes and a median of 22,416 seconds. Protected COD value was INR 4,744. The projection at INR 185 per rescue was INR 1,110. Actual savings and collected revenue are not verified. There were 9 simulated conversation starts, 8 simulated responses and zero confirmed WhatsApp contacts. Pending payment links were excluded.

The full Python suite passed 162 tests and skipped the optional database integration case. Chrome verified all nine views, cross-page count consistency, scheduled UI refresh preserving an unsent chat draft, date filtering and a CSV download. Run node tests/ops-check.js against a running local desk to repeat the view, count, date and export checks.

## M6 safety verification

The 69 checks in tests/test_safety.py passed. They cover captured model request bodies in five languages and two prompt modes, provider failures, application and API audit logs, message-free timeline entries, hostile model replies, prompt injection, multilingual financial promises, normalized STOP variants, prior suppression records, operator takeover and SQLite restart behavior. The full Python suite passed 231 cases including the existing 300-sample replay test. The optional general PostgreSQL integration case was skipped. The frontend build, three JavaScript unit tests and mocked multilingual Node agent checks passed.

The separate PostgreSQL and Redis safety check passed in an isolated schema. STOP removed the pending reminder and survived a fresh connection, repeated messages and a new AWB with the same normalized number. The running Docker desk also processed a synthetic address, phone number, injected instruction and STOP with model calls disabled. The local container logs returned zero matches for the unique test markers. The model-boundary tests intercepted requests locally. They do not audit third-party infrastructure or guarantee coverage of every possible phrase. No real WhatsApp send or TMS mutation was used for the safety tests.

## Address follow-up

The TMS desk keeps verified address corrections open for a separate slot confirmation. Mock TMS tests covered distinct write keys, stale submissions, restoration, takeover and STOP. The Python run passed 233 tests with one skip, including the 300-conversation standalone replay. Three Node tests passed. A read-only Chrome check verified an existing open corrected shipment, the editable chat, all nine views, report totals, date filters and CSV export. The browser did not submit a booking.
