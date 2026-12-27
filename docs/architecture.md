# NDR Rescue architecture

```mermaid
flowchart TD
    Desk[Browser on 3182] --> API[FastAPI]
    API --> Legacy[Existing Node dashboard on 3181]
    Legacy --> Ref[(Existing reference SQLite)]
    Webhook[Signed Meta webhook] --> Inbox[Durable inbox and Redis queue]
    Inbox --> Graph
    Poll[TMS NDR poller and consent gate] --> Graph
    API --> Graph[LangGraph]
    Replay[Offline or assisted evaluation] --> Graph
    Graph --> Safety{Opt-out and takeover}
    Safety --> Router[Failure-specific opening]
    Safety --> NLU[Language, entities, intent, memory]
    NLU --> Hints[Allowlisted signals to OpenRouter]
    Hints --> Schema[Pydantic validation]
    Schema --> Workflow
    NLU --> Workflow[Schedule, address, payment or return]
    Workflow --> Confirm[Validate and request confirmation]
    Confirm --> Gate{Explicit confirmation}
    Gate --> Sim[Simulation journal]
    Gate --> Real[Authenticated sandbox TMS]
    Safety --> Stop[Block contact and call opt-out]
    Graph --> State[(PostgreSQL or local SQLite)]
    State --> Jobs[Reminder clock and handoff]
    Jobs --> Graph
    Graph --> Output[Response, timeline and metrics]
    Output --> API
    Output --> WA[WhatsApp transport]
    Output --> Score[Evaluator compares prediction to gold]
```

## Boundaries

- The local gateway serves the existing interface with two extra views. It uses the original Node process for the seeded dashboard and adapts open chat actions to the graph. A separate overlay stores new graph conversations. The original demo and pilot databases are retained. Legacy standalone Node commands do not run Python.
- The graph runs one event at a time. Persistent snapshots include workflow state, pending actions, reminders and message history. The scheduler checks due timestamps in SQL, plus Redis when configured. Redis handles per-conversation locks, per-key pacing and queue notification. Use a single app instance. The development fallback uses SQLite and process-local locks.
- Simulation and sample replay have no TMS client. A successful simulated operation appends a proposed write to a local journal. It does not contact a courier. Live evaluation requires an explicit tenant key. The evaluator stores credentials in process memory only. Restart an authenticated evaluation after restarting the process.
- The TMS client spaces requests by at least 2.05 seconds per key. An action record is keyed by tenant fingerprint, shipment, event and operation. Retries reuse the same idempotency key. Conflicting bodies are rejected. After lost responses the client checks shipment state and timeline. A write without evidence of success is left for review, and no success is sent.
- The LLM receives language and fixed intent hints, never the raw message, address, name, phone, shipment or gold. The model can propose fields and short wording. Date, PIN, explicit confirmation and write checks run in code. Unseen wording can require clarification. Keep tracing disabled for customer data. The operator desk holds personal data locally. Add access control, managed storage, retention and auditing before any production use.
- Dataset replay passes only shipment metadata and each customer turn into the graph. The comparison routine reads expected fields only after prediction. Replay uses a fixed Monday, 21 December 2026, 10 AM IST, and two clock jumps for silence. Offline PIN coverage uses the shipment feed plus an independently verified sandbox lookup. Model-enabled batch replay caches equivalent sanitized prompts by language, model and signals. This reduces quota usage. Do not interpret cached replay latency as live model latency.

