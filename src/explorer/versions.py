"""Keep passage numbers steady when a transcript changes on the official site.

A passage's number is its address: links, student answers and coding all point to it. When a transcript is
corrected, unchanged and reworded passages keep their numbers, new passages get numbers never used before,
and removed passages' numbers are retired. Every change is written down with its old and new words.

  turn_index.csv       the number of every passage, in reading order, with a fingerprint of its words
  passage_changes.csv  every passage reworded, added or removed since the first version
  versions.csv         which transcript version followed which, so older work can be checked against later changes
"""
from __future__ import annotations
import csv
import hashlib
from datetime import date
from difflib import SequenceMatcher

from .config import Collection

CHANGE_FIELDS = ["on", "source_commit", "turn_id", "change", "before", "after"]
VERSION_FIELDS = ["on", "from_commit", "to_commit"]


def mark(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def read(col: Collection, name: str) -> list[dict]:
    p = col.dir / name
    if not p.exists():
        return []
    with p.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def append(col: Collection, name: str, head: list[str], rows: list[tuple]) -> None:
    if not rows:
        return
    p = col.dir / name
    new = not p.exists()
    with p.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(head)
        w.writerows(rows)


def registry(col: Collection) -> dict[str, list[tuple[str, str]]]:
    """Each interview's passages in reading order: (number, fingerprint)."""
    out: dict[str, list[tuple[str, str]]] = {}
    for r in read(col, "turn_index.csv"):
        out.setdefault(r["turn_id"].rsplit(":", 1)[0], []).append((r["turn_id"], r["sha256_12"]))
    return out


def likeness(a: str, b: str) -> float:
    x, y = a.split(), b.split()
    if not x or not y:
        return float(a == b)
    if 2 * min(len(x), len(y)) / (len(x) + len(y)) < 0.5:
        return 0.0
    return SequenceMatcher(None, x, y, autojunk=False).ratio()


def pair(old: list[str], new: list[str]) -> list[tuple[int, int]]:
    """Match reworded passages in order, by how many words they share. Between matches, passages pair up only if their number is equal."""
    n, m = len(old), len(new)
    s = [[likeness(a, b) for b in new] for a in old]
    best = [[0.0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            best[i][j] = max(best[i + 1][j], best[i][j + 1], best[i + 1][j + 1] + s[i][j] if s[i][j] >= 0.5 else 0.0)
    got, i, j = [], 0, 0
    while i < n and j < m:
        if s[i][j] >= 0.5 and best[i][j] == best[i + 1][j + 1] + s[i][j]:
            got.append((i, j))
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            i += 1
        else:
            j += 1
    out, a, b = [], 0, 0
    for i, j in [*got, (n, m)]:
        if i - a == j - b:
            out += zip(range(a, i), range(b, j))
        if i < n:
            out.append((i, j))
        a, b = i + 1, j + 1
    return out


def align(iid: str, old: list[tuple[str, str]], old_text: dict[str, str], new: list[str], used: set[str]) -> tuple[list[str], list[tuple]]:
    """Numbers for the new passages, and what changed as (number, change, before, after)."""
    ids: list[str | None] = [None] * len(new)
    changes = []
    for op, i1, i2, j1, j2 in SequenceMatcher(None, [h for _, h in old], [mark(t) for t in new], autojunk=False).get_opcodes():
        if op == "equal":
            for i, j in zip(range(i1, i2), range(j1, j2)):
                ids[j] = old[i][0]
            continue
        was = [old_text[t] for t, _ in old[i1:i2]]
        for i, j in pair(was, new[j1:j2]):
            ids[j1 + j] = old[i1 + i][0]
            changes.append((old[i1 + i][0], "reworded", was[i], new[j1 + j]))
    last = max([int(t.rsplit(":t", 1)[1]) for t in used | {t for t, _ in old} if t.startswith(iid + ":t")] or [0])
    for j, t in enumerate(ids):
        if t is None:
            last += 1
            ids[j] = f"{iid}:t{last:04d}"
            changes.append((ids[j], "added", "", new[j]))
    changes += [(t, "removed", old_text[t], "") for t, _ in old if t not in set(ids)]
    return ids, changes


def number(col: Collection, iid: str, texts: list[str], reg: dict, old_text: dict[str, str] | None) -> tuple[list[str], list[tuple]]:
    """The number of each passage of one interview. A mismatch is an error unless old_text is given, which allows renumbering."""
    if iid not in reg:
        return [f"{iid}:t{n:04d}" for n in range(1, len(texts) + 1)], []
    old = reg[iid]
    if [h for _, h in old] == [mark(t) for t in texts]:
        return [t for t, _ in old], []
    if old_text is None:
        raise SystemExit(f"The passages of {iid} no longer match turn_index.csv. Review the change, then run: explorer build --write-index")
    used = {r["turn_id"] for r in read(col, "passage_changes.csv")}
    return align(iid, old, old_text, texts, used)


def record(col: Collection, before: str, changes: list[tuple]) -> None:
    today = date.today().isoformat()
    append(col, "passage_changes.csv", CHANGE_FIELDS, [(today, col.commit, *c) for c in changes])
    if before != col.commit:
        append(col, "versions.csv", VERSION_FIELDS, [(today, before, col.commit)])


def changed_since(col: Collection, commit: str) -> dict[str, str] | None:
    """Passages reworded or removed after an earlier version, or None if that version is not one of ours."""
    after, c = [], commit
    follow = {r["from_commit"]: r["to_commit"] for r in read(col, "versions.csv")}
    while c != col.commit:
        c = follow.pop(c, None)
        if c is None:
            return None
        after.append(c)
    return {r["turn_id"]: r["change"] for r in read(col, "passage_changes.csv") if r["source_commit"] in after and r["change"] != "added"}


def removed(col: Collection) -> set[str]:
    return {r["turn_id"] for r in read(col, "passage_changes.csv") if r["change"] == "removed"}
