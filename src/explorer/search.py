"""Keyword search over speaker turns, with filters and surrounding context. Results are evidence to read, never a count of views."""
from __future__ import annotations
import re
import sqlite3
from collections import Counter
from dataclasses import dataclass, field

from .config import Collection

STOP = set("""a about after all also am an and any are as at be because been before being but by can could did do does doing done for from get got had has have he her him his how
i if in into is it its just like me more most my no not of on one or our out over say said says she should so some speak talk tell than that the their them then there these they this those
through to too up us was we were what when where which who whom whose why will with would you your anyone anybody someone""".split())
WEIGHTS = (1.0, 1.5, 0.3)   # the turn's words, whose interview it is, the question being answered
# Turns under 35 words get a weaker score, so a reply like "Yes." cannot outrank an answer just because the speaker's name matches.
TESTIMONY = ("interviewee", "panelist")


@dataclass
class Filters:
    interviews: list[str] = field(default_factory=list)    # page slugs
    roles: tuple[str, ...] = TESTIMONY                      # empty means every speaker
    person: str = ""                                        # who is speaking
    interviewer: str = ""
    year_from: int | None = None
    year_to: int | None = None
    doubtful: bool = False                                  # also turns whose speaker is in doubt, whatever role the label gives them


DOUBT = "SELECT turn_id FROM flag WHERE decision IS NULL AND ((priority=1 AND type LIKE 'label_%') OR type IN ('speaker_unresolved','speaker_uncertain'))"


def build_index(db: sqlite3.Connection) -> None:
    db.execute("DROP TABLE IF EXISTS turn_fts")
    db.execute("CREATE VIRTUAL TABLE turn_fts USING fts5(text, who, asked, tokenize='porter unicode61 remove_diacritics 2')")
    db.execute("""INSERT INTO turn_fts(rowid, text, who, asked) SELECT t.rowid, t.text, i.name || ' ' || coalesce(v.person, ''),
        CASE WHEN v.role IN ('interviewee','panelist') AND pv.role='interviewer' THEN p.text ELSE '' END
        FROM turn t JOIN interview i ON i.id=t.interview_id JOIN turn_speaker v ON v.turn_id=t.id
        LEFT JOIN turn p ON p.interview_id=t.interview_id AND p.ord=t.ord-1 AND p.recording_id=t.recording_id LEFT JOIN turn_speaker pv ON pv.turn_id=p.id""")


def read_query(q: str, aliases: list[dict] = (), common: list[str] = ()) -> dict:
    """"exact phrase" must appear, -word must not, and other words are ranked by how rare and how frequent they are."""
    q = re.sub("[\u201c\u201d]", '"', q).replace("\u2019", "'")
    phrases = [p.strip() for p in re.findall(r'"([^"]+)"', q) if re.search(r"\w", p)]
    rest = re.sub(r'"[^"]*"?', " ", q)
    drop = re.findall(r"(?:^|\s)-(\w[\w']*)", rest)
    rest = re.sub(r"(?:^|\s)-\w[\w']*", " ", rest)
    words = [w for w in dict.fromkeys(re.sub(r"'s?$", "", w) for w in re.findall(r"\w[\w']*", rest.lower())) if w and w not in STOP and w not in common]
    also = []
    for a in aliases:
        for x, y in ((a["variant"], a["canonical"]), (a["canonical"], a["variant"])):
            if re.search(rf"\b{re.escape(x)}\b", q, re.I):
                also.append(y)
    return {"must": phrases, "without": drop, "words": words, "also": also}


def understood(col: Collection, query: str) -> dict:
    """The query as the software read it, shown to the user so nothing is hidden."""
    return read_query(query, col.approved_aliases(), col.cfg.get("search", {}).get("common_words", []))


def fts(p: dict) -> str:
    quote = lambda s: '"' + s.replace('"', "") + '"'
    must = [f"text : {quote(x)}" for x in p["must"]]
    may = [quote(x) for x in p["words"] + p["also"]]
    if must:
        # Extra words then only affect the order, so an exact phrase is never lost for lack of them.
        core = " AND ".join(must)
        expr = f"({core}) AND ({core}{''.join(' OR ' + m for m in may)})"
    else:
        expr = " OR ".join(may)
    for x in p["without"]:
        expr = f"({expr}) NOT text : {quote(x)}" if expr else ""
    return expr


def allowed(db: sqlite3.Connection, f: Filters) -> tuple[str, list]:
    where, args = ["1"], []
    if f.interviews:
        ids = []
        for s in f.interviews:
            r = db.execute("SELECT coalesce(duplicate_of, id) FROM interview WHERE slug=?", (s,)).fetchone()
            if not r:
                raise ValueError(f"There is no interview page called '{s}'.")
            ids.append(r[0])
        where.append(f"t.interview_id IN ({','.join('?' * len(ids))})")
        args += ids
    if f.roles:
        where.append(f"(v.role IN ({','.join('?' * len(f.roles))}){f' OR t.id IN ({DOUBT})' if f.doubtful else ''})")
        args += f.roles
    if f.person:
        where.append("v.person LIKE ?")
        args.append(f"%{f.person}%")
    if f.interviewer:
        where.append("r.interviewers LIKE ?")
        args.append(f"%{f.interviewer}%")
    for op, y in ((">=", f.year_from), ("<=", f.year_to)):
        if y:
            where.append(f"r.year {op} ?")
            args.append(y)
    return " AND ".join(where), args


BASE = "FROM turn t JOIN interview i ON i.id=t.interview_id JOIN turn_speaker v ON v.turn_id=t.id LEFT JOIN recording r ON r.id=t.recording_id"


def ranked(db: sqlite3.Connection, col: Collection, query: str, f: Filters, depth: int = 1000, weights=WEIGHTS) -> list[tuple[str, str]]:
    """Best first: (turn, interview). Not yet limited per interview."""
    where, args = allowed(db, f)     # first, so a filter that names nothing is reported even when the query is empty
    expr = fts(understood(col, query))
    if not expr:
        return []
    q = f"SELECT t.id, t.interview_id {BASE} JOIN turn_fts x ON x.rowid=t.rowid WHERE turn_fts MATCH ? AND {where} ORDER BY bm25(turn_fts,?,?,?) * min(1.0, (t.words + 5) / 40.0), t.id LIMIT ?"
    return [tuple(r) for r in db.execute(q, [expr, *args, *weights, depth])]


def spread(rows: list[tuple[str, str]], limit: int, cap: int | None) -> list[str]:
    """Keep one long interview from filling the page."""
    seen, out = Counter(), []
    for tid, iid in rows:
        if cap and seen[iid] >= cap:
            continue
        seen[iid] += 1
        out.append(tid)
        if len(out) == limit:
            break
    return out


def card(db: sqlite3.Connection, turn_id: str) -> dict:
    r = db.execute(f"""SELECT t.id, t.text, t.ord, t.words, t.section, i.slug, i.name AS interview, i.page_url, i.source_path, r.video_url, r.year, r.interviewers,
        v.printed_label, v.person, v.role, v.reviewed {BASE} WHERE t.id=?""", (turn_id,)).fetchone()
    doubt = db.execute(f"SELECT 1 WHERE ? IN ({DOUBT})", (turn_id,)).fetchone()
    return dict(r) | {"speaker_in_doubt": bool(doubt)}


def search(db: sqlite3.Connection, col: Collection, query: str, filters: Filters | None = None, limit: int = 10, per_interview: int | None = 3, how: str = "keyword") -> dict:
    """how is keyword, meaning or both. Only keyword search can say how many turns contain the words."""
    f = filters or Filters()
    rows = ranked(db, col, query, f, depth=100000)
    matching, pages = len(rows), len({i for _, i in rows})
    if how != "keyword":
        from .semantic import Meaning, fuse
        where, args = allowed(db, f)
        near = Meaning(col).ranked(query, dict(db.execute(f"SELECT t.id, t.interview_id {BASE} WHERE {where}", args).fetchall()))
        rows = near if how == "meaning" else fuse(rows[:1000], near)
    if len(f.interviews) == 1:
        per_interview = None
    p = understood(col, query)
    return {"query": query, "how": how, "used": p, "matching_turns": matching, "matching_interviews": pages,
            "results": [card(db, t) for t in spread(rows, limit, per_interview)]}


def context(db: sqlite3.Connection, turn_id: str, before: int = 2, after: int = 2) -> list[dict]:
    t = db.execute("SELECT interview_id, recording_id, ord FROM turn WHERE id=?", (turn_id,)).fetchone()
    if not t:
        raise KeyError(turn_id)
    ids = db.execute("SELECT id FROM turn WHERE interview_id=? AND recording_id=? AND ord BETWEEN ? AND ? ORDER BY ord", (t[0], t[1], t[2] - before, t[2] + after)).fetchall()
    return [card(db, r[0]) | {"match": r[0] == turn_id} for r in ids]
