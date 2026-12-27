# Dellivery NDR Rescue | Discovery note

**Decision for the five-day pilot**  
Can multilingual chat reach customers early enough to prevent avoidable returns while keeping the operations desk in control? Test the workflow in the TMS sandbox first. Measure business outcomes over four weeks with pilot brands.

## Current workflow and bottleneck

About 18% of cash-on-delivery (COD) shipments fail on the first attempt. The courier records a non-delivery report (NDR) in the transport management system (TMS). The 40-person Gurugram desk works through a spreadsheet, calls customers and passes delivery changes back to operations. Staff reach about 35% of customers, often after the courier has marked the parcel for return to origin (RTO). Each return costs the brand ₹150–₹200 in freight.

Of 2,000 sample NDRs, 757 involved unreachable customers, 462 address issues and 270 requests for later delivery. Together these account for 74.5% of the sample. Prioritize quick scheduling and address correction. The remaining 266 refusals and 245 cash issues need separate handling.

## Who needs what

- **Customer** — Explain the failure in their language, offer a practical choice and let them decline or stop contact without pressure.
- **Fatima and the NDR desk** — See open cases, the conversation and shipment history together. Take over difficult cases without the bot replying in parallel.
- **Karan and the courier team** — Receive one valid instruction per confirmed change before the next run. Duplicate bookings can penalize couriers.
- **Ritu and pilot brands** — Understand returns, successful redeliveries, time to resolution and cost per rescue before expanding the pilot.

## Pilot scope

Poll open and closed NDRs, match each failure to its shipment and start a WhatsApp-style web chat. Support English, Hindi, Hinglish and Tamil. Ask for explicit confirmation before writing a delivery change. Show the TMS response and verification history in the ops console.

- **Unreachable or later delivery** — Offer morning, afternoon or evening from today through three days ahead, excluding Sundays in India.
- **Wrong address** — Collect house number, street, landmark, city and PIN. Check serviceability, confirm the correction and verify the saved address. Ask separately for a reattempt slot.
- **Cash unavailable** — Offer a prepaid switch. The TMS sends the link. Keep payment pending until the TMS confirms it.
- **Refusal or disputed order** — Clarify once. Respect a firm refusal, confirm RTO and close politely. End abusive conversations politely. After silence, send one reminder and hand off to the desk.

**Outside the pilot** — Production rollout across all 2,000 brands, outbound voice calls, courier routing, payment collection and refund decisions. The web chat demonstrates the interaction. Live customer reach requires a connected delivery channel.

## Four-week scorecard

Group pilot-brand COD shipments by first NDR week and count each shipment once. Compare with the same brands before launch. Confirm the historical RTO denominator with Ritu before comparing rates. Report open cases separately and revisit cohorts after final delivery outcomes arrive.

| Measure | Definition | Client target |
|---|---|---|
| Timely outreach | Eligible NDRs with first outreach within 30 minutes of the failed attempt ÷ eligible NDRs | 100% |
| RTO rate | Confirmed returns ÷ shipments in the NDR cohort | From 31% to below 24% |
| Reattempt success | Delivered on the next attempt ÷ completed next attempts | Above 70% |
| Median resolution time | Median elapsed time from failed attempt to verified booking, confirmed payment, delivery or RTO | Under 2 hours |
| Cost per rescue | Chat, model and incremental desk costs ÷ unique verified rescues | Explain costs above ₹10 to finance |

Track delivered messages and customer replies separately from outreach attempts. A verified booking counts as an operational rescue. An address edit alone earns no rescue credit. Use courier delivery events to measure reattempt success. Report missing outcomes and costs as unknown. Sandbox results cannot establish a reduction in real returns.

## Risks and controls

- **Missed events or throttling** — Poll all 50-record pages within 30 requests per minute per key. Back off on failures, preserve the last complete snapshot and flag stale data.
- **Lost write response** — Reuse the same idempotency key and read back the shipment before reporting success. Route unresolved mismatches to the desk.
- **Privacy and consent** — Keep phone numbers and addresses out of model prompts and logs. On STOP, suppress further contact immediately, persist the block and notify the TMS.
- **Misleading promises** — Never offer refunds, discounts, free delivery or guaranteed arrival. Escalate ambiguous requests to a human.

*Sources — Dellivery pilot pack v1.1, client brief, kickoff transcript and 2,000 NDR events. Targets are client goals. Measurement definitions are proposed for pilot review.*
