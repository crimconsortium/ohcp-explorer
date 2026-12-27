"""Search, filters, context and the question set."""
import csv
import json
import re

import pytest
from explorer import classwork as W
from explorer import evaluate as V
from explorer.config import Collection
from explorer.search import Filters, context, fts, ranked, read_query, search, spread
from explorer.semantic import fuse, pieces


def test_reading_a_query():
    p = read_query('What did he say about "drug courts" and prisons -police?')
    assert p == {"must": ["drug courts"], "without": ["police"], "words": ["prisons"], "also": []}
    a = [{"variant": "Godforson", "canonical": "Gottfredson"}]
    assert read_query("Gottfredson on control", a)["also"] == ["Godforson"]
    assert read_query("Who are the interviewees", common=["interviewees"])["words"] == []


@pytest.mark.parametrize("q", ["", "the of and", "-police", '"', "a'b AND OR NOT (", "text:*", "x NEAR/2 y", "'; DROP TABLE turn; --", "**", "\u201cdrug courts\u201d", "C. Ray Jeffery's"])
def test_odd_queries_never_break_it(db, col, q):
    search(db, col, q)
    assert db.execute("SELECT count(*) FROM turn").fetchone()[0] > 14000


def test_a_phrase_must_appear_and_a_minus_word_must_not(db, col):
    r = search(db, col, '"drug courts" experiments', limit=50, per_interview=None)["results"]
    assert r and all(re.search(r"drug\W+courts?", x["text"], re.I) for x in r)
    r = search(db, col, "gangs -police", limit=50)["results"]
    assert r and not any(re.search(r"\bpolice\b", x["text"], re.I) for x in r)


def test_results_are_testimony_unless_asked(db, col):
    assert {x["role"] for x in search(db, col, "sociology", limit=100)["results"]} <= {"interviewee", "panelist"}
    assert "interviewer" in {x["role"] for x in search(db, col, "sociology", Filters(roles=()), limit=200)["results"]}


def test_filters(db, col):
    r = search(db, col, "delinquency theory university", Filters(interviews=["albertcohen"]), limit=20)["results"]
    assert {x["slug"] for x in r} == {"albertcohen"} and len(r) > 3          # one interview: no limit per interview
    r = search(db, col, "theory", Filters(person="Cohen"), limit=20)["results"]
    assert r and all("Cohen" in x["person"] for x in r)
    r = search(db, col, "theory", Filters(year_from=2010, year_to=2012), limit=50)["results"]
    assert r and all(2010 <= x["year"] <= 2012 for x in r)
    r = search(db, col, "theory", Filters(interviewer="Dooley"), limit=50)["results"]
    assert r and all("Dooley" in x["interviewers"] for x in r)
    with pytest.raises(ValueError):
        search(db, col, "theory", Filters(interviews=["nobody"]))


def test_the_joint_interview_is_found_from_either_page(db, col):
    a, b = (search(db, col, "law", Filters(interviews=[s]))["results"] for s in ("jonathansimon", "malcolmfeeley"))
    assert a and [x["id"] for x in a] == [x["id"] for x in b]


def test_no_interview_fills_the_page(db, col):
    got = [x["slug"] for x in search(db, col, "gangs", limit=20)["results"]]
    assert max(map(got.count, got)) <= 3
    assert spread([("a1", "a"), ("a2", "a"), ("b1", "b")], 5, 1) == ["a1", "b1"]


def test_context_stays_in_order_and_marks_the_match(db, col):
    c = context(db, "ohcp:marvinwolfgang:t0062", 2, 2)
    assert [x["match"] for x in c] == [False, False, True, False, False]
    assert [x["ord"] for x in c] == list(range(c[0]["ord"], c[0]["ord"] + 5))
    assert c[2]["speaker_in_doubt"]
    assert len(context(db, "ohcp:marvinwolfgang:t0001", 5, 1)) == 2


def test_question_set(db, col):
    qs = V.questions(col)
    assert len(qs) >= 40 and len({q["id"] for q in qs}) == len(qs) == len({q["turn_id"] for q in qs})
    assert {q["status"] for q in qs} == {"provisional"}
    for q in qs:
        assert db.execute("SELECT role FROM turn_speaker WHERE turn_id=?", (q["turn_id"],)).fetchone()[0] == "interviewee"


def test_scoring_by_hand():
    qs = [{"id": x} for x in "abc"]
    s = V.score(qs, {"a": ["1", "2"], "b": ["9", "3"], "c": ["7"]}, {"a": {"1"}, "b": {"3", "4"}, "c": {"8"}})
    assert (s["hit"], s["first"], round(s["recall"], 3), s["mrr"]) == (2, 1, 0.5, 0.5)
    assert fuse([("x", "i"), ("y", "i")], [("y", "i"), ("z", "i")])[0][0] == "y"


def test_keyword_search_has_not_got_worse(db, col):
    qs = V.questions(col)
    hit = sum(q["turn_id"] in spread(ranked(db, col, q["question"], Filters()), 10, 3) for q in qs)
    assert hit >= 33      # what it scored when written: a floor, so a later change cannot quietly break it


def test_long_answers_are_covered_to_the_last_word():
    w = [str(i) for i in range(500)]
    assert {x for p in pieces(" ".join(w)) for x in p.split()} == set(w)


def test_second_assignment_covers_every_question_and_hides_how_passages_were_found(db, col):
    a = W.load_plan(col, "review-2")
    twice = [i for n in range(1, 21) for i in set(W.coder_items(a, f"C{n:02d}"))]
    assert set(twice) == set(a["items"]) and len({i["question_id"] for i in a["items"].values()}) == len(V.questions(col))
    for n in (1, 25):
        ids = W.coder_items(a, f"C{n:02d}")
        assert len(ids) == len(set(ids))
    html = W.packet(db, col, a, "C01")
    data = json.loads(re.search(r'type="application/json">(.*?)</script>', html, re.S)[1])
    assert [p["task"] for p in data["parts"]] == ["relevance"] and "drafted" not in {str(v) for i in data["parts"][0]["items"] for v in i.values()}
    asks = [i["ask"] for i in data["parts"][0]["items"]]
    assert len([1 for x, y in zip(asks, asks[1:]) if x != y]) == len(set(asks)) - 1      # each question's passages sit together
    assert not {"origin", "question_id"} & {k for i in data["parts"][0]["items"] for k in i}
