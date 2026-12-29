"""The public beta site: the release filter runs first, and held-back passages reach no page and no search record."""
import gzip
import json
import re
import shutil
from pathlib import Path

import pytest
from explorer.release import decisions, load_filter
from explorer.site import COLUMNS, build_site, inline, write_passages


def test_nothing_is_built_without_approval(lab):
    c, db = lab
    f = c.dir / "release_filter.toml"
    f.write_text(f.read_text(encoding="utf-8").replace('status = "approved"', 'status = "proposed"'), encoding="utf-8")
    with pytest.raises(SystemExit, match="not been approved"):
        build_site(db, c, index=False)
    assert not (c.data / "site").exists()


def test_everything_is_published_with_notes_where_in_doubt(lab):
    c, db = lab
    r = build_site(db, c, index=False)
    assert r["held_back"] == 0 and r["with_note"] > 0
    page = (c.data / "site" / "i" / "marvinwolfgang" / "index.html").read_text(encoding="utf-8")
    assert "may be wrong" in page and "held back" not in page


def test_held_back_passages_reach_no_page_and_no_search_record(lab):
    c, db = lab
    shutil.copy(Path(__file__).parent / "fixtures" / "release_filter_strict.toml", c.dir / "release_filter.toml")
    r = build_site(db, c, index=False)
    status = decisions(db, load_filter(c))
    held = [t for t, v in status.items() if v == "withhold"]
    assert r["held_back"] == len(held) > 0
    pages = "".join(p.read_text(encoding="utf-8") for p in (c.data / "site" / "i").rglob("index.html"))
    records = json.loads((c.data / "site_records.json").read_text(encoding="utf-8"))
    urls = {x["url"] for x in records}
    for t in held:
        text = db.execute("SELECT text FROM turn WHERE id=?", (t,)).fetchone()[0]
        piece = max(text.split("\n"), key=len)[:80]
        if len(piece) > 30:
            assert inline(piece) not in pages and piece not in json.dumps(records, ensure_ascii=False)
        slug, short = t.split(":")[1:]
        assert f"/i/{slug}/#{short}" not in urls
    assert all(len(x["content"].split()) >= 8 for x in records)
    shown = db.execute("SELECT text FROM turn WHERE id='ohcp:marvinwolfgang:t0012'").fetchone()[0]
    assert "ready resort to use of violence" in shown and "ready resort to use of violence" in pages
    home = (c.data / "site" / "index.html").read_text(encoding="utf-8")
    assert "beta" in home.lower() and "One passage is held back" in pages
    for name in ("index.html", "beta/index.html", "help/index.html", "about/index.html"):
        text = (c.data / "site" / name).read_text(encoding="utf-8")
        assert "](" not in text, name                       # every written link became a real link
        assert text.index('class="strip"') < text.index("<header>"), name   # the beta line comes first on every page
        assert "data-theme-toggle" in text and "theme.js" in text and "fonts.g" not in text
    assert (c.data / "site" / "fonts" / "Inter-normal.woff2").exists()
    assert "faculty.crimconsortium.com" in home
    for name in ("icon.svg", "favicon.ico", "apple-touch-icon.png"):
        assert (c.data / "site" / name).exists() and f'href="{name}"' in home
        assert f'href="../../{name}"' in pages
    assert "sitemap.xml" in (c.data / "site" / "robots.txt").read_text(encoding="utf-8")
    assert json.loads((c.data / "site" / "release.json").read_text(encoding="utf-8"))["release_filter"]["status"] == "approved"


def test_download_file_holds_every_search_record_word_for_word(lab):
    c, db = lab
    build_site(db, c, index=False)
    records = json.loads((c.data / "site_records.json").read_text(encoding="utf-8"))
    out = c.data / "site"
    (out / "pagefind" / "fragment").mkdir(parents=True)
    for n, r in enumerate(records):          # stand-ins for the files Pagefind writes
        (out / "pagefind" / "fragment" / f"en_{n}.pf_fragment").write_bytes(gzip.compress(b"pagefind_dcd" + json.dumps({"url": r["url"]}).encode(), 1))
    write_passages(records, out, c, {"attribution": "Credit.", "license": "L"})
    rows = json.loads((out / "passages.json").read_text(encoding="utf-8"))["rows"]
    assert len(rows) == len(records) > 10000
    text = dict(db.execute("SELECT id, text FROM turn"))
    for n, r in enumerate(records):
        row = dict(zip(COLUMNS, rows[f"en_{n}"], strict=True))
        assert row["text"].split() == text[row["passage_id"]].split() and row["link"].endswith(r["url"])
        assert not any(b in str(v) for v in row.values() for b in "\r\n")      # Excel stretches a row that holds a line break
    assert any("\n" in t for t in text.values())      # the rule above has something to do
    (out / "pagefind" / "fragment" / "en_0.pf_fragment").unlink()
    with pytest.raises(SystemExit, match="download file"):
        write_passages(records, out, c, {"attribution": "", "license": ""})


def test_people_are_counted_and_a_joint_interview_is_listed_under_both_names(lab):
    col, db = lab
    out = build_site(db, col, index=False)["folder"]
    people = db.execute("SELECT count(*) FROM interview WHERE type<>'panel'").fetchone()[0]
    listing = (out / "interviews" / "index.html").read_text(encoding="utf-8")
    assert f"Interviews with {people} criminologists, plus two panel discussions" in listing
    assert f"interviews with {people} criminologists, plus two panel discussions" in (out / "index.html").read_text(encoding="utf-8")
    for name, other in (("Malcolm Feeley", "Jonathan Simon"), ("Jonathan Simon", "Malcolm Feeley")):
        assert re.search(rf'<a href="\.\./i/jonathansimon/">{name}</a> <span class="meta">2018 · joint interview with {other}</span>', listing)
    assert listing.count("<li data-slug=") == people + 2
    assert "<h1>Jonathan Simon and Malcolm Feeley</h1>" in (out / "i" / "jonathansimon" / "index.html").read_text(encoding="utf-8")


def test_transcript_text_cannot_become_page_code():
    assert inline('<script>alert(1)</script> *book*') == "&lt;script&gt;alert(1)&lt;/script&gt; <em>book</em>"
    for bad in ("javascript:alert(1)", "JaVaScRiPt:x", "data:text/html,x"):
        assert "href" not in inline(f"[x]({bad})")
    assert inline("[a](beta/)") == '<a href="beta/">a</a>'


def test_abstracts_and_subjects_show_only_when_asked_and_match_the_dataset(lab):
    c, db = lab
    build_site(db, c, index=False, topics=False)
    out = c.data / "site"
    assert not (out / "topics.json").exists() and 'id="subject"' not in (out / "index.html").read_text(encoding="utf-8")
    from explorer.catalog import catalog
    cat = catalog(c)
    build_site(db, c, index=False, topics=True)
    t = json.loads((out / "topics.json").read_text(encoding="utf-8"))
    assert len(t) == len(list((out / "i").iterdir()))
    for slug, x in t.items():
        assert x["keywords"] == cat["pages"][slug]["keywords"] and x["subjects"]
        page = (out / "i" / slug / "index.html").read_text(encoding="utf-8")
        assert "drafted with AI" in page and page.count('?keyword=') == len(x["keywords"])
    names = {r["filters"]["interview"][0] for r in json.loads((c.data / "site_records.json").read_text(encoding="utf-8"))}
    assert {x["name"] for x in t.values()} == names          # the subject filter and the search use the same names
