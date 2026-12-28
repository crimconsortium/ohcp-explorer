import shutil
import uuid
from pathlib import Path

import pytest
from explorer.build import build, connect
from explorer.config import Collection
from explorer.source import fetch, verify


@pytest.fixture(scope="session")
def col():
    c = Collection()
    if not c.source.exists():
        fetch(c)
    verify(c)
    return c


@pytest.fixture(scope="session")
def db(col):
    build(col).close()
    return connect(col)


@pytest.fixture()
def lab(col):
    c = Collection()
    tmp = c.root / "data" / f"test-{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True)
    source = c.source
    c.dir = Path(shutil.copytree(col.dir, tmp / "ohcp"))
    c.data = tmp / "data"
    c.data.mkdir()
    c.source, c.db_path = source, c.data / "t.sqlite3"
    db = build(c)
    yield c, db
    db.close()
    shutil.rmtree(tmp, ignore_errors=True)
