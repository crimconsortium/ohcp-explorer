"""The free public site: static pages, passage search in the browser (a Pagefind index ranked by our own script), no AI and no server.

The approved release filter runs first. Any passage it holds back never reaches a page, an index or a download.
All wording specific to a collection comes from its site.toml.
"""
from __future__ import annotations
import gzip
import html
import json
import re
import shutil
import sqlite3
import subprocess
import tomllib
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import quote

from .catalog import catalog
from .config import Collection
from .release import decisions, load_filter, require_approval

DOUBT = "The speaker's name on this passage may be wrong. People are checking it."
NOTES = {"label_role_clash": DOUBT, "label_swap": DOUBT, "speaker_uncertain": DOUBT, "speaker_unresolved": DOUBT,
         "label_repeated": "The speaker's name on this passage may be wrong. People are checking it.",
         "label_self_name": "The speaker's name on this passage may be wrong. People are checking it.",
         "label_self_address": "The speaker's name on this passage may be wrong. People are checking it.",
         "name_variant": "A name in this passage may be spelled differently elsewhere.",
         "likely_mishearing": "A word in this passage may have been misheard by the transcriber."}
PAGEFIND = "1.6.0"      # before 1.5, the first search on a page could miss passages ("schools" did not load the entry for "school")
CSS = (Path(__file__).parent / "templates" / "site.css")


def esc(s) -> str:
    return html.escape(str(s if s is not None else ""), quote=True)


def inline(s: str) -> str:
    """Escape, then allow **bold**, *italics* and [links](url) only."""
    h = esc(s)
    h = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", h)
    h = re.sub(r"(?<![\w*])\*([^*\n]+?)\*(?![\w*])", r"<em>\1</em>", h)
    return re.sub(r"\[([^\]]+)\]\(((?:https?://)?[^):\s]+)\)", lambda m: f'<a href="{m[2]}">{m[1]}</a>', h)     # web links, or site links with no "scheme:", so never javascript:


def prose(md: str) -> str:
    """A small, safe subset of Markdown for the site's own wording: headings, paragraphs, lists and simple tables."""
    out = []
    for block in re.split(r"\n\s*\n", md.strip()):
        lines = block.strip().split("\n")
        if lines[0].startswith("## "):
            out.append(f'<h2 id="{re.sub(r"[^a-z0-9]+", "-", lines[0][3:].lower()).strip("-")}">{inline(lines[0][3:])}</h2>')
            lines = lines[1:]
            if not lines:
                continue
        if all(l.startswith("|") for l in lines):
            rows = [[c.strip() for c in l.strip("|").split("|")] for l in lines if not re.fullmatch(r"\|[-| ]+\|", l)]
            out.append('<div class="scroll"><table><thead><tr>' + "".join(f"<th>{inline(c)}</th>" for c in rows[0]) + "</tr></thead><tbody>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:]) + "</tbody></table></div>")
        elif all(re.match(r"(- |\d+\. )", l) for l in lines):
            tag = "ol" if lines[0][0].isdigit() else "ul"
            out.append(f"<{tag}>" + "".join(f"<li>{inline(re.sub(r'^(- |\d+\. )', '', l))}</li>" for l in lines) + f"</{tag}>")
        else:
            out.append(f"<p>{inline(' '.join(lines))}</p>")
    return "\n".join(out)


def transcript(text: str) -> str:
    return "".join(f"<p>{inline(p.strip())}</p>" for p in re.split(r"\n\s*\n", text) if p.strip())


TOGGLE = ('<button class="theme" type="button" data-theme-toggle aria-label="Switch between light and dark">'
          '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>'
          '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="5"/><path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42"/></svg></button>')


def page(s: dict, title: str, body: str, depth: int, here: str = "", desc: str = "", search: bool = False, path: str | None = None, head: str = "") -> str:
    up = "../" * depth
    url = f"https://{s['domain']}/{here if path is None else path}"
    nav = [("", "Search"), ("interviews/", "Interviews"), ("help/", "Help improve it"), ("about/", "About")]
    links = "".join(f'<a href="{up}{h}"{" aria-current=\"page\"" if h == here and path is None else ""}>{esc(n)}</a>' for h, n in nav)
    family = "".join(f'<li><a href="{esc(u)}">{esc(n)}</a></li>' for n, u in s.get("family", {}).items())
    family = f'<section class="family" aria-label="{esc(s["family_heading"])}"><h2>{esc(s["family_heading"])}</h2><ul>{family}</ul></section>' if family else ""
    full = esc(title if title == s["title"] else f"{title} | {s['title']}")
    banner = f'<aside class="strip" aria-label="Notice about this site"><p><strong>{esc(s["banner_lead"])}</strong> {esc(s["banner"])} <a href="{up}beta/">{esc(s["banner_link"])}</a></p></aside>\n' if s.get("banner") else ""
    look = s.get("design", {})
    styles = "".join(f'<link rel="stylesheet" href="{up}design/{esc(f)}">' for f in look.get("styles", []))
    head_search = f'<script type="module" src="{up}search.js"></script>' if search else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{full}</title><meta name="description" content="{esc(desc or s['description_text'])}">
<meta property="og:title" content="{full}"><meta property="og:description" content="{esc(desc or s['description_text'])}"><meta property="og:type" content="website"><meta property="og:url" content="{url}"><link rel="canonical" href="{url}">
<meta name="theme-color" content="{look.get('theme_light', '#f7f5f1')}" media="(prefers-color-scheme: light)"><meta name="theme-color" content="{look.get('theme_dark', '#000000')}" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{up}icon.svg" type="image/svg+xml"><link rel="icon" href="{up}favicon.ico" sizes="32x32"><link rel="apple-touch-icon" href="{up}apple-touch-icon.png">
<link rel="stylesheet" href="{up}site.css"><script src="{up}theme.js"></script>{head_search}{head}{styles}</head><body>
<a class="skip" href="#main">Skip to content</a>
{banner}{look.get("strip_html", "")}<header><div class="bar"><a class="name" href="{up}">{esc(s['title'])}</a><nav aria-label="Main">{links}</nav>{TOGGLE}</div></header>
<main id="main">{body}</main>
<footer>{family}<p>{esc(s['attribution'])} Transcripts: <a href="https://creativecommons.org/licenses/by-nc-sa/4.0/">{esc(s['license'])}</a>. No accounts, no tracking.</p><p>Built from transcripts version {esc(s['commit'][:12])} on {esc(s['built'])}.</p></footer>
</body></html>"""


COLUMNS = ["passage_id", "interview", "speaker", "role", "year", "text", "note", "link", "video"]


def one_line(text: str) -> str:
    """A paragraph break becomes a space: Excel stretches the row of any cell that holds a line break."""
    return re.sub(r"\s*[\r\n]\s*", " ", text)


BRIEF_FILES = {"site-brief.js": "brief.js", "site-brief-count.js": "count.js", "site-brief-draw.js": "draw.js", "site-brief.css": "brief.css"}


def brief_page(s: dict) -> str:
    """The research brief page: one search, counted and set out as a picture, all in the visitor's browser.

    The controls are the same for every collection. What the brief says about this one (its field, what its interviews are called) comes from [brief] in site.toml.
    """
    b = s["brief"]
    words = {"name": s["name"], "site": s["title"], "domain": s["domain"], "credit": f"Built by {s['publisher']}.", "license": s["license"],
             "where": b["where"], "interviews": b["interviews"], "field": b["field"]}
    data = json.dumps(words, ensure_ascii=False).replace("<", "\\u003c")      # a JSON block in the page, so it must not be able to close its own tag
    find = lambda n: "".join(f'<div class="finding"><input aria-label="Finding {i} number" data-edit="f{i - 1}n" autocomplete="off"><textarea aria-label="Finding {i} sentence" rows="2" data-edit="f{i - 1}t"></textarea></div>' for i in range(1, n + 1))
    return f"""<h1>{esc(b['title'])}</h1>
<div class="lede">{prose(b['intro'])}</div>
<form id="bf" role="search"><label for="bq" class="vh">Word or name to count</label><input id="bq" type="search" autocomplete="off" placeholder="{esc(b['placeholder'])}"><button type="submit">Count</button></form>
<p id="status" class="status" role="status" aria-live="polite"></p>
<p id="back" hidden><a href="../">Read the passages for this search</a></p>
<noscript><p>The research brief needs JavaScript. You can still <a href="../interviews/">browse every interview</a>.</p></noscript>
<section class="bench" id="bench" hidden aria-label="Your research brief">
<div class="controls">
<fieldset><legend>1. What to show</legend>
<div class="field" id="countField" hidden><label for="count">Count</label><select id="count"></select></div>
<div class="field"><label for="dim">Split the count by</label><select id="dim"></select></div>
</fieldset>
<fieldset><legend>2. Rows</legend>
<p class="hint">Type over a name to change it. Give two rows the same name to join them. Tick “Leave out” to drop a row; the brief will say so in its note.</p>
<label class="check" id="assumeField" hidden><input type="checkbox" id="assume"><span id="assumeText"></span></label>
<ul class="rows" id="rows"></ul>
<p class="row-tools"><button class="link" type="button" id="moreRows" hidden></button><button class="link" type="button" id="resetRows" hidden>Undo my renaming and leaving out</button></p>
<details id="review" hidden><summary>Check each mention yourself</summary>
<p class="hint">The page groups mentions by the word next to them. It cannot tell who is meant when a passage gives one name only. Read the passage, then type who it is.</p>
<div class="field inline"><label for="reviewShow">Show</label><select id="reviewShow"><option value="open">mentions with no second name</option><option value="all">every mention</option></select></div>
<ol class="mentions" id="mentions"></ol>
<p class="row-tools"><button class="link" type="button" id="moreMentions" hidden></button><button class="link" type="button" id="resetMentions" hidden>Undo my changes to the mentions</button></p>
<datalist id="groupNames"></datalist>
</details>
</fieldset>
<fieldset><legend>3. Wording</legend>
<p class="hint">The page suggests the wording. Change anything you like.</p>
<p class="warn" id="editWarn" hidden>You changed some wording by hand. It will stay as you wrote it if the numbers change. <button class="link" type="button" id="resetWords">Use the suggested wording again</button></p>
<div class="field"><label for="w-headline">Headline</label><textarea id="w-headline" rows="3" data-edit="headline"></textarea></div>
<div class="field"><label for="w-sub">Line under the headline</label><textarea id="w-sub" rows="2" data-edit="sub"></textarea></div>
<div class="field"><span class="label">Three findings: a number, then a sentence that follows it</span>{find(3)}</div>
<div class="field"><label for="w-lim">Limitations</label><textarea id="w-lim" rows="2" data-edit="limitations"></textarea></div>
<div class="field"><label for="w-note">Note</label><textarea id="w-note" rows="4" data-edit="note"></textarea></div>
<div class="field"><label for="extra">A sentence of your own to add to the note</label><input id="extra" autocomplete="off"></div>
<div class="field"><label for="author">Your name, as a citation would give it</label><input id="author" autocomplete="off" placeholder="Such as: Lee, A."><p class="hint">Leave this empty and the brief has no “Cite as” line.</p></div>
</fieldset>
</div>
<aside class="preview" aria-label="Preview">
<img id="brief" alt="" width="1080" height="1350">
<p class="fit warn" id="fitWarn" hidden></p>
<div class="actions"><button class="btn primary" type="button" id="save">Save the image</button><button class="btn" type="button" id="copyImg" hidden>Copy the image</button></div>
<p class="hint">A 2,160 by 2,700 pixel picture, a tall shape that suits a phone screen. If saving does not start, press and hold the picture, or right-click it, and choose to save it.</p>
<div class="field"><label for="alt">Description for people who cannot see the image (alt text)</label><textarea id="alt" rows="5" readonly></textarea>
<p class="row-tools"><button class="link" type="button" id="copyAlt">Copy the description</button><span class="hint" id="altCount"></span></p></div>
</aside>
</section>
<section class="how">{prose(b['how'])}</section>
<script type="application/json" id="brief-words">{data}</script>"""


def topic_block(c: dict | None, words: dict) -> str:
    """An interview's abstract and keywords, as the dataset has them. Each keyword opens the list of interviews that share it."""
    if not c or not (c["abstract"] or c["keywords"]):
        return ""
    keys = "".join(f'<li><a href="../../interviews/?keyword={quote(k)}">{esc(k)}</a></li>' for k in c["keywords"])
    return (f'<section class="topics" aria-label="About this interview"><h2>{esc(words["abstract_heading"])}</h2><p class="abstract">{esc(c["abstract"])}</p>'
            f'<h3>{esc(words["keywords_heading"])}</h3><ul class="keys">{keys}</ul><p class="hint">{inline(words["note"])}</p></section>')


def subject_choice(cat: dict, ident: str, label: str) -> str:
    return (f'<label for="{ident}">{esc(label)}</label> <select id="{ident}"><option value="">All subjects</option>'
            + "".join(f'<option>{esc(x)}</option>' for x in cat["subjects"]) + "</select>")


def write_passages(records: list, out: Path, col: Collection, s: dict) -> None:
    """passages.json: what "Download all results" writes, one row for each search record, keyed by the ID Pagefind gives it.

    Made only from the search records, so a held-back passage cannot reach it. Loaded only when a visitor asks for a download.
    """
    rows = {r["url"]: r["row"] for r in records}
    keyed = {}
    for f in (out / "pagefind" / "fragment").glob("*.pf_fragment"):
        raw = gzip.decompress(f.read_bytes())
        keyed[f.stem] = rows[json.loads(raw[raw.index(b"{"):])["url"]]
    if len(keyed) != len(records):
        raise SystemExit(f"The download file has {len(keyed)} passages but the search has {len(records)}.")
    (out / "passages.json").write_text(json.dumps({"name": col.dir.name, "credit": f"{s['attribution']} Transcripts: {s['license']}.", "columns": COLUMNS, "rows": keyed},
                                                  ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build_site(db: sqlite3.Connection, col: Collection, out: Path | None = None, index: bool = True, topics: bool | None = None) -> dict:
    rules = load_filter(col)
    require_approval(rules)                    # before anything is written
    status = decisions(db, rules)
    s = tomllib.loads((col.dir / "site.toml").read_text(encoding="utf-8"))
    words = s.get("topics", {})                # abstracts, keywords and subjects; `topics` overrides the switch in site.toml, for a test copy
    cat = catalog(col) if words and (words["show"] if topics is None else topics) else {"pages": {}, "subjects": []}
    out = out or col.data / "site"
    if out.exists():
        shutil.rmtree(out)
    (out / "i").mkdir(parents=True)
    flags = {}
    for tid, kind in db.execute("SELECT turn_id, type FROM flag WHERE decision IS NULL ORDER BY priority"):
        flags.setdefault(tid, []).append(kind)
    interviews = db.execute("""SELECT i.id, i.slug, i.name, i.page_url, i.type FROM interview i WHERE i.duplicate_of IS NULL
        AND EXISTS (SELECT 1 FROM turn t WHERE t.interview_id=i.id) ORDER BY i.name""").fetchall()
    counts = Counter(status.values())
    shown_words = 0
    listing, records, together = [], [], {}   # together: the interviewees of each page; two or more is a joint interview
    if s.get("design"):                        # the collection's own look, kept beside its site.toml
        folder = col.dir / s["design"]["folder"]
        s["design"]["strip_html"] = (folder / s["design"]["strip"]).read_text(encoding="utf-8") if s["design"].get("strip") else ""
        shutil.copytree(folder, out / "design", ignore=shutil.ignore_patterns("*.html", "*.ico", "icon.svg", "apple-touch-icon.png"))
    s |= {"attribution": col.cfg["attribution"], "license": col.cfg["data_license"], "commit": col.commit, "built": date.today().isoformat()}
    for iv in interviews:
        recs = db.execute("SELECT * FROM recording WHERE interview_id=? AND has_transcript=1 ORDER BY position", (iv["id"],)).fetchall()
        turns = db.execute("""SELECT t.id, t.text, t.words, t.recording_id, t.section, v.person, v.printed_label, v.role FROM turn t JOIN turn_speaker v ON v.turn_id=t.id
            WHERE t.interview_id=? ORDER BY t.ord""", (iv["id"],)).fetchall()
        people = [r[0] for r in db.execute("""SELECT p.name FROM interview_person ip JOIN person p ON p.id=ip.person_id WHERE ip.interview_id=? AND ip.role='interviewee' ORDER BY p.name""", (iv["id"],))]
        together[iv["slug"]] = people
        joint = [p for p in people if p != iv["name"]] if iv["name"] in people else []
        title = " and ".join([iv["name"], *joint])
        years = sorted({r["year"] for r in recs if r["year"]})
        parts = []
        for rec in recs:
            mine = [t for t in turns if t["recording_id"] == rec["id"]]
            if not mine:
                continue
            video = f' · <a href="{esc(rec["video_url"])}">Watch the video</a>' if rec["video_url"] else ""
            parts.append(f'<section class="recording"><h2>{esc(rec["caption"] or "Interview")}</h2><p class="meta">{esc(rec["length"] or "")}{video}</p>')
            for t in mine:
                short = t["id"].split(":")[-1]
                who = t["person"] or (t["printed_label"] or "").strip(" :?") or "Speaker"
                role = "" if t["role"] in ("interviewee", "panelist") else f' <span class="role">{esc(t["role"])}</span>'
                mail = (f'mailto:{s["report_email"]}?subject={quote("Problem with " + t["id"])}&body={quote("Passage: " + t["id"] + chr(10) + "What is wrong: ")}'
                        if s["report_email"] else f'../../help/#report-a-mistake')
                tools = f'<p class="tools"><a href="#{short}">Link to this passage</a> · <a href="{esc(mail)}">Report a problem</a></p>'
                if status[t["id"]] == "withhold":
                    parts.append(f'<div class="turn held" id="{short}"><p>One passage is held back until people review it. <a href="../../beta/">Why</a></p></div>')
                    continue
                shown_words += t["words"]
                notes = list(dict.fromkeys(NOTES[k] for k in flags.get(t["id"], []) if k in NOTES)) if status[t["id"]] == "notice" else []
                # Names and roles go in filters, not meta: Pagefind searches meta, so a surname would match every passage of that interview.
                if t["words"] >= 8:      # replies like "Yes." are on the page but not in the search
                    records.append({"url": f"/i/{iv['slug']}/#{short}", "content": f"{who}. {t['text']}",
                                    "filters": {"interview": [iv["name"]], "speaker": [who], "role": [t["role"]]},
                                    "row": [t["id"], iv["name"], who, t["role"], rec["year"], one_line(t["text"]), " ".join(notes), f"https://{s['domain']}/i/{iv['slug']}/#{short}", rec["video_url"]]})
                note = ""
                if status[t["id"]] == "notice":
                    note = "".join(f'<p class="note">{esc(NOTES[k])}</p>' for k in dict.fromkeys(flags.get(t["id"], [])) if k in NOTES) or ""
                parts.append(f'<div class="turn{" asks" if role else ""}"><h3 id="{short}">{esc(who)}{role}</h3>{note}{transcript(t["text"])}{tools}</div>')
            parts.append("</section>")
        held_here = sum(status[t["id"]] == "withhold" for t in turns)
        head = f"""<p class="crumbs"><a href="../../interviews/">Interviews</a></p><h1>{esc(title)}</h1>
<p class="meta">{esc(', '.join(map(str, years)))}{' · ' if years else ''}<a href="{esc(iv['page_url'])}">{esc(s['source_link_text'])}</a>{f' · {held_here} passage{"s" if held_here != 1 else ""} held back for review' if held_here else ''}</p>
<p class="hint">A transcript can be wrong. Check the recording before quoting.</p>{topic_block(cat["pages"].get(iv["slug"]), words)}"""
        body = f'<article>{head}{"".join(parts)}</article>'
        d = out / "i" / iv["slug"]
        d.mkdir()
        (d / "index.html").write_text(page(s | {"description_text": ""}, title, body, 2, desc=s["page_description"].format(people=", ".join(people) or iv["name"]), path=f"i/{iv['slug']}/"), encoding="utf-8")
        listing.append((iv, years, held_here))
    nums = {"interviews": len(interviews), "turns": f"{len(status):,}", "held": f"{counts['withhold']:,}", "noticed": f"{counts['notice']:,}", "words": f"{shown_words:,}",
            "commit_short": col.commit[:12], "source_url": f"https://github.com/{col.cfg['source']['repo']}/tree/{col.commit}",
            "report_line": f"Reports go to {s['report_email']}." if s["report_email"] else "Reporting opens when the site launches."}
    small = ["no", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
    panels = sum(iv["type"] == "panel" for iv in interviews)
    nums |= {"people": len({p for iv, *_ in listing for p in together[iv["slug"]]}), "panels": small[panels] if panels < 10 else panels}
    fill = lambda t: re.sub(r"\{(\w+)\}", lambda m: str(nums.get(m[1], m[0])), t)
    s["description_text"] = fill(s["description"])
    home = f"""<section class="hero"><h1>{esc(s['tagline'])}</h1>{prose(fill(s['intro']))}</section>
<section aria-label="Search the interviews"><form id="sf" role="search"{f' data-brief="{esc(s["brief"]["button"])}"' if s.get("brief") else ""}><label for="q" class="vh">Search the interviews</label><input id="q" type="search" autocomplete="off" placeholder="{esc(s['search_placeholder'])}"><button type="submit">Search</button></form>
{f'<p class="pick">{subject_choice(cat, "subject", "Search only interviews about")}</p>' if cat["subjects"] else ""}<p class="hint">Use "quotation marks" for an exact phrase. Results are passages to read, not a count of views.</p><div id="out" aria-live="polite"></div>
<noscript><p>Search needs JavaScript. You can still <a href="interviews/">browse every interview</a>.</p></noscript></section>"""
    (out / "index.html").write_text(page(s, s["title"], home, 0, "", search=True), encoding="utf-8")
    # A joint interview is listed under each of its people, and every name leads to the one page.
    entries = []
    for iv, y, _ in listing:
        who = together[iv["slug"]] if iv["name"] in together[iv["slug"]] else [iv["name"]]
        entries += [(name, iv["slug"], ", ".join(map(str, y)) + (f' · joint interview with {" and ".join(p for p in who if p != name)}' if len(who) > 1 else "")) for name in who]
    rows = "".join(f'<li data-slug="{esc(slug)}"><a href="../i/{esc(slug)}/">{esc(name)}</a> <span class="meta">{esc(meta)}</span></li>' for name, slug, meta in sorted(entries))
    by_subject = f'<div class="pick" id="pick" hidden>{subject_choice(cat, "subject", "Subject")}<p role="status" id="picked"></p></div>' if cat["subjects"] else ""
    pages = {"interviews": ("Interviews", f"<h1>Interviews</h1><p>{esc(fill(s.get('count_line', '{interviews} interviews, A to Z.')))}</p>{by_subject}<ul class=\"list\">{rows}</ul>", "interviews/"),
             "beta": ("What is limited, and how it will improve", "<h1>What is limited, and how it will improve</h1>" + prose(fill(s["beta_page"])), "beta/"),
             "help": ("Help improve it", "<h1>Help improve it</h1>" + prose(fill(s["help_page"])), "help/"),
             "about": ("About", "<h1>About</h1>" + prose(fill(s["about_page"])), "about/")}
    for key, (title, body, here) in pages.items():
        (out / key).mkdir()
        (out / key / "index.html").write_text(page(s, title, body, 1, here, head='<script type="module" src="../topics.js"></script>' if cat["subjects"] and key == "interviews" else ""), encoding="utf-8")
    if s.get("brief"):                         # a collection with no [brief] in its site.toml has no brief page and no button for one
        (out / "brief").mkdir()
        head = '<link rel="stylesheet" href="brief.css"><script type="module" src="brief.js"></script>'
        (out / "brief" / "index.html").write_text(page(s | {"name": col.dir.name}, s["brief"]["title"], brief_page(s | {"name": col.dir.name}), 1, "brief/", desc=fill(s["brief"]["description"]), head=head), encoding="utf-8")
        for src, name in BRIEF_FILES.items():
            shutil.copy(CSS.with_name(src), out / "brief" / name)
    shutil.copy(CSS, out / "site.css")
    shutil.copy(CSS.with_name("site-search.js"), out / "search.js")
    if cat["subjects"]:
        shutil.copy(CSS.with_name("site-topics.js"), out / "topics.js")
        shown = {iv["slug"]: cat["pages"][iv["slug"]] | {"name": iv["name"]} for iv, _, _ in listing if iv["slug"] in cat["pages"]}
        (out / "topics.json").write_text(json.dumps({k: {"name": v["name"], "subjects": v["subjects"], "keywords": v["keywords"]} for k, v in shown.items()}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copy(CSS.with_name("site-theme.js"), out / "theme.js")
    for name in ("icon.svg", "favicon.ico", "apple-touch-icon.png"):
        own = col.dir / s["design"]["folder"] / name if s.get("design") else CSS
        shutil.copy(own if own.name == name and own.exists() else CSS.with_name(name), out / name)
    shutil.copytree(CSS.with_name("fonts"), out / "fonts", dirs_exist_ok=True)
    (out / "CNAME").write_text(s["domain"] + "\n", encoding="utf-8")
    (out / ".nojekyll").write_text("", encoding="utf-8")
    (out / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: https://{s['domain']}/sitemap.xml\n", encoding="utf-8")
    urls = [""] + [f"{k}/" for k in pages] + (["brief/"] if s.get("brief") else []) + [f"i/{iv['slug']}/" for iv, _, _ in listing]
    (out / "sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                                     + "".join(f"<url><loc>https://{s['domain']}/{u}</loc></url>" for u in urls) + "</urlset>\n", encoding="utf-8")
    (out / "release.json").write_text(json.dumps({"source_commit": col.commit, "release_filter": {k: rules[k] for k in ("status", "approved_by", "approved_on")},
                                                  "published": counts["publish"], "with_note": counts["notice"], "held_back": counts["withhold"], "built": s["built"]}, indent=1), encoding="utf-8")
    rec = col.data / "site_records.json"
    rec.write_text(json.dumps(records, ensure_ascii=False), encoding="utf-8")
    if index:
        node = col.data / "node"
        have = node / "node_modules" / "pagefind" / "package.json"
        if not have.exists() or json.loads(have.read_text(encoding="utf-8"))["version"] != PAGEFIND:
            node.mkdir(exist_ok=True)
            subprocess.run(["npm", "install", "--prefix", str(node), f"pagefind@{PAGEFIND}"], check=True, capture_output=True)
        shutil.copy(CSS.with_name("site-index.mjs"), node / "site-index.mjs")
        r = subprocess.run(["node", str(node / "site-index.mjs"), str(rec), str(out / "pagefind")], capture_output=True, text=True)
        if r.returncode:
            raise SystemExit("The search index could not be built: " + (r.stderr or r.stdout)[-800:])
        write_passages(records, out, col, s)
    return {"folder": out, "records": len(records), "interviews": len(listing), "published": counts["publish"], "with_note": counts["notice"], "held_back": counts["withhold"], "words": shown_words}
