"""Async adapter. All callers, including the poller, share one budget per tenant."""

import asyncio, time, random, os
from collections import defaultdict, deque
from hashlib import sha256
import httpx

BASE = os.getenv("TMS_BASE_URL", "https://d2fx6o52qv8n2b.cloudfront.net").rstrip("/")


def digest(*xs):
    return sha256("|".join(xs).encode()).hexdigest()


class TmsError(Exception):
    def __init__(self, status):
        self.status = status
        super().__init__(f"TMS {status}")


class Window:
    def __init__(self):
        self.history = deque()
        self.lock = asyncio.Lock()
        self.pause = 0

    async def acquire(self, poll):
        async with self.lock:
            while True:
                now = time.monotonic()
                while self.history and self.history[0] + 60.1 <= now:
                    self.history.popleft()
                wait = self.pause - now
                if len(self.history) >= (24 if poll else 30):
                    wait = max(wait, self.history[0] + 60.1 - now)
                if wait <= 0:
                    self.history.append(now)
                    return
                if poll:
                    return False
                await asyncio.sleep(wait)


windows = defaultdict(Window)


class TMS:
    def __init__(self, key, transport=None):
        self.key = key
        self.gate = windows[digest(key)]
        self.transport = transport

    async def request(self, path, data=None, idem=None, poll=False):
        headers = {"Authorization": "Bearer " + self.key}
        if idem:
            headers["Idempotency-Key"] = idem
        async with httpx.AsyncClient(
            base_url=BASE + "/v1/", headers=headers, timeout=8, transport=self.transport
        ) as client:
            for attempt in range(5):
                while await self.gate.acquire(poll) is False:
                    await asyncio.sleep(2)
                status = 503
                try:
                    response = await client.request(
                        "GET" if data is None else "POST", path, json=data
                    )
                    status = response.status_code
                    if response.is_success:
                        return response.json() if response.content else {}
                    if status == 429:
                        try:
                            delay = float(response.headers.get("retry-after", "2"))
                        except ValueError:
                            delay = 2
                        self.gate.pause = max(self.gate.pause, time.monotonic() + delay)
                    elif status < 500 and status != 408:
                        raise TmsError(status)
                except (httpx.TransportError, ValueError):
                    status = 503
                if attempt < 4:
                    await asyncio.sleep(0.25 * 2**attempt + random.uniform(0, 0.2))
            raise TmsError(status)

    async def pages(self, awb=None):
        page = 1
        while page:
            result = await self.request(
                f"ndr?status=open&page={page}&per_page=50"
                + (f"&awb={awb}" if awb else ""),
                poll=not awb,
            )
            yield result["data"]
            page = result.get("next_page")

    async def find(self, awb):
        async for rows in self.pages(awb):
            for row in rows:
                if row["awb"] == awb:
                    return row
            break
        raise TmsError(404)

    async def serviceable(self, pin):
        if not self.key:
            return pin[:3] in {
                "110",
                "400",
                "411",
                "560",
                "600",
                "641",
                "226",
                "800",
                "302",
                "500",
            } and not pin.endswith("000")
        try:
            return (await self.request("pincodes/" + pin)).get("serviceable") is True
        except TmsError as e:
            if e.status in (400, 404, 422):
                return False
            raise

    async def write(self, event, action, payload):
        if not self.key:
            return {"simulated": True}
        route = {
            "address_update": "address",
            "opt_out": "opt-out",
            "prepaid": "payment-mode",
        }.get(action, action)
        idem = digest("relay-v1", event["ndr_id"], event["awb"], route)
        return await self.request(
            "shipments/" + event["awb"] + "/" + route, payload, idem
        )
