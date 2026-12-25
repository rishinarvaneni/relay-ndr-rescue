# Relay architecture

```mermaid
flowchart LR
  T[Sandbox TMS] -->|Open NDR pages| P[Poller]
  E[Evaluation hooks] -->|Lookup by AWB| T
  E --> A
  P --> A[Case state machine]
  A <--> C[Customer web chat]
  A -->|Unanswered reminder| F[Consent and suppression checks]
  F --> V[Voice preview or allowlisted Twilio call]
  A <--> O[Operations inbox]
  A <--> S[(Encrypted SQLite snapshots)]
  R[Reminder and recovery worker] --> A
  A -->|Confirmed operation| W[Rate limited TMS adapter]
  W -->|Stable Idempotency-Key| T
  T -->|PIN check and acknowledgements| A
```

## Boundaries

One FastAPI process serves the React bundle, JSON endpoints and asynchronous jobs. The browser refreshes the desk every four seconds and chat every 2.5 seconds. A full feed scan uses next_page and runs again after POLL_SECONDS. Deduplication absorbs repeated reads and overlapping pages. A scan of a changing offset-based feed may miss events until the next pass. The AWB lookup for evaluation uses the supplied tenant directly.

## Data model

| Record | Identity and fields |
| --- | --- |
| Case snapshot | Random conversation ID, source, TMS key, original NDR including AWB, customer, items and attempt, language, draft fields, proposal, confirmed operation, status, outcome, timestamps and suppression flag. Stored as a Fernet-encrypted blob. |
| Message | Ordered child of a case with role, text and Unix timestamp. Visible only in the case and its customer view. |
| Timeline entry | Ordered child with event label and timestamp. Contains no raw message text. |
| Brand policy | Brand primary key with greeting style, supported languages and allowed actions. Stored as configuration JSON. |
| Indexes | Rebuilt on startup from snapshots. Tenant plus NDR identifies duplicates. Tenant plus phone identifies suppressed contacts, falling back to AWB for synthetic data. |

## Decisions and failure handling

* The language detector uses script and vocabulary. High-priority rules handle opt-outs, refusal, abuse, unsafe requests and explicit confirmation. The fallback masks contact and address patterns and checks character trigram similarity. Lower-similarity phrases go to a multiclass logistic model trained locally on word and three- and four-character features from hand-authored examples. A score below 0.54 causes abstention. These scores are uncalibrated. Slot and address parsers populate a draft. Messages come from reviewed templates. No customer text enters a hosted model, prompt, telemetry or application log.
* A proposed change is distinct from authorization. A correction replaces the proposal. Before writing, the agent rechecks the brand and date window. The TMS serviceability endpoint checks the PIN before address confirmation. STOP immediately blocks output except the single acknowledgement specified by the sample outcomes.
* A case lock serializes inbound turns, operator actions and retries. The confirmed action and payload are saved atomically before I/O. The adapter derives the same idempotency key from the version, NDR, AWB and operation on every retry. A timeout after success therefore replays the same operation. A crash after acceptance leaves the persisted operation for recovery. Confirmation goes to the customer only after acceptance.
* The shared per-key rolling window permits 30 calls per minute. Background reads yield once 24 calls are consumed. A 429 delays the whole tenant according to Retry-After. Timeouts and server errors get up to five attempts with exponential backoff and jitter. Uncertain writes stay in Syncing and retry after a minute. Subsequent submission cycles back off to a maximum of 15 minutes. The same lock protects an administrator-triggered retry. Permanent rejections go to the desk. Actual one-write semantics depend on TMS idempotency retention.
* One reminder and a later handoff are driven by persisted timestamps. Operator takeover pauses the agent and clears any outstanding proposal. STOP is still recognized. Operator text passes a restricted-promise phrase check, which does not replace supervision.

## Scaling and trust

A single process keeps locking and local rate limits simple. Full encrypted snapshots favor crash recovery over long-history efficiency. Rate windows reset on restart. Run one worker with a persistent volume. For multiple replicas, move case ownership, durable jobs and the limiter into shared transactional services. Add retention policies, signed expiring links, operator SSO and an immutable external audit trail before production. The demo uses bearer-style random chat links. Anyone holding a link can read and reply as that customer. Keep URLs private and disable request-body and URL logging at the proxy. Enable evaluation only in sandbox environments, restrict request rates at the edge, and isolate evaluator and desk tenants.


## Public deployment

The public demo uses a random HTTP-only session cookie, per-session synthetic data and a bounded memory pool. A context variable selects the visitor desk only for non-evaluation API routes. The background worker iterates active desks and the primary store. Evaluation transcripts and credentials are encrypted and excluded from public inboxes. On Render Free SQLite is ephemeral. A separate private Valkey cache stores encrypted snapshots. The app restores evaluation cases at startup and browser sessions on demand, using a hash of the browser token. Evaluation snapshots expire 24 hours after a change. Browser snapshots expire within two hours of last activity. A cache outage leaves the live process running with local state. Eviction or a simultaneous cache and app restart can lose data. Use persistent storage for production.

The scheduled deployment test checks the live app through 31 January 2027. While regular requests reduce idle spin-downs, scheduling delays and service interruptions are possible. The worker checks overdue tasks after startup for recovered evaluation cases and after a returning browser restores its desk. Jobs cannot run while asleep.

With desk authentication enabled, ops administers policies and recovery, operator handles cases, and viewer receives only de-identified analytics rows. Customer links remain bearer capabilities. Voice mode defaults to simulation. The Twilio adapter requires a sandbox shipment, an exact consent list match and configured credentials. Its static prompt omits order information. Uncertain call requests are never automatically redialed.
