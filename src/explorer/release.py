"""Decide, turn by turn, what a public export may contain. Unknown always means withhold."""
from __future__ import annotations
import sqlite3
import tomllib

from .config import Collection


def load_filter(col: Collection) -> dict:
    return tomllib.loads((col.dir / "release_filter.toml").read_text(encoding="utf-8"))


def decisions(db: sqlite3.Connection, rules: dict) -> dict[str, str]:
    out = {r[0]: "publish" for r in db.execute("SELECT id FROM turn")}
    listed = set(rules["extra_withhold"]) | set(rules["cleared"])
    unknown = listed - set(out)
    if unknown:
        raise ValueError(f"The release filter names turns that do not exist: {sorted(unknown)}")
    for tid, kind, prio in db.execute("SELECT turn_id, type, priority FROM flag"):
        if kind in rules["withhold"] or (kind in rules["withhold_priority_1"] and prio == 1):
            out[tid] = "withhold"
        elif kind in rules["notice"] and out[tid] == "publish":
            out[tid] = "notice"
    out.update({t: "publish" for t in rules["cleared"]})
    out.update({t: "withhold" for t in rules["extra_withhold"]})
    return out


def require_approval(rules: dict) -> None:
    if rules["status"] != "approved" or not rules["approved_by"]:
        raise SystemExit("The release filter has not been approved. No public files were built.")
