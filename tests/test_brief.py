"""The research brief on the public site: a count of one search, made in the visitor's browser.

The counting is JavaScript, so these tests run it with Node and compare it with a separate count made here in Python.
"""
import json
import re
import shutil
import subprocess
from collections import Counter
from pathlib import Path

import pytest
from explorer.site import BRIEF_FILES, COLUMNS, build_site

WORDS = {"name": "test", "site": "Test Explorer", "domain": "example.org", "credit": "Built by Testers.", "license": "CC0",
         "where": "in the test histories", "interviews": "Test Project interviews", "field": "testing"}
TOKEN = re.compile(r"[^\W_]+(?:['’][^\W_]+)*")
node = pytest.mark.skipif(not shutil.which("node"), reason="Node is not installed")


def briefs(tmp_path: Path, jobs: list) -> list:
    f = tmp_path / "jobs.json"
    f.write_text(json.dumps(jobs, ensure_ascii=False), encoding="utf-8")
    r = subprocess.run(["node", str(Path(__file__).with_name("brief_count.mjs")), str(f)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    return json.loads(r.stdout)


def row(text, speaker="Ann Lee", interview="Ann Lee", role="interviewee", year=2001, n=[0]):
    n[0] += 1
    return {"passage_id": f"t:{n[0]}", "interview": interview, "speaker": speaker, "role": role, "year": year, "text": text, "link": f"https://example.org/i/x/#t{n[0]}"}


def words_of(text: str) -> list:
    """Each word in lower case, without a possessive ending."""
    return [re.sub(r"['’]s?$", "", w.lower()) for w in TOKEN.findall(text)]


def test_site_has_a_brief_page_only_when_the_collection_asks_for_one(lab):
    c, db = lab
    build_site(db, c, index=False)
    out = c.data / "site"
    page = (out / "brief" / "index.html").read_text(encoding="utf-8")
    home = (out / "index.html").read_text(encoding="utf-8")
    assert 'data-brief="Make a research brief"' in home and "<title>Research brief | " in page
    assert 'rel="canonical" href="https://ohcpexplorer.crimconsortium.com/brief/"' in page and 'name="description" content="Count how often' in page
    assert "/brief/</loc>" in (out / "sitemap.xml").read_text(encoding="utf-8")
    words = json.loads(re.search(r'<script type="application/json" id="brief-words">(.*?)</script>', page, re.S)[1])
    assert words["field"] == "criminology" and words["domain"] == "ohcpexplorer.crimconsortium.com" and words["license"] and words["name"] == "ohcp"
    assert "](" not in page and "It counts words." in page and "theme.js" in page and "../search.js" not in page      # search.js is loaded by brief.js, not twice
    for name in BRIEF_FILES.values():
        assert (out / "brief" / name).exists() and (name in page or name in (out / "brief" / "brief.js").read_text(encoding="utf-8"))
    for face in re.findall(r"url\(([^)]+)\)", (out / "brief" / "brief.css").read_text(encoding="utf-8")):
        assert (out / "brief" / face).resolve().exists(), face
    toml = c.dir / "site.toml"
    text = toml.read_text(encoding="utf-8")
    toml.write_text(text[:text.index("[brief]")], encoding="utf-8")
    build_site(db, c, index=False)
    assert not (out / "brief").exists() and "data-brief" not in (out / "index.html").read_text(encoding="utf-8")
    assert "brief/" not in (out / "sitemap.xml").read_text(encoding="utf-8")


def test_brief_code_names_no_collection_and_keeps_nothing():
    src = Path(__file__).parents[1] / "src" / "explorer"
    for name in BRIEF_FILES:
        text = (src / "templates" / name).read_text(encoding="utf-8")
        assert not re.search(r"ohcp|wolfgang|criminolog|crimconsortium", text, re.I), name
        assert not re.search(r"localStorage|sessionStorage|document\.cookie|XMLHttpRequest|sendBeacon", text), name      # nothing is kept or sent
    assert "fetch(" not in "".join((src / "templates" / n).read_text(encoding="utf-8") for n in ("site-brief-count.js", "site-brief-draw.js"))


@node
def test_brief_counts_agree_with_a_separate_count(lab, tmp_path):
    c, db = lab
    build_site(db, c, index=False)
    rows = [dict(zip(COLUMNS, r["row"], strict=True)) for r in json.loads((c.data / "site_records.json").read_text(encoding="utf-8"))]
    searches = {"Wolfgang": ["wolfgang"], "mentor": ["mentor"], "drug courts": ["drug", "court"], "go": ["go"]}
    jobs, expect = [], []
    for q, roots in searches.items():
        def mentions(text):
            w, n, i = words_of(text), 0, 0
            while i <= len(w) - len(roots):
                hit = all(w[i + j] == r if len(q) <= 3 else w[i + j].startswith(r) for j, r in enumerate(roots))
                n, i = n + hit, i + (len(roots) if hit else 1)
            return n
        found = [r for r in rows if roots[0] in r["text"].lower() or roots[0] in r["speaker"].lower()]      # more than a search returns; rows with no mention must not count
        per = Counter()
        for r in found:
            per[r["interview"]] += mentions(r["text"])
        jobs.append({"rows": found, "query": q, "words": WORDS, "settings": {"dim": "interview"}})
        expect.append((sum(per.values()), sum(mentions(r["text"]) > 0 for r in found), per))
    for (q, _), b, (n, passages, per) in zip(searches.items(), briefs(tmp_path, jobs), expect, strict=True):
        assert b["n"] == n > 0 and b["stats"]["withWord"] == passages, q
        assert {k: v for k, v in b["groups"]} == {k: v for k, v in per.items() if v}, q
        assert b["stats"]["results"] == len(jobs[list(searches).index(q)]["rows"])
        assert sum(count for _, count in b["groups"]) == n and sum(count for _, count, _ in b["bars"]) + (0 if b["otherShown"] else b["othersCount"]) == n, q
        assert "in the test histories" in b["words"]["headline"] and "Test Project interviews" in b["words"]["sub"] and "on testing cannot be estimated" in b["words"]["limitations"]
        assert b["words"]["source"] == f"Test Explorer search for “{q}”, 5 Jan. 2026 (example.org). Built by Testers. Transcripts: CC0."
    wolfgang, mentor, courts, go = briefs(tmp_path, [j | {"settings": {}} for j in jobs])
    assert wolfgang["person"] and wolfgang["dim"] == "name" and wolfgang["stats"]["speakerOnly"] > 0 and "in which the word is only in the speaker’s name" in wolfgang["words"]["note"]
    assert not mentor["name"] and mentor["dim"] == "interview" and "name" not in mentor["dims"] and "“mentoring”" in mentor["words"]["note"]
    assert courts["options"][0] == "p:drug courts" and "the phrase “drug courts”" in courts["words"]["note"]
    assert not go["name"] and go["words"]["note"].startswith("Counts the word “go” in passage text")


@node
def test_brief_groups_names_and_says_what_the_author_changed(tmp_path):
    rows = [row("I met Ann Hart in 1970, and Hart H. Bell was there. Hart's book came later."), row("Then Hart Bell said no.", "Hart Bell", "Hart Bell"), row("Hart left.", "Bo Chan", "Hart Bell", "interviewer"),
            row("The Hart Distinguished Alumni Award went to Mary Hart.", "Bo Chan", "Mary Hart"), row("Nothing to see here.", "Hart Bell", "Hart Bell"), row("We drove to Hartford with Hart Bell. Hartford!", "Bo Chan", "Bo Chan")]
    job = {"rows": rows, "query": "hart", "words": WORDS}
    plain, guess, moved, out, cited, short = briefs(tmp_path, [
        job, job | {"settings": {"assume": True}}, job | {"settings": {"renames": {"Mary Hart": "Ann Hart"}, "overrides": {"2": "Ann Hart"}}}, job | {"settings": {"hidden": ["Hartford"]}},
        job | {"edits": {"headline": "  ", "note": "Mine."}, "author": "Hart, A."}, {"rows": [row("Lee Park went to Leeds. Lee's idea.")], "query": "lee", "words": WORDS}])
    assert plain["person"] and dict(plain["groups"]) == {"Hart Bell": 3, "Hart, no second name": 2, "Hartford": 2, "Ann Hart": 1, "Mary Hart": 1, "Hart Distinguished Alumni Award": 1}
    assert plain["n"] == 10 and plain["stats"]["speakerOnly"] == 1 and plain["stats"]["results"] == 6 and "“Hartford” (n = 2)" in plain["words"]["note"]
    # The guess: "Hart left." is in the Hart Bell interview. "Hart's book" stays unassigned: its interview is with neither Hart and names two in full.
    g = dict(guess["groups"])
    assert g["Hart Bell"] == 4 and g["Ann Hart"] == 1 and g["Hart, no second name"] == 1 and "was taken to be the Hart the interview is with" in guess["words"]["note"] and "(n = 1)" in guess["words"]["note"]
    assert dict(moved["groups"])["Ann Hart"] == 3 and "1 mention was assigned by the author after reading the passage" in moved["words"]["note"]
    assert out["n"] == 8 and "Leaves out 2 mentions at the author’s choice (Hartford)" in out["words"]["note"]
    assert cited["words"]["headline"] == plain["words"]["headline"] and cited["words"]["note"] == "Mine."      # an emptied headline goes back to the suggested one
    assert cited["words"]["cite"] == {"before": "Hart, A. (2026). ", "title": plain["words"]["headline"], "after": " [Research brief]. Test Explorer. https://example.org/?q=hart"}
    assert "Disclosure: the author is one of the Harts." in briefs(tmp_path, [job | {"settings": {"author": "Hart, A."}}])[0]["words"]["note"]
    # A word of three letters or fewer is counted whole: "Leeds" is not a "Lee", and the note says so.
    assert short["n"] == 2 and short["words"]["note"].startswith("Counts the word “lee” in passage text, and no longer word that begins with it.")


@node
def test_brief_handles_places_long_tails_and_tiny_shares(tmp_path):
    place = [row("We lived in Paris then.", "Bo Chan", f"Person {i}") for i in range(30)] + [row("The Paris School mattered. Paris School people came. The Paris School again.", "Bo Chan", "Person 1"), row("South Paris was fine.", "Bo Chan", "Person 2")]
    tail = [row("A mentor helped. " * (20 - i), f"Speaker {i}", f"Speaker {i}") for i in range(12)] + [row("So much mentoring. " * 400, "Speaker 0", "Speaker 0"), row("One mentorship.", "Speaker 99", "Speaker 99")]
    paris, by_name, long, forms, none = briefs(tmp_path, [
        {"rows": place, "query": "Paris", "words": WORDS}, {"rows": place, "query": "Paris", "words": WORDS, "settings": {"dim": "name"}},
        {"rows": tail, "query": "mentor", "words": WORDS, "settings": {"dim": "speaker"}}, {"rows": tail, "query": "mentor", "words": WORDS, "settings": {"dim": "form"}},
        {"rows": [row("Nothing here.", "Lee Park")], "query": "lee", "words": WORDS}])
    assert paris["name"] and not paris["person"] and paris["dim"] == "interview" and paris["dims"][-1] == "name"
    assert "mentions of Paris" in paris["words"]["headline"] and "Parises" not in json.dumps(paris, ensure_ascii=False) + json.dumps(by_name, ensure_ascii=False)
    assert dict(by_name["groups"]) == {"Paris on its own": 30, "Paris School": 3, "South Paris": 1} and by_name["words"]["headline"] == "Nearly nine in ten mentions of Paris in the test histories give Paris on its own"
    assert not paris["otherShown"] and paris["others"] == 24 and len(paris["bars"]) == 6 and "the six largest of 30 interviews shown" in paris["words"]["sub"] and "Not shown: 24 other interviews" in paris["words"]["note"]
    assert long["otherShown"] and long["bars"][-1][0] == "Other speakers*" and "*7 other speakers" in long["words"]["note"]
    assert ["mentorship", 1, "<1%"] in forms["bars"]
    assert none["n"] == 0 and none["words"]["headline"].startswith("No ") and none["stats"]["speakerOnly"] == 1


@node
def test_brief_keeps_a_final_s_when_dropping_it_would_count_something_else(tmp_path):
    rows = [row("William Park and Hank Williams met. Then Williams left with Mary Williams."), row("The courts were full, and one court was shut. Its status was unclear under the statute.")]
    name, plural, whole, never = briefs(tmp_path, [{"rows": rows, "query": q, "words": WORDS, "settings": {"dim": "form"}} for q in ("Williams", "courts", "status", "Parks")])
    assert dict(name["groups"]) == {"Williams": 3} and "w-i-l-l-i-a-m-s" in name["words"]["note"]      # a name in its own right: "William" is someone else
    assert dict(plural["groups"]) == {"courts": 1, "court": 1}                                           # an ordinary plural also counts the singular
    assert dict(whole["groups"]) == {"status": 1}                                                        # "statu" is never said, so "statute" is not counted
    assert dict(never["groups"]) == {"Park": 1}                                                          # "Parks" is never said; "Park" is


@node
def test_brief_note_stays_true_when_words_are_mixed_or_rows_are_changed(tmp_path):
    rows = [row("Hart Bell met Ann Wells. Wells left; go on, said Hart.", "Bo Chan", "Ann Wells"), row("Wells and Hart again. William was gone.", "Bo Chan", "Mary Hart"), row("Dr. Hart spoke.", "Bo Chan", "Hart Bell")]
    job = {"rows": rows, "words": WORDS}
    both, short, joined, renamed, settled = briefs(tmp_path, [
        job | {"query": "Hart Wells"}, job | {"query": "Wells go", "settings": {"count": "any"}},
        job | {"query": "Hart", "settings": {"dim": "interview", "renames": {"Mary Hart": "Ann Wells"}}}, job | {"query": "Hart", "settings": {"dim": "interview", "renames": {"Hart Bell": "Tape 3"}}},
        job | {"query": "Hart", "settings": {"assume": True, "overrides": {"3": "Hart Bell"}}}])
    # Two names searched together are two words, not one person: no "the same Hart".
    assert both["dim"] == "interview" and not both["name"] and both["n"] == 7 and "name" not in both["dims"] and "same" not in both["words"]["headline"]
    assert both["words"]["note"].startswith("Counts every word beginning with “hart” or “wells” in passage text.")      # "Wells" keeps its s: it is a name here
    assert short["words"]["note"].startswith("Counts every word beginning with “wells”, and the word “go” whole in passage text.")
    # Joining two interviews makes a row that is not one interview, and the brief says who joined them.
    assert dict(joined["groups"]) == {"Ann Wells": 3, "Hart Bell": 1} and joined["words"]["headline"] == "About three quarters of all mentions of Hart in the test histories fall under “Ann Wells”"
    assert "At the author’s choice, “Mary Hart” is counted with “Ann Wells”." in joined["words"]["note"] and "“Hart Bell” is shown as “Tape 3”" in renamed["words"]["note"]
    # A guess the author then settles by hand is reported as the author's, not as a guess.
    assert settled["stats"]["assumed"] == 3 and "(n = 2)" in settled["words"]["note"] and "1 mention was assigned by the author" not in settled["words"]["note"]      # the author agreed with the guess, so nothing moved


@node
def test_brief_headline_never_overstates_a_share(tmp_path):
    rows = [row("mentor " * 199, "Speaker 0", "Speaker 0"), row("mentor", "Speaker 1", "Speaker 1")]
    spread = [row("mentor " * (29 if i == 0 else 3), f"Speaker {i}", f"Speaker {i}") for i in range(127)]      # 29 of 407 is 7.13%
    nearly, flat = briefs(tmp_path, [{"rows": rows, "query": "mentor", "words": WORDS}, {"rows": spread, "query": "mentor", "words": WORDS}])
    assert nearly["words"]["headline"].startswith("Nearly all mentions")      # 199 of 200 is not "All"
    assert flat["n"] == 407 and flat["bars"][0][2] == "7%" and flat["words"]["headline"].startswith("No single interview accounts for more than 8% of")


@node
def test_brief_folds_accents_and_does_not_call_a_place_a_person(tmp_path):
    jose = [row("Jose Diaz came, and José too. San José was far."), row("Joseph stayed.")]
    town = [row("We were at Berkeley then.", "Bo Chan", f"Person {i}") for i in range(20)] + [row("Bishop Berkeley and Berkeley Hills came up. An Avery Olin visit.", "Bo Chan", "Person 1")]
    accent, plain, place, vowel = briefs(tmp_path, [{"rows": jose, "query": "José", "words": WORDS, "settings": {"dim": "form"}}, {"rows": jose, "query": "Jose", "words": WORDS, "settings": {"dim": "form"}},
                                                    {"rows": town, "query": "Berkeley", "words": WORDS}, {"rows": town, "query": "Olin", "words": WORDS}])
    assert accent["n"] == plain["n"] == 4 and accent["groups"] == plain["groups"]      # as the search does: with or without the accent
    assert place["name"] and not place["person"] and place["dim"] == "interview" and "Berkeleys" not in json.dumps(place, ensure_ascii=False)      # 2 of 22 come with another name: not enough to say "person"
    assert vowel["person"] and "mentioned an Olin" in json.dumps(vowel["words"], ensure_ascii=False)


def test_brief_is_drawn_in_the_colours_of_the_site():
    import re
    from explorer.site import CSS
    draw = (CSS.parent / "site-brief-draw.js").read_text(encoding="utf-8")
    light = CSS.read_text(encoding="utf-8").split('[data-theme="dark"]{')[0]      # the light theme comes first
    colours = set(re.findall(r"#[0-9a-f]{6}", draw))
    assert len(colours) >= 5 and all(c in light for c in colours), sorted(c for c in colours if c not in light)
