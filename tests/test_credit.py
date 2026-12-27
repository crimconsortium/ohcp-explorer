"""Credit: students are named only if they said yes, and nothing about their answers or codes becomes public."""
import types

import pytest
from explorer import credit as C


@pytest.fixture()
def col(tmp_path):
    (tmp_path / "CONTRIBUTORS.md").write_text(f"# People\n\n{C.BEGIN}\n{C.END}\n\nAfter.\n")
    c = types.SimpleNamespace(root=tmp_path, data=tmp_path / "data")
    C.add(c, "Lead Person", "Runs the project", "https://example.org/me")
    done = [{"code": x, "item_id": i} for x in ("C01", "C02", "C03", "C04") for i in ("S001", "S002", "S003")]
    assert C.record(c, "review-1", done, {"S001", "S002"}, [("C02", "Gossip")]) == 9
    assert C.record(c, "review-1", done, {"S001", "S002"}, [("C02", "Gossip")]) == 0      # adopting twice adds nothing
    return c


def choose(c, *lines):
    C.write(c.data / "credit" / "choices.csv", C.CHOICES, [dict(zip(C.CHOICES, x)) for x in lines])


def text(c):
    return (c.root / "CONTRIBUTORS.md").read_text() + (c.root / "contributors.csv").read_text()


def test_only_people_who_said_yes_are_named_and_only_with_totals(col):
    assert C.publish(col) == {"people": 1, "waiting": [f"C0{n} (review-1)" for n in (1, 2, 3, 4)]}     # no choice, no name
    choose(col, ("C01", "all", "yes", "Ann Lee", "javascript:bad()"), ("C02", "all", "Yes", "Sky | <b>K</b>", "https://orcid.org/1"), ("C03", "all", "no", "Real Name", ""))
    r = C.publish(col)
    t = text(col)
    assert r == {"people": 3, "waiting": ["C04 (review-1)"]}
    assert "| Ann Lee | Reviewed 2 approved items (class assignment review-1). |" in t and "proposed 1 adopted category" in t
    assert "javascript" not in t and "<b>" not in t and "Real Name" not in t and "After." in t
    assert not any(x in t for x in ("C01", "C02", "C03", "C04", "S001", "Gossip"))
    choose(col, ("C01", "all", "no", "Ann Lee", ""))         # a change of mind
    C.publish(col)
    assert "Ann Lee" not in text(col) and "Lead Person" in text(col)


def test_yes_without_a_name_stops_and_reused_codes_can_be_told_apart(col):
    choose(col, ("C01", "all", "yes", "", ""))
    with pytest.raises(SystemExit):
        C.publish(col)
    C.record(col, "review-9", [{"code": "C01", "item_id": "S001"}], {"S001"}, [])
    choose(col, ("C01", "review-1", "yes", "Ann Lee", ""), ("C01", "review-9", "yes", "Bo Ray", ""))
    C.publish(col)
    t = (col.root / "CONTRIBUTORS.md").read_text()
    assert "| Ann Lee | Reviewed 2 approved items (class assignment review-1). |" in t and "| Bo Ray | Reviewed 1 approved item (class assignment review-9). |" in t
