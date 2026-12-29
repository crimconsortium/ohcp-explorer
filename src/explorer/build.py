"""Build the local database from the pinned source."""
from __future__ import annotations
import csv
import re
import sqlite3
from pathlib import Path

from . import __version__
from .catalog import tables
from .config import Collection
from .parse import parse, spoken_words
from .source import sha256, verify
from .speakers import Resolver
from .versions import mark, number, record, registry


def names(value) -> list[str]:
    return [n.strip() for n in (value or "").split(";") if n.strip()]


def section(turn_words: int, text: str, role: str, order: int, total: int, cfg: dict) -> str:
    """Mark interviewer recitals of a career and readings of an award citation. Rule-based and approximate."""
    if role != "interviewer" or turn_words < cfg["recital_words"]:
        return "talk"
    low = text.lower()
    if order <= cfg["opening_turns"] and sum(c in low for c in cfg["recital_cues"]) >= 4:
        return "interviewer_recital"
    if order > total * (1 - cfg["closing_share"]) and sum(c in low for c in cfg["citation_cues"]) >= 3:
        return "award_citation"
    return "talk"


def earlier(col: Collection) -> tuple[str, dict[str, str]] | None:
    """The version and passages of the database as it stands, read before a rebuild replaces it."""
    if not col.db_path.exists():
        return None
    db = sqlite3.connect(col.db_path)
    try:
        return db.execute("SELECT source_commit FROM collection").fetchone()[0], dict(db.execute("SELECT id, text FROM turn"))
    except (sqlite3.Error, TypeError):
        return None
    finally:
        db.close()


def build(col: Collection, before: tuple[str, dict[str, str]] | None = None) -> sqlite3.Connection:
    """With `before` (see earlier), changed passages are matched to their old numbers and the changes are written down.
    Without it, a passage that differs from turn_index.csv stops the build."""
    from .classwork import apply_decisions
    from .qa import run_checks
    from .search import build_index
    verify(col)
    col.data.mkdir(parents=True, exist_ok=True)
    col.db_path.unlink(missing_ok=True)
    db = sqlite3.connect(col.db_path)
    db.row_factory = sqlite3.Row
    db.executescript((Path(__file__).parent / "schema.sql").read_text(encoding="utf-8"))
    c = col.cfg
    db.execute("INSERT INTO collection VALUES (?,?,?,?,?,?,?)",
               (col.id, c["name"], c["source"]["repo"], col.commit, __version__, c["data_license"], c["attribution"]))
    joint = {j["duplicate"]: j for j in c.get("joint", [])}
    also = {j["canonical"]: j["interviewees"] for j in c.get("joint", [])}
    resolver = Resolver(col)
    reg, changes = registry(col), []
    paths = sorted(col.source.glob(c["source"]["transcripts"]))
    for path in paths:
        rel = path.relative_to(col.source).as_posix()
        raw = path.read_bytes()
        text = raw.decode("utf-8")
        p = parse(text, c["parse"]["recording_dividers"], c["parse"]["header_note"])
        slug, iid = p.front["slug"], f"{col.id}:{p.front['slug']}"
        dup = joint.get(slug)
        db.execute("INSERT INTO source_file VALUES (?,?,?,?,?,?,?)",
                   (rel, sha256(raw), "transcript", "processed",
                    f"Same recording as {dup['canonical']}. Turns are stored once, under that page. {dup['reason']}" if dup else None,
                    iid, len(text)))
        db.execute("INSERT INTO interview VALUES (?,?,?,?,?,?,?,?)",
                   (iid, col.id, slug, p.front["name"], p.front["type"], p.front["page_url"], rel,
                    f"{col.id}:{dup['canonical']}" if dup else None))
        panel = p.front["type"] == "panel"
        people = {(n, "interviewee") for n in also.get(slug, [p.front["name"]])}
        for i, r in enumerate(p.front["recordings"]):
            db.execute("INSERT INTO recording VALUES (?,?,?,?,?,?,?,?,?,?)",
                       (r["id"], iid, i, r.get("video_url"), r.get("caption"), r.get("interviewers"), r.get("year"),
                        r.get("length"), r.get("transcript_words"), int(any(t.recording == i for t in p.turns))))
            people |= {(n, "interviewer") for n in names(r.get("interviewers"))}
            people |= {(n, "panelist") for n in names(r.get("participants"))}
        interviewees = {n for n, r in people if r == "interviewee"}
        people = {(n, r) for n, r in people if r == "interviewee" or n not in interviewees}
        for i, s in enumerate(p.segments):
            db.execute("INSERT INTO segment VALUES (?,?,?,?,?)", (iid, i, s.kind, s.start, s.end))
        for n, r in sorted(people):
            db.execute("INSERT OR IGNORE INTO person(name) VALUES (?)", (n,))
            r = "subject" if panel and r == "interviewee" else r
            db.execute("INSERT OR IGNORE INTO interview_person SELECT ?, id, ? FROM person WHERE name=?", (iid, r, n))
        if dup:
            continue
        seen: dict[str, tuple[int, str]] = {}
        ids, ch = number(col, iid, [t.text for t in p.turns], reg, before and before[1])
        changes += ch
        for tid, t in zip(ids, p.turns):
            if t.label not in seen:
                r = resolver.resolve(slug, t.label, sorted(people))
                pid = None
                if r["person"]:
                    db.execute("INSERT OR IGNORE INTO person(name) VALUES (?)", (r["person"],))
                    pid = db.execute("SELECT id FROM person WHERE name=?", (r["person"],)).fetchone()[0]
                cur = db.execute("INSERT INTO speaker(interview_id,original_label,person_id,role,method,uncertain) VALUES (?,?,?,?,?,?)",
                                 (iid, t.label, pid, r["role"], r["method"], int(r["uncertain"])))
                seen[t.label] = (cur.lastrowid, r["role"])
            sid, role = seen[t.label]
            w = spoken_words(t.text)
            rid = p.front["recordings"][t.recording]["id"]
            db.execute("INSERT INTO turn VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                       (tid, iid, rid, t.order, sid, t.label_form, t.start, t.text_start, t.text_end,
                        t.text, w, section(w, t.text, role, t.order, len(p.turns), c["sections"])))
    for path in sorted(col.source.glob(c["source"]["pdfs"])):
        rel = path.relative_to(col.source).as_posix()
        iid = f"{col.id}:{path.stem}"
        ok = db.execute("SELECT 1 FROM interview WHERE id=?", (iid,)).fetchone()
        db.execute("INSERT INTO source_file VALUES (?,?,?,?,?,?,?)",
                   (rel, sha256(path.read_bytes()), "pdf", "excluded" if ok else "unresolved",
                    "PDF copy of a transcript. Kept for checking only, never counted." if ok else "No transcript with this name.",
                    iid if ok else None, None))
    for key, rel in tables(col).items():
        path = col.source / rel
        db.execute("INSERT INTO source_file VALUES (?,?,?,?,?,?,?)",
                   (rel, sha256(path.read_bytes()), "metadata", "excluded",
                    "Used to cross-check counts." if key in ("videos_csv", "interviews_csv") else "Shown beside the interviews, never counted as transcript.", None, None))
    if before:
        record(col, before[0], changes)
    run_checks(db, col)
    apply_decisions(db, col)
    build_index(db)
    db.commit()
    return db


def connect(col: Collection) -> sqlite3.Connection:
    if not col.db_path.exists():
        raise SystemExit("No database yet. Run: explorer build")
    db = sqlite3.connect(col.db_path)
    db.row_factory = sqlite3.Row
    return db


def source_text(col: Collection, rel: str) -> str:
    return (col.source / rel).read_bytes().decode("utf-8")


def get_turn(db: sqlite3.Connection, col: Collection, turn_id: str) -> dict:
    """Return a turn with its text read from the source file, not from the database."""
    r = db.execute("""SELECT t.*, s.original_label, s.role, s.reviewed_label, i.source_path, i.name AS interview, i.page_url
                      FROM turn t JOIN speaker s ON s.id=t.speaker_id JOIN interview i ON i.id=t.interview_id
                      WHERE t.id=?""", (turn_id,)).fetchone()
    if not r:
        raise KeyError(turn_id)
    exact = source_text(col, r["source_path"])[r["text_start"]:r["text_end"]]
    if exact != r["text"]:
        raise ValueError(f"{turn_id}: stored text no longer matches the source")
    return dict(r) | {"text": exact, "source_commit": col.commit}


def turn_index(db: sqlite3.Connection) -> list[tuple]:
    """A text-free fingerprint of every turn, so a change to the parser cannot quietly move an ID."""
    return [(r["id"], r["text_start"], r["text_end"], mark(r["text"]))
            for r in db.execute("SELECT * FROM turn ORDER BY interview_id, ord")]


def write_turn_index(db: sqlite3.Connection, col: Collection) -> None:
    with (col.dir / "turn_index.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["turn_id", "text_start", "text_end", "sha256_12"])
        w.writerows(turn_index(db))
