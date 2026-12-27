"""Compare ways of searching on a fixed set of questions, and turn the results into passages for students to judge."""
from __future__ import annotations
import csv
import json
import random
import sqlite3
import time
from collections import defaultdict
from statistics import median

from .config import Collection
from .search import Filters, allowed, BASE, ranked, spread

TOP = 10
ANSWERS = "Answers it"
NAMES = {"keyword": "Keyword", "meaning": "Meaning", "both": "Both combined"}


def questions(col: Collection) -> list[dict]:
    return list(csv.DictReader((col.dir / "questions.csv").open(encoding="utf-8", newline="")))


def judged(col: Collection) -> dict[str, dict[str, str]]:
    """Approved class judgments: question -> turn -> answer. The latest row wins."""
    p, out = col.dir / "relevance.csv", defaultdict(dict)
    if p.exists():
        for r in csv.DictReader(p.open(encoding="utf-8", newline="")):
            out[r["question_id"]][r["turn_id"]] = r["decision"]
    return out


def run(db: sqlite3.Connection, col: Collection) -> tuple[dict, dict]:
    """Every method gets the same questions, the same eligible turns and the same limit per interview."""
    try:
        from .semantic import Meaning, fuse
        mean = Meaning(col)
    except (ImportError, SystemExit):
        mean = None
    where, args = allowed(db, Filters())
    allow = dict(db.execute(f"SELECT t.id, t.interview_id {BASE} WHERE {where}", args).fetchall())
    found, ms = defaultdict(dict), defaultdict(list)
    for q in questions(col):
        a = time.perf_counter()
        kw = ranked(db, col, q["question"], Filters())
        b = time.perf_counter()
        found["keyword"][q["id"]] = spread(kw, TOP, 3)
        ms["keyword"].append(1000 * (b - a))
        if mean:
            me = mean.ranked(q["question"], allow)
            c = time.perf_counter()
            found["meaning"][q["id"]] = spread(me, TOP, 3)
            found["both"][q["id"]] = spread(fuse(kw, me), TOP, 3)
            ms["meaning"].append(1000 * (c - b))
            ms["both"].append(1000 * (time.perf_counter() - a))
    return dict(found), {k: median(v) for k, v in ms.items()}


def score(qs: list[dict], got: dict[str, list[str]], right: dict[str, set[str]]) -> dict:
    """Recall@10: share of the known answers in the first ten results. MRR: one divided by the rank of the first right one, averaged."""
    qs = [q for q in qs if right.get(q["id"])]
    ranks = [next((n for n, t in enumerate(got[q["id"]], 1) if t in right[q["id"]]), 0) for q in qs]
    n = len(qs)
    return {"n": n, "hit": sum(r > 0 for r in ranks), "first": sum(r == 1 for r in ranks),
            "recall": sum(len(right[q["id"]] & set(got[q["id"]])) / len(right[q["id"]]) for q in qs) / n if n else None,
            "mrr": sum(1 / r for r in ranks if r) / n if n else None, "ranks": dict(zip((q["id"] for q in qs), ranks))}


def report(db: sqlite3.Connection, col: Collection) -> dict:
    from .report import table, write_csv
    qs, (found, ms) = questions(col), run(db, col)
    drafted = {q["id"]: {q["turn_id"]} for q in qs}
    votes = judged(col)
    agreed = {q: {t for t, d in v.items() if d == ANSWERS} for q, v in votes.items()}
    f2 = lambda x: "" if x is None else f"{x:.2f}"

    def rows(right, sets):
        out = []
        for label, keep in sets:
            for m in found:
                s = score([q for q in qs if keep(q)], found[m], right)
                if s["n"]:
                    out.append((label, NAMES[m], s["n"], s["hit"], s["first"], f2(s["recall"]), f2(s["mrr"])))
        return out
    head = ["Questions", "Search", "Number", "Found in first ten", "Ranked first", "Recall@10", "MRR"]
    main = rows(drafted, [("Held back for testing", lambda q: q["set"] == "test"), ("Used while adjusting", lambda q: q["set"] == "tune"), ("All", lambda q: True)])
    each = {m: score(qs, found[m], drafted)["ranks"] for m in found}
    duel = ""
    if "both" in each:
        for m in ("keyword", "meaning"):
            up = sum((1 / a if a else 0) > (1 / b if b else 0) for a, b in zip(each["both"].values(), each[m].values()))
            down = sum((1 / a if a else 0) < (1 / b if b else 0) for a, b in zip(each["both"].values(), each[m].values()))
            duel += f"Combined search ranked the answer higher than {NAMES[m].lower()} search on {up} questions and lower on {down}. "
    cls = rows(agreed, [("Judged by the class", lambda q: True)]) if agreed else []
    notes = "".join(f"- {q['id']}: {q['note']}\n" for q in qs if q.get("note"))
    md = f"""# Search test

Written by `explorer evaluate`. Source version `{col.commit[:12]}`.

**Provisional.** An AI assistant wrote the {len(qs)} questions after reading one passage for each. Students have {'judged ' + str(len(votes)) + ' of them' if votes else 'not checked them yet'}.

## Results against the drafted answers

{table(head, main)}
**Recall@10** is the share of known answers that appear in the first ten results. **MRR** (mean reciprocal rank) is higher when the answer is nearer the top: 1 means always first, 0.5 is typical of second place.

{duel}

## Results against the class's judgments

{table(head, cls) if cls else "None yet. Students judge these passages in the `review-2` packet. Once approved, this section fills in." + chr(10)}
## Typical time per question

{table(["Search", "Median milliseconds"], [(NAMES[m], f"{v:.0f}") for m, v in ms.items()])}
Times are from the computer that wrote this report.

## How to read this

- Each question has one drafted answer. Other passages may answer it as well or better, so these figures understate all three searches.
- A question written from a passage tends to share its words. That favors keyword search.
- With this few questions, a difference of one or two is not evidence that one search is better.
- Weights for keyword search were chosen on the "used while adjusting" questions only. Judge by the held-back ones.
{notes}- Class judgments cover only the top few keyword and meaning results plus the drafted answer, so an answer that every search missed stays unknown.

## Every question

Rank of the drafted answer. "No" means it was not in the first ten.

{table(["ID", "Question", *[NAMES[m] for m in found]], [(q["id"], q["question"], *[each[m][q["id"]] or "No" for m in found]) for q in qs])}"""
    (col.reports / "SEARCH_TEST.md").write_text(md, encoding="utf-8", newline="\n")
    return {m: {k: v for k, v in score([q for q in qs if q["set"] == "test"], found[m], drafted).items() if k != "ranks"} for m in found}


def plan_review(db: sqlite3.Connection, col: Collection, name: str, depth: int = 4, blocks: int = 25, seed: int = 2) -> dict:
    """Two questions go to everyone. The rest go around the class in overlapping pairs. No item says which search found it."""
    from .classwork import plan_path
    found, _ = run(db, col)
    if "meaning" not in found:
        raise SystemExit("Both kinds of search are needed to choose passages fairly. Run: explorer meaning")
    rng, qs = random.Random(seed), questions(col)
    rng.shuffle(qs)
    items, by_q = [], {}
    for q in qs:
        pool = {}
        for m in ("keyword", "meaning"):
            for t in found[m][q["id"]][:depth]:
                pool.setdefault(t, m)
        pool.setdefault(q["turn_id"], "drafted")
        by_q[q["id"]] = [{"task": "relevance", "turn": t, "origin": o, "question_id": q["id"], "question": q["question"]} for t, o in pool.items()]
        items += by_q[q["id"]]
    order = items[:]
    rng.shuffle(order)
    for n, i in enumerate(order, 1):
        i["id"] = f"R{n:03d}"
    ids = lambda some: [i["id"] for q in some for i in by_q[q["id"]]]
    rest = qs[2:]
    a = {"assignment": name, "source_commit": col.commit, "seed": seed, "random_pool": 0, "shared": ids(qs[:2]),
         "blocks": [ids([rest[(2 * b + k) % len(rest)] for k in (0, 1)]) for b in range(blocks)],
         "items": {i["id"]: {k: v for k, v in i.items() if k != "id"} for i in sorted(order, key=lambda i: i["id"])}}
    path = plan_path(col, name)
    if path.exists():
        raise SystemExit(f"'{name}' already exists. An assignment never changes once made.")
    path.write_text(json.dumps(a, indent=1), encoding="utf-8", newline="\n")
    return a
