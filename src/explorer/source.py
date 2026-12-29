"""Fetch the pinned source and prove it is unchanged. Source files are never edited."""
from __future__ import annotations
import hashlib
import io
import json
import shutil
import urllib.request
import zipfile
from pathlib import Path

from .catalog import tables
from .config import Collection


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def wanted(rel: str, col: Collection) -> bool:
    from fnmatch import fnmatch
    s = col.cfg["source"]
    if fnmatch(rel, s["pdfs"]):
        return True
    if fnmatch(rel, s["transcripts"]) and rel.count("/") == s["transcripts"].count("/"):
        return True
    return rel in tables(col).values()


def fetch(col: Collection, archive: Path | None = None) -> None:
    """Download the archive of the pinned commit and unpack only the files we use."""
    if archive:
        blob = Path(archive).read_bytes()
    else:
        url = col.cfg["source"]["archive_url"].format(commit=col.commit)
        with urllib.request.urlopen(url, timeout=120) as r:
            blob = r.read()
    if col.source.exists():
        shutil.rmtree(col.source)
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for name in z.namelist():
            rel = name.split("/", 1)[1] if "/" in name else ""
            if name.endswith("/") or not wanted(rel, col):
                continue
            out = col.source / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(z.read(name))


def hashes(col: Collection) -> dict[str, str]:
    return {p.relative_to(col.source).as_posix(): sha256(p.read_bytes())
            for p in sorted(col.source.rglob("*")) if p.is_file()}


def write_lock(col: Collection) -> None:
    col.lock.write_text(json.dumps({"commit": col.commit, "files": hashes(col)}, indent=1) + "\n",
                        encoding="utf-8", newline="\n")


def verify(col: Collection) -> None:
    lock = json.loads(col.lock.read_text(encoding="utf-8"))
    if lock["commit"] != col.commit:
        raise SystemExit("The lock file is for a different source commit.")
    have = hashes(col)
    bad = sorted(k for k in set(have) | set(lock["files"]) if have.get(k) != lock["files"].get(k))
    if bad:
        raise SystemExit(f"Source files differ from the pinned commit: {bad[:5]} ({len(bad)} in total)")
