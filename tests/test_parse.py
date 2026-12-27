"""Label forms seen in the source, on made-up text."""
import pytest
from explorer.parse import front_matter, parse, spoken_words

HEAD = '---\nname: "A B"\nrecordings:\n  - id: "x#1"\n    year: 1996\n---\n# A B\n\n'


def run(body, dividers=()):
    text = HEAD + body
    p = parse(text, list(dividers), "")
    assert "".join(text[s.start:s.end] for s in p.segments) == text
    return p


@pytest.mark.parametrize("line,label,text", [
    ("**Ann:** Hi.", "Ann", "Hi."), ("**Ann**: Hi.", "Ann", "Hi."), ("Ann**:** Hi.", "Ann", "Hi."),
    ("**Ann::** Hi.", "Ann", "Hi."), ("**[00:04:51] Ann:** Hi.", "[00:04:51] Ann", "Hi."),
    ("**Ann: [unintelligible 00:01:00]** yes", "Ann", "[unintelligible 00:01:00]** yes"), ("**?Ann:** Hi.", "?Ann", "Hi."),
])
def test_label_forms(line, label, text):
    t = run(line + "\n").turns
    assert [(x.label, x.text) for x in t] == [(label, text)]


def test_loose_labels_need_a_known_name():
    t = run("**Ann:** One.\n\nAnn: Two.\n\n**Ann** Three.\n\nAnn [continued]: Four.\n\nRemember: five.\n").turns
    assert [x.text for x in t] == ["One.", "Two.", "Three.", "Four.\n\nRemember: five."]


def test_label_inside_a_paragraph_starts_a_turn():
    t = run("**Ann:** One.\n\n**Bob:** Two. **Ann:** Three. Bob: Four.\n").turns
    assert [(x.label, x.text) for x in t] == [("Ann", "One."), ("Bob", "Two."), ("Ann", "Three."), ("Bob", "Four.")]


def test_page_text_after_the_talk_is_not_speech():
    p = run("**Ann:** Bye.\n\n# Bonus Material\n\nVideo: here\n")
    assert p.turns[-1].text == "Bye."
    assert [s.kind for s in p.segments if s.kind == "page_note"] == ["page_note", "page_note"]


def test_dividers_move_to_the_next_recording():
    t = run("PART 1\n\n**Ann:** One.\n\nPART 2\n\n**Ann:** Two.\n", [r"^PART \d+\s*$"]).turns
    assert [x.recording for x in t] == [0, 1]


def test_words_and_front_matter():
    assert spoken_words("I don't [laughs] know. **[inaudible 00:01:02]**") == 3
    assert front_matter(HEAD)["recordings"] == [{"id": "x#1", "year": 1996}]
