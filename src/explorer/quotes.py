"""Exact quotes. A quote is shown only when it is found, word for word, in the turn it names.

The only differences allowed are spacing and curly versus straight quotation marks.
A quote that fails is refused with a reason. It is never repaired, trimmed or matched to the nearest text.
"""
from __future__ import annotations
import sqlite3
from dataclasses import dataclass

from .build import get_turn
from .config import Collection

STRAIGHT = {"\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"'}


@dataclass(frozen=True)
class Quote:
    ok: bool
    turn_id: str
    reason: str = ""
    text: str = ""          # taken from the source, never from the caller
    start: int = -1         # position inside the turn
    end: int = -1
    label: str = ""
    person: str | None = None
    role: str = ""
    source_path: str = ""
    source_commit: str = ""


def plain(text: str) -> tuple[str, list[int]]:
    """Even out spacing and quotation marks, remembering where each character came from."""
    out, where = [], []
    for i, c in enumerate(text):
        if c.isspace():
            if out and out[-1] == " ":
                continue
            c = " "
        out.append(STRAIGHT.get(c, c))
        where.append(i)
    return "".join(out), where


def find(quote: str, text: str) -> tuple[int, int] | None:
    q = plain(quote)[0].strip()
    t, where = plain(text)
    at = t.find(q) if q else -1
    while at >= 0:
        end = at + len(q)
        cuts = (at and t[at - 1].isalnum() and q[0].isalnum()) or (end < len(t) and t[end].isalnum() and q[-1].isalnum())
        if not cuts:
            return where[at], where[end - 1] + 1
        at = t.find(q, at + 1)
    return None


def check(db: sqlite3.Connection, col: Collection, turn_id: str, quote: str, person: str | None = None) -> Quote:
    """Look for a quote in one turn. Give a person's name to also check who is speaking."""
    if not any(c.isalnum() for c in quote):
        return Quote(False, turn_id, "The quote has no words.")
    try:
        t = get_turn(db, col, turn_id)
    except KeyError:
        return Quote(False, turn_id, "There is no such turn.")
    who = db.execute("SELECT * FROM turn_speaker WHERE turn_id=?", (turn_id,)).fetchone()
    if person and who["person"] != person:
        return Quote(False, turn_id, f"The speaker of this turn is {who['person'] or who['printed_label']}, not {person}.")
    span = find(quote, t["text"])
    if span:
        return Quote(True, turn_id, "", t["text"][span[0]:span[1]], *span, who["printed_label"], who["person"], who["role"], t["source_path"], col.commit)
    if find(quote.replace("*", ""), t["text"].replace("*", "")):
        return Quote(False, turn_id, "The words match, but the source has formatting marks (such as *italics*) that the quote leaves out or adds.")
    for r in db.execute("SELECT id, text FROM turn WHERE interview_id=? ORDER BY ord", (t["interview_id"],)):
        if find(quote, r["text"]):
            return Quote(False, turn_id, f"These words are not in this turn. They are in {r['id']}.")
    return Quote(False, turn_id, "These words are not in this turn.")


def span(db: sqlite3.Connection, col: Collection, turn_id: str, start: int, end: int) -> Quote:
    """Build a quote from positions, for when software or a person picks a passage and never types it."""
    t = get_turn(db, col, turn_id)
    if not 0 <= start < end <= len(t["text"]):
        return Quote(False, turn_id, "Those positions are outside the turn.")
    who = db.execute("SELECT * FROM turn_speaker WHERE turn_id=?", (turn_id,)).fetchone()
    return Quote(True, turn_id, "", t["text"][start:end], start, end, who["printed_label"], who["person"], who["role"], t["source_path"], col.commit)
