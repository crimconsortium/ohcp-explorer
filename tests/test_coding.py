"""Systematic analysis, tested with a pretend AI and a simulated class. No real student work is stored here."""
import csv
import io
import json
import random
import re
import shutil
import uuid
from pathlib import Path

import pytest
from explorer import classwork as W
from explorer import coding as K
from explorer.ask import sentences
from explorer.build import build
from explorer.config import Collection
from explorer.models import ModelError

SLUGS = ["marvinwolfgang", "travishirschi"]
UTAH = "ohcp:travishirschi:t0001"


@pytest.fixture()
def lab(col):
    """A throwaway copy of the collection and its data, so nothing here touches the real ones."""
    c = Collection()
    tmp = c.root / "data" / f"test-{uuid.uuid4().hex[:8]}"
    tmp.mkdir(parents=True)
    source = c.source
    c.dir = Path(shutil.copytree(col.dir, tmp / "ohcp"))
    for f in ("class_decisions.csv", "categories.csv", "relevance.csv", "coding_decisions.csv"):
        (c.dir / f).unlink(missing_ok=True)
    for f in (c.dir / "codebooks").glob("*.lock.json"):
        f.unlink()
    c.data = tmp / "data"
    c.data.mkdir()
    c.source, c.db_path = source, c.data / "t.sqlite3"
    db = build(c)
    yield c, db
    db.close()
    shutil.rmtree(tmp, ignore_errors=True)


class Fake:
    """A pretend local model. It marks 'school' present when a sentence names a university, and can be told to misbehave."""
    kind, name = "local", "fake"

    def __init__(self, fail_on=(), bad_on=(), typed_on=()):
        self.fail_on, self.bad_on, self.typed_on, self.calls = set(fail_on), set(bad_on), set(typed_on), 0

    def chat(self, system, user, schema):
        self.calls += 1
        d = json.loads(user)
        text = " ".join(d["sentences"].values())
        if any(k in text for k in self.fail_on):
            raise ModelError("pretend failure")
        hits = [int(n) for n, s in d["sentences"].items() if re.search(r"\bUniversity of\b", s)]
        out = {c: {"value": "absent", "sentences": []} for c in schema["required"]}
        if hits:
            out["school"] = {"value": "present", "sentences": hits}
        if any(k in text for k in self.bad_on):
            out["school"] = {"value": "present", "sentences": [999]}
        if any(k in text for k in self.typed_on):
            out["mentor"] = {"value": "present", "sentences": []}
        out["career"] = {"value": "uncertain", "sentences": []} if "advice" in text.lower() else out["career"]
        return out, {"model": "fake", "digest": "", "tokens_in": 0, "tokens_out": 0}


def freeze(c):
    cb = K.Codebook(c, "pilot")
    cb.freeze("Test")
    return cb


def test_kappa_matches_the_textbook_example():
    # Wikipedia's worked example: 20 yes-yes, 5 yes-no, 10 no-yes, 15 no-no gives kappa 0.4.
    pairs = [("y", "y")] * 20 + [("y", "n")] * 5 + [("n", "y")] * 10 + [("n", "n")] * 15
    assert K.kappa(pairs) == pytest.approx(0.4)
    assert K.kappa([("y", "y")] * 5) is None        # everyone chose one answer: chance agreement is total, so kappa says nothing


def test_alpha_matches_krippendorffs_worked_example():
    # Krippendorff (2011), "Computing Krippendorff's alpha-reliability", nominal data, 4 observers, 12 units: alpha 0.743.
    A = [1, 2, 3, 3, 2, 1, 4, 1, 2, None, None, None]
    B = [1, 2, 3, 3, 2, 2, 4, 1, 2, 5, None, 3]
    C = [None, 3, 3, 3, 2, 3, 4, 2, 2, 5, 1, None]
    D = [1, 2, 3, 3, 2, 4, 4, 1, 2, 5, 1, None]
    units = [[v for v in col if v is not None] for col in zip(A, B, C, D)]
    assert W.alpha(units) == pytest.approx(0.743, abs=0.001)


def test_a_run_needs_a_frozen_unchanged_codebook(lab):
    c, db = lab
    cb = K.Codebook(c, "pilot")
    with pytest.raises(SystemExit, match="not frozen"):
        K.start_run(db, c, cb, Fake(), {}, [])
    freeze(c)
    cb.path.write_text(cb.text.replace("at any level", "at any level at all"), encoding="utf-8")
    with pytest.raises(SystemExit, match="changed after it was frozen"):
        K.start_run(db, c, K.Codebook(c, "pilot"), Fake(), {}, [])
    with pytest.raises(SystemExit, match="already frozen"):
        K.Codebook(c, "pilot").freeze("Someone")


def test_only_interviewee_talk_is_eligible(lab):
    c, db = lab
    cb = freeze(c)
    turns = K.eligible(db, cb, SLUGS)
    assert UTAH in turns
    rows = db.execute(f"""SELECT v.role, t.section, t.words FROM turn t JOIN turn_speaker v ON v.turn_id=t.id
        WHERE t.id IN ({','.join('?' * len(turns))})""", turns).fetchall()
    assert {r[0] for r in rows} == {"interviewee"} and {r[1] for r in rows} == {"talk"} and min(r[2] for r in rows) >= cb.min_words
    assert "ohcp:marvinwolfgang:t0062" not in turns       # Freda Adler's question printed under a doubtful label
    assert not set(turns) & {r[0] for r in db.execute(K.DOUBT)}


def test_every_turn_gets_a_status_and_evidence_is_the_source(lab):
    c, db = lab
    cb = freeze(c)
    turns = K.eligible(db, cb, SLUGS)
    m = Fake(fail_on=["Patterns in Criminal Homicide"], bad_on=["Arthur Beeley"], typed_on=["subculture"])
    rid = K.start_run(db, c, cb, m, {"description": "test"}, turns)
    K.run(db, c, rid, m, limit=10)
    d = K.results(db, c, rid)
    for code in d["codes"]:
        assert sum(code[v] for v in K.VALUES) == code["of"] == len(turns)       # no silent gaps
        assert code["not_processed"] == len(turns) - 10
    K.run(db, c, rid, m)                                                     # resume finishes; nothing is redone
    d = K.results(db, c, rid)
    assert all(code["not_processed"] == 0 for code in d["codes"])
    s = K.store(c)
    assert s.execute("SELECT count(*) FROM ai_coding WHERE run_id=?", (rid,)).fetchone()[0] == len(turns) * 3
    assert s.execute("SELECT finished_at FROM run WHERE id=?", (rid,)).fetchone()[0]
    by = {(r["turn_id"], r["code"]): r for r in d["rows"]}
    # Hirschi's opening names Utah but also Arthur Beeley, where the pretend AI gives a sentence that does not exist: failed, not repaired.
    assert by[(UTAH, "school")]["value"] == "failed" and by[(UTAH, "school")]["evidence"] == ""
    for r in d["rows"]:
        if r["value"] == "present":
            text = db.execute("SELECT text FROM turn WHERE id=?", (r["turn_id"],)).fetchone()[0]
            assert all(p in text for p in r["evidence"].split(" [...] "))     # shown words come from the source
        if r["code"] == "mentor" and r["value"] != "absent":
            assert r["value"] == "failed"                                    # present without evidence is never counted
    assert any(r["value"] == "failed" and "pretend failure" in r["reason"] for r in d["rows"])
    assert any(r["value"] == "present" and r["code"] == "school" for r in d["rows"])
    out = K.write_results(db, c, rid)
    md = (out / "REPORT.md").read_text(encoding="utf-8")
    assert K.NOT_VALIDATED in md and f"of {len(turns)}" in md
    assert len((out / "results.jsonl").read_text(encoding="utf-8").splitlines()) == len(turns) * 3


def test_counts_match_a_hand_count(lab):
    c, db = lab
    cb = freeze(c)
    turns = K.eligible(db, cb, ["travishirschi"])
    m = Fake()
    rid = K.start_run(db, c, cb, m, {}, turns)
    K.run(db, c, rid, m)
    texts = {t: db.execute("SELECT text FROM turn WHERE id=?", (t,)).fetchone()[0] for t in turns}
    by_hand = sum(any(re.search(r"\bUniversity of\b", texts[t][a:b]) for a, b in sentences(texts[t])) for t in turns)
    school = next(x for x in K.results(db, c, rid)["codes"] if x["code"] == "school")
    assert school["present"] == by_hand and school["of"] == len(turns)


def test_a_long_turn_is_coded_in_pieces(lab, monkeypatch):
    c, db = lab
    cb = freeze(c)
    monkeypatch.setattr(K, "CHUNK_WORDS", 200)
    m = Fake()
    got = K.code_turn(db, cb, m, UTAH)
    assert m.calls > 1 and got["school"]["value"] == "present"
    text = db.execute("SELECT text FROM turn WHERE id=?", (UTAH,)).fetchone()[0]
    assert any("University of Utah" in text[a:b] for a, b in got["school"]["spans"])


def returned(a, coder, answer):
    base = {f: "" for f in W.FIELDS} | {"packet": f"ohcp/{a['assignment']}", "coder": coder, "last_saved": "2027-02-01T10:00:00Z"}
    rows = [base | {"record": "consent", "answer": "Yes"}, base | {"record": "memo", "item_id": "rule", "text": "Define influence."},
            base | {"record": "category", "task": "coding", "item_id": "Names a place of work", "text": "Says where they worked."}]
    for i in W.coder_items(a, coder):
        it = a["items"][i]
        rows.append(base | {"record": "answer", "task": "coding", "item_id": i, "turn_id": it["turn"], "answer": answer(it, coder),
                            "kinds": "Clear case", "confidence": "Sure", "basis": W.BASIS[0], "text": "The words say so plainly."})
    b = io.StringIO()
    w = csv.DictWriter(b, W.FIELDS)
    w.writeheader()
    w.writerows(rows)
    return b.getvalue().encode("utf-8-sig")


def test_a_simulated_class_of_25_codes_compares_and_adopts(lab):
    c, db = lab
    cb = freeze(c)
    turns = K.eligible(db, cb, ["travishirschi", "marvinwolfgang", "michaelgottfredson", "johnhagan"])
    m = Fake()
    rid = K.start_run(db, c, cb, m, {}, turns)
    K.run(db, c, rid, m)
    zpath = K.make_packets(db, c, "coding-t", rid, 25, blocks=25, per_block=2, shared=2)
    a = W.load_plan(c, "coding-t")
    with __import__("zipfile").ZipFile(zpath) as z:
        names = z.namelist()
        html = z.read(names[0]).decode("utf-8")
    assert len(names) == 25
    data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)[1])
    shown = json.dumps(data)
    assert '"origin"' not in shown and "ai_present" not in shown and rid not in shown     # students never see the AI's answers or the sampling
    assert data["parts"][0]["task"] == "coding" and data["parts"][0]["items"][0]["ask_label"] == "Code"
    order = [x["id"][-1] for x in data["parts"][0]["items"]]
    assert order == sorted(order, key="SMC".index)                                          # one code at a time
    truth = {}
    rng = random.Random(5)

    def answer(it, coder):         # a class that mostly agrees with a hidden truth; C07 always says present
        key = (it["turn"], it["code"])
        truth.setdefault(key, "Present" if rng.random() < 0.3 else "Absent")
        if coder == "C07":
            return "Present"
        return truth[key] if random.Random(f"{coder}{key}").random() < 0.9 else W.UNSURE

    folder = c.data / "class" / "coding-t" / "returns"
    for n in range(1, 26):
        (folder / f"C{n:02d}.csv").write_bytes(returned(a, f"C{n:02d}", answer))
    out = W.report(db, c, "coding-t")
    md = (out / "CLASS_REPORT.md").read_text(encoding="utf-8")
    assert "25 files read, 0 refused" in md and "Cohen's kappa, AI and class" in md and "Krippendorff's alpha among students" in md
    dec = list(csv.DictReader((out / "decisions.csv").open(encoding="utf-8-sig", newline="")))
    agreed = [r for r in dec if r["approve"] == "yes"]
    assert agreed and all(r["class_answer"] in ("Present", "Absent") for r in agreed)
    got = W.adopt(db, c, "coding-t", "Test Lead")
    assert got["decisions"] == len(agreed)
    assert W.adopt(db, c, "coding-t", "Test Lead")["decisions"] == 0                      # adopting twice adds nothing
    # The lead overrules one answer: a new row is added, and the old one stays as history.
    first = agreed[0]
    rows = list(csv.DictReader((out / "decisions.csv").open(encoding="utf-8-sig", newline="")))
    for r in rows:
        if r["item_id"] == first["item_id"]:
            r["class_answer"] = "Absent" if first["class_answer"] == "Present" else "Present"
    with (out / "decisions.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    assert W.adopt(db, c, "coding-t", "Test Lead")["decisions"] == 1
    hist = list(csv.DictReader(K.decisions_path(c).open(encoding="utf-8", newline="")))
    it = a["items"][first["item_id"]]
    mine = [h for h in hist if h["turn_id"] == it["turn"] and h["code_id"] == it["code"]]
    assert len(mine) == 2 and mine[0]["value"] != mine[1]["value"]
    # A new AI run never changes a human decision, and the report compares against the latest one.
    before = K.decisions_path(c).read_text(encoding="utf-8")
    rid2 = K.start_run(db, c, cb, m, {}, turns)
    K.run(db, c, rid2, m)
    assert K.decisions_path(c).read_text(encoding="utf-8") == before
    d = K.results(db, c, rid2)
    assert sum(x["human_checked"] for x in d["codes"]) > 0
    assert "not yet validated" not in (K.write_results(db, c, rid2) / "REPORT.md").read_text(encoding="utf-8").lower()
    with pytest.raises(SystemExit, match="cannot be approved"):
        rows[0]["class_answer"], rows[0]["approve"] = W.UNSURE, "yes"
        with (out / "decisions.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        W.adopt(db, c, "coding-t", "Test Lead")


def test_coder_names_never_appear(lab):
    c, db = lab
    assert "*coder_key*" in (c.root / ".gitignore").read_text(encoding="utf-8")
    assert not list(c.dir.rglob("*coder_key*"))


def test_a_class_judges_saved_ai_claims(lab):
    """review-3: students judge real-looking Ask claims without seeing the software's checks."""
    from explorer import judging as J
    c, db = lab
    turns = [r[0] for r in db.execute("SELECT t.id FROM turn t JOIN turn_speaker v ON v.turn_id=t.id WHERE v.role='interviewee' AND t.words>40 ORDER BY t.id LIMIT 80")]
    with (c.data / "asked.jsonl").open("w", encoding="utf-8") as f:
        for n, t in enumerate(turns):
            text = db.execute("SELECT text FROM turn WHERE id=?", (t,)).fetchone()[0]
            ev = {"turn_id": t, "start": 0, "end": min(80, len(text)), "text": text[:80]}
            f.write(json.dumps({"id": f"x{n}", "question": f"Question {n // 2}?", "model": "qwen3:14b", "kind": "local", "digest": "d", "source_commit": c.commit,
                                "claims": [{"claim": f"Claim {n}", "evidence": [ev], "notes": ["AI wording check: the claim may be too strong."] if n % 3 == 0 else []}]}) + "\n")
    zpath = J.make(db, c, "review-t", "qwen3:14b", students=5)
    a = W.load_plan(c, "review-t")
    with __import__("zipfile").ZipFile(zpath) as z:
        html = z.read(z.namelist()[0]).decode("utf-8")
    data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)[1])
    shown = json.dumps(data)
    assert "wording check" not in shown and '"notes"' not in shown and '"origin"' not in shown      # students never see the software's checks
    it = data["parts"][0]["items"][0]
    assert it["highlight"] and it["ask_label"].startswith("The AI's claim")
    folder = c.data / "class" / "review-t" / "returns"

    def answer(item, coder):
        return "Too strong" if item["notes"] or item["claim_text"].endswith("1") else "Supported"
    for n in range(1, 6):
        (folder / f"C{n:02d}.csv").write_bytes(returned(a, f"C{n:02d}", answer).replace(b"coding", b"claim").replace(b"Clear case", b"Nothing wrong"))
    md = (W.report(db, c, "review-t") / "CLASS_REPORT.md").read_text(encoding="utf-8")
    assert "5 files read, 0 refused" in md and "Software had flagged" in md and "Missed by the software" in md
    n = W.adopt(db, c, "review-t", "Test Lead")["decisions"]
    assert n > 0 and W.adopt(db, c, "review-t", "Test Lead")["decisions"] == 0
    assert len((c.dir / "claim_judgments.csv").read_text(encoding="utf-8").splitlines()) == n + 1


def test_the_app_shows_counts_and_the_passages_behind_them(lab):
    pytest.importorskip("fastapi")
    from fastapi.testclient import TestClient
    from explorer import app as P
    c, db = lab
    cb = freeze(c)
    turns = K.eligible(db, cb, ["travishirschi"])
    m = Fake()
    rid = K.start_run(db, c, cb, m, {"description": "test"}, turns)
    K.run(db, c, rid, m, limit=5)
    web = TestClient(P.create(c, 8765), base_url="http://127.0.0.1:8765")
    assert web.get("/api/coding").json()[0]["id"] == rid
    d = web.get(f"/api/coding/{rid}").json()
    assert d["label"] == K.NOT_VALIDATED
    school = next(x for x in d["codes"] if x["code"] == "school")
    assert sum(school[v] for v in K.VALUES) == school["of"] == len(turns) and school["not_processed"] == len(turns) - 5
    rows = web.get(f"/api/coding/{rid}/rows", params={"code": "school", "value": "not_processed"}).json()
    assert rows["total"] == len(turns) - 5 and len(rows["rows"]) <= 50
    assert web.get("/api/coding/nothing-here").status_code == 404
    assert web.get(f"/api/coding/{rid}/rows", params={"code": "school", "value": "maybe"}).status_code == 400


def test_a_second_model_reviews_claims_and_coding(lab):
    from explorer import review as V
    c, db = lab
    turns = [r[0] for r in db.execute("SELECT t.id FROM turn t JOIN turn_speaker v ON v.turn_id=t.id WHERE v.role='interviewee' AND t.words>40 ORDER BY t.id LIMIT 6")]
    with (c.data / "asked.jsonl").open("w", encoding="utf-8") as f:
        for n, t in enumerate(turns):
            ev = {"turn_id": t, "start": 0, "end": 10, "text": "x"}
            notes = [["The speaker hedges (maybe). The claim does not."], ["AI wording check: the claim may be too strong."], []][n % 3]
            f.write(json.dumps({"id": f"a{n}", "question": f"Q{n}?", "model": "qwen3:14b", "kind": "local", "source_commit": c.commit,
                                "claims": [{"claim": f"Claim {n}", "evidence": [ev], "notes": notes}, {"claim": f"Other {n}", "evidence": [ev], "notes": []}]}) + "\n")

    class Reviewer:
        kind, name = "local", "rev:1"
        calls = 0

        def chat(self, system, user, schema):
            Reviewer.calls += 1
            items = json.loads(user)
            return {"results": [{"number": x["number"], "result": "not there" if x["claim"].startswith("Other 1") else "same strength"} for x in items]}, {"digest": "r"}
    r = V.review_claims(c, Reviewer())
    assert len(r["claims"]) == 12 and Reviewer.calls == 6
    V.review_claims(c, Reviewer())
    assert Reviewer.calls == 6                                        # nothing reviewed twice
    s = V.claims_summary(r["claims"])
    assert s["verdicts"]["not there"] == 1 and len(s["weak_unflagged"]) == 1 and s["fine_flagged"] == 4
    cb = freeze(c)
    t2 = K.eligible(db, cb, ["travishirschi"])
    ra = K.start_run(db, c, cb, Fake(), {}, t2)
    K.run(db, c, ra, Fake())
    m2 = Fake(bad_on=["Utah"])
    rb = K.start_run(db, c, cb, m2, {}, t2)
    K.run(db, c, rb, m2)
    cmp = {x["code"]: x for x in V.compare_runs(db, c, ra, rb)}
    assert cmp["mentor"]["agree"] == cmp["mentor"]["compared"] and cmp["school"]["left_out"] >= 1
    md = V.write_report(db, c, r["claims"], (ra, rb))
    assert "is not accuracy" in md and "Cohen's kappa" in md
