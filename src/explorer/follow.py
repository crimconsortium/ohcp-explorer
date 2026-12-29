"""Watch the old site. It is no longer the master, so nothing is copied from it; an edit made there by mistake is reported.

Since 2026-12-29 the dataset on GitHub is the master and every tool follows it (see sync.py). Until the old site is closed
someone could still edit a page there. Once a day this compares each page with how it looked last time and says which changed,
so the edit can be made in the dataset too. It writes to no repository except its own report, on the branch follow-status.
"""
from __future__ import annotations
import hashlib
import json
import os
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

from . import official
from .config import Collection
from .official import PageError
from .sync import Stop, git, split, transcripts, wording

MAX_UNREADABLE = 5      # more pages than this failing means the site or the connection is in trouble
PAUSE = 0.7             # seconds between pages: this is someone's website


def fresh(repo: Path) -> None:
    """These copies belong to the follower alone. Start from exactly what is on GitHub."""
    git(repo, "fetch", "-q", "origin", "main")
    git(repo, "reset", "-q", "--hard", "origin/main")
    git(repo, "clean", "-qfd")


def mark(body: str) -> str:
    return hashlib.sha256(body.encode()).hexdigest()


def compare(col: Collection, data: Path, seen: dict, read=official.get, pause: float = PAUSE) -> tuple[list[dict], dict]:
    """Pages edited on the old site since last time, as [{page, why}], and what each page looks like now."""
    site = col.cfg["site"].rstrip("/")
    ours = transcripts(data)
    try:
        listed = official.page_slugs(read(site + "/"))
    except PageError as e:
        raise Stop(f"The old site could not be read: {e}.")
    held = [{"page": s, "why": "New page on the old site. Add the interview to the dataset."}
            for s in sorted(listed - ours.keys() - set(col.cfg.get("follow", {}).get("not_transcripts", [])))]
    now, unread = dict(seen), []
    for slug, path in ours.items():
        if slug not in listed:
            continue
        try:
            body = official.markdown(read(f"{site}/{slug}"))
        except PageError as e:
            unread.append({"page": slug, "why": f"The page on the old site could not be read: {e}."})
            continue
        finally:
            time.sleep(pause)
        mine = split(path.read_bytes().decode("utf-8"))[1]
        if body == mine:
            now[slug] = mark(body)
        elif seen.get(slug) != mark(body):      # not marked as seen, so it is reported every day until the dataset agrees or it is accepted
            held.append({"page": slug, "why": "Edited on the old site. Make the same edit in the dataset, or ignore it. " + wording(mine, body)})
    if len(unread) > MAX_UNREADABLE:
        raise Stop(f"{len(unread)} pages could not be read, for example {unread[0]['page']}: {unread[0]['why']}")
    return held + unread, now


def report_status(root: Path, status: dict) -> None:
    """Leave the result on its own branch, where a daily check on GitHub reads it and opens an issue if a person is needed."""
    blob = git(root, "hash-object", "-w", "--stdin", data=json.dumps(status, indent=1, ensure_ascii=False).encode()).strip()
    tree = git(root, "mktree", data=f"100644 blob {blob}\tstatus.json\n".encode()).strip()
    git(root, "push", "-q", "-f", "origin", git(root, "commit-tree", tree, "-m", f"Checked {status['checked_at']}").strip() + ":refs/heads/follow-status")


def tell(text: str) -> None:
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "Old interview site", text], capture_output=True)


def run(home: Path, accept: tuple = (), check_only: bool = False) -> dict:
    """One daily look. `accept` names pages whose old-site wording was looked at and is to be left alone."""
    root, data = home / "explorer", home / "dataset"
    lock, memory = home / "running", home / "old-site-seen.json"
    if lock.exists() and time.time() - lock.stat().st_mtime < 3 * 3600:
        raise SystemExit("Another run is in progress.")
    lock.touch()
    status = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "role": "watching the old site; nothing is copied from it", "changed": [], "held": [], "stopped": ""}
    try:
        for r in (root, data):
            fresh(r)
        col = Collection(root=root)
        if not col.cfg.get("follow", {}).get("watch_old_site", True):
            status["role"] = "the old site is closed; this check can be removed"
            return status
        seen = json.loads(memory.read_text(encoding="utf-8")) if memory.exists() else first_look(col, data)
        status["held"], now = compare(col, data, seen)
        for h in [h for h in status["held"] if h["page"] in accept]:
            now[h["page"]] = mark(official.markdown(official.get(f"{col.cfg['site'].rstrip('/')}/{h['page']}")))
            status["held"].remove(h)
        if not check_only:
            memory.write_text(json.dumps(now, indent=1), encoding="utf-8")
    except (Stop, SystemExit, Exception) as e:      # whatever happens, someone must be able to find out
        status["stopped"] = str(e) or type(e).__name__
    finally:
        lock.unlink(missing_ok=True)
        if not check_only:
            try:
                report_status(root, status)
            except Stop as e:
                status["stopped"] = status["stopped"] or str(e)
            (home / "status.json").write_text(json.dumps(status, indent=1, ensure_ascii=False), encoding="utf-8")
    if not check_only and (status["held"] or status["stopped"]):
        tell(status["stopped"][:200] or f"{len(status['held'])} page(s) need a look.")
    return status


def first_look(col: Collection, data: Path) -> dict:
    """What the old site looked like when it stopped being the master: the dataset as it was on that day."""
    base = col.cfg.get("follow", {}).get("last_followed", "")
    if not base:
        return {}
    out = {}
    for slug in transcripts(data):
        r = subprocess.run(["git", "-C", str(data), "show", f"{base}:transcripts/{slug}.md"], capture_output=True)
        if not r.returncode:
            out[slug] = mark(split(r.stdout.decode("utf-8"))[1])
    return out


def default_home(name: str) -> Path:
    return Path(os.environ.get("EXPLORER_FOLLOW_HOME", Path.home() / ".local" / "share" / f"{name}-follow"))
