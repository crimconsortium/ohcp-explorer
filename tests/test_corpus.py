"""Promises made about the real transcripts."""
import csv
import re
import tomllib
from pathlib import Path

import pytest
from explorer.build import get_turn, source_text, turn_index
from explorer.parse import parse
from explorer.release import decisions, load_filter, require_approval
from explorer.report import word_check


def test_every_source_file_is_rebuilt_exactly(db, col):
    files = db.execute("SELECT id, source_path FROM interview").fetchall()
    assert len(files) == 144
    for f in files:
        text = source_text(col, f["source_path"])
        segs = db.execute("SELECT start, end FROM segment WHERE interview_id=? ORDER BY seq", (f["id"],)).fetchall()
        assert "".join(text[s["start"]:s["end"]] for s in segs) == text, f["id"]


def test_no_paragraph_is_left_without_a_speaker(db):
    assert db.execute("SELECT count(*) FROM segment WHERE kind='unlabeled'").fetchone()[0] == 0


def test_every_turn_id_returns_the_exact_source_text(db, col):
    cache = {}
    n = 0
    for r in db.execute("SELECT t.*, i.source_path FROM turn t JOIN interview i ON i.id=t.interview_id"):
        text = cache.setdefault(r["source_path"], source_text(col, r["source_path"]))
        assert text[r["text_start"]:r["text_end"]] == r["text"] and r["text"].strip()
        n += 1
    assert n > 14000
    t = get_turn(db, col, "ohcp:marvinwolfgang:t0062")
    assert t["text"].startswith("There have been both quantitative and qualitative changes")
    assert t["source_commit"] == col.commit


def test_turn_ids_have_not_moved(db, col):
    with (col.dir / "turn_index.csv").open(encoding="utf-8", newline="") as f:
        saved = [(r["turn_id"], int(r["text_start"]), int(r["text_end"]), r["sha256_12"]) for r in csv.DictReader(f)]
    assert saved == turn_index(db)


def test_wolfgang_freda_is_flagged_and_not_changed(db):
    kinds = {r[0] for r in db.execute("SELECT type FROM flag WHERE turn_id='ohcp:marvinwolfgang:t0062' AND priority=1")}
    assert "label_role_clash" in kinds
    s = db.execute("SELECT s.* FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE t.id='ohcp:marvinwolfgang:t0062'").fetchone()
    assert s["original_label"] == "Freda" and s["reviewed_label"] is None


def test_godforson_is_flagged_in_both_places(db):
    got = {r[0].split(":")[1] for r in db.execute("SELECT turn_id FROM flag WHERE detail LIKE '%Godforson%'")}
    assert got == {"cherylmaxson", "dongottfredson"}


def test_inventory_covers_every_file(db, col):
    listed = {r[0] for r in db.execute("SELECT path FROM source_file")}
    assert listed == {p.relative_to(col.source).as_posix() for p in col.source.rglob("*") if p.is_file()}
    assert db.execute("SELECT count(*) FROM source_file WHERE status='unresolved'").fetchone()[0] == 0


def test_joint_interview_is_stored_once_with_two_interviewees(db):
    assert db.execute("SELECT count(*) FROM turn WHERE interview_id='ohcp:malcolmfeeley'").fetchone()[0] == 0
    who = {r[0] for r in db.execute("SELECT DISTINCT p.name FROM speaker s JOIN person p ON p.id=s.person_id WHERE s.interview_id='ohcp:jonathansimon' AND s.role='interviewee'")}
    assert who == {"Jonathan Simon", "Malcolm Feeley"}


def test_word_counts_agree_with_the_published_dataset(db, col):
    rows = word_check(db, col)
    assert len(rows) == 146
    # On this page 42 labels lack a colon ("**Martin** text"), and the published count includes them as speech.
    known = {"martin-schwartz#1": 42}
    assert all(abs(a - b) <= known.get(r, 10) for r, a, b in rows)
    assert sum(a == b for _, a, b in rows) >= 115


def test_interviewer_words_are_never_an_interviewees(db):
    bad = db.execute("SELECT count(*) FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE section!='talk' AND s.role!='interviewer'").fetchone()[0]
    assert bad == 0
    both = db.execute("""SELECT count(*) FROM (SELECT interview_id, person_id FROM speaker WHERE person_id IS NOT NULL
        GROUP BY 1,2 HAVING count(DISTINCT role)>1)""").fetchone()[0]
    assert both == 0


def test_public_export_is_blocked_until_approved(db, col):
    rules = load_filter(col)
    d = decisions(db, rules)
    assert "withhold" not in d.values()                                  # Scott, 2026-12-27: don't censor the data
    assert d["ohcp:juliusdebro:t0038"] == "publish" and d["ohcp:marvinwolfgang:t0062"] == "notice"
    strict = tomllib.loads((Path(__file__).parent / "fixtures" / "release_filter_strict.toml").read_text(encoding="utf-8"))
    s = decisions(db, strict)
    assert s["ohcp:juliusdebro:t0039"] == s["ohcp:juliusdebro:t0038"] == s["ohcp:marvinwolfgang:t0062"] == "withhold"
    if rules["status"] == "proposed":
        with pytest.raises(SystemExit):
            require_approval(rules)


def test_core_never_mentions_this_collection():
    src = Path(__file__).parents[1] / "src"
    for p in [*src.rglob("*.py"), *src.rglob("*.html")]:
        text = p.read_text(encoding="utf-8")
        text = text.replace('name: str = "ohcp"', "").replace('default="ohcp"', "")
        assert not re.search(r"ohcp|wolfgang|criminolog", text, re.I), p.name


def test_answers_without_a_colon_are_not_given_to_the_interviewer(db):
    n = dict(db.execute("""SELECT s.role, sum(t.words) FROM turn t JOIN speaker s ON s.id=t.speaker_id
        WHERE t.interview_id='ohcp:martin-schwartz' GROUP BY 1""").fetchall())
    assert n["interviewee"] > n["interviewer"]
