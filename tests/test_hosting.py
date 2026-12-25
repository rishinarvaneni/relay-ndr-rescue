import time

import pytest
from cryptography.fernet import Fernet
from fakeredis import FakeRedis, FakeServer
from fastapi.testclient import TestClient

from app import demo, main, recovery
from app.tms import TMS


@pytest.fixture
def cache(monkeypatch, tmp_path):
    server = FakeServer()
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "first"))
    monkeypatch.setenv("DATA_KEY", Fernet.generate_key().decode())
    monkeypatch.setenv("RECOVERY_URL", "redis://example.invalid")
    monkeypatch.setenv("ISOLATE_DEMO", "true")
    monkeypatch.setattr(
        recovery.Redis, "from_url", lambda *a, **kw: FakeRedis(server=server)
    )
    return server


def test_session_survives_web_server_replacement(cache, tmp_path, monkeypatch):
    with TestClient(main.app) as client:
        assert client.get("/health").json()["recovery"]
        cid = client.get("/api/inbox").json()["rows"][0]["id"]
        url = "/api/cases/" + cid
        assert client.post(url + "/take", json={"text": "test"}).is_success
        token = client.cookies.get("relay_session")
    redis = FakeRedis(server=cache)
    (key,) = redis.keys("relay:v1:desk:*")
    assert token.encode() not in key and cid.encode() not in redis.get(key)
    assert 0 < redis.ttl(key) <= 7200
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "new"))
    with TestClient(main.app) as client:
        assert client.get(url).status_code == 404
        client.cookies.clear()
        client.cookies.set("relay_session", token)
        assert client.get(url).json()["status"] == "Human"


def test_eval_survives_replacement(cache, tmp_path, monkeypatch):
    async def find(self, awb):
        return {
            **demo.event(
                1, "Example", "boAt", "Bengaluru", "en", "COD_NOT_READY", time.time()
            ),
            "awb": awb,
        }

    monkeypatch.setattr(TMS, "find", find)
    key = Fernet.generate_key().decode()
    path = "/api/eval/conversations"
    body = dict(awb="TEST", tms_api_key=key)
    with TestClient(main.app) as client:
        cid = client.post(path, json=body).json()["conversation_id"]
        assert client.post(
            path + "/" + cid + "/messages", json={"text": "prepaid"}
        ).is_success
    redis = FakeRedis(server=cache)
    snapshot = "relay:v1:eval:" + cid
    assert 0 < redis.ttl(snapshot) <= 86400
    assert key.encode() not in redis.get(snapshot)
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "new"))
    with TestClient(main.app) as client:
        assert client.post(path, json=body).json()["conversation_id"] == cid
        assert main.store.base.cases[cid]["pending"][0] == "prepaid"
        assert client.get("/api/chat/" + cid).status_code == 404


def test_cache_outage_keeps_app_usable(cache):
    cache.connected = False
    with TestClient(main.app) as client:
        assert client.get("/health").json() == {"ok": True, "recovery": False}
        assert len(client.get("/api/inbox").json()["rows"]) == 128
