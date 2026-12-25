# Discovery note · Dellivery NDR rescue

## Who needs what

The 40-person Gurugram desk works a spreadsheet and calls customers after failed first attempts. About 18% of COD shipments fail the first attempt. Calls reach about 35% of affected customers, often after the courier initiates a return. A return costs a brand ₹150–200 in freight. These figures are pilot assumptions from the client brief. The sample file contains failures only and cannot establish the overall failure rate.

Customers need a short exchange in their language, a clear summary to approve and an easy way to stop. Desk agents need the failure reason, history, outstanding work and a way to intervene. Couriers need a single correct instruction in the TMS. The ops lead needs evidence of completed deliveries and cost, including mistakes and escalations.

## Pilot scope

Poll open NDRs, deduplicate by tenant and event, and open one web chat per shipment failure. Use English when no preference is available, then switch on customer language cues. Handle unreachable, future delivery, wrong address, refused and COD-not-ready cases. Collect a day and slot, a house number with landmark and serviceable PIN, a prepaid request or an explicit return confirmation. Require confirmation after showing the proposed change. Only the TMS requests payment. Send one reminder after 30 minutes of silence and route to the desk 60 minutes later. Immediately suppress outreach on STOP.

The pilot excludes native WhatsApp delivery, calls, identity verification, payment collection, compensation, address changes across cities and changes to courier routing. Web chat makes both sides observable. Opening a chat does not establish message receipt. Shipping outside the sandbox requires a consented channel and verified customer identity.

## Measurement plan

Compare eligible NDRs for the same brands, language mix and failure reasons, with a randomly assigned manual-desk holdout. Use the first NDR per shipment, a fixed follow-up window and a separate pending bucket. Include opt-outs and nonresponders in the assigned cohort.

| Measure | Definition and decision |
| --- | --- |
| RTO rate | Confirmed returns divided by eligible shipments in a mature cohort. Four-week goal below 24% from the client's 31% baseline. |
| Reattempt success | Delivered on the next run divided by completed reattempts. Target above 70%. Obtain scan outcomes from the courier. |
| Time to resolution | Median time from first chat message to accepted TMS action. Target under two hours. Track unresolved age alongside it. |
| Contact speed | Share of failures with first message recorded within 30 minutes of attempted_at. Target 100% of reachable, eligible customers. Track delayed feed arrivals separately. |
| Cost | Messaging cost divided by confirmed rescue actions. Review above ₹10 and add actual channel, compute and desk costs before scaling. |

The dashboard counts accepted non-return corrections as rescues. The operating decision depends on actual delivery scans, which the pilot does not observe end to end.

## First week and risks

Start with two brands and manual review of the first 50 proposed updates. Check PIN rejection, language changes, false cancellations, STOP leakage, duplicate writes, unanswered queues and retries daily. Review every incorrect booking with the desk and the TMS team. Pause affected actions for any duplicate or post-opt-out message. Compare reply and handoff rates by language before expanding. Reconcile delayed writes using shipment timelines and the same idempotency key. Treat transcripts as sensitive and keep them off external model providers and access logs.
