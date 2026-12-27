"""Judging AI answers: students decide whether each claim from Ask is supported by the words it points to.

The claims come from real Ask answers saved on this computer. Students see the claim and the highlighted source words,
never the software's own checks, so their judgments can measure how well those checks work.
"""
from __future__ import annotations
import json
import random
import sqlite3
from collections import Counter
from datetime import date

from .config import Collection

VERDICTS = ["Supported", "Too strong", "Not supported"]
FIELDS = ["ask_id", "question", "claim", "turn_id", "judgment", "votes_for", "votes_total", "assignment", "approved_by", "approved_on"]


def pool(col: Collection, model: str) -> tuple[list[dict], dict]:
    """Every claim from the latest answer to each question by this model. Claims resting on more than one turn are left out and counted."""
    from .versions import changed_since
    latest = {}
    path = col.data / "asked.jsonl"
    if not path.exists():
        raise SystemExit("No saved Ask answers on this computer. Ask some questions first.")
    for line in path.read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("model") == model and r.get("kind") == "local" and changed_since(col, r.get("source_commit", "")) is not None:
            latest[r["question"]] = r
    out, skipped = [], Counter()
    for r in latest.values():
        for n, c in enumerate(r["claims"], 1):
            turns = {e["turn_id"] for e in c["evidence"]}
            if len(turns) != 1:
                skipped["more than one turn"] += 1
                continue
            if turns & changed_since(col, r["source_commit"]).keys():
                skipped["passage has since changed"] += 1
                continue
            out.append({"ask_id": r["id"], "claim_no": n, "asked": r["question"], "claim_text": c["claim"], "turn": turns.pop(),
                        "spans": [[e["start"], e["end"]] for e in c["evidence"]], "notes": c["notes"], "model": r["model"], "digest": r.get("digest", "")})
    return out, {"questions": len(latest), "claims": len(out), "left_out": dict(skipped)}


def plan(col: Collection, name: str, model: str, blocks: int = 25, per_block: int = 4, shared: int = 6, seed: int = 1) -> dict:
    """Half the claims are ones the software flagged, half not, so both misses and false alarms can be measured. Students are not told which."""
    rng = random.Random(seed)
    claims, about = pool(col, model)
    need = shared + blocks * per_block
    flagged = [c for c in claims if c["notes"]]
    plain = [c for c in claims if not c["notes"]]
    take_f = min(len(flagged), need // 2)
    pick = rng.sample(flagged, take_f) + rng.sample(plain, min(len(plain), need - take_f))
    if len(pick) < need:
        raise SystemExit(f"Only {len(claims)} usable claims; this plan needs {need}. Ask more questions, or use fewer blocks.")
    rng.shuffle(pick)
    items = {}
    for n, c in enumerate(pick, 1):
        items[f"A{n:03d}"] = {"task": "claim", "turn": c["turn"], "origin": "flagged" if c["notes"] else "plain"} | {k: c[k] for k in ("ask_id", "claim_no", "asked", "claim_text", "spans", "notes")}
    ids = list(items)
    return {"assignment": name, "source_commit": col.commit, "seed": seed, "random_pool": len(claims), "kind": "claims", "model": model,
            "digest": pick[0]["digest"], "pool": about, "shared": ids[:shared],
            "blocks": [ids[shared + b * per_block: shared + (b + 1) * per_block] for b in range(blocks)], "items": items}


def make(db: sqlite3.Connection, col: Collection, name: str, model: str, students: int = 25):
    from . import classwork as W
    path = W.plan_path(col, name)
    if not path.exists():      # an assignment is fixed once made, so late packets still match early ones
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(plan(col, name, model, blocks=students), indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    return W.make(db, col, name, students)


def software_vs_class(d: dict) -> str:
    """For the class report: did the software's checks flag the claims the class found wanting, and only those?"""
    from .report import table
    agreed = [r for r in d["results"] if r["task"] == "claim" and r["settled"] and r["top"] in VERDICTS]
    good = [r for r in agreed if r["top"] == "Supported"]
    bad = [r for r in agreed if r["top"] != "Supported"]
    rows = [("Supported", len(good), sum(bool(r["notes"]) for r in good), "False alarms"),
            ("Too strong or not supported", len(bad), sum(bool(r["notes"]) for r in bad), "Caught; the rest were missed")]
    missed = [(r["id"], r["claim_text"], r["top"], r["asked"]) for r in bad if not r["notes"]]
    return ("Students did not see the software's checks. Half the claims were ones it had flagged, so these figures do not show how often claims are wrong in general.\n\n"
            + table(["Class agreed", "Claims", "Software had flagged", "Meaning"], rows)
            + ("\n**Missed by the software**\n\n" + table(["Item", "Claim", "Class", "Question"], missed) if missed else ""))


def adopt(col: Collection, a: dict, rows: list[dict], by: str) -> int:
    """Record approved judgments for evaluation. The file only grows."""
    from .classwork import append_rows
    path = col.dir / "claim_judgments.csv"
    have = set()
    if path.exists():
        import csv
        have = {(r["ask_id"], r["claim"], r["judgment"]) for r in csv.DictReader(path.open(encoding="utf-8", newline=""))}
    out, today = [], date.today().isoformat()
    for r in rows:
        it = a["items"][r["item_id"]]
        if r["class_answer"] not in VERDICTS or r["turn_id"] != it["turn"]:
            raise SystemExit(f"{r['item_id']}: '{r['class_answer']}' cannot be approved. Nothing was changed.")
        if (it["ask_id"], it["claim_text"], r["class_answer"]) in have:
            continue
        out.append((it["ask_id"], it["asked"], it["claim_text"], it["turn"], r["class_answer"], r["votes_for"], r["votes_total"], a["assignment"], by, today))
    append_rows(path, FIELDS, out)
    return len(out)
