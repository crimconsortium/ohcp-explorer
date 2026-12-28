"""Requirement 8: once installed, everything except fetching the transcripts and an outside AI works with no internet."""
import re
import socket

import pytest
from explorer.config import Collection

LOCAL = ("127.0.0.1", "localhost", "::1")


@pytest.fixture()
def no_internet(monkeypatch):
    real = socket.socket.connect

    def connect(self, address):
        host = address[0] if isinstance(address, tuple) else address
        if isinstance(host, str) and host not in LOCAL and not host.startswith("/"):
            raise OSError(f"test blocked a connection to {host}")
        return real(self, address)

    monkeypatch.setattr(socket.socket, "connect", connect)


def test_search_and_app_work_with_no_internet(db, col, no_internet):
    with pytest.raises(OSError):
        socket.create_connection(("93.184.215.14", 80), timeout=2)      # the block is real
    from explorer.search import Filters, search
    assert search(db, col, "drug courts", Filters())["results"]
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from explorer import app as P
    web = TestClient(P.create(col, 8765), base_url="http://127.0.0.1:8765")
    d = web.post("/api/search", json={"query": "mentor"}, headers={"x-explorer": "1"}).json()
    assert d["results"]


def test_nothing_the_user_opens_loads_from_the_internet():
    src = Collection().root / "src" / "explorer"
    files = [*(src / "web").glob("*.*"), src / "templates" / "packet.html", src / "templates" / "site.css", src / "templates" / "site-search.js", *(src / "templates").glob("site-brief*")]
    for p in files:
        t = p.read_text(encoding="utf-8")
        assert not re.search(r"""(src|href)\s*=\s*["']https?://[^"']*\.(js|css|woff2?)|@import|url\(\s*["']?https?:|import\(\s*["']https?:|fonts\.googleapis""", t), p.name
