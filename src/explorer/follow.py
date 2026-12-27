"""Follow the official site. When a transcript changes there, every copy changes with it.

One run, in order:
  1. Read every transcript page on the official site and compare it with the dataset on GitHub.
  2. Bring changed pages into the dataset: Markdown, archived page, PDF and a line in the correction log.
  3. If the dataset moved for any reason, rebuild Explorer from it, keeping passage numbers steady.
  4. If the public site is behind Explorer, publish it.
Each step starts from what is on GitHub, so a run that was cut off is finished by the next one.

Nothing is ever deleted because a page is missing. A page that looks wrong is held, with a notice, while the others go ahead.
If the site as a whole looks wrong, nothing is published.
Runs in its own folder, with its own copies of the three repositories, so it never touches anyone's working files.
"""
from __future__ import annotations
import csv
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import time
from datetime import date, datetime, timezone
from difflib import SequenceMatcher
from pathlib import Path

from . import official
from .build import build, earlier, write_turn_index
from .config import Collection
from .official import PageError
from .parse import parse, spoken_words

MAX_UNREADABLE = 5      # more pages than this failing means the site or the connection is in trouble
MAX_CHANGED = 25        # more changes than this in one day looks like a fault or a redesign, not corrections
MIN_KEPT = 0.85         # a page that loses more than 15% of its spoken words is held
PAUSE = 0.7             # seconds between pages: this is someone's website


class Stop(Exception):
    """Something is wrong enough that nothing should be published."""


def git(repo: Path, *args: str, data: bytes | None = None) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=data)
    if r.returncode:
        raise Stop(f"git {args[0]} failed in {repo.name}: {r.stderr.decode(errors='replace').strip()[-400:]}")
    return r.stdout.decode()


def fresh(repo: Path) -> None:
    """These copies belong to the follower alone. Start from exactly what is on GitHub."""
    git(repo, "fetch", "-q", "origin", "main")
    git(repo, "reset", "-q", "--hard", "origin/main")
    git(repo, "clean", "-qfd")


def push(repo: Path, message: str) -> bool:
    git(repo, "add", "-A")
    if not git(repo, "status", "--porcelain"):
        return False
    git(repo, "commit", "-q", "-m", message)
    git(repo, "push", "-q", "origin", "HEAD:main")
    return True


# ---------- 1. compare ----------

def split(md: str) -> tuple[str, str]:
    i = md.index("\n---\n", 4) + 5
    return md[:i], md[i:]


def top(body: str) -> list[str]:
    """The page's heading and videos. The dataset's tables describe these, so a change needs a person."""
    return [x for x in body.split("\n") if x.startswith(("# ", "Video"))]


def words(col: Collection, md: str) -> list[int]:
    p = col.cfg["parse"]
    d = parse(md, p["recording_dividers"], p["header_note"])
    return [sum(spoken_words(t.text) for t in d.turns if t.recording == n) for n in range(len(d.front["recordings"]))]


def judge(col: Collection, old: str, body: str) -> str:
    """Why this change should wait for a person, or an empty string."""
    head, was = split(old)
    if top(was) != top(body):
        return "The heading or a video changed, which also affects the dataset's tables."
    a, b = sum(words(col, old)), sum(words(col, head + body))
    if a and b < MIN_KEPT * a:
        return f"The transcript is much shorter: {b:,} spoken words, was {a:,}."
    return ""


def compare(col: Collection, data: Path, read=official.get, accept: tuple = (), pause: float = PAUSE) -> tuple[dict[str, tuple[str, str]], list[dict]]:
    """Changed pages as {slug: (new body, page as served)}, and what is held as [{page, why}]."""
    site = col.cfg["site"].rstrip("/")
    ours = {p.stem: p for p in sorted((data / "transcripts").glob("*.md")) if p.stem != "README"}
    try:
        listed = official.page_slugs(read(site + "/"))
    except PageError as e:
        raise Stop(f"The official site could not be read: {e}.")
    held = [{"page": s, "why": "New page on the official site. Adding an interview also needs its video details, so it waits for a dataset update."}
            for s in sorted(listed - ours.keys() - set(col.cfg.get("follow", {}).get("not_transcripts", [])))]
    changed, unread = {}, []
    for slug, path in ours.items():
        old = path.read_bytes().decode("utf-8")
        try:
            page = read(f"{site}/{slug}")
            body = official.markdown(page)
        except PageError as e:
            unread.append({"page": slug, "why": f"The page could not be used: {e}. Our copy is unchanged."})
            continue
        finally:
            time.sleep(pause)
        if body == split(old)[1]:
            continue
        why = "" if slug in accept else judge(col, old, body)
        if why:
            held.append({"page": slug, "why": why})
        else:
            changed[slug] = (body, page)
    if len(unread) > MAX_UNREADABLE:
        raise Stop(f"{len(unread)} pages could not be read, for example {unread[0]['page']}: {unread[0]['why']}")
    if len(changed) > MAX_CHANGED and "all" not in accept:
        raise Stop(f"{len(changed)} transcripts changed at once. That is more than corrections usually explain, so nothing was published.")
    return changed, held + unread


# ---------- 2. the dataset ----------

def wording(old: str, new: str, most: int = 4) -> str:
    """The changed words, briefly, for the public log. The full comparison is in the repository history."""
    said = lambda t: re.sub(r"</?su[bp]>|\*\*", "", "\n".join(x for x in t.split("\n") if "professionally proofread" not in x)).split()
    a, b = said(old), said(new)
    if a == b:
        return "The page's note or formatting only; no words of the interview changed."
    out = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal":
            continue
        cut = lambda w: " ".join(w[:12]) + (" ..." if len(w) > 12 else "")
        x, y = cut(a[i1:i2]), cut(b[j1:j2])
        out.append(f'"{x}" became "{y}"' if x and y else f'Added "{y}"' if y else f'Removed "{x}"')
    more = len(out) - most
    text = "; ".join(out[:most]) + (f"; and {more} more change{'s' if more > 1 else ''}" if more > 0 else "") + "."
    return text.replace("|", " ")


def pdf_maker(col: Collection):
    """How a collection's PDFs look is the collection's business, so the code for it lives in the collection folder."""
    spec = importlib.util.spec_from_file_location("make_pdf", col.dir / "make_pdf.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m.build


def update_dataset(col: Collection, data: Path, changed: dict[str, tuple[str, str]], today: str) -> None:
    make_pdf = pdf_maker(col)
    site, sums, log = col.cfg["site"].rstrip("/"), {}, []
    for slug, (body, page) in changed.items():
        path = data / "transcripts" / f"{slug}.md"
        old = path.read_bytes().decode("utf-8")
        head, was = split(old)
        moved = [b - a for a, b in zip(words(col, old), words(col, head + body))]
        n = iter(moved)
        head = re.sub(r"(?m)^(    transcript_words: )(\d+|null)$", lambda m: (lambda d: m[0] if m[2] == "null" else f"{m[1]}{int(m[2]) + d}")(next(n, 0)), head)
        head = re.sub(r'(?m)^archived: ".*"$', f'archived: "{today}"', head)
        path.write_bytes((head + body).encode("utf-8"))
        name = re.search(r'(?m)^name: "(.*)"$', head)[1]
        raw = (f"<!-- Archived copy of the page body of {site}/{slug}, fetched {today}. Only #main-content is kept; site scripts, styles and embedded data are removed. -->\n"
               f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><title>{name}</title><link rel="canonical" href="{site}/{slug}"></head>\n'
               f"<body>\n{official.body_html(page)}\n</body></html>\n")
        (data / "site-archive" / "html" / f"{slug}.html").write_bytes(raw.encode("utf-8"))
        make_pdf(str(data), slug)
        for rel in (f"transcripts/{slug}.md", f"site-archive/html/{slug}.html"):
            sums[rel] = hashlib.sha256((data / rel).read_bytes()).hexdigest()
        log.append(f"| {today} | {name} | [transcripts/{slug}.md](transcripts/{slug}.md) | {wording(was, body)} | Official site, brought in automatically |")
    m = data / "site-archive" / "manifest.csv"
    rows = list(csv.DictReader(io.StringIO(m.read_bytes().decode("utf-8"), newline="")))
    for r in rows:
        if r["File"] in sums:
            r["Archived"], r["SHA-256"] = today, sums[r["File"]]
    with m.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    c = data / "CORRECTIONS.md"
    c.write_text(c.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(log) + "\n", encoding="utf-8", newline="\n")


# ---------- 3. Explorer ----------

def behind(col: Collection, data: Path, head: str) -> bool:
    if head == col.commit:
        return False
    s = col.cfg["source"]
    r = subprocess.run(["git", "-C", str(data), "diff", "--quiet", col.commit, head, "--", "transcripts", s["videos_csv"], s["interviews_csv"]])
    if r.returncode > 1:
        raise Stop("The dataset's history no longer holds the version Explorer was built from.")
    return r.returncode == 1


def update_explorer(root: Path, data: Path, head: str) -> dict:
    """Move Explorer to a new dataset version. Returns how many passages changed."""
    from .report import write_reports
    from .source import fetch, write_lock
    from .versions import read
    col = Collection(root=root)
    old = earlier(col)
    if not old or old[0] != col.commit:
        archive(data, col.commit, root)
        fetch(col, root / "data" / "source.zip")
        build(col).close()
        old = earlier(col)
    noted = len(read(col, "passage_changes.csv"))
    cfg = col.dir / "config.toml"
    cfg.write_bytes(cfg.read_bytes().replace(col.commit.encode(), head.encode()))
    col = Collection(root=root)
    archive(data, head, root)
    fetch(col, root / "data" / "source.zip")
    write_lock(col)
    db = build(col, old)
    write_turn_index(db, col)
    now = db.execute("SELECT count(*) FROM turn").fetchone()[0]
    if now < 0.98 * len(old[1]):
        raise Stop(f"Explorer would lose {len(old[1]) - now} passages.")
    write_reports(db, col)
    db.close()
    kinds = [r["change"] for r in read(col, "passage_changes.csv")[noted:]]
    return {k: kinds.count(k) for k in ("reworded", "added", "removed")}


def archive(data: Path, commit: str, root: Path) -> None:
    (root / "data").mkdir(exist_ok=True)
    git(data, "archive", "--format=zip", "--prefix=source/", "-o", str(root / "data" / "source.zip"), commit)


# ---------- 4. the public site ----------

def publish(root: Path, site: Path) -> bool:
    from .build import connect
    from .site import build_site
    col = Collection(root=root)
    was = json.loads((site / "release.json").read_text(encoding="utf-8"))
    if was["source_commit"] == col.commit:
        return False
    if not col.source.exists() or (earlier(col) or [""])[0] != col.commit:
        raise Stop("Explorer's database is not at the version to be published.")
    r = build_site(connect(col), col)
    if r["published"] + r["with_note"] < 0.98 * (was["published"] + was["with_note"]):
        raise Stop("The rebuilt public site would lose passages.")
    for p in site.iterdir():
        if p.name not in (".git", "README.md"):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(r["folder"], site, dirs_exist_ok=True)
    return push(site, f"Follow transcripts {col.commit[:12]}")


# ---------- one run ----------

def report_status(root: Path, status: dict) -> None:
    """Leave the result on its own branch, where a daily check on GitHub reads it and opens an issue if a person is needed."""
    blob = git(root, "hash-object", "-w", "--stdin", data=json.dumps(status, indent=1, ensure_ascii=False).encode()).strip()
    tree = git(root, "mktree", data=f"100644 blob {blob}\tstatus.json\n".encode()).strip()
    git(root, "push", "-q", "-f", "origin", git(root, "commit-tree", tree, "-m", f"Checked {status['checked_at']}").strip() + ":refs/heads/follow-status")


def tell(text: str) -> None:
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "Official transcripts", text], capture_output=True)


def run(home: Path, accept: tuple = (), check_only: bool = False) -> dict:
    root, data, site = home / "explorer", home / "dataset", home / "site"
    lock = home / "running"
    if lock.exists() and time.time() - lock.stat().st_mtime < 3 * 3600:
        raise SystemExit("Another run is in progress.")
    lock.touch()
    status = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "changed": [], "held": [], "stopped": "", "passages": {}, "published": False}
    try:
        for r in (root, data, site):
            fresh(r)
        col = Collection(root=root)
        changed, status["held"] = compare(col, data, accept=accept)
        status["changed"] = sorted(changed)
        if check_only:
            return status
        if changed:
            update_dataset(col, data, changed, date.today().isoformat())
            push(data, "Transcripts updated from the official site: " + ", ".join(sorted(changed)))
        head = git(data, "rev-parse", "HEAD").strip()
        if behind(col, data, head):
            status["passages"] = update_explorer(root, data, head)
            push(root, f"Follow the official transcripts to {head[:12]}")
        elif (earlier(col) or [""])[0] != col.commit:      # first run here, or someone moved Explorer by hand
            from .source import fetch
            archive(data, col.commit, root)
            fetch(col, root / "data" / "source.zip")
            build(col).close()
        status["published"] = publish(root, site)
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
        if status["stopped"]:
            tell("Update stopped, nothing further was published: " + status["stopped"][:200])
        elif status["changed"] or status["held"]:
            tell(f"{len(status['changed'])} updated, {len(status['held'])} waiting for you.")
    return status


def default_home(name: str) -> Path:
    return Path(os.environ.get("EXPLORER_FOLLOW_HOME", Path.home() / ".local" / "share" / f"{name}-follow"))
