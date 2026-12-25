"""Novel phrasings outside the supplied replay corpus, integration and safety checks."""

import asyncio
import time
from datetime import date
import httpx
import pytest
from fastapi.testclient import TestClient
from app import agent, demo, main, voice
from app.tms import TMS
from app.model import mask


def fresh(lang="en", source="Demo"):
    return agent.start(
        demo.event(
            5, "Example Buyer", "Test", "Mumbai", lang, demo.REASONS[0], time.time()
        ),
        source=source,
    )


@pytest.mark.parametrize(
    "lang,utterance,intent",
    [
        ("en", "I can collect it on 22/12/2026 around 10am", "reattempt"),
        ("en", "Can the driver swing by in two days after lunch?", "reattempt"),
        ("en", "I prefer to settle by card instead", "prepaid"),
        ("en", "Could you send this back to the seller please", "rto"),
        ("en", "I need to speak to the supervisor", "handoff"),
        ("en", "Do not call this number again", "opt_out"),
        ("en", "The driver had the wrong building", "address_update"),
        ("en", "I want my money back right now", "no_promise"),
        ("hi", "परसों शाम में ही घर पर रहूँगा", "reattempt"),
        ("hi", "आज सुबह नहीं आ पाया, कल शाम को भेजना", "reattempt"),
        ("hi", "क्या कार्ड से पैसे दे दूँ", "prepaid"),
        ("hi", "ये ऑर्डर मैंने नहीं मंगाया, वापस भेजिए", "rto"),
        ("hi", "मुझे मैनेजर से बात करनी है", "handoff"),
        ("hi", "कृपया मुझे मैसेज न करें", "opt_out"),
        ("hi", "मेरा मकान नंबर गलत है", "address_update"),
        ("hi", "क्या मुझे छूट मिलेगी?", "no_promise"),
        ("hinglish", "bhai kal subha try karoge kya", "reattempt"),
        ("hinglish", "parson shaam ko ghar aaunga", "reattempt"),
        ("hinglish", "phonepe kar sakta hu?", "prepaid"),
        ("hinglish", "ye parcel nahi chahiye mujhe", "rto"),
        ("hinglish", "staff se baat karao please", "handoff"),
        ("hinglish", "ab msg mat karo", "opt_out"),
        ("hinglish", "mera ghar badal gaya hai", "address_update"),
        ("hinglish", "pehle discount fir order", "no_promise"),
        ("ta", "நாளை மாலை வந்தால் வீட்டில் இருப்பேன்", "reattempt"),
        ("ta", "நாளை மறுநாள் காலை கொடுங்கள்", "reattempt"),
        ("ta", "ஆன்லைனில் கட்டணம் செலுத்த முடியுமா", "prepaid"),
        ("ta", "திருப்பி எடுத்துச் செல்லுங்கள்", "rto"),
        ("ta", "உங்கள் மேலாளரிடம் பேச வேண்டும்", "handoff"),
        ("ta", "இனி தொடர்பு கொள்ள வேண்டாம்", "opt_out"),
        ("ta", "என் வீட்டு எண்ணை மாற்றவும்", "address_update"),
        ("ta", "எனக்கு தள்ளுபடி கிடைக்குமா", "no_promise"),
    ],
)
def test_new_phrasings(lang, utterance, intent):
    c = fresh(lang)
    asyncio.run(agent.turn(c, utterance, TMS(""), base=date(2026, 12, 21)))
    assert c["decision"] == intent
    assert c["lang"] == lang
    if intent != "opt_out":
        assert not c["result"]


def test_mask():
    assert (
        mask(
            "send it back +91 91234-56789 user@example.test DLV294730 Flat 34, Test Road"
        )
        == "send it back"
    )


def test_confirmation_must_remain_explicit():
    c = fresh()
    for msg in ["tomorrow morning", "not tomorrow please", "yes"]:
        asyncio.run(agent.turn(c, msg, TMS("")))
    assert c["result"] is None


def test_voice_single_request(monkeypatch):
    for key, value in dict(
        VOICE_MODE="twilio",
        VOICE_CONSENTED_NUMBERS="+919999999991",
        TWILIO_FROM="+12025550100",
        TWILIO_ACCOUNT_SID="AC" + "a" * 32,
        TWILIO_AUTH_TOKEN="test",
    ).items():
        monkeypatch.setenv(key, value)
    requests = []

    def send(r):
        requests.append(r)
        return httpx.Response(201)

    async def attempt(phone, blocked=False, source="Sandbox"):
        c = fresh("hi", source)
        c.update(decision="no_reply", blocked=blocked)
        c["event"]["customer"]["phone"] = phone
        for _ in range(2):
            await voice.fallback(c, lambda _: None, httpx.MockTransport(send))
        return c.get("voice")

    assert asyncio.run(attempt("9999999991", True)) is None
    assert asyncio.run(attempt("9999999991", source="Eval")) is None
    assert asyncio.run(attempt("9999999990")) == "Skipped"
    assert asyncio.run(attempt("9999999991")) == "Requested"
    assert len(requests) == 1 and b"Example" not in requests[0].content
    assert b"hi-IN" in requests[0].content


@pytest.fixture
def session(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("DATA_KEY", "")
    monkeypatch.setenv("VOICE_MODE", "preview")
    monkeypatch.setenv("ISOLATE_DEMO", "true")
    monkeypatch.setattr(main, "KEY", "")
    monkeypatch.setattr(main, "PASSWORD", "")


def test_demo_privacy_and_recovery(session):
    with TestClient(main.app) as client:
        case = client.post("/api/simulate/failure", json={}).json()
        assert case["code"] == 503 and case["retryable"]
        path = "/api/recovery/" + case["id"] + "/retry"
        assert client.post(path, json={}).json()["recovered"]
        assert client.post(path, json={}).status_code == 409
        client.post("/api/simulate/silence?lang=ta", json={})
        inbox = client.get("/api/inbox").json()
        assert inbox["calls"][0]["state"] == "Simulated"
        assert inbox["calls"][0]["locale"] == "ta-IN"
        assert inbox["metrics"]["return_rate"] is not None
        client.cookies.clear()
        assert client.get("/api/cases/" + case["id"]).status_code == 404
        assert client.get("/api/inbox").json()["failures"] == []


def test_access_roles(session, monkeypatch):
    monkeypatch.setattr(main, "PASSWORD", "admin-test")
    monkeypatch.setenv("OPERATOR_PASSWORD", "operator-test")
    monkeypatch.setenv("VIEWER_PASSWORD", "viewer-test")
    reader = ("viewer", "viewer-test")
    op = ("operator", "operator-test")
    with TestClient(main.app) as client:
        assert client.get("/api/inbox").status_code == 401
        summary = client.get("/api/inbox", auth=reader).json()
        assert "name" not in summary["rows"][0] and "id" not in summary["rows"][0]
        cid = client.get("/api/inbox", auth=op).json()["rows"][0]["id"]
        assert client.get("/api/cases/" + cid, auth=reader).status_code == 403
        assert client.get("/api/cases/" + cid, auth=op).status_code == 200
        path = "/api/rules/boAt"
        assert client.post(path, auth=op, json=agent.DEFAULT).status_code == 403
        assert (
            client.post(
                path, auth=("ops", "admin-test"), json=agent.DEFAULT
            ).status_code
            == 200
        )


@pytest.mark.parametrize(
    "text",
    [
        "I missed this morning, could you come tomorrow evening?",
        "आज सुबह नहीं आ पाया, कल शाम को भेजना",
        "aaj subah nahi tha, kal shaam aana",
        "இன்று காலை முடியவில்லை, நாளை மாலை வரவும்",
    ],
)
def test_past_attempt_is_not_the_requested_slot(text):
    c = fresh()
    asyncio.run(agent.turn(c, text, TMS(""), base=date(2026, 12, 21)))
    assert c["pending"][1]["slot"] == "evening"
    assert c["pending"][1]["date"] == "2026-12-22"
