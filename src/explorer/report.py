"""Write the inventory and the quality report from the database."""
from __future__ import annotations
import csv
import sqlite3
from collections import Counter

from .build import source_text
from .config import Collection
from .parse import parse, spoken_words
from .release import decisions, load_filter

TITLES = {
    "label_role_clash": "Label contradicts the words", "label_swap": "Labels may be swapped", "label_repeated": "Same label twice in a row",
    "label_self_name": "Self-introduction under another name", "label_self_address": "Speaker addresses themselves",
    "speaker_unresolved": "Speaker not identified", "speaker_uncertain": "Transcriber unsure of speaker",
    "likely_mishearing": "Likely mishearing (guess)", "name_variant": "Name spelling variant (guess)",
    "sensitive_off_record": "Possibly off the record", "sensitive_health": "Health or death", "sensitive_family": "Family",
    "sensitive_third_party": "About a third party or victimization", "sensitive_own_offending": "Speaker's own arrest or drug use",
    "sensitive_hedge": "'I shouldn't say' (usually self-correction)", "uncertain_audio": "Unintelligible or inaudible words"}


def facts(db: sqlite3.Connection) -> dict:
    one = lambda q: db.execute(q).fetchone()[0]
    return {
        "Transcript files": one("SELECT count(*) FROM source_file WHERE kind='transcript'"),
        "PDF copies (never counted)": one("SELECT count(*) FROM source_file WHERE kind='pdf'"),
        "Files unresolved": one("SELECT count(*) FROM source_file WHERE status='unresolved'"),
        "Interviewees (one per interview page)": one("SELECT count(*) FROM interview WHERE type='interview'"),
        "Panel pages": one("SELECT count(*) FROM interview WHERE type='panel'"),
        "Distinct transcripts (joint interview counted once)": one("SELECT count(*) FROM interview WHERE duplicate_of IS NULL"),
        "Distinct recorded conversations with a transcript": one("SELECT count(*) FROM recording r JOIN interview i ON i.id=r.interview_id WHERE has_transcript AND duplicate_of IS NULL"),
        "Recordings listed without a transcript": one("SELECT count(*) FROM recording WHERE NOT has_transcript"),
        "Speaker turns": one("SELECT count(*) FROM turn"),
        "Turns by interviewees": one("SELECT count(*) FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE s.role='interviewee'"),
        "Turns by interviewers": one("SELECT count(*) FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE s.role='interviewer'"),
        "Turns by panelists": one("SELECT count(*) FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE s.role='panelist'"),
        "Turns by crew or unnamed speakers": one("SELECT count(*) FROM turn t JOIN speaker s ON s.id=t.speaker_id WHERE s.role IN ('other','unresolved')"),
        "Spoken words, distinct transcripts": one("SELECT sum(words) FROM turn"),
        "Interviewer career recitals tagged": one("SELECT count(*) FROM turn WHERE section='interviewer_recital'"),
        "Award citations tagged": one("SELECT count(*) FROM turn WHERE section='award_citation'"),
    }


def word_check(db: sqlite3.Connection, col: Collection) -> list[tuple]:
    """Compare our count with the published count, recording by recording."""
    p, out = col.cfg["parse"], []
    for i in db.execute("SELECT * FROM interview ORDER BY slug").fetchall():
        turns = parse(source_text(col, i["source_path"]), p["recording_dividers"], p["header_note"]).turns
        for r in db.execute("SELECT * FROM recording WHERE interview_id=? ORDER BY position", (i["id"],)):
            if r["published_words"]:
                out.append((r["id"], r["published_words"], sum(spoken_words(t.text) for t in turns if t.recording == r["position"])))
    return out


def table(head: list[str], rows) -> str:
    esc = lambda v: str(v).replace("|", "\\|").replace("\n", " ")
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(map(esc, r)) + " |" for r in rows]) + "\n"


def write_csv(path, head, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as f:   # the BOM lets Excel show accents correctly
        w = csv.writer(f, lineterminator="\n")
        w.writerow(head)
        w.writerows(rows)


def write_reports(db: sqlite3.Connection, col: Collection) -> None:
    col.reports.mkdir(exist_ok=True)
    f = facts(db)
    write_csv(col.reports / "inventory.csv", ["path", "kind", "status", "interview_id", "reason", "characters", "sha256"],
              [tuple(r) for r in db.execute("SELECT path,kind,status,interview_id,reason,chars,sha256 FROM source_file ORDER BY kind DESC, path")])
    npath = col.dir / "qa_notes.csv"
    notes = {r["turn_id"]: r for r in csv.DictReader(npath.open(encoding="utf-8", newline=""))} if npath.exists() else {}
    from .versions import removed
    gone = removed(col)
    missing = [t for t in notes if t not in gone and not db.execute("SELECT 1 FROM turn WHERE id=?", (t,)).fetchone()]
    if missing:
        raise ValueError(f"qa_notes.csv names turns that do not exist: {missing}")
    rel = decisions(db, load_filter(col))
    rows = db.execute("""SELECT f.*, s.original_label, i.name, i.page_url, i.source_path, t.start FROM flag f JOIN turn t ON t.id=f.turn_id
        JOIN speaker s ON s.id=t.speaker_id JOIN interview i ON i.id=t.interview_id ORDER BY f.priority, f.type, f.turn_id""").fetchall()
    line = {}
    for r in rows:
        if r["source_path"] not in line:
            line[r["source_path"]] = source_text(col, r["source_path"])
    lineno = lambda r: line[r["source_path"]].count("\n", 0, r["start"]) + 1
    note = lambda r, k: notes.get(r["turn_id"], {}).get(k, "") if not r["type"].startswith("uncertain_audio") else ""
    write_csv(col.reports / "qa_flags.csv",
              ["priority", "type", "turn_id", "interview", "printed_label", "why", "evidence", "assistant_reading", "assistant_suggestion", "release_default", "source_line", "page", "your_decision", "your_note", "source_commit"],
              [(r["priority"], TITLES[r["type"]], r["turn_id"], r["name"], r["original_label"], r["detail"], r["evidence"], note(r, "reading"),
                note(r, "suggestion"), rel[r["turn_id"]], f"{r['source_path']}:{lineno(r)}", r["page_url"], "", "", col.commit) for r in rows])
    words = word_check(db, col)
    exact = sum(a == b for _, a, b in words)
    worst = max(words, key=lambda w: abs(w[1] - w[2]))
    link = lambda r: f"[{r['turn_id'].split(':', 1)[1]}](https://github.com/{col.cfg['source']['repo']}/blob/{col.commit}/{r['source_path']}?plain=1#L{lineno(r)})"

    def section(rows, text=300):
        done, out = set(), []
        for r in rows:
            if r["turn_id"] in done:
                continue
            done.add(r["turn_id"])
            out.append((len(out) + 1, link(r), r["original_label"], r["evidence"][:text], note(r, "reading") or r["detail"], note(r, "suggestion") or "Your call"))
        return table(["#", "Turn", "Printed label", "Words", "My reading", "Suggestion"], out), len(out)

    is_label = lambda r: r["type"].startswith(("label_", "speaker_unresolved"))
    a, na = section([r for r in rows if r["priority"] <= 2 and is_label(r) and note(r, "suggestion") not in ("Keep",)])
    kept = sorted({r["turn_id"] for r in rows if r["priority"] <= 2 and is_label(r) and note(r, "suggestion") == "Keep"})
    b, nb = section([r for r in rows if r["priority"] == 1 and r["type"] == "sensitive_off_record"])
    c, nc = section([r for r in rows if r["priority"] == 1 and r["type"] in ("name_variant", "likely_mishearing")])
    sens = [r for r in rows if r["priority"] == 2 and r["type"].startswith("sensitive_")]
    sens_rows, done = [], set()
    for r in sens:
        if r["turn_id"] not in done:
            done.add(r["turn_id"])
            sens_rows.append((len(sens_rows) + 1, link(r), TITLES[r["type"]], r["evidence"]))
    var = Counter()
    for r in rows:
        if r["priority"] == 2 and r["type"] == "name_variant":
            var[r["detail"]] += 1
    rc = Counter(rel.values())
    counts = Counter((r["type"], r["priority"]) for r in rows)
    rules = db.execute("""SELECT i.slug, s.original_label, p.name, s.role FROM speaker s JOIN person p ON p.id=s.person_id JOIN interview i ON i.id=s.interview_id
        WHERE s.method='rule' ORDER BY 1,2""").fetchall()
    md = f"""# Quality report

Source: [{col.cfg['source']['repo']}](https://github.com/{col.cfg['source']['repo']}/tree/{col.commit}) at commit `{col.commit}`.
Written by `explorer report`. Nothing in the source was changed. A flag is a question, not a finding.

**A class can do this review.** See `docs/CLASS_GUIDE.md`. Do not show this report to students first: it contains suggested answers.

**To review it yourself (about 30 minutes):** read parts 1 to 4. Turn links open the exact line in the source. Turns are numbered in order, so `t0062` is the 62nd turn on that page.
Reply "accept your suggestions", then list any exceptions by turn. Parts 5 to 7 are reference.

"My reading" is the AI assistant's opinion from the text alone. It has not listened to any recording.

## 1. Labels that may name the wrong person ({na})

{a}
Checked and left alone: {', '.join(k.split(':', 1)[1] for k in kept)}.

## 2. Possibly off the record ({nb})

{b}
## 3. Likely mishearings ({nc})

These are guesses. The text is never changed. An alias only helps search find both spellings, and only after you approve it.

{c}
## 4. Sensitive passages the public site would withhold ({len(sens_rows)})

Under the proposed release filter these stay off the new site unless you clear them. They remain in your own app, and they are already public in the source repository and on the interview pages.

{table(["#", "Turn", "Kind", "Words"], sens_rows)}
## 5. What the audit counted

{table(["Measure", "Count"], [(k, f"{v:,}") for k, v in f.items()])}
{chr(10).join("- " + n for n in col.cfg["qa"].get("report_notes", []))}
- **Word check:** {exact} of {len(words)} recordings match the published word count exactly. The largest gap is {abs(worst[1] - worst[2])} words ({worst[0]}).
- **Video links:** the transcripts do not carry regular timestamps. Those present almost all mark unintelligible words, so a turn can link to its video but not to a moment in it.
- **Recitals and citations:** found by rule (long interviewer turn, near the start or end, with career or award words). Expect some misses. They are always shown as interviewer speech.

## 6. Name variants for the alias table ({len(var)} guesses)

Two different people can have similar names. None of these is applied.

{table(["Guess", "Turns"], sorted(var.items()))}
## 7. All flags, and labels matched by a written rule

{table(["Type", "Priority", "Flags"], [(TITLES[k], p, n) for (k, p), n in sorted(counts.items(), key=lambda x: (x[0][1], x[0][0]))])}
The checks use word patterns, so they will miss problems, especially sensitive material phrased in ordinary words. Full list: `reports/qa_flags.csv`.

{table(["Page", "Printed label", "Read as", "Role"], [tuple(r) for r in rules])}
"""
    (col.reports / "QA_REPORT.md").write_text(md, encoding="utf-8", newline="\n")
    rf = f"""# Proposed release filter

This decides what the future public site may show. It is a proposal. The software refuses to build public files until the filter is marked approved.

| Decision | Turns | What the visitor sees |
|---|---|---|
| Publish | {rc['publish']:,} | The turn as printed |
| Publish with a notice | {rc['notice']:,} | The turn as printed, plus a note such as "speaker uncertain" |
| Withhold | {rc['withhold']:,} | "Passage withheld pending review", with a link to the original interview page |

**Withheld by default:** possible off-the-record remarks; health and death; family; third parties and victimization; a speaker's own arrests or drug use; and turns whose speaker is in serious doubt.

**Limits**
- It covers only the new site. The same words are already public in the source repository and on the interview pages.
- It relies on word patterns and will miss some sensitive passages.
- Clearing or withholding a turn is recorded in `collections/{col.id}/release_filter.toml`, with history in Git.
"""
    (col.reports / "RELEASE_FILTER_PROPOSAL.md").write_text(rf, encoding="utf-8", newline="\n")
