# Relay · Dellivery NDR Rescue

[Live demo](https://relay-ndr-rescue-t67e.onrender.com) · [Interview practice](docs/interview.md) · [Source](https://github.com/rishinarvaneni/relay-ndr-rescue)

Relay opens a WhatsApp-style web chat for failed deliveries. Customers can change a slot, correct an address, request prepaid payment, confirm a return or opt out. The operations desk can review each event and take over.

![Synthetic rescue inbox](docs/inbox.png)

[Discovery](docs/discovery.md) · [Architecture and data model](ARCHITECTURE.md) · [Demo and three-line submission draft](docs/walkthrough.md)

## Explore the public demo

No login is needed. Each browser receives a separate synthetic workspace. Open the customer view in another tab in the same browser. Use **Recovery → Simulate failure** to exercise the pending write queue, or select a language and choose **Simulate no reply** for the voice preview. No real calls or TMS writes are made by the demo. Evaluation hooks are isolated and use the sandbox key supplied with each start request.

The demo runs on Render Free in Singapore. [Render documents the free service lifecycle](https://render.com/docs/free). An idle instance can sleep after 15 minutes and take around a minute to restart. Local files are lost on restarts and redeploys. The public demo keeps up to 32 active browser sessions in memory. A separate private Render Key Value cache can recover encrypted demo snapshots for up to two hours after activity and evaluation snapshots for 24 hours after an update. A cache restart or eviction can lose snapshots. Avoid sensitive data. For persistent pilot use, run the single-worker container with a persistent /data volume and authenticated access.

![RTO trend and interactive freight estimate](docs/analytics.png)

[Live checks](https://github.com/rishinarvaneni/relay-ndr-rescue/actions/workflows/live-check.yml) test the deployed UI, health endpoint and both evaluation routes on a five-minute schedule through 31 January 2027 UTC. Requests use empty evaluation inputs to check validation without TMS writes. GitHub can delay or drop runs, so the app may still have a cold start. Scheduled work pauses while asleep. The checks disable themselves after the judging window.

## Quick start

On macOS, run `./start.command` from the project directory. It opens [the local desk](http://127.0.0.1:8765). The launcher uses uv if available, otherwise Python 3.11+ is required. Install Node 20.19+ or 22 with npm. After editing the frontend, rebuild with `npm --prefix web run build`.

For a fresh checkout on macOS or Linux, use Python 3.13 and Node 22.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
cp .env.example .env
uvicorn app.main:app --port 8765 --no-access-log
```

The default workspace has **128 synthetic cases**, relative timestamps, local PIN checks and simulated writes. No login or API key is needed. Use fictional inputs. Click **New case** and **Open customer chat** to test both sides. The desk can also simulate customer replies on local cases. **Take over** pauses automation and lets the operator write. **Resume agent** returns control. Confirming a fresh proposal is required for an automated write.

Use a different DATA_DIR for each mode. A new empty directory starts a fresh workspace. Keep the key file and database together. Do not commit or upload either. The operator login is `ops` and the password is the configured OPS_PASSWORD when authentication is enabled.

## Access and recovery

Set OPS_PASSWORD to enable HTTP Basic authentication behind HTTPS. Use distinct private passwords. Restricted accounts are disabled until their corresponding variables are configured. The public demo uses its own isolated workspace per browser.

| User | Environment variable | Access |
| --- | --- | --- |
| ops | OPS_PASSWORD | Desk, manual retry, brand policies, simulations in demo mode |
| operator | OPERATOR_PASSWORD | Desk, takeover, replies and recovery monitoring |
| viewer | VIEWER_PASSWORD | Analytics and de-identified cohort rows only |

A chat link grants customer access independently of the desk role. Protect it like an invitation. The Recovery page records failed submission cycles, the most recent HTTP code and next retry. A cycle may include up to five transport attempts. The retry button is available to administrators only while an authorized operation remains pending. Permanent errors require human review. The RTO chart uses confirmed returns divided by all cases in a creation-time cohort. Incomplete cohorts can understate return rates. The savings slider multiplies rescue actions by the assumed incremental prevention fraction and ₹150–₹200 freight, then deducts outbound message costs.

## Optional voice fallback

The default VOICE_MODE=preview shows a script and browser playback when supported. A simulated call is available under Recovery. Use VOICE_MODE=off to disable it. For an approved sandbox phone test, set VOICE_MODE=twilio, TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM and VOICE_CONSENTED_NUMBERS in private runtime settings. Use E.164 numbers and a comma-separated allowlist of recipients who agreed to test. Never use the pilot dataset as an allowlist.

Only an allowlisted Sandbox case with no reply and no opt-out can reach the [Twilio Calls API](https://www.twilio.com/docs/voice/api/call-resource). The script contains no address, name or payment request. The provider receives the phone numbers and a static localized script. The request is reserved before dialing. An uncertain response is left for review to avoid placing a second call. Check the provider console for actual delivery and charges. No paid calls were made during development.

## TMS and pilot data

* For the [hosted sandbox](https://d2fx6o52qv8n2b.cloudfront.net/), create an isolated tenant with the documented POST /v1/sandbox/tenants request. Store its api_key as TMS_API_KEY in .env, set a private OPS_PASSWORD and use a new DATA_DIR. Restart the server. The feed polls 50 events per page and leaves capacity for interactive writes. Use the customer chat link for sandbox replies. The sandbox handles payment links.
* To replay the local file without sending TMS writes, stop the server, set OPS_PASSWORD and a fresh DATA_DIR in .env and leave TMS_API_KEY blank. Run `python import_pilot.py /path/to/ndr_events.jsonl`, then restart the server. The importer deduplicates by NDR ID. The pilot files contain personal fields and are deliberately excluded.
* In local mode a six-digit PIN is accepted only for a supported pilot prefix and a nonzero final block. In hosted mode the sandbox serviceability endpoint decides. The city stays as recorded on the shipment. Review cross-city moves manually.
* Set REMINDER_MINUTES and HANDOFF_MINUTES to tune the first reminder and subsequent desk escalation. The worker wakes every ten seconds. No automated follow-up is sent after a customer reply. STOP suppresses future chat outreach for the same tenant and contact.
* Information about the rate window, retry strategy, language routing and access boundaries is in [ARCHITECTURE.md](ARCHITECTURE.md).

## Evaluation hooks

Set ENABLE_EVAL=true before starting the server to register both required endpoints. Leave the default false outside the judging sandbox. Use an independent evaluation tenant. No global polling credential is required to run these hooks. Evaluation cases are private to their random conversation ID and excluded from desk metrics.

```http
POST /api/eval/conversations
Content-Type: application/json

{"awb":"<open sandbox AWB>","tms_api_key":"<sandbox tenant key>"}
```

Returns `{"conversation_id":"…","messages":[{"text":"…"}]}`.

```http
POST /api/eval/conversations/{id}/messages
Content-Type: application/json

{"text":"Please deliver tomorrow morning"}
```

Returns `{"messages":[{"text":"…"}]}` after processing. Send a second message with the customer's confirmation. An opted-out or completed chat can return an empty messages list. A transport failure after the retry budget results in an unconfirmed pending update and durable recovery. Use a valid Indian date from today through three days ahead, excluding Sundays.

## Verification

```bash
python -m pytest -q
python evaluate.py /path/to/sample_conversations.jsonl
```

The implementation run passed 63 automated tests, including loss of the first successful response, duplicate confirmation, crash recovery, 429, 500, pagination, the request window, restricted actions, Sunday dates, handoff and opt-out. Browser checks covered desktop and mobile layouts, simulated replies and a second customer window. Live sandbox checks verified the five write routes, serviceable and unserviceable PINs, authenticated polling and both evaluation hooks.

The expanded suite includes 32 additional phrasings in four languages, four mixed-time corrections, isolation and role checks, masking, recovery and a mocked voice provider.

The offline replay matched **300 of 300** provided samples, including 55 address changes, 97 reattempts and 31 prepaid requests. The harness uses Monday 21 December 2026 as the reference date to keep both relative days legal. It inspects recorded actions, structured fields, rejected PINs and reminder behavior. The samples guided development. This is a regression result, not a held-out estimate. Outcomes do not establish successful delivery.

The replay recorded 820 outbound messages and 183 rescue actions. At an assumed ₹0.25 per message, estimated messaging cost is ₹1.12 per rescue. Change MESSAGE_COST_INR for dashboard calculations. Excludes staff, hosting and carrier fees. Contacted counts a recorded opening message. Resolved counts accepted rescue and RTO actions. Rescue rate divides rescue actions by cases in the selected creation window. Median resolution runs from opening to accepted write. Sparkline buckets summarize case creation cohorts.

## Deploy

Use a persistent single-instance container host with HTTPS. Build from the project root.

```bash
docker build -t relay .
docker run --rm -p 8000:8000 -v relay-data:/data -e ENABLE_EVAL=true relay
```

Optional recovery uses RECOVERY_URL for a private Redis-compatible cache plus a stable Fernet DATA_KEY in runtime settings. Leave RECOVERY_URL unset for local SQLite only. The public deployment uses these settings directly on Render. The example render.yaml deploys a standalone web service without provisioning a cache.

The container honors PORT, defaulting to 8000. Mount a persistent writable volume at /data for UID 10001. Supply a stable Fernet DATA_KEY via a secret manager or preserve the automatically generated file there. Check GET /health and the unauthenticated synthetic demo in an incognito window. Do not mix real data into an open demo. Protect requests with proxy rate limits, disable body and URL logs and keep the instance awake for scheduled jobs. The public demo uses ISOLATE_DEMO=true and ENABLE_EVAL=true. Contest submission is separate.

## Feature status and limitations

The desk, agent, customer web chat, polling, TMS writes, multilingual templates, PIN checks, reminders, evaluation harness and brand controls are implemented. English, Hindi, Hinglish and Tamil are supported. Free-form input outside the local classifier's coverage can require human review. The public simulation uses web chat and voice preview. Native WhatsApp messaging and customer identity verification are outside the pilot. A confirmed prepaid request is not proof of payment. A confirmed reattempt is not proof of final delivery. Production needs a verified channel, retention controls, stronger operator authentication, and a final scan feed.

## AI usage log

OpenAI Codex inspected the supplied screenshots and pilot material, authored the frontend, backend, tests and documentation, and ran replay, browser and isolated sandbox checks. At runtime, deterministic checks, character retrieval and a small multilingual logistic classifier run locally. The model fits hand-authored examples on first use and never trains on customer chats. Common phone, email, AWB and address patterns are masked before classification. This filter cannot identify every possible personal detail. There are no third-party model calls, prompt logs, or paid AI credentials. The operator message filter is a phrase guard and requires human supervision.
