"""One master, every copy in step. The dataset repository is the master: transcripts, abstracts, keywords and the keyword list.

A change is made there and nowhere else. The dataset's own workflow then runs these steps, in order:
  1. Check that the dataset agrees with itself. If it does not, nothing is published and the reason is given.
  2. Bring what is made from a transcript up to date: its PDF, its word count, the correction log and the keyword counts.
  3. If the dataset moved, rebuild Explorer from it, keeping passage numbers steady.
  4. If the public site is behind Explorer, publish it.
The website and Bookmaker are rebuilt from the same commit by their own builders (see the workflow).
Each step starts from what is on GitHub, so a run that was cut off is finished by the next one.
"""
from __future__ import annotations
import csv
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path

from .build import build, earlier, write_turn_index
from .catalog import split_keywords, tables
from .config import Collection
from .parse import parse, spoken_words

MAX_CHANGED = 25        # more transcripts than this in one go looks like a fault, not corrections
MIN_KEPT = 0.85         # a transcript that loses more than 15% of its spoken words waits for a person


class Stop(Exception):
    """Something is wrong enough that nothing should be published."""


def git(repo: Path, *args: str, data: bytes | None = None) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, input=data)
    if r.returncode:
        raise Stop(f"git {args[0]} failed in {repo.name}: {r.stderr.decode(errors='replace').strip()[-400:]}")
    return r.stdout.decode()


def push(repo: Path, message: str) -> bool:
    git(repo, "add", "-A")
    if not git(repo, "status", "--porcelain"):
        return False
    git(repo, "commit", "-q", "-m", message)
    git(repo, "push", "-q", "origin", "HEAD:main")
    return True


# ---------- 1. the dataset agrees with itself ----------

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


def rows(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_rows(path: Path, new: list[dict]) -> None:
    raw = path.read_bytes()
    with path.open("w", encoding="utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(new[0]), lineterminator="\r\n" if b"\r\n" in raw[:4000] else "\n")
        w.writeheader()
        w.writerows(new)


def transcripts(data: Path) -> dict[str, Path]:
    return {p.stem: p for p in sorted((data / "transcripts").glob("*.md")) if p.stem != "README"}


def problems(col: Collection, data: Path) -> list[str]:
    """Everything that would make two tools disagree, in words a person can act on."""
    out, t, files = [], tables(col), transcripts(data)
    known = "".join((data / t[k]).read_text(encoding="utf-8-sig") for k in ("videos_csv", "other_recordings_csv") if k in t)
    for slug, p in files.items():
        try:
            head, body = split(p.read_bytes().decode("utf-8"))
            words(col, head + body)
        except Exception as e:
            out.append(f"transcripts/{slug}.md cannot be read: {e or type(e).__name__}. Check the block between the two --- lines at the top.")
            continue
        for u in re.findall(r"(?m)^Video: .*?\(<?(https?://[^)>\s]+)", body):
            if u not in head:
                out.append(f"transcripts/{slug}.md shows a video that its own header does not list: {u}")
        for u in re.findall(r'(?m)^    video_url: "([^"]+)"', head):
            if u not in known:
                out.append(f"transcripts/{slug}.md uses a video that is in none of the dataset's video tables: {u}")
    if "keywords_csv" not in t:
        return out
    listed = Counter(r["Keyword"].strip() for r in rows(data / t["keyword_list_csv"]))
    out += [f"{t['keyword_list_csv']} lists “{k}” {n} times." for k, n in listed.items() if n > 1]
    used = set()
    for key, field in (("abstracts_csv", "Abstract"), ("keywords_csv", "Keywords")):
        got = rows(data / t[key])
        seen = Counter(r["Slug"].strip() for r in got)
        out += [f"{t[key]} has {n} rows for {s}." for s, n in seen.items() if n > 1]
        out += [f"{t[key]} has no row for transcripts/{s}.md." for s in files if s not in seen]
        out += [f"{t[key]} has a row for {s}, which has no transcript." for s in seen if s not in files]
        out += [f"{t[key]} is empty for {r['Slug']}." for r in got if not r[field].strip()]
        if key == "keywords_csv":
            for r in got:
                ks = split_keywords(r[field])
                used.update(ks)
                out += [f"{r['Slug']} has the keyword “{k}” twice." for k, n in Counter(ks).items() if n > 1]
                out += [f"{r['Slug']} has the keyword “{k}”, which is not in {t['keyword_list_csv']}. Add it there or use the wording on the list." for k in dict.fromkeys(ks) if k not in listed]
    out += [f"“{k}” is in {t['keyword_list_csv']} but no interview uses it. Remove the row." for k in listed if k not in used]
    for r in rows(data / t["keyword_list_csv"]):
        b = r["Broader keyword"].strip()
        if b and b not in listed:
            out.append(f"“{r['Keyword']}” points to a broader keyword that is not on the list: “{b}”.")
        if not (r["Subject code"].strip() or r["Type"].strip()):
            out.append(f"“{r['Keyword']}” has no subject area.")
    return out


# ---------- 2. what is made from a transcript ----------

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


def handled(data: Path, rel: str, sha: str) -> str:
    """The last version of a file that was fully dealt with, found by the fingerprint in the manifest."""
    for c in git(data, "log", "--format=%H", "--", rel).split():
        r = subprocess.run(["git", "-C", str(data), "show", f"{c}:{rel}"], capture_output=True)
        if not r.returncode and hashlib.sha256(r.stdout).hexdigest() == sha:
            return r.stdout.decode("utf-8")
    raise Stop(f"No earlier version of {rel} matches the fingerprint in site-archive/manifest.csv.")


def refresh(col: Collection, data: Path, today: str, accept: tuple = ()) -> list[str]:
    """Deal with every transcript edited since the last run. Returns their page names."""
    m = data / "site-archive" / "manifest.csv"
    man = rows(m)
    known = {r["File"]: r for r in man}
    todo = []
    for slug, p in transcripts(data).items():
        rel, now = f"transcripts/{slug}.md", p.read_bytes()
        if rel not in known:
            site = col.cfg["site"].rstrip("/")
            man.append(known.setdefault(rel, {"File": rel, "Kind": "transcript (Markdown)", "Source URL": f"{site}/{slug}", "Archived": today, "SHA-256": ""}))
            todo.append((slug, p, None))
        elif hashlib.sha256(now).hexdigest() != known[rel]["SHA-256"]:
            todo.append((slug, p, handled(data, rel, known[rel]["SHA-256"])))
    if len(todo) > MAX_CHANGED and "all" not in accept:
        raise Stop(f"{len(todo)} transcripts changed at once. That is more than corrections usually explain, so nothing was published. To go ahead, run the workflow by hand and accept: all")
    for slug, p, old in todo:
        if old and slug not in accept and "all" not in accept:
            a, b = sum(words(col, old)), sum(words(col, p.read_bytes().decode("utf-8")))
            if a and b < MIN_KEPT * a:
                raise Stop(f"transcripts/{slug}.md is much shorter: {b:,} spoken words, was {a:,}. Nothing was published. To go ahead, run the workflow by hand and accept: {slug}")
    make_pdf, log = (pdf_maker(col) if todo else None), []
    for slug, p, old in todo:
        md = p.read_bytes().decode("utf-8").replace("\r\n", "\n")
        head, body = split(md)
        name = re.search(r'(?m)^name: "(.*)"$', head)[1]
        if old:
            moved = iter([b - a for a, b in zip(words(col, old), words(col, md))])
            before = re.findall(r"(?m)^    transcript_words: (\d+|null)$", split(old)[0])
            if before == re.findall(r"(?m)^    transcript_words: (\d+|null)$", head):      # someone who set the count by hand is left alone
                head = re.sub(r"(?m)^(    transcript_words: )(\d+|null)$", lambda m: (lambda d: m[0] if m[2] == "null" else f"{m[1]}{int(m[2]) + d}")(next(moved, 0)), head)
        p.write_bytes((head + body).encode("utf-8"))
        make_pdf(str(data), slug)
        known[f"transcripts/{slug}.md"]["SHA-256"] = hashlib.sha256(p.read_bytes()).hexdigest()
        if not old or split(old)[1] != body:
            log.append(f"| {today} | {name} | [transcripts/{slug}.md](transcripts/{slug}.md) | {wording(split(old)[1], body) if old else 'New interview.'} | Edited in this repository |")
    if todo:
        write_rows(m, man)
    if log:
        c = data / "CORRECTIONS.md"
        c.write_text(c.read_text(encoding="utf-8").rstrip("\n") + "\n" + "\n".join(log) + "\n", encoding="utf-8", newline="\n")
    t = tables(col)
    if "keywords_csv" in t:      # the count beside each keyword is worked out, never typed
        n = Counter(k for r in rows(data / t["keywords_csv"]) for k in split_keywords(r["Keywords"]))
        ks = rows(data / t["keyword_list_csv"])
        if any(r["Interviews"] != str(n[r["Keyword"].strip()]) for r in ks):
            for r in ks:
                r["Interviews"] = str(n[r["Keyword"].strip()])
            write_rows(data / t["keyword_list_csv"], ks)
    return [s for s, _, _ in todo]


def sync_dataset(col: Collection, data: Path, accept: tuple = (), today: str | None = None) -> dict:
    bad = problems(col, data)
    if bad:
        raise Stop("The dataset does not agree with itself, so nothing was published:\n" + "\n".join(f"- {b}" for b in bad[:40]) + (f"\n- and {len(bad) - 40} more" if len(bad) > 40 else ""))
    done = refresh(col, data, today or date.today().isoformat(), accept)
    push(data, "Bring PDFs, counts and the correction log up to date" + (": " + ", ".join(done) if done else ""))
    return {"transcripts": done, "commit": git(data, "rev-parse", "HEAD").strip()}


# ---------- 3. Explorer ----------

def behind(col: Collection, data: Path, head: str) -> bool:
    if head == col.commit:
        return False
    r = subprocess.run(["git", "-C", str(data), "diff", "--quiet", col.commit, head, "--", "transcripts", *tables(col).values()])
    if r.returncode > 1:
        raise Stop("The dataset's history no longer holds the version Explorer was built from.")
    return r.returncode == 1


def update_explorer(root: Path, data: Path, head: str, accept: tuple = ()) -> dict:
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
    cfg.write_bytes(re.sub(rb'(?m)^commit = "[0-9a-f]{40}"', f'commit = "{head}"'.encode(), cfg.read_bytes(), count=1))      # no other line that names a version
    col = Collection(root=root)
    archive(data, head, root)
    fetch(col, root / "data" / "source.zip")
    write_lock(col)
    db = build(col, old)
    write_turn_index(db, col)
    now = db.execute("SELECT count(*) FROM turn").fetchone()[0]
    if now < 0.98 * len(old[1]) and not accept:      # a person who accepted a much shorter transcript has accepted this too
        raise Stop(f"Explorer would lose {len(old[1]) - now} passages.")
    write_reports(db, col)
    db.close()
    kinds = [r["change"] for r in read(col, "passage_changes.csv")[noted:]]
    return {k: kinds.count(k) for k in ("reworded", "added", "removed")}


def archive(data: Path, commit: str, root: Path) -> None:
    (root / "data").mkdir(exist_ok=True)
    git(data, "archive", "--format=zip", "--prefix=source/", "-o", str(root / "data" / "source.zip"), commit)


# ---------- 4. the public site ----------

def publish(root: Path, site: Path, accept: tuple = ()) -> bool:
    from .build import connect
    from .site import build_site
    col = Collection(root=root)
    was = json.loads((site / "release.json").read_text(encoding="utf-8"))
    if was["source_commit"] == col.commit:
        return False
    if not col.source.exists() or (earlier(col) or [""])[0] != col.commit:
        raise Stop("Explorer's database is not at the version to be published.")
    r = build_site(connect(col), col)
    if r["published"] + r["with_note"] < 0.98 * (was["published"] + was["with_note"]) and not accept:
        raise Stop("The rebuilt public site would lose passages.")
    for p in site.iterdir():
        if p.name not in (".git", "README.md"):
            shutil.rmtree(p) if p.is_dir() else p.unlink()
    shutil.copytree(r["folder"], site, dirs_exist_ok=True)
    return push(site, f"Dataset {col.commit[:12]}")


def sync_explorer(root: Path, data: Path, site: Path, accept: tuple = ()) -> dict:
    """Steps 3 and 4: Explorer, then its public site, moved to the dataset's current version."""
    col, out = Collection(root=root), {"passages": {}}
    head = git(data, "rev-parse", "HEAD").strip()
    if behind(col, data, head):
        out["passages"] = update_explorer(root, data, head, accept)
        push(root, f"Move to dataset {head[:12]}")
    elif (earlier(col) or [""])[0] != col.commit:      # a fresh copy, or someone moved Explorer by hand
        from .source import fetch
        archive(data, col.commit, root)
        fetch(col, root / "data" / "source.zip")
        build(col).close()
    out["published"] = publish(root, site, accept)
    return out
