"""One serial state machine per NDR. Persistence happens before network writes."""

import time, re, os
from datetime import date, datetime, timezone, timedelta
from uuid import uuid4
from .phrases import LANGS, say
from . import nlu
from .tms import TmsError, digest

IST = timezone(timedelta(hours=5, minutes=30))
RESCUES = ["reattempt", "address_update", "prepaid"]
DEFAULT = {"tone": "Friendly", "languages": LANGS, "actions": RESCUES + ["rto"]}
REMINDER = int(os.getenv("REMINDER_MINUTES", "30")) * 60
ESCALATE = int(os.getenv("HANDOFF_MINUTES", "60")) * 60


def today():
    return datetime.now(IST).date()


def valid(d, base):
    return 0 <= (d - base).days <= 3 and d.weekday() != 6


def log(c, label, ts=None):
    now = ts or time.time()
    c["timeline"].append(dict(label=label, at=now))
    c["updated"] = now


def message(c, role, text, ts=None):
    if c["blocked"] and role != "system":
        return
    now = ts or time.time()
    c["messages"].append(dict(role=role, text=text, at=now))
    log(
        c,
        {
            "agent": "Agent replied",
            "customer": "Customer replied",
            "operator": "Operator replied",
            "system": "Opt-out acknowledged",
        }[role],
        now,
    )


def reply(c, key, **args):
    message(c, "agent", say(c, key, **args))


def start(event, key="", rules=DEFAULT, source="Demo", now=None, blocked=False):
    now = now or time.time()
    user = event["customer"]
    lang = user.get("preferred_language") or "en"
    if lang not in rules["languages"]:
        lang = rules["languages"][0]
    c = dict(
        id=uuid4().hex,
        event=event,
        source=source,
        key=key,
        lang=lang,
        created=now,
        updated=now,
        timeline=[],
        messages=[],
        status="Waiting",
        blocked=blocked,
        draft={},
        pending=None,
        confirmed=None,
        result=None,
        finished=None,
        reminded=False,
        replied=False,
        unknown=0,
        decision=None,
        contact=digest(key, user.get("phone") or event["awb"]),
    )
    try:
        attempt = datetime.fromisoformat(
            event["attempted_at"].replace("Z", "+00:00")
        ).timestamp()
    except (ValueError, KeyError):
        attempt = now
    log(c, "Delivery failed", attempt)
    log(c, "NDR received", now)
    if blocked:
        c.update(status="Opted out", result="opt_out", finished=now)
        log(c, "Contact suppressed", now)
        return c
    reason = event["reason_code"]
    intro = (
        say(c, "hello", name=user["name"].split()[0], brand=event["brand"]) + " "
        if rules["tone"] == "Friendly"
        else ""
    )
    message(
        c,
        "agent",
        intro
        + say(
            c,
            reason
            if reason
            in (
                "ADDRESS_ISSUE",
                "CUSTOMER_NOT_REACHABLE",
                "COD_NOT_READY",
                "FUTURE_DELIVERY_REQUESTED",
                "CUSTOMER_REFUSED",
            )
            else "redirect",
        ),
        now,
    )
    return c


def handoff(c, label="Needs human review", notify=True):
    c.update(status="Needs help", pending=None)
    if notify:
        reply(c, "handoff")
    log(c, label)


def tick(c, now):
    if c["status"] != "Waiting" or c["replied"] or c["blocked"]:
        return False
    if not c["reminded"] and now >= c["created"] + REMINDER:
        c["reminded"] = True
        message(c, "agent", say(c, "reminder"), now)
        log(c, "Reminder sent", now)
        return True
    if c["reminded"] and now >= c["updated"] + ESCALATE:
        c.update(decision="no_reply", status="Needs help")
        log(c, "No response · sent to desk", now)
        return True
    return False


def details(c, action, payload):
    if action == "reattempt":
        return payload["date"] + ", " + say(c, payload["slot"])
    if action == "address_update":
        return ", ".join(payload[k] for k in ("line1", "landmark", "city", "pincode"))
    return ""


async def commit(c, tms, save):
    action, payload = c["confirmed"]
    c["status"] = "Syncing"
    c["batches"] = c.get("batches", 0) + 1
    c["retry_at"] = None
    c["operation"] = action
    log(c, "Submitting " + action.replace("_", " "))
    save(c)
    try:
        if c.pop("simulate_failure", False) and c["source"] == "Demo":
            raise TmsError(503)
        await tms.write(c["event"], action, payload)
    except TmsError as exc:
        log(c, f"TMS error {exc.status}")
        c.update(error_code=exc.status, failed_at=time.time())
        if exc.status in (408, 429) or exc.status >= 500:
            c["retry_at"] = time.time() + min(900, 60 * 2 ** min(c["batches"] - 1, 4))
            if not c.get("warned") and not c["blocked"]:
                reply(c, "pending")
            c["warned"] = True
        else:
            c["confirmed"] = None
            handoff(c, "TMS rejected update", not c["blocked"])
        save(c)
        return
    if c.get("error_code"):
        c["recovered_at"] = time.time()
    c.update(
        status="Opted out" if action == "opt_out" else "Resolved",
        result=action,
        outcome=payload,
        confirmed=None,
        finished=time.time(),
        pending=None,
    )
    log(
        c,
        ("Simulated TMS" if not c["key"] else "TMS") + " · " + action.replace("_", " "),
    )
    if action == "opt_out":
        message(c, "system", say(c, "done_opt_out"))
    else:
        reply(c, "done_" + action, details=details(c, action, payload))
    save(c)


async def turn(c, raw, tms, save=lambda c: None, rules=DEFAULT, base=None):
    text = nlu.normalize(raw)
    base = base or today()
    if c["blocked"]:
        return
    stop = bool(re.search(nlu.STOP, text))
    if not stop and c["status"] in ("Resolved", "Closed", "Syncing"):
        return
    c["replied"] = True
    message(c, "customer", raw)
    lang = nlu.language(text, c["lang"])
    if lang in rules["languages"]:
        c["lang"] = lang
    if stop:
        c.update(
            blocked=True, confirmed=["opt_out", {}], decision="opt_out", pending=None
        )
        return await commit(c, tms, save)
    if c["status"] in ("Human", "Needs help"):
        return
    if lang not in rules["languages"]:
        return handoff(c, "Language outside brand policy")
    if re.search(nlu.ABUSE, text):
        c.update(
            status="Closed",
            decision="close_politely",
            result="close_politely",
            finished=time.time(),
            pending=None,
        )
        return reply(c, "close_politely")
    if re.search(nlu.AGENT, text):
        return handoff(c, "Customer requested an operator")
    if re.search(nlu.PROMISE, text):
        c.update(decision="no_promise", pending=None)
        return reply(c, "no_promise")
    if c["pending"] and re.match(nlu.YES, text):
        action, payload = c["pending"]
        if action not in rules["actions"]:
            return handoff(c, "Action restricted by brand")
        if action == "reattempt" and not valid(
            date.fromisoformat(payload["date"]), base
        ):
            c.update(pending=None, draft={})
            return reply(c, "invalid")
        c.update(confirmed=c["pending"], pending=None, decision=action)
        log(c, "Customer confirmed")
        return await commit(c, tms, save)
    if re.match(nlu.NO, text) or re.search(
        r"don'?t cancel|do not cancel|cancel mat|don'?t return|do not return|don'?t want to (?:cancel|return|pay)|not online|नहीं करना",
        text,
    ):
        c.update(pending=None, draft={}, decision="redirect")
        return reply(c, "redirect")
    pending = c["pending"]
    c["pending"] = None
    draft = c["draft"]
    schedule = nlu.schedule_clause(text)
    d = nlu.day(schedule, base)
    slot = nlu.slot(schedule)
    reason = c["event"]["reason_code"]
    if re.search(
        r"not (?:tomorrow|today|this morning)|कल नहीं|நாளை வேண்டாம்|\b(?:do not|don.t) (?:pay|switch|reschedule|send)|रद्द मत|रद्द नहीं|cancel nahi|ரத்து செய்ய வேண்டாம்",
        schedule,
    ):
        c.update(draft={}, decision="redirect")
        return reply(c, "redirect")
    if re.search(nlu.OFFTOPIC, text):
        action = "redirect"
    elif re.search(nlu.RETURN, text):
        action = "rto"
    elif re.search(nlu.PREPAY, text):
        action = "prepaid"
    elif (d or slot) and not re.search(nlu.ADDRESS, text):
        action = "reattempt"
    elif (
        re.search(nlu.ADDRESS, text)
        or draft.get("action") == "address_update"
        or (reason == "ADDRESS_ISSUE" and re.search(r"\d", text))
    ):
        action = "address_update"
    elif re.match(nlu.YES, text) and not pending:
        action = "prepaid" if reason == "COD_NOT_READY" else "reattempt"
    else:
        action = nlu.predict(text)
    c["decision"] = action
    if action == "redirect":
        c["unknown"] += 1
        if c["unknown"] >= 3:
            return handoff(c, "Unclear customer request")
        return reply(c, "redirect")
    if action not in rules["actions"]:
        return handoff(c, "Manual review required")
    c["unknown"] = 0
    if action != draft.get("action"):
        draft = c["draft"] = {"action": action, "fields": {}}
    fields = draft["fields"]
    if action == "reattempt":
        if slot:
            fields["slot"] = slot
        if d:
            fields["date"] = d.isoformat()
        if "date" not in fields:
            return reply(c, "askday")
        if not valid(date.fromisoformat(fields["date"]), base):
            fields.pop("date")
            return reply(c, "invalid")
        if not fields.get("slot"):
            return reply(c, "askslot")
        fields["note"] = "Customer confirmed via delivery chat"
    elif action == "address_update":
        if re.match(nlu.YES, text):
            return reply(
                c,
                next(
                    (k for k in ("line1", "landmark", "pincode") if not fields.get(k)),
                    "redirect",
                ),
            )
        fields = draft["fields"] = nlu.address(raw, fields)
        pin = fields.get("pincode")
        if pin:
            try:
                ok = bool(re.fullmatch("[1-9][0-9]{5}", pin)) and await tms.serviceable(
                    pin
                )
            except TmsError:
                return handoff(c, "PIN check unavailable")
            if not ok:
                fields.pop("pincode")
                log(c, "PIN rejected")
                return reply(c, "badpin")
            log(c, "PIN serviceability checked")
        for field in ("line1", "landmark", "pincode"):
            if not fields.get(field):
                return reply(c, field)
        fields["city"] = c["event"]["address"]["city"]
    elif action == "prepaid":
        fields = {"mode": "prepaid"}
    elif action == "rto":
        fields = {"reason": "Customer confirmed return"}
    c["pending"] = [action, fields.copy()]
    log(c, "Confirmation requested")
    reply(c, action, details=details(c, action, fields))
