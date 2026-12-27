"""Class review: make offline student packets, read what students send back, and apply what the lead approves.

Students answer without seeing the software's suggestion. Nothing they submit changes the collection until the lead adopts it.
"""
from __future__ import annotations
import csv
import io
import json
import random
import re
import sqlite3
import zipfile
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from .config import Collection

FIELDS = ["record", "packet", "coder", "task", "item_id", "turn_id", "answer", "kinds", "confidence", "basis", "where", "text", "first_saved", "last_saved"]
MIXED, UNSURE, SKIP = "Two speakers are mixed together", "Can't tell", "Skipped"
SAME = "Same"
RELEASE = {"Show it": "publish", "Show it with a notice": "notice", "Hold it back": "withhold"}
CONFIDENCE = ["Sure", "Fairly sure", "Guessing"]
BASIS = ["The words on this page", "The recording", "Another source"]
TASKS = {
    "speaker": {
        "prefix": "S", "title": "Who is speaking?",
        "intro": "Transcripts sometimes put the wrong name on a turn. Read the exchange and decide who said the marked turn. The printed label may be right.",
        "question": "Who do you think said the marked turn?", "options": None,
        "kinds_question": "What is this person doing in the marked turn?",
        "kinds": ["Asking a question", "Giving first-hand memories", "Explaining an idea or finding", "Reacting or commenting", "Formal introduction or award reading"], "none": None},
    "content": {
        "prefix": "P", "title": "Should the public site show this?",
        "intro": "These interviews are already public. A new, searchable site makes a passage easier to find, so each one deserves a second look. Some passages here were picked by software and some at random. You are not told which.",
        "question": "What should the public site do with the marked turn?", "options": [*RELEASE, UNSURE],
        "kinds_question": "What is in it? Choose every category that fits.",
        "kinds": ["Possibly off the record", "Health or death", "Family or private life", "The speaker's own arrest or drug use", "Someone else's private matter or alleged wrongdoing", "Victimization", "Nothing sensitive"], "none": "Nothing sensitive"},
    "name": {
        "prefix": "N", "title": "Is this the same name?",
        "intro": "Transcribers sometimes mishear names. Software guessed that two spellings refer to the same person or thing. Similar names can also belong to two different people, so look for evidence.",
        "question": "Do the two spellings refer to the same person or thing here?", "options": [SAME, "Different", UNSURE],
        "kinds_question": None, "kinds": [], "none": None},
    "relevance": {
        "prefix": "R", "title": "Does this answer the question?",
        "intro": "A search tool is only as good as the passages it finds. You will see a question and a passage, and decide whether the passage answers it. An AI assistant drafted the questions. You are not told how each passage was found.",
        "question": "Does the marked turn answer the question?", "options": ["Answers it", "Answers part of it", "Does not answer it", UNSURE],
        "kinds_question": "How does it relate to the question? Choose every category that fits.",
        "kinds": ["First-hand account", "The speaker's opinion", "Same topic, different question", "Same words, different meaning", "Wrong person, place or time", "Needs the turns around it", "The question itself is unclear"], "none": None},
    "claim": {
        "prefix": "A", "title": "Do the words support the claim?",
        "intro": "An AI answered a question about the interviews. It wrote a claim and pointed to the speaker's words, which are highlighted. The software copied those words from the transcript; the AI did not type them. Decide whether the highlighted words support the claim exactly as written.",
        "question": "Do the highlighted words support the claim?", "options": ["Supported", "Too strong", "Not supported", UNSURE],
        "kinds_question": "What is wrong, if anything? Choose every category that fits.",
        "kinds": ["Nothing wrong", "Drops a doubt or adds certainty", "Adds an amount, such as most or many", "Turns a link into a cause", "Adds a word or detail that is not there",
                  "Changes the time or tense", "Credits the wrong person", "True, but beside the point of the question", "Needs the turns around it"], "none": "Nothing wrong"},
    "coding": {
        "prefix": "K", "title": "Is the code there?",
        "intro": "Read the marked turn and decide whether the speaker says what the code describes. Code what is said outright, not what you think is implied. The turns around it are context only.",
        "question": "Does the marked turn contain this code?", "options": ["Present", "Absent", UNSURE],
        "kinds_question": "Anything to note? Choose every category that fits.",
        "kinds": ["Clear case", "Borderline case", "Needs the turns around it", "The definition does not settle this", "Fits a code that does not exist yet"], "none": "Clear case"},
}
MEMO = {
    "hardest": "Which category was hardest to apply, and why? Point to at least one passage by its number.",
    "missing": "What did the given categories miss? Explain a category you added, or why you did not need one.",
    "rule": "Suggest one rule that would help the software find these problems better.",
    "ai_use": "Did you use an AI tool for any part of this? If so, say which and how. If not, write \"No\".",
}
MEMO_FOR = {"claim": {
    "hardest": "Which claim was hardest to judge, and why? Point to it by its number.",
    "missing": "What kind of mistake did the categories miss? Explain a category you added, or why you did not need one.",
    "rule": "Suggest one rule that would help software catch claims that go further than the quoted words."},
    "coding": {
    "hardest": "Which code was hardest to apply, and why? Point to at least one passage by its number.",
    "missing": "What did the codes miss? Describe a code you would add, with a definition and what it does not include.",
    "rule": "Suggest one change to a code's definition that would help everyone apply it the same way."},
    "relevance": {
    "hardest": "Which question was hardest to judge, and why? Point to at least one passage by its number.",
    "rule": "Suggest one change that would help the search tool find better passages.",
    "missing": "Write one new question a researcher might ask of these interviews, and say why it would be hard to answer by searching for words."}}
FLAGS_FOR = {"speaker": ("label_", "speaker_"), "content": ("sensitive_",), "name": ("name_variant", "likely_mishearing")}


# ---------- choosing the passages ----------

def plan(db: sqlite3.Connection, name: str, blocks: int = 25, seed: int = 1, tasks=("speaker", "content", "name")) -> dict:
    """Shared items go to every student. Each student also gets two neighboring blocks, so neighbors overlap."""
    rng = random.Random(seed)
    flags = db.execute("SELECT turn_id, type, priority, detail FROM flag ORDER BY priority, type, turn_id").fetchall()
    shared, own, taken = [], [], set()

    def item(task, turn, origin, **extra):
        return {"task": task, "turn": turn, "origin": origin} | extra

    def once(rows, task, origin):
        out = []
        for r in rows:
            if (task, r["turn_id"]) not in taken:
                taken.add((task, r["turn_id"]))
                out.append(item(task, r["turn_id"], origin))
        return out

    is_label = lambda r: r["type"].startswith(FLAGS_FOR["speaker"]) and r["type"] != "speaker_uncertain"
    shared += once([r for r in flags if is_label(r) and r["priority"] <= 2], "speaker", "flagged")
    if "content" in tasks:      # a collection that publishes everything leaves this question out
        shared += once([r for r in flags if r["type"].startswith("sensitive_") and r["priority"] <= 2], "content", "flagged")
    labels = once([r for r in flags if is_label(r) and r["priority"] == 3], "speaker", "repeated")
    names, guesses = [], set()
    for r in flags:
        if not r["type"].startswith(FLAGS_FOR["name"]) or r["priority"] > 2:
            continue
        m = re.match(r"Guess: '(.+?)'(?: \(.*?\))? may be '(.+?)'", r["detail"])
        if r["priority"] == 1:
            shared.append(item("name", r["turn_id"], "flagged", variant=m[1], canonical=m[2]))
        elif (m[1], m[2]) not in guesses:
            guesses.add((m[1], m[2]))
            names.append(item("name", r["turn_id"], "flagged", variant=m[1], canonical=m[2]))
    flagged = {r["turn_id"] for r in flags if r["priority"] <= 2}
    plain = [r[0] for r in db.execute("""SELECT t.id FROM turn t JOIN speaker s ON s.id=t.speaker_id
        WHERE s.role='interviewee' AND t.words BETWEEN 40 AND 250 AND t.section='talk' ORDER BY t.id""") if r[0] not in flagged]
    rand = [item("content", t, "random") for t in rng.sample(plain, min(3 * blocks, len(plain)))] if "content" in tasks else []
    rng.shuffle(labels)
    rng.shuffle(names)
    own = [names[2 * b:2 * b + 2] + labels[b:b + 1] + rand[3 * b:3 * b + 3] for b in range(blocks)]
    # Numbers are dealt after mixing, so a number gives no hint about where an item came from.
    pool = shared + [i for b in own for i in b]
    for task, spec in TASKS.items():
        some = [i for i in pool if i["task"] == task]
        rng.shuffle(some)
        for n, i in enumerate(some, 1):
            i["id"] = f"{spec['prefix']}{n:03d}"
    commit = db.execute("SELECT source_commit FROM collection").fetchone()[0]
    return {"assignment": name, "source_commit": commit, "seed": seed, "random_pool": len(plain),
            "shared": [i["id"] for i in shared], "blocks": [[i["id"] for i in b] for b in own],
            "items": {i["id"]: {k: v for k, v in i.items() if k != "id"} for i in sorted(pool, key=lambda i: i["id"])}}


def memo_for(a: dict) -> dict:
    tasks = {i["task"] for i in a["items"].values()}
    return MEMO | (MEMO_FOR.get(tasks.pop(), {}) if len(tasks) == 1 else {})


def plan_path(col: Collection, name: str) -> Path:
    return col.dir / "assignments" / f"{name}.json"


def load_plan(col: Collection, name: str) -> dict:
    p = plan_path(col, name)
    if not p.exists():
        raise SystemExit(f"There is no assignment called '{name}'.")
    a = json.loads(p.read_text(encoding="utf-8"))
    from .versions import changed_since
    changed = changed_since(col, a["source_commit"])
    if changed is None:
        raise SystemExit("This assignment was made from a version of the transcripts this project never used.")
    # Passages the official site has since reworded or removed are dropped: students must not be judged on, or judge, old words.
    a["dropped"] = {i: it["turn"] for i, it in a["items"].items() if it["turn"] in changed}
    keep = lambda ids: [i for i in ids if i not in a["dropped"]]
    return a | {"items": {i: it for i, it in a["items"].items() if i not in a["dropped"]}, "shared": keep(a["shared"]), "blocks": [keep(b) for b in a["blocks"]]}


def coder_items(a: dict, coder: str) -> list[str]:
    n = int(coder[1:]) - 1
    k = len(a["blocks"])
    if not re.fullmatch(r"C\d\d", coder) or not 0 <= n < k:
        raise ValueError(f"{coder} is not a code in this assignment (C01 to C{k:02d}).")
    return a["shared"] + a["blocks"][n] + (a["blocks"][(n + 1) % k] if k > 1 else [])


def people_on(db: sqlite3.Connection, interview_id: str) -> dict[str, str]:
    out = {}
    for q in ("SELECT p.name, ip.role FROM interview_person ip JOIN person p ON p.id=ip.person_id WHERE ip.interview_id=? AND ip.role<>'subject' ORDER BY ip.role, p.name",
              "SELECT coalesce(p.name, trim(s.original_label,'?: ')), s.role FROM speaker s LEFT JOIN person p ON p.id=s.person_id WHERE s.interview_id=? ORDER BY 1"):
        for n, r in db.execute(q, (interview_id,)):
            out.setdefault(n, r)
    return out


def show_item(db: sqlite3.Connection, col: Collection, iid: str, it: dict) -> dict:
    t = db.execute("""SELECT t.*, i.name AS interview, i.page_url, r.video_url FROM turn t JOIN interview i ON i.id=t.interview_id
        LEFT JOIN recording r ON r.id=t.recording_id WHERE t.id=?""", (it["turn"],)).fetchone()
    before, after = (3, 2) if it["task"] == "speaker" else (1, 1)
    near = db.execute("""SELECT t.id, t.text, s.original_label AS label FROM turn t JOIN speaker s ON s.id=t.speaker_id
        WHERE t.interview_id=? AND t.recording_id=? AND t.ord BETWEEN ? AND ? ORDER BY t.ord""",
        (t["interview_id"], t["recording_id"], t["ord"] - before, t["ord"] + after)).fetchall()
    out = {"id": iid, "turn": it["turn"], "interview": t["interview"], "page": t["page_url"], "video": t["video_url"],
           "turns": [{"label": n["label"].strip(), "text": n["text"], "mark": n["id"] == it["turn"]} for n in near]}
    if it["task"] == "speaker":
        out["options"] = [*people_on(db, t["interview_id"]), MIXED, UNSURE]
    if it["task"] == "relevance":
        out["ask"] = it["question"]
    if it["task"] == "name":
        out |= {"variant": it["variant"], "canonical": it["canonical"]}
    if it["task"] == "coding":
        out |= {"ask": it["code_text"], "ask_label": "Code"}
    if it["task"] == "claim":
        out |= {"ask": it["claim_text"], "ask_label": "The AI's claim, answering: " + it["asked"], "highlight": [t["text"][a:b] for a, b in it["spans"]]}
    return out


def adopted_categories(col: Collection) -> list[dict]:
    p = col.dir / "categories.csv"
    return list(csv.DictReader(p.open(encoding="utf-8-sig", newline=""))) if p.exists() else []


def packet(db: sqlite3.Connection, col: Collection, a: dict, coder: str) -> str:
    mine = coder_items(a, coder)
    rng = random.Random(f"{a['assignment']}-{coder}")
    parts = []
    for task, spec in TASKS.items():
        ids = [i for i in mine if a["items"][i]["task"] == task]
        if not ids:
            continue
        rng.shuffle(ids)
        if task == "relevance":     # keep each question's passages together, in no telling order
            first = list(dict.fromkeys(a["items"][i]["question_id"] for i in ids))
            ids.sort(key=lambda i: first.index(a["items"][i]["question_id"]))
        if task == "coding":        # one code at a time, in codebook order
            ids.sort(key=lambda i: a["codes"].index(a["items"][i]["code"]))
        extra = [c for c in adopted_categories(col) if c["task"] == task]
        parts.append({"task": task} | {k: spec[k] for k in ("title", "intro", "question", "options", "kinds_question", "none")} |
                     {"kinds": spec["kinds"] + [c["name"] for c in extra], "help": {c["name"]: c["definition"] for c in extra},
                      "items": [show_item(db, col, i, a["items"][i]) for i in ids]})
    data = {"packet": f"{col.id}/{a['assignment']}", "file": f"{col.id.upper()}_{a['assignment']}_{coder}", "coder": coder, "collection": col.cfg["name"],
            "license": col.cfg["data_license"], "attribution": col.cfg["attribution"], "commit": a["source_commit"],
            "foot": "Software chose the passages." + (" An AI assistant drafted the questions, and nothing here shows the answer it expected." if any(p["task"] == "relevance" for p in parts)
            else " An AI also coded these passages, and nothing here shows its answers." if any(p["task"] == "coding" for p in parts)
            else " An AI wrote the claims. Software copied the highlighted words from the transcript. Nothing here shows the software's own checks." if any(p["task"] == "claim" for p in parts) else " No AI-written suggestions are shown here."), "fields": FIELDS, "confidence": CONFIDENCE, "basis": BASIS, "skip": SKIP, "memo": memo_for(a), "parts": parts}
    html = (Path(__file__).parent / "templates" / "packet.html").read_text(encoding="utf-8")
    # Transcript text is data: escaping "<" stops any of it from being read as page code.
    return html.replace("__TITLE__", f"{col.cfg['name']}: class review {coder}").replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("<", "\\u003c"))


def make(db: sqlite3.Connection, col: Collection, name: str, students: int = 25) -> Path:
    path = plan_path(col, name)
    if not path.exists():   # an assignment is fixed once made, so late packets still match early ones
        path.parent.mkdir(exist_ok=True)
        path.write_text(json.dumps(plan(db, name, tasks=col.cfg.get("class", {}).get("review_tasks", ("speaker", "content", "name"))), indent=1), encoding="utf-8", newline="\n")
    a = load_plan(col, name)
    if not 1 <= students <= len(a["blocks"]):
        raise SystemExit(f"This assignment has packets for 1 to {len(a['blocks'])} students.")
    out = col.data / "class" / name
    (out / "returns").mkdir(parents=True, exist_ok=True)
    zpath = out / f"{col.id.upper()}_{name}_student_packets.zip"
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for n in range(1, students + 1):
            z.writestr(f"{col.id.upper()}_{name}_C{n:02d}.html", packet(db, col, a, f"C{n:02d}"))
    return zpath


# ---------- reading what comes back ----------

def clean(v: str | None) -> str:
    v = (v or "").strip()
    return v[1:] if re.match(r"'[=+\-@]", v) else v


def read_return(db: sqlite3.Connection, col: Collection, a: dict, raw: bytes) -> dict:
    """Check one returned file. Anything that does not fit the assignment is refused, never repaired."""
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    if not rows or not set(FIELDS) <= set(rows[0]):
        raise ValueError("This is not a file saved by the review packet.")
    rows = [{k: clean(r[k]) for k in FIELDS} for r in rows]
    if {r["packet"] for r in rows} != {f"{col.id}/{a['assignment']}"}:
        raise ValueError("The file belongs to a different assignment.")
    coders = {r["coder"] for r in rows}
    if len(coders) != 1:
        raise ValueError("The file mixes more than one student code.")
    coder = coders.pop()
    mine = set(coder_items(a, coder))
    out = {"coder": coder, "answers": {}, "categories": {}, "memo": {}, "consent": "", "assigned": len(mine), "saved": max(r["last_saved"] for r in rows)}
    for r in rows:
        if r["record"] == "category":
            out["categories"][(r["task"], r["item_id"])] = {"definition": r["text"], "excludes": r["where"]}
    for r in rows:
        if r["record"] == "memo" and r["item_id"] in MEMO:
            out["memo"][r["item_id"]] = r["text"]
        elif r["record"] == "consent":
            out["consent"] = r["answer"]
        elif r["record"] == "answer":
            iid = r["item_id"]
            if a["dropped"].get(iid) == r["turn_id"]:
                continue           # answered before the official transcript changed
            if iid not in mine or a["items"][iid]["turn"] != r["turn_id"] or a["items"][iid]["task"] != r["task"]:
                raise ValueError(f"Item {iid} was not assigned to {coder}.")
            if iid in out["answers"]:
                raise ValueError(f"Item {iid} appears twice.")
            opts = TASKS[r["task"]]["options"] or [*people_on(db, r["turn_id"].rsplit(":", 1)[0]), MIXED, UNSURE]
            if r["answer"] not in (*opts, SKIP):
                raise ValueError(f"Item {iid} has an answer that was not offered: '{r['answer']}'.")
            r["kinds"] = [k for k in r["kinds"].split(" | ") if k]
            known = set(TASKS[r["task"]]["kinds"]) | {c["name"] for c in adopted_categories(col) if c["task"] == r["task"]} | {n for t, n in out["categories"] if t == r["task"]}
            if set(r["kinds"]) - known:
                raise ValueError(f"Item {iid} uses a category with no definition: {sorted(set(r['kinds']) - known)}.")
            out["answers"][iid] = r
    return out


def alpha(units: list[list[str]]) -> float | None:
    """Krippendorff's alpha for categories with no order. 1 is perfect agreement; 0 is what chance would give."""
    units = [u for u in units if len(u) > 1]
    total = Counter(v for u in units for v in u)
    n = sum(total.values())
    expected = sum(total[x] * total[y] for x in total for y in total if x != y)
    if not expected:
        return None
    seen = sum(sum(c[x] * c[y] for x in c for y in c if x != y) / (len(u) - 1) for u in units for c in [Counter(u)])
    return 1 - (n - 1) * seen / expected


def printed_person(db: sqlite3.Connection, turn_id: str) -> str:
    return db.execute("SELECT coalesce(p.name, trim(s.original_label,'?: ')) FROM turn t JOIN speaker s ON s.id=t.speaker_id LEFT JOIN person p ON p.id=s.person_id WHERE t.id=?", (turn_id,)).fetchone()[0]


def read_all(db: sqlite3.Connection, col: Collection, name: str, folder: Path | None = None) -> dict:
    a = load_plan(col, name)
    folder = folder or col.data / "class" / name / "returns"
    good, refused, replaced = {}, [], []
    for p in sorted(folder.glob("*.csv")):
        try:
            r = read_return(db, col, a, p.read_bytes()) | {"file": p.name}
        except (ValueError, UnicodeDecodeError, csv.Error) as e:
            refused.append((p.name, str(e)))
            continue
        old = good.get(r["coder"])
        if old:
            replaced.append((min(old, r, key=lambda x: x["saved"])["file"], r["coder"]))
        if not old or r["saved"] >= old["saved"]:
            good[r["coder"]] = r
    votes = defaultdict(list)
    for r in good.values():
        if r["consent"] == "Yes":
            for iid, x in r["answers"].items():
                if x["answer"] != SKIP:
                    votes[iid].append(x)
    results = []
    for iid, it in a["items"].items():
        vs = votes.get(iid, [])
        if not vs:
            continue
        top, n = Counter(v["answer"] for v in vs).most_common(1)[0]
        settled = len(vs) >= 2 and 3 * n >= 2 * len(vs)
        results.append(it | {"id": iid, "votes": vs, "top": top, "for": n, "of": len(vs), "settled": settled and top not in (UNSURE, MIXED),
                             "status": "Agreed" if settled and top not in (UNSURE, MIXED) else "Needs more evidence" if settled else "Only one answer" if len(vs) == 1 else "Discuss"})
    return {"plan": a, "returns": good, "refused": refused, "replaced": replaced, "results": results}


def report(db: sqlite3.Connection, col: Collection, name: str, folder: Path | None = None) -> Path:
    from .report import TITLES, table, write_csv
    d = read_all(db, col, name, folder)
    out = col.data / "class" / name
    out.mkdir(parents=True, exist_ok=True)
    npath = col.dir / "qa_notes.csv"
    notes = {r["turn_id"]: r["suggestion"] for r in csv.DictReader(npath.open(encoding="utf-8", newline=""))} if npath.exists() else {}
    tally = lambda r: "; ".join(f"{k}: {n}" for k, n in Counter(v["answer"] for v in r["votes"]).most_common())
    kinds = lambda r: "; ".join(f"{k}: {n}" for k, n in Counter(k for v in r["votes"] for k in v["kinds"]).most_common())
    people = []
    for c, r in sorted(d["returns"].items()):
        ans = r["answers"].values()
        shared = [x for x in d["results"] if x["of"] >= 3]
        mine = [(x, r["answers"][x["id"]]["answer"]) for x in shared if x["id"] in r["answers"] and r["answers"][x["id"]]["answer"] != SKIP] if r["consent"] == "Yes" else []
        days = {x["last_saved"][:10] for x in ans if x["last_saved"]}
        people.append((c, f"{len(ans)} of {r['assigned']}", sum(x["answer"] == SKIP for x in ans), round(sum(len(x["text"].split()) for x in ans) / max(1, len(ans))),
                       sum(x["basis"] == BASIS[1] for x in ans), sum(1 for k in r["categories"]), f"{sum(bool(v) for v in r['memo'].values())} of {len(MEMO)}", len(days),
                       f"{sum(v == x['top'] for x, v in mine)} of {len(mine)}" if mine else "", r["consent"] or "Not answered"))
    write_csv(out / "decisions.csv", ["approve", "status", "item_id", "turn_id", "task", "class_answer", "votes_for", "votes_total", "all_answers", "categories", "software_suggestion", "reasons", "question"],
              [("yes" if r["settled"] else "", r["status"], r["id"], r["turn"], r["task"], r["top"], r["for"], r["of"], tally(r), kinds(r), notes.get(r["turn"], ""),
                " // ".join(v["text"] for v in r["votes"] if v["text"]), r.get("question", "")) for r in d["results"]])
    cats = [(task, n, v["definition"], v["excludes"], c, sum(n in x["kinds"] for x in r["answers"].values() if x["task"] == task),
             ", ".join(sorted(i for i, x in r["answers"].items() if x["task"] == task and n in x["kinds"])))
            for c, r in sorted(d["returns"].items()) if r["consent"] == "Yes" for (task, n), v in sorted(r["categories"].items())]
    write_csv(out / "student_categories.csv", ["adopt_as", "task", "name", "definition", "does_not_include", "proposed_by", "times_used", "items"], [("", *c) for c in cats])
    write_csv(out / "answers_by_code.csv", ["code", "item_id"],      # private: lets approved work be credited later
              [(v["coder"], r["id"]) for r in d["results"] for v in r["votes"]])
    agree = []
    used = {i["task"] for i in d["plan"]["items"].values()}
    for task, spec in TASKS.items():
        if task not in used:
            continue
        rs = [r for r in d["results"] if r["task"] == task and r["of"] >= 2]
        vals = []
        for r in rs:
            who = printed_person(db, r["turn"]) if task == "speaker" else None
            vals.append([v["answer"] if task != "speaker" or v["answer"] in (MIXED, UNSURE) else "printed" if v["answer"] == who else "someone else" for v in r["votes"]])
        al = alpha(vals)
        agree.append((spec["title"], len(rs), sum(r["settled"] for r in rs), "Cannot be computed" if al is None else f"{al:.2f}"))
    rand = [r for r in d["results"] if r["task"] == "content" and r["origin"] == "random" and r["settled"]]
    missed = [r for r in rand if RELEASE[r["top"]] != "publish"]
    caught = [r for r in d["results"] if r["task"] == "content" and r["origin"] == "flagged" and r["settled"]]
    fine = [r for r in caught if RELEASE[r["top"]] == "publish"]
    link = lambda t: f"`{t.split(':', 1)[1]}`"
    row = lambda r: (r["id"], link(r["turn"]) + (f" {r['question_id']}: {r['question']}" if "question" in r else ""), tally(r), kinds(r), notes.get(r["turn"], ""))
    if any(i["task"] == "relevance" for i in d["plan"]["items"].values()):
        rel = [r for r in d["results"] if r["task"] == "relevance"]
        draft = {q["id"]: q["turn_id"] for q in csv.DictReader((col.dir / "questions.csv").open(encoding="utf-8", newline=""))}
        per = []
        for q in sorted({r["question_id"] for r in rel}):
            some = [r for r in rel if r["question_id"] == q]
            mine = next((r for r in some if r["turn"] == draft.get(q)), None)
            per.append((q, some[0]["question"], len(some), sum(r["settled"] for r in some), sum(r["settled"] and r["top"] == "Answers it" for r in some), mine["top"] if mine and mine["settled"] else "No agreement yet"))
        software = "The first number is passages with at least one answer.\n\n" + table(["ID", "Question", "Passages", "Agreed", "Agreed: answers it", "Class on the drafted answer"], per) + "\nAfter you approve the answers, `explorer evaluate` scores each kind of search against them.\n"
    elif d["plan"].get("kind") == "claims":
        from .judging import software_vs_class
        software = software_vs_class(d)
    elif "codebook" in d["plan"]:
        from .coding import class_vs_ai
        software = class_vs_ai(col, d)
    else:
        software = f"""**False alarms.** Of {len(caught)} sensitive passages the software flagged, with an agreed answer, the class would simply show {len(fine)}.

**Misses.** Of {len(rand)} randomly chosen passages with an agreed answer, the class would add a notice to or hold back {len(missed)}. The software had flagged none of them. They were drawn from {d['plan']['random_pool']:,} unflagged interviewee turns of 40 to 250 words, so this says nothing about shorter or longer turns.

{table(["Item", "Turn", "Answers", "Categories", "Software suggested"], map(row, missed)) if missed else ""}"""
    memos = [(c, r["memo"][k]) for k in MEMO for c, r in sorted(d["returns"].items()) if r["memo"].get(k)]
    wrote = "\n".join(f"**{q}**\n\n" + (table(["Code", "Answer"], [(c, r["memo"][k]) for c, r in sorted(d["returns"].items()) if r["memo"].get(k)]) or "") for k, q in memo_for(d["plan"]).items()) if memos else "No answers yet.\n"
    disc = [r for r in d["results"] if r["status"] == "Discuss"]
    rec = [r for r in d["results"] if r["status"] == "Needs more evidence"]
    md = f"""# Class review results: {name}

Written by `explorer class read`. Counts come from ordinary code. Nothing here has changed the collection.

**{len(d['returns'])} files read, {len(d['refused'])} refused.** {sum(r['settled'] for r in d['results'])} of {len(d['results'])} answered passages have an agreed answer: at least two students, and at least two thirds choosing the same thing.

## 1. Who did what

{table(["Code", "Answered", "Skipped", "Words per reason", "Used recording", "Own categories", "Memo", "Days worked", "Matches the class's top answer", "Use answers?"], people)}
"Matches" counts passages with three or more answers. It is not a grade: a student who disagrees may be right. "Days worked" comes from the student's own computer clock. These files show the work submitted; they cannot prove who did it.

{"**Refused files**" + chr(10) + chr(10) + table(["File", "Why"], d["refused"]) if d["refused"] else ""}{"**Older files set aside**" + chr(10) + chr(10) + table(["File", "Code"], d["replaced"]) if d["replaced"] else ""}
## 2. How well the class agreed

{table(["Part", "Passages with two or more answers", "Agreed", "Krippendorff's alpha"], agree)}
Alpha measures agreement beyond chance: 1 is perfect, 0 is what chance alone would give. Students who asked for their answers not to be used are left out from here on.

## 3. Discuss in class ({len(disc)})

{table(["Item", "Turn", "Answers", "Categories", "Software suggested"], map(row, disc))}
## 4. Needs more evidence ({len(rec)})

{table(["Item", "Turn", "Answers", "Categories", "Software suggested"], map(row, rec))}
## 5. Categories students added ({len(cats)})

{table(["Part", "Name", "Definition", "Does not include", "Code", "Times used", "Items"], [(TASKS[c[0]]["title"], *c[1:]) for c in cats])}
To adopt one, write its final name in the `adopt_as` column of `student_categories.csv`. Give two rows the same name to merge them. Adopted categories are offered in the next assignment.

## 6. How well the software did

{software}
## 7. What students wrote

{wrote}
Each reason is in `decisions.csv`, and each student's full work is in the file they returned.
"""
    (out / "CLASS_REPORT.md").write_text(md, encoding="utf-8", newline="\n")
    return out


# ---------- applying what the lead approves ----------

DECISION_FIELDS = ["turn_id", "task", "decision", "votes_for", "votes_total", "assignment", "approved_by", "approved_on"]


def append_rows(path: Path, head: list[str], rows: list[tuple]) -> None:
    new = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(head)
        w.writerows(rows)


def adopt(db: sqlite3.Connection, col: Collection, name: str, by: str) -> dict:
    """Record approved answers, then note privately whose work they rest on, so it can be credited."""
    done = adopt_answers(db, col, name, by)
    from .credit import record, rows
    out = col.data / "class" / name
    approved = {r["item_id"] for r in rows(out / "decisions.csv") if r["approve"].strip().lower() == "yes"}
    cats = [(r["proposed_by"], r["adopt_as"].strip()) for r in rows(out / "student_categories.csv") if r["adopt_as"].strip()]
    record(col, name, rows(out / "answers_by_code.csv"), approved, cats)
    return done


def adopt_answers(db: sqlite3.Connection, col: Collection, name: str, by: str) -> dict:
    """Record approved answers. The file only grows; the latest row for a turn wins and older ones stay as history."""
    if not by.strip():
        raise SystemExit("Give the name of the person approving, with --by.")
    a, out, today = load_plan(col, name), col.data / "class" / name, date.today().isoformat()
    rows = [r for r in csv.DictReader((out / "decisions.csv").open(encoding="utf-8-sig", newline="")) if r["approve"].strip().lower() == "yes"]
    have = {(r["turn_id"], r["task"]): r["decision"] for r in load_decisions(col)}
    decided, aliases, judged = [], [], []
    from .evaluate import judged as load_judged
    seen_rel = load_judged(col)
    known = {(r["variant"], r["canonical"]) for r in col.approved_aliases()}
    if "codebook" in a or a.get("kind") == "claims":
        if "codebook" in a:
            from .coding import adopt_coding
            n = adopt_coding(col, a, rows, by)
        else:
            from .judging import adopt as adopt_claims
            n = adopt_claims(col, a, rows, by)
        cats = []
        seen_c = {(c["task"], c["name"]) for c in adopted_categories(col)}
        for r in csv.DictReader((out / "student_categories.csv").open(encoding="utf-8-sig", newline="")):
            key = (r["task"], r["adopt_as"].strip().replace("|", "/"))
            if key[1] and key not in seen_c:
                seen_c.add(key)
                cats.append((*key, r["definition"], r["does_not_include"], name, by, today))
        append_rows(col.dir / "categories.csv", ["task", "name", "definition", "does_not_include", "assignment", "approved_by", "approved_on"], cats)
        return {"decisions": n, "aliases": 0, "categories": len(cats)}
    for r in rows:
        it = a["items"][r["item_id"]]
        opts = TASKS[it["task"]]["options"] or [*people_on(db, it["turn"].rsplit(":", 1)[0])]
        if r["class_answer"] not in opts or r["class_answer"] in (MIXED, UNSURE) or r["turn_id"] != it["turn"]:
            raise SystemExit(f"{r['item_id']}: '{r['class_answer']}' cannot be approved. Nothing was changed.")
        if it["task"] == "name":
            pair = (it["variant"], it["canonical"])
            if r["class_answer"] == SAME and pair not in known:
                known.add(pair)
                aliases.append((*pair, by, today, f"{name}: {r['votes_for']} of {r['votes_total']} students"))
        if it["task"] == "relevance":
            if seen_rel.get(it["question_id"], {}).get(it["turn"]) != r["class_answer"]:
                judged.append((it["question_id"], it["turn"], r["class_answer"], r["votes_for"], r["votes_total"], name, by, today))
        elif have.get((it["turn"], it["task"])) != r["class_answer"]:
            decided.append((it["turn"], it["task"], r["class_answer"], r["votes_for"], r["votes_total"], name, by, today))
    cats, seen = [], {(c["task"], c["name"]) for c in adopted_categories(col)}
    for r in csv.DictReader((out / "student_categories.csv").open(encoding="utf-8-sig", newline="")):
        key = (r["task"], r["adopt_as"].strip().replace("|", "/"))
        if key[1] and key not in seen:
            seen.add(key)
            cats.append((*key, r["definition"], r["does_not_include"], name, by, today))
    if judged:
        append_rows(col.dir / "relevance.csv", ["question_id", *[f for f in DECISION_FIELDS if f != "task"]], judged)
    append_rows(col.dir / "class_decisions.csv", DECISION_FIELDS, decided)
    append_rows(col.dir / "name_aliases.csv", ["variant", "canonical", "approved_by", "approved_on", "note"], aliases)
    append_rows(col.dir / "categories.csv", ["task", "name", "definition", "does_not_include", "assignment", "approved_by", "approved_on"], cats)
    return {"decisions": len(decided) + len(judged), "aliases": len(aliases), "categories": len(cats)}


def load_decisions(col: Collection) -> list[dict]:
    p = col.dir / "class_decisions.csv"
    if not p.exists():
        return []
    return list({(r["turn_id"], r["task"]): r for r in csv.DictReader(p.open(encoding="utf-8", newline=""))}.values())


def apply_decisions(db: sqlite3.Connection, col: Collection) -> None:
    """During a build: record each approved answer beside the printed text, which never changes."""
    from .versions import removed
    gone = removed(col)
    for r in load_decisions(col):
        t = db.execute("SELECT interview_id FROM turn WHERE id=?", (r["turn_id"],)).fetchone()
        if not t and r["turn_id"] in gone:
            continue               # the passage was taken out of the official transcript; the decision stays as history
        if not t:
            raise ValueError(f"class_decisions.csv names a turn that does not exist: {r['turn_id']}")
        role = None
        if r["task"] == "speaker":
            people = people_on(db, t[0])
            if r["decision"] not in people:
                raise ValueError(f"{r['turn_id']}: '{r['decision']}' is not on that page.")
            role = people[r["decision"]]
        db.execute("INSERT INTO review_decision VALUES (?,?,?,?,?,?,?)", (r["turn_id"], r["task"], r["decision"], role, r["assignment"], r["approved_by"], r["approved_on"]))
        for f in db.execute("SELECT id, type FROM flag WHERE turn_id=?", (r["turn_id"],)).fetchall():
            if f["type"].startswith(FLAGS_FOR[r["task"]]):
                db.execute("UPDATE flag SET decision=?, decided_by=?, decided_at=? WHERE id=?", (r["decision"], r["approved_by"], r["approved_on"], f["id"]))
