import os
from dotenv import load_dotenv

load_dotenv()
import asyncio, secrets, statistics, time, re
from contextlib import asynccontextmanager
from collections import defaultdict
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel, Field, SecretStr
from . import agent, demo, nlu, voice
from .store import Store
from .visitors import Workspaces
from .tms import TMS, TmsError, digest


def enabled(key):
    return os.getenv(key, "").lower() in ("true", "1", "yes")


KEY = os.getenv("TMS_API_KEY", "")
PASSWORD = os.getenv("OPS_PASSWORD", "")
COST = float(os.getenv("MESSAGE_COST_INR", "0.25"))
locks = defaultdict(asyncio.Lock)
sync = "Demo"
store = None


def ingest(event, key, source):
    existing = store.index.get(digest(key, event["ndr_id"]))
    if existing:
        return store.cases[existing]
    person = digest(key, event["customer"].get("phone") or event["awb"])
    rules = (
        store.rules.get(event["brand"], agent.DEFAULT)
        if source != "Eval"
        else agent.DEFAULT
    )
    c = agent.start(event, key, rules, source, blocked=person in store.suppressed)
    store.save(c)
    return c


async def poll():
    global sync
    while True:
        try:
            sync = "Syncing"
            async for page in TMS(KEY).pages():
                for event in page:
                    ingest(event, KEY, "Sandbox")
            sync = "Connected"
        except (TmsError, KeyError, ValueError):
            sync = "Retrying"
        await asyncio.sleep(int(os.getenv("POLL_SECONDS", "120")))


async def advance(c, now):
    if c["contact"] in store.suppressed or not agent.tick(c, now):
        return
    store.save(c)
    if c["decision"] == "no_reply":
        await voice.fallback(c, store.save)


async def maintain():
    while True:
        for desk in [store.base] + [d for _, d in list(store.sessions.values())]:
            token = store.context.set(desk)
            try:
                await run_due()
                if desk is not store.base:
                    desk.snapshot()
            finally:
                store.context.reset(token)
        await asyncio.sleep(10)


async def run_due():
    for c in list(store.cases.values()):
        if locks[c["id"]].locked():
            continue
        async with locks[c["id"]]:
            if c["confirmed"] and time.time() >= (c.get("retry_at") or 0):
                await agent.commit(c, TMS(c["key"]), store.save)
            else:
                await advance(c, time.time())


@asynccontextmanager
async def life(app):
    global store, sync
    sync = "Demo"
    if KEY and not PASSWORD:
        raise RuntimeError("Set OPS_PASSWORD before enabling the TMS feed")
    store = Store(os.getenv("DATA_DIR", "data"))
    if not PASSWORD and any(
        c["source"] in ("Sandbox", "Pilot") for c in store.cases.values()
    ):
        raise RuntimeError("Stored feed requires OPS_PASSWORD")
    if not KEY and not any(
        c["source"] in ("Demo", "Pilot") for c in store.cases.values()
    ):
        await demo.seed(store)
    if any(c["source"] == "Pilot" for c in store.cases.values()):
        sync = "Pilot replay"
    if os.getenv("RECOVERY_URL"):
        from .recovery import Recovery

        recovery = Recovery(store.cipher)
        recovery.restore(store)
        store.recovery = recovery
    store = Workspaces(store)
    tasks = [asyncio.create_task(maintain())]
    if KEY:
        tasks.append(asyncio.create_task(poll()))
    try:
        yield
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if store.recovery:
            store.recovery.client.close()
        store.db.close()


app = FastAPI(lifespan=life, docs_url=None, redoc_url=None, openapi_url=None)
auth = HTTPBasic(auto_error=False)


def role(user: HTTPBasicCredentials | None = Depends(auth)):
    if not PASSWORD:
        return "demo"
    passwords = {
        "ops": PASSWORD,
        "operator": os.getenv("OPERATOR_PASSWORD"),
        "viewer": os.getenv("VIEWER_PASSWORD"),
    }
    expected = passwords.get(user.username) if user else None
    if not expected or not secrets.compare_digest(
        user.password.encode(), expected.encode()
    ):
        raise HTTPException(401, "Sign in", headers={"WWW-Authenticate": "Basic"})
    return user.username


def ops(identity=Depends(role)):
    if identity == "viewer":
        raise HTTPException(403, "Operator access required")
    return identity


def admin(identity=Depends(ops)):
    if identity == "operator":
        raise HTTPException(403, "Administrator access required")
    return identity


access = [Depends(ops)]
management = [Depends(admin)]


@app.middleware("http")
async def guard(request: Request, call_next):
    if (
        request.method == "POST"
        and request.headers.get("content-type", "").split(";")[0] != "application/json"
    ):
        return JSONResponse({"detail": "Send JSON"}, 415)
    if int(request.headers.get("content-length", "0") or 0) > 16384:
        return JSONResponse({"detail": "Request too large"}, 413)
    path = request.url.path
    if (
        enabled("ISOLATE_DEMO")
        and not PASSWORD
        and not KEY
        and path.startswith("/api/")
        and not path.startswith("/api/eval/")
    ):
        cookie, desk = await store.visit(request.cookies.get("relay_session"))
        token = store.context.set(desk)
        try:
            if len(desk.cases) > 200 and (
                path == "/api/cases" or path.startswith("/api/simulate/")
            ):
                return JSONResponse({"detail": "Demo case limit reached"}, 429)
            res = await call_next(request)
            desk.snapshot()
            res.set_cookie(
                "relay_session",
                cookie,
                httponly=True,
                samesite="lax",
                secure=request.url.scheme == "https",
            )
        finally:
            store.context.reset(token)
    else:
        res = await call_next(request)
    res.headers["Referrer-Policy"] = "no-referrer"
    res.headers["Cache-Control"] = "no-store"
    res.headers["X-Content-Type-Options"] = "nosniff"
    res.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'"
    )
    return res


@app.exception_handler(RequestValidationError)
async def invalid_body(request, exc):
    return JSONResponse({"detail": "Invalid request fields"}, 422)


@app.exception_handler(TmsError)
async def failed(request, exc):
    return JSONResponse(
        {"detail": "TMS request failed"},
        exc.status if exc.status in (401, 403, 404, 429) else 502,
    )


@app.get("/health")
def health():
    cache = store.base.recovery
    if cache:
        return {"ok": True, "recovery": bool(cache.execute(cache.client.ping))}
    return {"ok": True}


class Begin(BaseModel):
    awb: str = Field(pattern="^[A-Za-z0-9_-]{1,64}$")
    tms_api_key: SecretStr = Field(min_length=1, max_length=512)


class Text(BaseModel):
    text: str = Field(min_length=1, max_length=1000, pattern=r"\S")


class New(BaseModel):
    name: str = Field(min_length=1, max_length=60, pattern=r"\S")
    brand: str = Field(min_length=1, max_length=60)
    city: str = Field(min_length=1, max_length=60)
    lang: Literal["en", "hi", "ta", "hinglish"]
    reason: str
    amount: int = Field(ge=1, le=1000000)


class Policy(BaseModel):
    tone: Literal["Friendly", "Concise"]
    languages: list[Literal["en", "hi", "ta", "hinglish"]] = Field(min_length=1)
    actions: list[Literal["rto", "address_update", "prepaid", "reattempt"]]


def get(cid, eval_only=False):
    c = store.cases.get(cid)
    if not c or (c["source"] == "Eval") != eval_only:
        raise HTTPException(404, "Case not found")
    return c


def answers(c, index):
    return [
        {"text": m["text"]} for m in c["messages"][index:] if m["role"] != "customer"
    ]


async def receive(c, body):
    async with locks[c["id"]]:
        i = len(c["messages"])
        if c["contact"] not in store.suppressed:
            policy = (
                agent.DEFAULT
                if c["source"] == "Eval"
                else store.rules.get(c["event"]["brand"], agent.DEFAULT)
            )
            await agent.turn(c, body.text.strip(), TMS(c["key"]), store.save, policy)
            store.save(c)
            if c["blocked"]:
                for other in list(store.cases.values()):
                    if (
                        other is not c
                        and other["contact"] == c["contact"]
                        and not other["blocked"]
                    ):
                        other.update(blocked=True, status="Opted out", pending=None)
                        agent.log(other, "Contact opted out")
                        store.save(other)
        return {"messages": answers(c, i)}


if enabled("ENABLE_EVAL"):

    @app.post("/api/eval/conversations")
    async def begin(body: Begin):
        key = body.tms_api_key.get_secret_value().strip()
        if not re.fullmatch("[!-~]+", key):
            raise HTTPException(400, "Invalid key")
        async with locks[digest(key, body.awb)]:
            previous = next(
                (
                    c
                    for c in store.cases.values()
                    if c["key"] == key
                    and c["event"]["awb"] == body.awb
                    and c["source"] == "Eval"
                ),
                None,
            )
            c = previous or ingest(await TMS(key).find(body.awb), key, "Eval")
            if c["source"] != "Eval":
                raise HTTPException(409, "Use an isolated evaluation tenant")
            return {
                "conversation_id": c["id"],
                "messages": [] if c["blocked"] else answers(c, 0)[:1],
            }

    @app.post("/api/eval/conversations/{id}/messages")
    async def send(id: str, body: Text):
        return await receive(get(id, True), body)


def summary(c):
    e = c["event"]
    return dict(
        id=c["id"],
        name=e["customer"]["name"],
        brand=e["brand"],
        awb=e["awb"],
        reason=e["reason_code"],
        lang=c["lang"],
        status=c["status"],
        updated=c["updated"],
        result=c["result"],
        source=c["source"],
        replied=c["replied"],
        created=c["created"],
        finished=c["finished"],
    )


def public(c):
    e = c["event"]
    return {
        **summary(c),
        "city": e["address"]["city"],
        "attempt": e["attempt_no"],
        "items": e["items"],
        "payment": e["payment_mode"],
        "amount": e["cod_amount"],
        **{
            k: c[k]
            for k in ("messages", "timeline", "blocked", "pending", "draft", "finished")
        },
    }


def metrics(cases):
    total = len(cases)
    done = [c for c in cases if c["status"] == "Resolved"]
    rescued = sum(c["result"] in agent.RESCUES for c in done)
    outbound = sum(m["role"] != "customer" for c in cases for m in c["messages"])
    times = [(c["finished"] - c["created"]) / 60 for c in done]
    returns = sum(c["result"] == "rto" for c in done)
    return dict(
        return_rate=round(100 * returns / total, 1) if total else None,
        contacted=sum(bool(c["messages"]) for c in cases),
        resolved=len(done),
        rescued=rescued,
        rate=round(rescued * 100 / max(total, 1), 1),
        median=round(statistics.median(times), 1) if times else None,
        cost=round(outbound * COST / rescued, 2) if rescued else None,
        unit=COST,
        outbound=outbound,
        responded=sum(c["replied"] for c in cases),
        rto=sum(c["result"] == "rto" for c in done),
    )


def recovery(c):
    return dict(
        id=c["id"],
        awb=c["event"]["awb"],
        status=c["status"],
        code=c.get("error_code"),
        at=c.get("failed_at"),
        batches=c.get("batches", 0),
        operation=c.get("operation"),
        retry=c.get("retry_at"),
        recovered=c.get("recovered_at"),
        retryable=bool(
            c["confirmed"]
            and c["status"] == "Syncing"
            and c.get("error_code")
            and (not c["blocked"] or c["confirmed"][0] == "opt_out")
        ),
    )


@app.get("/api/inbox")
async def inbox(hours: int = 0, identity=Depends(role)):
    cases = sorted(
        (
            c
            for c in store.cases.values()
            if c["source"] != "Eval"
            and (not hours or c["created"] >= time.time() - hours * 3600)
        ),
        key=lambda c: -c["updated"],
    )
    brands = sorted(set(demo.BRANDS) | {c["event"]["brand"] for c in cases})
    viewer = identity == "viewer"
    rows = [summary(c) for c in cases]
    if viewer:
        rows = [
            {
                k: r[k]
                for k in (
                    "reason",
                    "status",
                    "result",
                    "created",
                    "updated",
                    "finished",
                )
            }
            for r in rows
        ]
    return dict(
        role=identity,
        rows=rows,
        failures=[]
        if viewer
        else [recovery(c) for c in cases if c.get("error_code") or c.get("confirmed")],
        voice=voice.mode(),
        calls=[]
        if viewer
        else [
            dict(
                id=c["id"],
                awb=c["event"]["awb"],
                state=c["voice"],
                lang=c["lang"],
                **voice.script(c["lang"]),
            )
            for c in cases
            if c.get("voice")
        ],
        metrics=metrics(cases),
        sync=sync,
        policies={b: store.rules.get(b, agent.DEFAULT) for b in brands},
    )


@app.post("/api/rules/{brand}", dependencies=management)
async def rules(brand: str, body: Policy):
    store.policy(brand, body.model_dump())
    return {"ok": True}


@app.post("/api/cases", dependencies=access)
async def new(body: New):
    if body.reason not in demo.REASONS:
        raise HTTPException(422, "Invalid reason")
    return public(
        ingest(
            demo.event(
                -1,
                body.name,
                body.brand,
                body.city,
                body.lang,
                body.reason,
                time.time(),
                body.amount,
            ),
            "",
            "Demo",
        )
    )


@app.post("/api/recovery/{cid}/retry", dependencies=management)
async def retry(cid: str):
    c = get(cid)
    async with locks[cid]:
        if not recovery(c)["retryable"] or (
            c["contact"] in store.suppressed and c["confirmed"][0] != "opt_out"
        ):
            raise HTTPException(409, "No eligible pending update")
        agent.log(c, "Manual retry requested")
        await agent.commit(c, TMS(c["key"]), store.save)
        return recovery(c)


@app.post("/api/simulate/{kind}", dependencies=management)
async def simulate(
    kind: Literal["failure", "silence"],
    lang: Literal["en", "hi", "ta", "hinglish"] = "en",
):
    if KEY or sync != "Demo":
        raise HTTPException(409, "Only available in demo mode")
    now = time.time()
    event = demo.event(
        -1, "Demo Customer", "Relay Lab", "Bengaluru", lang, demo.REASONS[2], now
    )
    c = agent.start(event)
    if kind == "failure":
        c["simulate_failure"] = True
        await agent.turn(c, "Pay online", TMS(""), store.save)
        await agent.turn(c, "Yes", TMS(""), store.save)
        return recovery(c)
    # Fast-forward only this fictional case through both deadlines.
    c["created"] = now - agent.REMINDER - agent.ESCALATE - 2
    for entry in c["messages"] + c["timeline"]:
        entry["at"] -= agent.REMINDER + agent.ESCALATE + 2
    await advance(c, now - agent.ESCALATE - 1)
    await advance(c, now)
    return {"id": c["id"], "voice": c.get("voice", "Disabled")}


@app.get("/api/cases/{cid}", dependencies=access)
async def case(cid: str):
    return public(get(cid))


@app.post("/api/cases/{cid}/messages", dependencies=access)
async def customer(cid: str, body: Text):
    c = get(cid)
    if c["source"] == "Sandbox":
        raise HTTPException(403, "Use customer chat")
    return await receive(c, body)


@app.post("/api/cases/{cid}/{action}", dependencies=access)
async def control(cid: str, action: str, body: Text | None = None):
    async with locks[cid]:
        c = get(cid)
        if c["contact"] in store.suppressed or c["status"] not in (
            "Waiting",
            "Human",
            "Needs help",
        ):
            raise HTTPException(409, "Case is read-only")
        if action == "take":
            c.update(status="Human", replied=True, pending=None, draft={})
            agent.log(c, "Operator took over")
        elif action == "release" and c["status"] == "Human":
            c.update(status="Waiting")
            agent.log(c, "Returned to agent")
        elif action == "close" and c["status"] == "Human":
            c.update(status="Closed", finished=time.time())
            agent.log(c, "Closed by operator")
        elif action == "operator" and body and c["status"] == "Human":
            if re.search(nlu.PROMISE, nlu.normalize(body.text)):
                raise HTTPException(
                    422, "Refunds, discounts and free delivery are restricted."
                )
            agent.message(c, "operator", body.text.strip())
        else:
            raise HTTPException(409, "Take over first")
        store.save(c)
        return public(c)


@app.get("/api/chat/{cid}")
async def chat(cid: str):
    c = get(cid)
    view = public(c)
    return {
        **{
            k: view[k]
            for k in (
                "brand",
                "messages",
                "status",
                "lang",
                "blocked",
                "source",
                "reason",
                "result",
            )
        },
        "pending": bool(c["pending"]),
        "needsSlot": bool(c["draft"].get("fields", {}).get("date")),
        "editingAddress": c["draft"].get("action") == "address_update",
    }


@app.post("/api/chat/{cid}")
async def answer(cid: str, body: Text):
    return await receive(get(cid), body)


app.mount(
    "/",
    StaticFiles(
        check_dir=False,
        directory=Path(__file__).resolve().parent.parent / "web/dist",
        html=True,
    ),
)
