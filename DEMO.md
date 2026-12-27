# Screenshot demo

Run `npm run demo` with Node 24, then open http://127.0.0.1:3181. This separate service uses reference.sqlite. It leaves the original pilot on port 3180 and its databases alone. To rebuild after changing public-demo sources, run `npm run build:demo` and restart. Run `node demo-test.js` for an in-memory smoke test.

The demo uses the same frontend and request handlers on the local machine and on Sites. The local adapter uses SQLite. The hosted version uses D1. These are separate databases. The 2,000 synthetic sample records initialize on first API request. Local edits persist. Hosted edits are scoped to the visitor cookie. Use fictional data only and never enter real contact or payment details. No courier or WhatsApp messages are sent. Integrations, operator identity and financial projections illustrate the pilot.

## Optional free model

Create a fresh key at https://openrouter.ai/settings/keys. In the project root .env set AGENT_API_KEY to the key and restart the local demo. Never put credentials inside public-demo, the browser, or Git. An unset key keeps the application on local rules. Both local dashboards use OpenRouter for conversational follow-ups. Set AI_MODEL to openrouter/free or a model ending in :free. Restart after changing .env. Only fixed intent hints and a language instruction go to the model. The backend keeps raw messages, customer details, confirmations and shipment changes local. Direct requests, greetings and confirmations use local replies. The AI call has a 3.5 second timeout. Hosted sample conversations continue using local rules. The WABA field is for display and delay preferences do not send messages.

## Deployment

The hosted project contains only public-demo. Access remains owner-only unless publication to anyone with the link is explicitly approved. The Worker handles /api, /api/{AWB}, /sync and /config. The DB binding uses the demo_seed and demo_edits tables. Never point an anonymous demo at the pilot TMS.
