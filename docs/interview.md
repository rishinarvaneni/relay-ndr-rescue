# Relay interview practice

[Open the demo](https://relay-ndr-rescue-t67e.onrender.com) · [Architecture diagram](../ARCHITECTURE.md) · [Pilot scope](discovery.md)

## A 45-second introduction

“After a failed cash-on-delivery attempt, the desk has a short window to find out what went wrong. Relay opens a conversation in the customer's language. A customer can correct a bad address, approve a new time, request online payment or confirm a return. The agent reads back the proposed change and waits. If the transport system drops its response, Relay retries with the same operation key. Operators can take over at any time. The pilot measures accepted corrections. To prove a reduction in returns, I would join those corrections to final courier scans and compare them with a manual holdout.”

Use your own words. Be ready to explain the implementation and what you personally reviewed.

## Three-minute demonstration

| Time | Show | Point to make |
| --- | --- | --- |
| 0–40 s | Inbox → New case → Customer unreachable. Type “कल शाम को आना” or an available weekday if tomorrow is Sunday. Change the slot, then confirm. | The draft changes before a single write. Dates use Indian local time. |
| 40–75 s | New address case. Send “Flat 14, Lake Road, near City Mall, PIN 999999”, then “560038”. | The first PIN fails. House and landmark survive the correction. Local demo and sandbox PIN checks use different adapters. |
| 75–105 s | Recovery → Simulate failure → Retry now. Open the shipment by AWB. | A temporary 503 leaves an authorized operation pending. Recovery reuses that operation. The simulated failure does not contact a courier. |
| 105–135 s | Recovery → Tamil → Simulate no reply → Play preview. | The accelerated clock shows one reminder and escalation. The preview uses browser voices. No one is called. |
| 135–160 s | Open a waiting case in customer chat, take over in the desk, send STOP from the other tab. | Human and automatic replies stop. |
| 160–180 s | Analytics → select a bar → adjust the avoided-return assumption. | Show how costs change and explain why a scan is needed to verify savings. |

## Questions to rehearse

**A courier got a wrong slot. What do you tell the ops lead?**

“First I’ll hold the affected run and have the desk contact dispatch. I’ll inspect the exact text, date conversion, last proposal, confirmation and TMS timeline. If the error is systematic, I’ll disable reschedules for the brand. I’ll ask dispatch to correct the existing booking and check for similar shipments. Before re-enabling the action I’ll replay the failure, add a regression test and review it with the desk.”

**Why keep language understanding separate from execution?**

The classifier can identify a request without knowing whether a write is valid. Local script detection, intent rules, character similarity and a trained linear model suggest an action. The state machine checks the allowed action, structured data and confirmation. The model has no credentials and cannot invoke TMS tools. A limitation is that complex mixed requests can need a person.

**What if the TMS accepted the write and the process died?**

The encrypted snapshot already contains the exact confirmed payload. On restart the worker replays the operation using the same key derived from NDR, AWB and route. The guarantee depends on the TMS retaining that key. After an unusually long outage, inspect the shipment timeline before any manual correction.

**Why one process? How would you grow it?**

One process shares the lock and rate budget. At larger scale I would partition by tenant and NDR, use a transactional outbox, enforce unique operation IDs in shared storage, lease work and limit per tenant across replicas. I would alert on queue age, stale confirmations and duplicate courier schedules.

**Can you claim 100% accuracy or savings?**

The 300 provided outcomes matched during replay using a fixed Monday. The additional cases are authored regression tests. Neither establishes hidden-set performance. One sample cost calculation is 820 outbound messages × ₹0.25 ÷ 183 rescue actions, or ₹1.12 per action before staff, hosting and calls. To claim savings, estimate incremental deliveries relative to the control group and subtract full costs.

**What would you measure in week one?**

Compare similar brands, reasons, languages and service areas with a randomized manual cohort. Measure contact within 30 minutes, replies, valid proposals, customer corrections, write latency and review load daily. Investigate every duplicate and every post-opt-out contact. Track final RTO and successful reattempt rates on mature cohorts with scan data. Escalate if the median exceeds two hours or unit cost approaches ₹10.

**What did AI contribute?**

Codex produced and tested the app, deployment configuration and documentation from the brief. Runtime predictions use the local model and language rules. The voice preview and scripted telephony path use reviewed text. Keep claims about code review, customer research and live calls limited to what actually happened.
