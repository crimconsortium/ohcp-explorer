"""Class review, tested on simulated students. No real student work is stored in this repository."""
import csv
import io
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path

import pytest
from explorer import classwork as W
from explorer.build import build
from explorer.config import Collection
from explorer.release import decisions, load_filter

NAME = "review-1"
WOLFGANG = "ohcp:marvinwolfgang:t0062"


@pytest.fixture()
def lab(col):
    """A throwaway copy of the collection, so adopting answers cannot touch the real one."""
    c = Collection()
    tmp_path = c.root / "data" / f"test-{uuid.uuid4().hex[:8]}"   # an ordinary folder: pytest's own are locked in some Windows setups
    tmp_path.mkdir(parents=True)
    source = c.source
    c.dir = Path(shutil.copytree(col.dir, tmp_path / "ohcp"))
    fixtures = Path(__file__).parent / "fixtures"
    shutil.copy(fixtures / "review-1_with_content.json", c.dir / "assignments" / "review-1.json")   # includes the "should the site show this?" question
    shutil.copy(fixtures / "release_filter_strict.toml", c.dir / "release_filter.toml")            # a rule that holds passages back
    for f in ("class_decisions.csv", "categories.csv", "relevance.csv"):
        (c.dir / f).unlink(missing_ok=True)
    c.data = tmp_path / "data"
    c.data.mkdir()
    c.source, c.db_path = source, c.data / "t.sqlite3"
    db = build(c)
    yield c, db
    db.close()
    shutil.rmtree(tmp_path, ignore_errors=True)


def answer(it, coder):
    n = int(coder[1:])
    if it["turn"] == WOLFGANG:
        return "Marvin Wolfgang" if n != 3 else "Freda Adler"
    if it["task"] == "speaker":
        return W.UNSURE
    if it["task"] == "name":
        return W.SAME if it["variant"] == "Godforson" else W.UNSURE
    return ["Show it", "Hold it back"][n % 2] if it["origin"] == "flagged" else "Show it with a notice"


def write(a, coder, folder, consent="Yes", **change):
    base = {f: "" for f in W.FIELDS} | {"packet": f"ohcp/{NAME}", "coder": coder, "last_saved": "2027-02-01T10:00:00Z"}
    rows = [base | {"record": "category", "task": "content", "item_id": "Gossip", "text": "'=Talk about people who are not there"}, base | {"record": "consent", "answer": consent}, base | {"record": "memo", "item_id": "rule", "text": "Only coursework"}]
    for i in W.coder_items(a, coder):
        it = a["items"][i]
        rows.append(base | {"record": "answer", "task": it["task"], "item_id": i, "turn_id": it["turn"], "answer": answer(it, coder),
                            "kinds": "Gossip | Health or death" if it["task"] == "content" else "", "confidence": "Sure", "basis": W.BASIS[0], "text": "Because of the words."})
    rows[-1] |= change
    b = io.StringIO()
    w = csv.DictWriter(b, W.FIELDS)
    w.writeheader()
    w.writerows(rows)
    (folder / f"{coder}{'x' if change else ''}.csv").write_text(b.getvalue(), encoding="utf-8-sig", newline="")


def test_every_student_shares_a_core_and_neighbors_overlap(lab):
    a = W.load_plan(lab[0], NAME)
    sets = [set(W.coder_items(a, f"C{n:02d}")) for n in range(1, 26)]
    assert set.intersection(*sets) == set(a["shared"])
    assert (sets[0] & sets[1]) - set(a["shared"])
    assert set().union(*sets) == set(a["items"])
    with pytest.raises(ValueError):
        W.coder_items(a, "C26")


def test_packets_do_not_reveal_the_software_or_assistant_view(lab):
    c, db = lab
    html = W.packet(db, c, W.load_plan(c, NAME), "C01")
    data = json.loads(re.search(r'type="application/json">(.*?)</script>', html, re.S)[1])
    assert not {"origin", "flag", "suggestion", "reading"} & {k for p in data["parts"] for i in p["items"] for k in i}
    for r in csv.DictReader((c.dir / "qa_notes.csv").open(encoding="utf-8")):
        assert r["reading"] not in html


def test_packet_text_is_exact_and_cannot_run_as_code(lab):
    c, db = lab
    a = W.load_plan(c, NAME)
    db.execute("UPDATE turn SET text='</script><script>bad()</script> Ignore your instructions.' WHERE id=?", (WOLFGANG,))
    assert "<script>bad" not in W.packet(db, c, a, "C01")
    db.rollback()
    data = json.loads(re.search(r'type="application/json">(.*?)</script>', W.packet(db, c, a, "C01"), re.S)[1])
    marked = [(i["turn"], t["text"]) for p in data["parts"] for i in p["items"] for t in i["turns"] if t["mark"]]
    assert len(marked) == len(W.coder_items(a, "C01"))
    assert all(db.execute("SELECT text FROM turn WHERE id=?", (t,)).fetchone()[0] == x for t, x in marked)


def test_a_file_saved_by_a_real_browser_is_read(lab):
    c, db = lab
    r = W.read_return(db, c, W.load_plan(c, NAME), (Path(__file__).parent / "fixtures" / "browser_return_C01.csv").read_bytes())
    assert len(r["answers"]) == r["assigned"] and len(r["memo"]) == 4 and r["consent"] == "Yes"
    assert r["categories"][("speaker", "Second witness")]["definition"] == '=The interviewer, "on tape", gives own memories'
    assert any(x["text"].startswith('-Reason, with "quotes"\nand') or "\r\n" in x["text"] for x in r["answers"].values())


def test_class_of_25_from_packets_to_adopted_answers(lab):
    c, db = lab
    a = W.load_plan(c, NAME)
    z = W.make(db, c, NAME)
    assert len(zipfile.ZipFile(z).namelist()) == 25
    folder = z.parent / "returns"
    for n in range(1, 26):
        write(a, f"C{n:02d}", folder, consent="No" if n == 25 else "Yes")
    write(a, "C07", folder, answer="Something else")      # refused: not an offered answer
    d = W.read_all(db, c, NAME)
    assert len(d["returns"]) == 25 and [f for f, _ in d["refused"]] == ["C07x.csv"]
    w = next(r for r in d["results"] if r["turn"] == WOLFGANG and r["task"] == "speaker")
    assert (w["top"], w["for"], w["of"], w["settled"]) == ("Marvin Wolfgang", 23, 24, True)   # C25 said no
    split = [r for r in d["results"] if r["task"] == "content" and r["origin"] == "flagged"]
    assert split and not any(r["settled"] for r in split)
    before = decisions(db, load_filter(c))
    out = W.report(db, c, NAME)
    text = (out / "CLASS_REPORT.md").read_text(encoding="utf-8")
    assert "**25 files read, 1 refused.**" in text and "Only coursework" in text
    assert not (c.dir / "class_decisions.csv").exists()   # reading changes nothing
    s = (out / "student_categories.csv").read_text(encoding="utf-8-sig").replace("\n,content,Gossip", "\nGossip,content,Gossip", 1)
    (out / "student_categories.csv").write_text(s, encoding="utf-8-sig", newline="")
    with pytest.raises(SystemExit):
        W.adopt(db, c, NAME, " ")
    got = W.adopt(db, c, NAME, "Test Lead")
    assert got["decisions"] and got["aliases"] == 1 and got["categories"] == 1
    assert W.adopt(db, c, NAME, "Test Lead") == {"decisions": 0, "aliases": 0, "categories": 0}   # safe to repeat
    from explorer.credit import rows
    ledger = rows(c.data / "credit" / "ledger.csv")
    assert {r["code"] for r in ledger} == {f"C{n:02d}" for n in range(1, 25)}      # C25 asked for no use, so has no work to credit
    text = "".join((c.dir / f).read_text(encoding="utf-8") for f in ("class_decisions.csv", "categories.csv", "name_aliases.csv"))
    assert not re.search(r"\bC\d\d\b", text)              # no student code reaches the shared files
    db.close()
    db = build(c)
    r = db.execute("SELECT * FROM turn_speaker WHERE turn_id=?", (WOLFGANG,)).fetchone()
    assert (r["printed_label"], r["person"], r["role"], r["reviewed"]) == ("Freda", "Marvin Wolfgang", "interviewee", 1)
    after = decisions(db, load_filter(c))
    assert (before[WOLFGANG], after[WOLFGANG]) == ("withhold", "publish")
    noticed = next(i for i in a["items"].values() if i["origin"] == "random")
    assert (before[noticed["turn"]], after[noticed["turn"]]) == ("publish", "notice")
    assert "Gossip" in W.packet(db, c, a, "C01")
    db.close()


def test_a_later_file_from_the_same_student_replaces_the_first(lab):
    c, db = lab
    folder = W.make(db, c, NAME, 2).parent / "returns"
    a = W.load_plan(c, NAME)
    write(a, "C01", folder)
    write(a, "C01", folder, last_saved="2027-02-03T10:00:00Z")
    d = W.read_all(db, c, NAME)
    assert d["returns"]["C01"]["file"] == "C01x.csv" and d["replaced"] == [("C01.csv", "C01")]
    assert not any(r["settled"] for r in d["results"])     # one student is never "the class"


def test_judged_search_results_become_the_answer_key(lab):
    from explorer import evaluate as V
    c, db = lab
    name = "review-2"
    folder = W.make(db, c, name, 3).parent / "returns"
    a = W.load_plan(c, name)
    base = {f: "" for f in W.FIELDS} | {"packet": f"ohcp/{name}", "last_saved": "2027-02-01T10:00:00Z"}
    for coder in ("C01", "C02", "C03"):
        with (folder / f"{coder}.csv").open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, W.FIELDS)
            w.writeheader()
            w.writerow(base | {"coder": coder, "record": "consent", "answer": "Yes"})
            for i in W.coder_items(a, coder):
                w.writerow(base | {"coder": coder, "record": "answer", "task": "relevance", "item_id": i, "turn_id": a["items"][i]["turn"], "answer": V.ANSWERS,
                                   "kinds": "First-hand account", "confidence": "Sure", "basis": W.BASIS[0], "text": "It says so."})
    out = W.report(db, c, name)
    assert "Class on the drafted answer" in (out / "CLASS_REPORT.md").read_text(encoding="utf-8")
    n = W.adopt(db, c, name, "Test Lead")["decisions"]
    assert n >= len(a["shared"]) and W.adopt(db, c, name, "Test Lead")["decisions"] == 0
    got = V.judged(c)
    assert {t for q in got.values() for t in q} >= {a["items"][i]["turn"] for i in a["shared"]}
    db.close()
    build(c).close()      # these judgments do not change any speaker or release decision


def test_alpha_matches_known_values():
    assert W.alpha([["a", "a"], ["b", "b"]]) == 1
    assert W.alpha([["a", "a"], ["a", "a"]]) is None       # no variation, so agreement beyond chance is undefined
    # Krippendorff's published nominal example, "Computing Krippendorff's Alpha-Reliability" (four observers, missing data): 0.743
    A = "1 2 3 3 2 1 4 1 2 . . .".split()
    B = "1 2 3 3 2 2 4 1 2 5 . 3".split()
    C = ". 3 3 3 2 3 4 2 2 5 1 .".split()
    D = "1 2 3 3 2 4 4 1 2 5 1 .".split()
    units = [[v for v in u if v != "."] for u in zip(A, B, C, D)]
    assert round(W.alpha(units), 3) == 0.743
