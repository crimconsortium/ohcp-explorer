"""Following the official site: numbers stay put, old work is not misread, and a broken site publishes nothing."""
import csv
import html
import json
import shutil
import subprocess
import types
import uuid
from pathlib import Path

import pytest
from explorer import coding as K, follow as F, official, versions as V
from explorer.config import Collection
from explorer.official import PageError


def page(*body):
    return '<html><body><script>x</script><div id="main-content"><div class="editor">' + "".join(body) + "</div></div></body></html>"


def test_page_becomes_the_datasets_markdown():
    p = page('<h1 id="a">Ann Lee</h1><div><hr/></div><p></p><figure><iframe src="https://www.youtube.com/embed/abcdefghijk?feature=oembed"></iframe><figcaption><p>With Bo Ray (2001)</p></figcaption></figure>',
             '<p><br/><sup>Please </sup><a href="/cdn-cgi/l/email-protection#432236222022232e6d2c"><sup>email us</sup></a><sup>.</sup></p>',
             "<p><strong>Bo: </strong>I read <em>Less Law</em>,\u00a0twice &amp; more.</p><p>1. A_b</p>")
    md = official.markdown(p)
    assert md.startswith("# Ann Lee\n\nVideo: [With Bo Ray (2001)](<https://www.youtube.com/watch?v=abcdefghijk>)\n\n<sup>Please</sup> [<sup>email us</sup>](mailto:")
    assert md.endswith("**Bo:** I read *Less Law*, twice & more.\n\n\\1. A\\_b\n")
    assert official.markdown(official.body_html(p)) == md and "<script" not in official.body_html(p)


@pytest.mark.parametrize("bad", ["<html>Just a moment...</html>", page("<p>Hi</p><table><tr><td>x</td></tr></table>"), page("loose words")])
def test_unfamiliar_page_is_refused_not_guessed(bad):
    with pytest.raises(PageError):
        official.markdown(bad)


OLD = ["Hello and welcome to the program.", "Thank you.", "Where did you go to school and who taught you?", "I went to Utah and then to Iowa for the degree.", "Thank you."]


def renumber(new, used=()):
    old = [(f"c:x:t{n:04d}", V.mark(t)) for n, t in enumerate(OLD, 1)]
    ids, ch = V.align("c:x", old, {i: t for (i, _), t in zip(old, OLD)}, new, set(used))
    return [i[-2:] for i in ids], sorted((c[0][-2:], c[1]) for c in ch)


def test_numbers_stay_put_when_a_passage_is_added_removed_or_reworded():
    assert renumber(OLD) == (["01", "02", "03", "04", "05"], [])
    assert renumber([OLD[0], "A new remark nobody made before.", *OLD[1:]]) == (["01", "06", "02", "03", "04", "05"], [("06", "added")])
    assert renumber(OLD[:1] + OLD[2:]) == (["01", "03", "04", "05"], [("02", "removed")])
    assert renumber([*OLD[:3], "I went to Utah State and then to Iowa for the degree.", OLD[4]]) == (["01", "02", "03", "04", "05"], [("04", "reworded")])
    # reworded and added side by side: the reworded one is recognised by its words, not its place
    assert renumber([*OLD[:3], "Something else entirely, quite unrelated.", "I went to Utah State and then to Iowa for the degree.", OLD[4]])[0] == ["01", "02", "03", "06", "04", "05"]
    assert renumber([*OLD, "One more."], used={"c:x:t0006"})[0][-1] == "07"      # a retired number is never given out again


def sh(*a, cwd=None):
    subprocess.run(a, cwd=cwd, check=True, capture_output=True)


@pytest.fixture()
def world(col, monkeypatch):
    """The three repositories, as small local stand-ins, and an official site made from the dataset itself."""
    base = col.root / "data" / f"test-follow-{uuid.uuid4().hex[:8]}"
    slugs = ["cassia-spohn", "travishirschi", "danmears"]
    src = base / "make" / "dataset"
    for s in slugs:
        for rel in (f"transcripts/{s}.md", f"transcripts/pdf/{s}.pdf"):
            (src / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(col.source / rel, src / rel)
    (src / "data").mkdir()
    for k in ("videos_csv", "interviews_csv"):
        shutil.copy(col.source / col.cfg["source"][k], src / col.cfg["source"][k])
    (src / "site-archive" / "html").mkdir(parents=True)
    for s in slugs:
        (src / "site-archive" / "html" / f"{s}.html").write_text("old")
    (src / "site-archive" / "manifest.csv").write_text("File,Kind,Source URL,Archived,SHA-256\n" + "".join(f"transcripts/{s}.md,md,u,2026-12-01,x\n" for s in slugs))
    (src / "CORRECTIONS.md").write_text("| Date |\n")
    git = lambda d, *a: sh("git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main", *a, cwd=d)
    for k, v in {"GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}.items():
        monkeypatch.setenv(k, v)
    git(src, "init", "-q"), git(src, "add", "-A"), git(src, "commit", "-qm", "one")
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=src, capture_output=True, text=True).stdout.strip()

    root = base / "make" / "explorer"
    shutil.copytree(col.dir, root / "collections" / "ohcp")
    c0 = root / "collections" / "ohcp"
    (c0 / "config.toml").write_bytes((c0 / "config.toml").read_bytes().replace(col.commit.encode(), head.encode()))
    (c0 / "make_pdf.py").write_text("def build(d, s): open(f'{d}/transcripts/pdf/{s}.pdf', 'wb').write(b'new pdf')\n")
    for f in ("passage_changes.csv", "versions.csv", "class_decisions.csv", "qa_notes.csv"):
        (c0 / f).unlink(missing_ok=True)
    rows = [r for r in csv.reader((col.dir / "turn_index.csv").open(encoding="utf-8")) if r[0].split(":")[1:2] in ([], *[[s] for s in slugs])]
    with (c0 / "turn_index.csv").open("w", newline="") as f:
        csv.writer(f, lineterminator="\n").writerows(rows)
    (root / ".gitignore").write_text("data/\n")
    c = Collection(root=root)
    F.archive(src, head, root)
    from explorer.source import fetch, write_lock
    fetch(c, root / "data" / "source.zip"), write_lock(c)
    git(root, "init", "-q"), git(root, "add", "-A"), git(root, "commit", "-qm", "one")
    site = base / "make" / "site"
    site.mkdir()
    (site / "release.json").write_text(json.dumps({"source_commit": head, "published": 1, "with_note": 0}))
    git(site, "init", "-q"), git(site, "add", "-A"), git(site, "commit", "-qm", "one")
    for n in ("dataset", "explorer", "site"):
        sh("git", "clone", "-q", "--bare", str(base / "make" / n), str(base / f"{n}.git"))
        sh("git", "clone", "-q", str(base / f"{n}.git"), str(base / "home" / n))

    from explorer import site as S
    real = S.build_site
    monkeypatch.setattr(S, "build_site", lambda db, c: real(db, c, index=False))
    monkeypatch.setattr(F, "tell", lambda t: None)
    # The official site: each body is served as text the reader turns back into the same Markdown.
    live = {s: F.split((src / "transcripts" / f"{s}.md").read_text(encoding="utf-8"))[1] for s in slugs}
    monkeypatch.setattr(official, "markdown", lambda p: p if p.startswith("# ") else (_ for _ in ()).throw(PageError("blocked")))
    monkeypatch.setattr(official, "body_html", lambda p: "<div>body</div>")
    extra = []

    def read(url):
        s = url.rstrip("/").rsplit("/", 1)[-1]
        if s == "www.criminologystories.com":
            d = {"communityData": {"pages": [{"slug": x, "isPublic": True} for x in [*slugs, "about", *extra]]}}
            return f'<script id="initial-data" data-json="{html.escape(json.dumps(d))}">'
        return live[s]
    monkeypatch.setattr(F, "compare", lambda col, data, accept=(), _c=F.compare: _c(col, data, read=read, accept=accept, pause=0))
    yield types.SimpleNamespace(home=base / "home", live=live, extra=extra, base=base, head=head)
    shutil.rmtree(base, ignore_errors=True)


def reword(body):
    """A small correction to one passage, made up here so the tests never depend on a mistake in the real transcripts."""
    paras = body.split("\n\n")
    n = max(i for i, p in enumerate(paras) if p.startswith("**") and len(p.split()) > 30)
    paras[n] = paras[n].rstrip() + " Corrected."
    return "\n\n".join(paras)


def tip(w, name):
    return subprocess.run(["git", "rev-parse", "main"], cwd=w.base / f"{name}.git", capture_output=True, text=True).stdout.strip()


def test_a_correction_reaches_every_copy_and_older_work_is_not_misread(world):
    w = world
    before = {n: tip(w, n) for n in ("dataset", "explorer", "site")}
    r = F.run(w.home)
    assert not r["stopped"], r
    assert {n: tip(w, n) for n in before} == before        # nothing changed, so nothing was written

    paras = w.live["danmears"].split("\n\n")
    n = next(i for i, p in enumerate(paras) if p.startswith("**Daniel") or p.startswith("**Dan"))
    paras.insert(n, "**Brendan Dooley:** This question was missing from the first version.")
    last = max(i for i, p in enumerate(paras) if p.startswith("**") and len(p.split()) > 30)
    paras[last] += " And one more sentence at the end."
    w.live["danmears"] = "\n\n".join(paras)
    r = F.run(w.home)
    assert not r["stopped"] and r["changed"] == ["danmears"] and r["published"], r
    assert r["passages"] == {"reworded": 1, "added": 1, "removed": 0}
    d = w.home / "dataset"
    assert F.split((d / "transcripts" / "danmears.md").read_text(encoding="utf-8"))[1] == w.live["danmears"]
    assert (d / "transcripts" / "pdf" / "danmears.pdf").read_bytes() == b"new pdf"
    log = (d / "CORRECTIONS.md").read_text()
    assert "Dan Mears" in log and "missing from the first version" in log
    assert json.loads((w.home / "site" / "release.json").read_text())["source_commit"] == tip(w, "dataset")

    c = Collection(root=w.home / "explorer")
    ch = V.read(c, "passage_changes.csv")
    old_ids = [t for t, _ in V.registry(Collection())["ohcp:danmears"]]
    new_ids = [t for t, _ in V.registry(c)["ohcp:danmears"]]
    assert [t for t in new_ids if t in old_ids] == old_ids and len(new_ids) == len(old_ids) + 1
    said = next(x["turn_id"] for x in ch if x["change"] == "reworded")
    assert V.changed_since(c, w.head) == {said: "reworded"} and V.changed_since(c, "0" * 40) is None
    status = subprocess.run(["git", "show", "follow-status:status.json"], cwd=w.base / "explorer.git", capture_output=True, text=True).stdout
    assert json.loads(status)["changed"] == ["danmears"]

    # Coding done on the old words is set aside for that passage only.
    from explorer.build import connect
    db, cb = connect(c), K.Codebook(c, "pilot")
    other = next(t for t in K.eligible(db, cb, ["danmears"]) if t != said)
    s = K.store(c)
    s.execute("INSERT INTO run VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", ("r", cb.id, cb.version, cb.sha, "local", "m", "", "p", '{"min_words":20}', w.head, "{}", json.dumps([said, other]), "x", "x"))
    for t in (said, other):
        s.execute("INSERT INTO ai_coding VALUES ('r',?,?,'present','[0]',0,1,'',0,'x')", (t, cb.codes[0]["id"]))
    s.commit()
    got = {x["turn_id"]: x for x in K.results(db, c, "r")["rows"] if x["code"] == cb.codes[0]["id"]}
    assert got[other]["value"] == "present" and got[said]["value"] == "not_processed" and got[said]["reason"] == K.CHANGED and not got[said]["evidence"]
    db.close(), s.close()


def test_a_page_that_looks_wrong_waits_and_the_others_go_ahead(world):
    w = world
    w.live["danmears"] = w.live["danmears"][:len(w.live["danmears"]) // 2]      # half the transcript gone
    w.live["travishirschi"] = "Just a moment..."                                # a block page
    w.live["cassia-spohn"] = reword(w.live["cassia-spohn"])
    w.extra.append("newperson")
    r = F.run(w.home)
    assert not r["stopped"] and r["changed"] == ["cassia-spohn"], r
    assert {h["page"] for h in r["held"]} == {"danmears", "travishirschi", "newperson"}
    assert (w.home / "dataset" / "transcripts" / "travishirschi.md").exists()
    assert F.run(w.home, accept=("danmears",))["changed"] == ["danmears"]       # once a person has looked


def test_a_broken_site_publishes_nothing(world, monkeypatch):
    w = world
    before = {n: tip(w, n) for n in ("dataset", "explorer", "site")}
    monkeypatch.setattr(F, "MAX_UNREADABLE", 2)
    for s in w.live:
        w.live[s] = "Just a moment..."
    assert "could not be read" in F.run(w.home)["stopped"]
    monkeypatch.setattr(F, "MAX_CHANGED", 0)
    monkeypatch.setattr(F, "MAX_UNREADABLE", 9)
    w.live["cassia-spohn"] = "# Cassia Spohn\n"
    F.run(w.home)
    assert {n: tip(w, n) for n in before} == before


def test_a_run_that_was_cut_off_is_finished_by_the_next(world, monkeypatch):
    w = world
    w.live["cassia-spohn"] = reword(w.live["cassia-spohn"])
    real = F.update_explorer

    def cut(*a):
        raise F.Stop("power cut")
    monkeypatch.setattr(F, "update_explorer", cut)
    assert F.run(w.home)["stopped"] == "power cut"
    monkeypatch.setattr(F, "update_explorer", real)
    r = F.run(w.home)
    assert r["changed"] == [] and r["passages"]["reworded"] == 1 and r["published"], r
    assert json.loads((w.home / "site" / "release.json").read_text())["source_commit"] == tip(w, "dataset")
