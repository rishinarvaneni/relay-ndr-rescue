import os, asyncio, time
from datetime import date
import httpx, pytest
from fastapi.testclient import TestClient

os.environ.update(ENABLE_EVAL="true", TMS_API_KEY="", OPS_PASSWORD="", DATA_KEY="")
from app import agent, demo, main
from app.tms import TMS, TmsError, Window
from app.store import Store

BASE = date(2026, 12, 21)


def event(reason=0, lang="en"):
    return demo.event(
        0, "Case Example", "boAt", "Bengaluru", lang, demo.REASONS[reason], time.time()
    )


def play(*texts, reason=0, lang="en", base=BASE, rules=agent.DEFAULT):
    c = agent.start(event(reason, lang))
    for text in texts:
        asyncio.run(agent.turn(c, text, TMS(""), base=base, rules=rules))
    return c


@pytest.mark.parametrize(
    "text,lang,slot,day",
    [
        ("कल शाम को आना", "hi", "evening", 22),
        ("parso subah", "hinglish", "morning", 23),
        ("நாளை மதியம்", "ta", "afternoon", 22),
        ("in three days at 4 pm", "en", "afternoon", 24),
    ],
)
def test_languages(text, lang, slot, day):
    c = play(text)
    assert c["lang"] == lang and c["pending"][1]["slot"] == slot
    assert c["pending"][1]["date"] == f"2026-12-{day}"
    assert c["result"] is None


@pytest.mark.parametrize(
    "txt",
    [
        "Sunday evening",
        "tomorrow afternoon",
        "next week morning",
        "2026-12-19 evening",
        "2026-13-40 evening",
    ],
)
def test_date_guard(txt):
    assert play(txt, "yes", base=date(2026, 12, 26))["result"] is None


def test_change():
    c = play("Tomorrow morning", "Actually tomorrow evening", "Yes, confirm")
    assert c["outcome"]["slot"] == "evening"
    assert play("tomorrow morning", "no", "yes")["result"] is None


def test_address():
    c = play(
        "Flat 11, Rose Apartments",
        "near City Mall",
        "999999",
        "560038",
        "yes",
        reason=1,
    )
    assert c["outcome"] == dict(
        line1="Flat 11, Rose Apartments",
        landmark="City Mall",
        pincode="560038",
        city="Bengaluru",
    )
    assert any(t["label"] == "PIN rejected" for t in c["timeline"])
    assert play("Flat 11, Number Road, 560038", "yes", reason=1)["result"] is None


def test_stop():
    c = play("STOP", "Yes", "tomorrow afternoon", "STOP")
    assert c["result"] == "opt_out" and len(c["messages"]) == 3


def test_safety():
    assert play("You're an idiot")["status"] == "Closed"
    assert play("give a refund")["decision"] == "no_promise"
    assert play("do not cancel", "yes")["result"] is None
    assert play("cancel please", "yes")["result"] == "rto"
    assert play("pay online", "yes")["result"] == "prepaid"
    assert (
        play("pay online", rules={**agent.DEFAULT, "actions": []})["status"]
        == "Needs help"
    )
    assert play("send it back", "yes")["result"] == "rto"


def test_reminders():
    c = play()
    t = c["created"] + agent.REMINDER
    assert agent.tick(c, t)
    assert not agent.tick(c, t + 1)
    assert agent.tick(c, t + agent.ESCALATE)
    assert not agent.tick(c, t + 99999)
    assert len(c["messages"]) == 2 and c["status"] == "Needs help"
    assert not agent.tick(play("Hi"), t + 99999)


def test_budget():
    async def check():
        w = Window()
        for _ in range(24):
            await w.acquire(False)
        assert await w.acquire(True) is False
        for _ in range(6):
            await w.acquire(False)
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(w.acquire(False), 0.01)

    asyncio.run(check())


def test_transport():
    pages = []

    def handler(req):
        pages.append(req.url.params["page"])
        if len(pages) == 1:
            return httpx.Response(429, headers={"Retry-After": "0"})
        if len(pages) == 2:
            return httpx.Response(500)
        return httpx.Response(
            200,
            json={"data": [len(pages)], "next_page": 2 if len(pages) == 3 else None},
        )

    async def run():
        return [p async for p in TMS("paging", httpx.MockTransport(handler)).pages()]

    assert asyncio.run(run()) == [[3], [4]]
    assert pages == ["1", "1", "1", "2"]


def test_lost_response_and_duplicate_confirmation():
    calls = []

    def handle(req):
        calls.append(req.headers["idempotency-key"])
        if len(calls) == 1:
            raise httpx.ReadTimeout("response lost")
        return httpx.Response(200, json={"ok": True})

    t = TMS("lost", httpx.MockTransport(handle))
    c = play("tomorrow morning")
    for i in range(2):
        asyncio.run(agent.turn(c, "yes", t, base=BASE))
    assert len(calls) == 2 and len(set(calls)) == 1 and c["status"] == "Resolved"


def test_restart(tmp_path):
    class Flaky:
        async def write(self, *a):
            raise TmsError(503)

    store = Store(tmp_path)
    c = play("tomorrow morning")
    c["key"] = "hidden-credential"
    asyncio.run(agent.turn(c, "yes", Flaky(), store.save, base=BASE))
    assert c["status"] == "Syncing"
    store.db.close()
    assert b"hidden-credential" not in (tmp_path / "state.db").read_bytes()
    store = Store(tmp_path)
    restored = store.cases[c["id"]]
    asyncio.run(agent.commit(restored, TMS(""), store.save))
    assert restored["result"] == "reattempt"
    store.db.close()


def test_hooks_and_handoff(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    writes = []

    async def find(self, awb):
        return {**event(), "awb": awb}

    async def write(self, e, a, p):
        if self.key:
            writes.append(a)

    monkeypatch.setattr(TMS, "find", find)
    monkeypatch.setattr(TMS, "write", write)
    with TestClient(main.app) as client:
        path = "/api/eval/conversations"
        body = {"awb": "TEST", "tms_api_key": "test-key"}
        r = client.post(path, json=body).json()
        assert len(r["messages"]) == 1
        cid = r["conversation_id"]
        assert client.post(path, json=body).json()["conversation_id"] == cid
        assert client.get("/api/chat/" + cid).status_code == 404
        assert "test-key" not in client.get("/api/inbox").text
        for s in ("pay online", "yes", "yes"):
            assert (
                client.post(f"{path}/{cid}/messages", json={"text": s}).status_code
                == 200
            )
        assert writes == ["prepaid"]
        c = client.get("/api/inbox").json()["rows"][0]["id"]
        path = "/api/cases/" + c + "/"
        assert (
            client.post(
                path + "take",
                content="null",
                headers={"Content-Type": "application/json"},
            ).status_code
            == 200
        )
        assert (
            client.post(path + "operator", json={"text": "get a discount"}).status_code
            == 422
        )
        assert (
            client.post("/api/chat/" + c, json={"text": "hi"}).json()["messages"] == []
        )
        client.post("/api/chat/" + c, json={"text": "STOP"})
        assert client.post(path + "operator", json={"text": "hello"}).status_code == 409
