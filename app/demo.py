"""Synthetic, relative-time demonstration. Never contacts the hosted sandbox."""

import random, time
from datetime import datetime, timedelta
from .agent import start, turn, IST, today
from .tms import TMS
from uuid import uuid4

REASONS = [
    "CUSTOMER_NOT_REACHABLE",
    "ADDRESS_ISSUE",
    "COD_NOT_READY",
    "CUSTOMER_REFUSED",
    "FUTURE_DELIVERY_REQUESTED",
]
NAMES = [
    "Aarav Sharma",
    "Priya Nair",
    "Kabir Singh",
    "Meera Iyer",
    "Rohan Verma",
    "Ananya Rao",
    "Arjun Desai",
    "Diya Patel",
    "Aditya Roy",
    "Kavya Reddy",
    "Nikhil Joshi",
    "Isha Shah",
    "Sanjay Kumar",
    "Sara Ali",
    "Sana Khan",
    "Aditi Gupta",
    "Vikram Mehta",
    "Harini Ravi",
    "Riya Sen",
    "Dev Anand",
]
BRANDS = [
    "boAt",
    "Mamaearth",
    "Wakefit",
    "Snitch",
    "Plum",
    "Bewakoof",
    "The Souled Store",
    "Sugar Cosmetics",
    "Bombay Shaving Co",
    "Lenskart Lite",
]
CITIES = [
    "Bengaluru",
    "Mumbai",
    "Delhi",
    "Chennai",
    "Pune",
    "Hyderabad",
    "Patna",
    "Lucknow",
]
ITEMS = [
    "Wireless earbuds",
    "Face wash",
    "Travel pillow",
    "Linen shirt",
    "Moisturizer",
    "Oversized tee",
    "Graphic tee",
    "Lipstick",
    "Shaving kit",
    "Sunglasses",
]


def event(i, name, brand, city, lang, reason, now, amount=None):
    idx = BRANDS.index(brand) if brand in BRANDS else 0
    return dict(
        awb="DLV"
        + str(
            8472910356 + i * 73 if i >= 0 else random.randrange(1000000000, 8000000000)
        ),
        ndr_id=uuid4().hex,
        customer=dict(name=name, preferred_language=lang),
        brand=brand,
        reason_code=reason,
        attempt_no=1 + i % 2,
        attempted_at=datetime.fromtimestamp(now - 360, IST).isoformat(),
        address=dict(city=city),
        payment_mode="COD",
        cod_amount=amount
        or [1499, 599, 899, 1299, 499, 799, 1199, 699, 999, 2199][idx],
        items=[dict(name=ITEMS[idx], qty=1)],
    )


async def seed(store):
    rng = random.Random(7)
    now = time.time()
    for i in range(128):
        reason = REASONS[[0, 1, 2, 4, 3, 0, 1, 2][i]] if i < 8 else rng.choice(REASONS)
        lang = "en" if i < 8 else rng.choice(["en", "hi", "ta", "hinglish"])
        age = [1, 3, 5, 8, 10, 12, 15, 17][i] if i < 8 else rng.randint(20, 1130)
        duration = rng.randrange(2, 23) if i > 7 else 2
        when = now - 60 * (age + duration)
        ev = event(
            i, NAMES[i % len(NAMES)], BRANDS[i % 10], CITIES[i % 8], lang, reason, when
        )
        c = start(ev, now=when)
        if i < 8:
            mode = [
                "active",
                "help",
                "waiting",
                "done",
                "help",
                "active",
                "done",
                "waiting",
            ][i]
        else:
            mode = rng.choices(["done", "help", "waiting", "active"], [73, 16, 0, 11])[
                0
            ]
        if mode == "done":
            slot = "today" if today().weekday() != 6 else "tomorrow"
            txt = {
                "ADDRESS_ISSUE": "House 18, Lake Road, near Central Park, PIN 560038",
                "COD_NOT_READY": "I want to pay online",
                "CUSTOMER_REFUSED": "Please return it",
            }.get(reason, slot + " evening")
            await turn(c, txt, TMS(""))
            await turn(c, "Yes", TMS(""))
        elif mode == "active":
            when_day = (
                "tomorrow" if (today() + timedelta(days=1)).weekday() != 6 else "Monday"
            )
            await turn(
                c,
                f"Sorry, I missed the call. Can you deliver {when_day} instead?",
                TMS(""),
            )
        elif mode == "help":
            await turn(c, "Can I speak to a person about this delivery?", TMS(""))
        else:
            c["created"] = when = now - 60 * age
            c["messages"][0]["at"] = when
            for entry in c["timeline"][1:]:
                entry["at"] = when
        if len(c["messages"]) > 1:
            for j, m in enumerate(c["messages"]):
                m["at"] = when + duration * 60 * j / (len(c["messages"]) - 1)
            for j, t in enumerate(c["timeline"][2:]):
                t["at"] = when + duration * 60 * j / (len(c["timeline"]) - 3)
        c["updated"] = now - 60 * age
        if c["finished"]:
            c["finished"] = c["updated"]
        store.save(c)
