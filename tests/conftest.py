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
