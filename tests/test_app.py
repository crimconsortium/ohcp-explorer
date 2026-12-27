"""The local app's own rules."""
import json

import pytest
pytest.importorskip("fastapi")
from fastapi.testclient import TestClient
from explorer import app as P
from explorer.models import ModelError

GO = {"x-explorer": "1"}


@pytest.fixture(scope="module")
def web(db, col):
    return TestClient(P.create(col, 8765), base_url="http://127.0.0.1:8765")


def test_only_this_computer_may_use_it(web):
    assert web.get("/api/info").status_code == 200
    assert web.get("/api/info", headers={"host": "evil.example"}).status_code == 403
    assert web.post("/api/search", json={"query": "gangs"}).status_code == 403      # no header: another site could have sent it


def test_page_loads_nothing_from_outside(web):
    r = web.get("/")
    assert "default-src 'self'" in r.headers["content-security-policy"]
    text = r.text + web.get("/web/app.js").text + web.get("/web/app.css").text
    assert 'src="http' not in text and "@import" not in text and "url(" not in text


def test_search_context_and_quote(web):
    d = web.post("/api/search", json={"query": "drug courts"}, headers=GO).json()
    r = d["results"][0]
    assert web.get("/api/context", params={"turn_id": r["id"]}).json()
    q = web.post("/api/quote", json={"turn_id": r["id"], "text": " ".join(r["text"].split()[:9])}, headers=GO).json()
    assert q["ok"] and not web.post("/api/quote", json={"turn_id": r["id"], "text": "never said"}, headers=GO).json()["ok"]
    assert web.get("/api/context", params={"turn_id": "x"}).status_code == 404
    assert web.post("/api/search", json={"query": "a", "interviews": ["nobody"]}, headers=GO).status_code == 400


def test_outside_ai_needs_agreement_and_the_key_is_never_returned(web, col):
    c = {"base_url": "https://ai.example/v1", "model": "m", "key": "SECRET-KEY"}
    assert web.post("/api/connect", json=c, headers=GO).status_code == 400
    assert web.post("/api/connect", json=c | {"agree": True, "base_url": "http://ai.example"}, headers=GO).status_code == 502
    assert web.post("/api/connect", json=c | {"agree": True}, headers=GO).json() == {"host": "ai.example"}
    assert "SECRET" not in web.get("/api/ai").text
    web.post("/api/disconnect", json={}, headers=GO)
    assert web.post("/api/ask", json={"question": "why gangs", "kind": "connected"}, headers=GO).status_code == 400


def test_local_failure_does_not_fall_back(web, monkeypatch):
    web.post("/api/connect", json={"base_url": "https://ai.example/v1", "model": "m", "key": "k", "agree": True}, headers=GO)
    called = []
    monkeypatch.setattr(P.ConnectedModel, "chat", lambda *a: called.append(1))

    def down(self):
        raise ModelError("not running")
    monkeypatch.setattr(P.LocalModel, "available", down)
    r = web.post("/api/ask", json={"question": "why do gangs form", "kind": "local", "model": "x"}, headers=GO)
    assert r.status_code == 502 and "not running" in r.text and not called
    web.post("/api/disconnect", json={}, headers=GO)


def test_class_screen(web):
    a = {x["name"]: x for x in web.get("/api/class").json()}
    assert a["review-1"]["most"] == 25 and "review-2" in a
    assert web.post("/api/class/review-1/return", content=b"not a packet", headers=GO).status_code == 400
    assert web.get("/api/class/..%2F..%2Fx/packets").status_code == 404
    assert web.get("/api/class/review-1/file/../../config.toml").status_code == 404
