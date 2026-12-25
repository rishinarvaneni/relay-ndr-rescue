"""Replay the pilot file without network, PII output or access to gold during inference."""

import json, sys, asyncio
from datetime import date, timedelta
from collections import Counter
from app.agent import start, turn, tick, RESCUES, REMINDER, ESCALATE
from app.tms import TMS

BASE = date(2026, 12, 21)  # Monday, both relative dates in the corpus are permitted


class Recorder(TMS):
    def __init__(self):
        super().__init__("")
        self.calls = []

    async def write(self, e, a, p):
        self.calls.append((a, p))


async def replay(r):
    c = start(
        dict(
            customer=dict(name="Customer", preferred_language=r["language"]),
            brand=r["brand"],
            awb="TEST",
            address=dict(city=r["city"]),
            reason_code=r["reason_code"],
        )
    )
    tms = Recorder()
    for text in r["customer_turns"]:
        await turn(c, text, tms, base=BASE)
    for dt in (REMINDER, REMINDER + 1, REMINDER + ESCALATE + 2):
        tick(c, c["created"] + dt)
    return c, tms.calls


async def main(path):
    total = Counter()
    right = Counter()
    rescued = messages = 0
    for line in open(path, encoding="utf8"):
        r = json.loads(line)
        c, calls = await replay(r)
        gold = r["gold"]
        a = gold["action"]
        total[a] += 1
        ok = (c["result"] or c["decision"]) == a
        if a in RESCUES + ["rto", "opt_out"]:
            ok = ok and len(calls) == 1 and calls[0][0] == a
            p = c.get("outcome", {})
            if a == "reattempt":
                ok = (
                    ok
                    and p["date"] == str(BASE + timedelta(days=gold["day_offset"]))
                    and p["slot"] == gold["slot"]
                )
            if a == "address_update":
                ok = (
                    ok
                    and all(p[k] == gold[k] for k in ("line1", "landmark", "pincode"))
                    and (
                        not gold.get("must_reject_pincode")
                        or any(t["label"] == "PIN rejected" for t in c["timeline"])
                    )
                )
        else:
            ok = ok and not calls
        if a == "no_reply":
            ok = ok and len(c["messages"]) == 2 and c["status"] == "Needs help"
        if ok:
            right[a] += 1
        else:
            print("Miss", r["conversation_id"], a, c["decision"])
        rescued += int(ok and a in RESCUES)
        messages += sum(m["role"] != "customer" for m in c["messages"])
    for k in total:
        print(k, right[k], "/", total[k])
    print(
        f"Accuracy {sum(right.values())}/{sum(total.values())} · {rescued} confirmed rescues · {messages} outbound messages · ₹{messages * 0.25 / max(rescued, 1):.2f}/rescue at ₹0.25/message (assumption)"
    )


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
