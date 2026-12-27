"""The quote checker: exact or refused, never repaired."""
import random

import pytest
from explorer.quotes import check, find, plain, span

WOLFGANG = "ohcp:marvinwolfgang:t0062"


@pytest.mark.parametrize("quote,text,ok", [
    ("the cat sat", "Then the cat sat down.", True),
    ("the  cat\n sat", "Then the cat sat down.", True),          # spacing only
    ("it's \"fine\"", "He said it\u2019s \u201cfine\u201d now.", True),       # curly quotes only
    ("The cat sat", "Then the cat sat down.", False),            # capital letter
    ("the cat, sat", "Then the cat sat down.", False),           # punctuation
    ("he cat sat", "Then the cat sat down.", False),             # starts inside a word
    ("the cat sa", "Then the cat sat down.", False),             # ends inside a word
    ("the cat ... down", "Then the cat sat down.", False),       # shortened
    ("a long-term", "a long\u2013term", False),                       # different dash
    ("", "anything", False), ("   ", "anything", False),
])
def test_what_counts_as_the_same(quote, text, ok):
    assert bool(find(quote, text)) is ok


def test_shown_text_always_comes_from_the_source():
    text = "He said  it\u2019s\nover."
    a, b = find("said it's over", text)
    assert text[a:b] == "said  it\u2019s\nover"


def test_a_later_whole_word_match_is_found():
    assert find("art", "start with art") == (11, 14)


def test_random_real_passages_pass_and_one_changed_word_fails(db, col):
    rng = random.Random(5)
    rows = db.execute("SELECT id, text FROM turn WHERE words BETWEEN 30 AND 400 ORDER BY id").fetchall()
    for r in rng.sample(rows, 200):
        w = r["text"].split()
        i = rng.randrange(len(w) - 12)
        q = " ".join(w[i:i + 12])
        got = check(db, col, r["id"], q)
        assert got.ok and plain(got.text)[0] == plain(q)[0] and r["text"][got.start:got.end] == got.text
        w[i + 5] = "zebra"
        bad = check(db, col, r["id"], " ".join(w[i:i + 12]))
        assert not bad.ok and bad.text == "" and bad.reason


def test_the_reason_names_the_right_turn_and_speaker(db, col):
    t = db.execute("SELECT id, text FROM turn WHERE interview_id='ohcp:albertcohen' AND words>60 ORDER BY ord").fetchone()
    words = " ".join(t["text"].split()[:15])
    r = check(db, col, "ohcp:albertcohen:t0003", words)
    assert not r.ok and t["id"] in r.reason
    assert "not Edwin Sutherland" in check(db, col, t["id"], words, person="Edwin Sutherland").reason
    assert check(db, col, "ohcp:nobody:t0001", "hello").reason == "There is no such turn."


def test_formatting_marks_are_reported_not_ignored(db, col):
    r = db.execute("SELECT id, text FROM turn WHERE text GLOB '*[*][A-Za-z]*[a-z][*]*' AND text NOT LIKE '%**%' LIMIT 1").fetchone()
    got = check(db, col, r["id"], r["text"].replace("*", ""))
    assert not got.ok and "formatting marks" in got.reason


def test_a_passage_can_be_shown_by_position(db, col):
    text = db.execute("SELECT text FROM turn WHERE id=?", (WOLFGANG,)).fetchone()[0]
    assert span(db, col, WOLFGANG, 0, 20).text == text[:20]
    assert not span(db, col, WOLFGANG, 5, len(text) + 1).ok
