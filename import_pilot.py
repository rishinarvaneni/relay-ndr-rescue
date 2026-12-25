"""Idempotent local import. Do not run concurrently with the web process."""

import os, sys, json
from dotenv import load_dotenv

load_dotenv()
from app.store import Store
from app.agent import start, DEFAULT
from app.tms import digest

if __name__ == "__main__":
    if not os.getenv("OPS_PASSWORD"):
        raise SystemExit("Set OPS_PASSWORD before importing")
    store = Store(os.getenv("DATA_DIR", "data"))
    count = 0
    with open(sys.argv[1], encoding="utf8") as f:
        for line in f:
            event = json.loads(line)
            if digest("", event["ndr_id"]) in store.index:
                continue
            person = digest("", event["customer"].get("phone") or event["awb"])
            store.save(
                start(
                    event,
                    rules=store.rules.get(event["brand"], DEFAULT),
                    source="Pilot",
                    blocked=person in store.suppressed,
                )
            )
            count += 1
    print(count, "local NDRs imported")
