# WhatsApp Cloud API setup

The project ships with outbound WhatsApp disabled. Never use real customers or production keys in the demo. Use a Meta test phone and a separate sandbox tenant. Do not put secrets into browser forms or source files.

1. Create a Meta developer app with WhatsApp Business messaging, a phone number and a token with messaging permission. Configure the App Secret and a distinct webhook verification string. Check the supported Graph API version for your app. Keep the leading v.
2. Copy .env.example to .env only if .env is missing. Fill WHATSAPP_ACCESS_TOKEN, WHATSAPP_PHONE_NUMBER_ID, WHATSAPP_APP_SECRET, WHATSAPP_VERIFY_TOKEN, WHATSAPP_API_VERSION, WEBHOOK_BASE_URL and TMS_KEY locally. Use the new App Runner sandbox key. The public URL is a deployment setting. The server will not create a tunnel.
3. Obtain approval for the templates below in every enabled locale. Configure the exact template names, plus WA_LANG_EN, WA_LANG_HI, WA_LANG_HINGLISH, WA_LANG_TA and WA_LANG_TE to match approved language codes. Set up approved quick replies on the opening template when needed. A text reply or a template quick reply enters the shared graph.
4. Set WHATSAPP_ENABLED=true and restart. Expose only /webhooks/whatsapp via your HTTPS reverse proxy. Keep every dashboard, lab and evaluation route private. Configure Meta's callback to the WEBHOOK_BASE_URL followed by /webhooks/whatsapp, supply the verification string and subscribe the WhatsApp Business account to messages. Disable logging of webhook query strings at the proxy.
5. Test with a verified test recipient. Set WA_CONSENTED_NUMBERS to a comma-separated allowlist of consented country-code numbers without spaces. Without this allowlist no new outbound shipments are started. Keep evidence of consent separately. Removing a number prevents new starts. STOP creates a persistent block. Never reuse consent from another purpose.
6. Watch the Chat Simulator’s WhatsApp operations section. Select a shipment and take over to send a real operator message. Refresh the session to inspect receipts. A successful Graph API submission means accepted, not delivered. Check the message status webhook. A failed or uncertain outbound submission needs manual review before retrying.

## Template contract

| Setting | Body parameters in order |
|---|---|
| WA_TEMPLATE_MISS | Customer name, brand |
| WA_TEMPLATE_LATER | Customer name |
| WA_TEMPLATE_ADDRESS | Customer name |
| WA_TEMPLATE_CASH | Customer name, amount |
| WA_TEMPLATE_REFUSED | Customer name, brand |
| WA_TEMPLATE_REMINDER | None |
| WA_TEMPLATE_RESUME | None |

The transport uses approved templates for openings and reminders. Outside the customer service window the resume template is used instead of free-form text. In-window messages use up to three reply buttons or a list. The app checks HMAC-SHA256 over the exact webhook bytes. Message IDs deduplicate inbound events. The SQL inbox allows recovery after a service restart, while the outbox prevents automatic duplicate sends after ambiguous network failures. Contact routing allows one active shipment per phone. The configured indicator only means the required local credentials are present. It cannot prove delivery or approval.

See [Meta Cloud API message reference](https://developers.facebook.com/documentation/business-messaging/whatsapp/reference/whatsapp-business-phone-number/message-api) and [interactive message guidance](https://developers.facebook.com/docs/whatsapp/guides/interactive-messages).

