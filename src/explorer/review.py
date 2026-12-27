"""Evaluation by a different model. A second model, from a different maker, gives an independent opinion on Ask's claims and on coding.

Agreement between two models is not accuracy: two models can share a mistake. Students' approved judgments are the reference;
these figures say where to look first and give the checks a second, independent test.
"""
from __future__ import annotations
import csv
import json
from collections import Counter
from datetime import datetime, timezone

from .ask import CHECK, CHECK_SCHEMA
from .coding import VALUES, kappa, results, store
from .config import Collection
from .versions import changed_since

def latest_answers(col: Collection, model: str) -> list[dict]:
    latest = {}
    for line in (col.data / "asked.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        if r.get("model") == model and r.get("kind") == "local" and changed_since(col, r.get("source_commit", "")) is not None:
            latest[r["question"]] = r
    return [r for r in latest.values() if r["claims"]]


def flags(notes: list[str]) -> tuple[bool, bool]:
    """(word rules flagged it, the answering model's own second look flagged it)."""
    ai = any(n.startswith("AI wording check") for n in notes)
    return any(not n.startswith("AI wording check") and "gave no result" not in n for n in notes), ai


def review_claims(col: Collection, reviewer, answered_by: str = "qwen3:14b") -> dict:
    """The reviewer compares every saved claim with its quoted words, one answer at a time."""
    out_path = col.data / "reviews" / f"claims_{reviewer.name.replace(':', '-')}.jsonl"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    done = {}
    if out_path.exists():
        for line in out_path.read_text(encoding="utf-8").splitlines():
            x = json.loads(line)
            done[(x["ask_id"], x["claim_no"])] = x
    from .models import ModelError
    with out_path.open("a", encoding="utf-8") as f:
        for r in latest_answers(col, answered_by):
            if all((r["id"], n) in done for n in range(1, len(r["claims"]) + 1)):
                continue
            data = json.dumps([{"number": n, "claim": c["claim"], "words": [e["text"] for e in c["evidence"]]} for n, c in enumerate(r["claims"], 1)], ensure_ascii=False)
            try:
                got, about = reviewer.chat(CHECK, data, CHECK_SCHEMA)
                seen = {x.get("number"): x.get("result") for x in got.get("results", []) if isinstance(x, dict)}
            except ModelError as e:
                seen, about = {}, {"error": str(e)}
            for n, c in enumerate(r["claims"], 1):
                rule, own = flags(c["notes"])
                v = seen.get(n)
                x = {"ask_id": r["id"], "claim_no": n, "question": r["question"], "claim": c["claim"], "turns": sorted({e["turn_id"] for e in c["evidence"]}),
                     "rules_flagged": rule, "own_check_flagged": own, "reviewer": reviewer.name, "reviewer_digest": about.get("digest", ""),
                     "verdict": v if v in ("same strength", "too strong", "not there") else "no result", "reviewed_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                done[(r["id"], n)] = x
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
    return {"path": out_path, "claims": list(done.values())}


def claims_summary(rows: list[dict]) -> dict:
    n = len(rows)
    weak = [r for r in rows if r["verdict"] in ("too strong", "not there")]
    flagged = lambda r: r["rules_flagged"] or r["own_check_flagged"]
    tab = Counter((r["verdict"], "flagged" if flagged(r) else "not flagged") for r in rows)
    pairs = [("weak" if r["verdict"] != "same strength" else "fine", "weak" if flagged(r) else "fine") for r in rows if r["verdict"] != "no result"]
    own = [("weak" if r["verdict"] != "same strength" else "fine", "weak" if r["own_check_flagged"] else "fine") for r in rows if r["verdict"] != "no result"]
    return {"claims": n, "verdicts": Counter(r["verdict"] for r in rows), "table": tab, "kappa_any": kappa(pairs), "kappa_own": kappa(own),
            "weak_unflagged": [r for r in weak if not flagged(r)], "fine_flagged": sum(1 for r in rows if r["verdict"] == "same strength" and flagged(r))}


def compare_runs(db, col: Collection, a: str, b: str) -> list[dict]:
    """Two coding runs on the same turns and codebook version: how often do they agree, code by code?"""
    ra, rb = results(db, col, a), results(db, col, b)
    if (ra["run"]["codebook"], ra["run"]["version"]) != (rb["run"]["codebook"], rb["run"]["version"]):
        raise SystemExit("The two runs use different codebooks or versions.")
    va = {(x["turn_id"], x["code"]): x["value"] for x in ra["rows"]}
    vb = {(x["turn_id"], x["code"]): x["value"] for x in rb["rows"]}
    out = []
    for c in ra["codes"]:
        keys = [k for k in va if k[1] == c["code"] and k in vb]
        both = [(va[k], vb[k]) for k in keys if va[k] in ("present", "absent") and vb[k] in ("present", "absent")]
        out.append({"code": c["code"], "name": c["name"], "shared_turns": len(keys), "compared": len(both),
                    "present_a": sum(x == "present" for x, _ in both), "present_b": sum(y == "present" for _, y in both),
                    "both_present": sum(x == y == "present" for x, y in both), "agree": sum(x == y for x, y in both), "kappa": kappa(both),
                    "left_out": len(keys) - len(both)})
    return out


def write_report(db, col: Collection, claim_rows: list[dict], runs: tuple[str, str] | None) -> str:
    from .report import table
    s = claims_summary(claim_rows)
    f2 = lambda k: "cannot be computed" if k is None else f"{k:.2f}"
    reviewer = claim_rows[0]["reviewer"] if claim_rows else "none"
    in_class = set()
    p = col.dir / "assignments" / "review-3.json"
    if p.exists():
        in_class = {(i["ask_id"], i["claim_no"]) for i in json.loads(p.read_text(encoding="utf-8"))["items"].values()}
    v = s["verdicts"]
    md = f"""# Evaluation by a different model

Written by `explorer review`. Counts come from ordinary code.

**What this is and is not.** {reviewer} (made by Microsoft) reviewed work done by qwen3:14b (made by Alibaba), both on Scott's RTX computer. Agreement between two models is not accuracy: they can share a mistake, and either can be wrong. Students' approved judgments (`review-3`, `coding-1`) are the reference when they arrive. Until then, these figures show where to look first.

## 1. Ask: are claims true to their quotes?

{reviewer} compared each of {s['claims']} saved claims with the exact words it rests on, using the same instructions as Ask's own second look.

{table(["Reviewer's verdict", "Claims", "Ask's checks had flagged", "Not flagged"], [(k, v[k], s['table'][(k, 'flagged')], s['table'][(k, 'not flagged')]) for k in ("same strength", "too strong", "not there", "no result")])}
- Claims the reviewer found too strong or not there that no check had flagged: **{len(s['weak_unflagged'])}**.
- Claims the reviewer found fine that a check had flagged: **{s['fine_flagged']}**.
- Agreement between the reviewer and any check (word rules or qwen3's own second look), as Cohen's kappa: {f2(s['kappa_any'])}. Between the reviewer and qwen3's own second look only: {f2(s['kappa_own'])}.

**Weak claims no check flagged** (the reviewer's view; students judge the ones marked "in review-3"):

{table(["Claim", "Reviewer", "Question", "In review-3"], [(r['claim'], r['verdict'], r['question'], "yes" if (r['ask_id'], r['claim_no']) in in_class else "") for r in s['weak_unflagged']])}
"""
    if runs:
        cmp = compare_runs(db, col, *runs)
        md += f"""
## 2. Coding: does a second model code the same way?

Run A `{runs[0]}`; run B `{runs[1]}`. Same codebook version, same turns. Only turns where both said present or absent are compared.

{table(["Code", "Compared", "A present", "B present", "Both present", "Agree", "Cohen's kappa", "Left out (uncertain or failed)"],
       [(f"{c['code']}: {c['name']}", c['compared'], c['present_a'], c['present_b'], c['both_present'], f"{c['agree']} of {c['compared']}", f2(c['kappa']), c['left_out']) for c in cmp])}
A low kappa means at least one model is unreliable on that code; a high one does not mean either is right.
"""
    md += f"""
## {3 if runs else 2}. Search

See [the search test](SEARCH_TEST.md). One known failure is not yet fixed: very short turns can outrank the answer (KNOWN_ISSUES.md). The fix waits for Scott because it changes the results students are judging in `review-2`.
"""
    return md
