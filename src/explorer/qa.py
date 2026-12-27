"""Look for likely problems. Checks only flag; they never change text or labels.

priority 1 = look at first, 2 = look if time allows, 3 = recorded for reference.
"""
from __future__ import annotations
import re
import sqlite3
from collections import Counter, defaultdict

from .config import Collection
from .speakers import fold

SENSITIVE = {
    "off_record": (1, r"(?<!left anything )(?<!may have left )off[- ]the[- ]record|edit (?:that|this|it) out|cut (?:that|this) out|turn (?:the camera|the tape) off|shut the tape off|don't (?:record|quote|print|publish) (?:this|that|me)|not for (?:publication|attribution)|between you and me|shouldn't (?:say|be saying) (?:this|that) on|strike that|delete (?:that|this)|stop the (?:tape|camera|recording)|i (?:had )?better not (?:say|tell|mention)|(?:while|since|because) (?:we're|this is) (?:on tape|on camera|being recorded)"),
    "hedge": (3, r"\bi (?:probably )?(?:shouldn't|should not) (?:say|tell|mention)"),
    "health": (2, r"\b(?:my|his|her|our) (?:cancer|stroke|heart attack|depression|surgery|dementia|alzheimer's|illness|breakdown|addiction|alcoholism|diagnosis|tumor|chemo)|\b(?:i|he|she) (?:was|were|got|been) (?:diagnosed|hospitalized|suicidal)|\bhad (?:a stroke|cancer|a heart attack|a breakdown|a miscarriage)|\bcommitted suicide\b|\bkilled (?:himself|herself)\b|\b(?:he|she) was (?:an alcoholic|a drunk)"),
    "family": (2, r"\b(?:my|our|his|her|their) divorce|\bgot divorced|\bex-(?:wife|husband)|\bmy (?:first|second|third) (?:wife|husband|marriage)|\bhad an affair|\bmy (?:son|daughter|brother|sister|mother|father|wife|husband) (?:died|was killed|was murdered|was arrested|went to prison)"),
    "third_party": (2, r"\b(?:he|she|they) (?:was|were|got|is) (?:fired|a racist|racist|sexist|a crook|incompetent|a liar|arrested|convicted|indicted|an idiot|a jerk|an asshole|a fraud)|\b(?:sexual(?:ly)? )?(?:harass|assault|abus|rap)\w* (?:of )?me\b|\bharassment that i experienced|\bstories\b[^.]*\bsexual abuse|\b(?:she|he) sued\b|\b(?:my|our) (?:graduate )?students of being sexually\b|\bplagiari\w+|\b(?:fabricat|falsif)\w+ (?:the |his |her |their )?data\b|\bslept with\b|\b(?:his|her|an) affair with\b"),
    "own_offending": (2, r"\bi (?:was|got|been) (?:arrested|convicted|busted|incarcerated|locked up)\b|\bwhen i was in (?:prison|jail)\b|\bi (?:used heroin|used cocaine|sold drugs|smoked (?:pot|weed|marijuana|dope))"),
}
SELF = re.compile(r"\b(?:my name is|i'm|i am)\s+((?:[A-Z][\w.'’\-]*\s?){2,4})")
MARK = re.compile(r"\[(unintelligible|inaudible|indiscernible|unclear)[^\]]*\]", re.I)
CAP = r"[A-Z][a-z'’]+(?:[A-Z][a-z]+)?"
FULL = re.compile(rf"\b({CAP}) (?:[A-Z]\. )?({CAP}(?:-{CAP})?)\b")

NOT_FIRST = {"The", "South", "North", "Justice", "American", "New", "West", "East", "National"}


def distance(a: str, b: str, limit: int = 2) -> int:
    if abs(len(a) - len(b)) > limit:
        return limit + 1
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        prev, row[0] = row[0], i
        for j, y in enumerate(b, 1):
            prev, row[j] = row[j], min(row[j] + 1, row[j - 1] + 1, prev + (x != y))
    return row[-1]


def snippet(text: str, a: int, b: int, pad: int = 90) -> str:
    return re.sub(r"\s+", " ", text[max(0, a - pad):b + pad]).strip()


def run_checks(db: sqlite3.Connection, col: Collection) -> None:
    rows = db.execute("""SELECT t.*, s.original_label, s.role, s.method, s.uncertain, p.name AS person, i.slug
        FROM turn t JOIN speaker s ON s.id=t.speaker_id LEFT JOIN person p ON p.id=s.person_id
        JOIN interview i ON i.id=t.interview_id ORDER BY t.interview_id, t.ord""").fetchall()
    n = Counter()
    seen = set()

    def flag(turn, kind, prio, detail, evidence, rule):
        key = (turn["id"], kind, evidence)
        if key in seen:
            return
        seen.add(key)
        n[turn["id"]] += 1
        db.execute("INSERT INTO flag(id,turn_id,type,priority,detail,evidence,rule) VALUES (?,?,?,?,?,?,?)",
                   (f"{turn['id']}:f{n[turn['id']]:02d}", turn["id"], kind, prio, detail, evidence, rule))

    by = defaultdict(list)
    for r in rows:
        by[r["interview_id"]].append(r)
    for turns in by.values():
        told = set()
        for k, t in enumerate(turns):
            prev = turns[k - 1] if k else None
            nxt = turns[k + 1] if k + 1 < len(turns) else None
            text = t["text"]
            if t["role"] == "unresolved" and t["original_label"] not in told:
                told.add(t["original_label"])
                flag(t, "speaker_unresolved", 1, f"Label '{t['original_label']}' does not match anyone on the page.", snippet(text, 0, 120, 0), "speaker_match")
            if t["uncertain"]:
                flag(t, "speaker_uncertain", 2, f"The transcriber marked this speaker as uncertain ('{t['original_label']}').", snippet(text, 0, 120, 0), "question_mark_label")
            # Two turns in a row with one label: one may belong to someone else.
            if prev and prev["recording_id"] == t["recording_id"] and prev["person"] and prev["person"] == t["person"] and not t["uncertain"]:
                cut = bool(re.search(r"(?:--?|\.\.\.)\W*$", prev["text"]) or re.match(r"\W*(?:--?|\.\.\.)", text))
                asks = prev["text"].rstrip(' "*”').endswith("?")
                interviewer = t["role"] == "interviewer"
                hot = not cut and (asks if interviewer else asks or text.rstrip().endswith("?")) and t["words"] >= 5
                longish = interviewer and not cut and t["words"] >= 60 and t["section"] == "talk"
                flag(t, "label_repeated", 1 if hot else 2 if longish else 3,
                     f"Two turns in a row are labeled '{t['original_label']}'." + (" The first ends with a question, so the second may be the other person's answer." if hot and asks else ""),
                     snippet(prev["text"], max(0, len(prev["text"]) - 90), len(prev["text"]), 0) + " || " + snippet(text, 0, 150, 0), "repeated_label")
            # The interviewee asks and the interviewer gives a long answer: the labels may be swapped.
            if (prev and prev["role"] == "interviewee" and t["role"] == "interviewer" and prev["text"].rstrip(' "*”').endswith("?")
                    and t["words"] >= 80 and "?" not in t["text"] and t["ord"] > col.cfg["sections"]["opening_turns"]):
                flag(t, "label_swap", 1, f"'{prev['original_label']}' asks a question and '{t['original_label']}' gives a long answer. The labels may be swapped.",
                     snippet(prev["text"], max(0, len(prev["text"]) - 90), len(prev["text"]), 0) + " || " + snippet(text, 0, 150, 0), "question_then_long_answer")
            # Someone introduces themselves under another person's label.
            if t["ord"] <= 12 and t["person"]:
                for m in SELF.finditer(text):
                    said = fold(m[1])
                    last = fold(t["person"]).split()[-1]
                    others = {o["person"] for o in turns if o["person"] and o["person"] != t["person"]}
                    hit = [o for o in others if fold(o).split()[-1] in said.split() and fold(o).split()[0] in said.split()]
                    if hit and last not in said.split():
                        flag(t, "label_self_name", 1, f"Labeled '{t['original_label']}' but says 'I am {m[1].strip()}'.", snippet(text, m.start(), m.end()), "self_introduction")
            # Someone addresses themselves by name.
            if t["person"] and t["role"] in ("interviewee", "interviewer"):
                first = re.escape(t["person"].split()[0])
                m = re.search(rf"(?:^|[.?!] )(?:Well, |So, |Okay, |Now, |Thank you(?: very much| so much)?, |Thanks, ){first}[,.?!]|(?:^|[.?!] ){first}, (?:you|what|how|when|can|could|do|did|tell|let me|I want|thank)\b", text)
                same_first = sum(1 for o in {o["person"] for o in turns if o["person"]} if o.split()[0] == t["person"].split()[0]) > 1
                if m and not same_first:
                    flag(t, "label_self_address", 1, f"Labeled '{t['original_label']}' but seems to address {t['person'].split()[0]} by name.", snippet(text, m.start(), m.end()), "self_address")
            # An interviewer's long turn that sounds like testimony about teaching or working with the interviewer.
            if t["role"] == "interviewer" and re.search(r"\bwhen (?:I was (?:instructing|teaching|supervising|advising) you|you were my student|you took my)\b", text):
                flag(t, "label_role_clash", 1, "The interviewer's label is on words that sound like the interviewee's.", snippet(text, *re.search(r"\bwhen (?:I was|you were|you took)\b", text).span(), 150), "teacher_student")
            for m in MARK.finditer(text):
                flag(t, "uncertain_audio", 3, "The transcriber could not make out these words.", snippet(text, m.start(), m.end(), 50), "transcriber_marker")
            low = text.lower().replace("’", "'")
            for kind, (prio, rx) in SENSITIVE.items():
                m = re.search(rx, low)
                if m:
                    flag(t, "sensitive_" + kind, prio, f"Possible {kind.replace('_', ' ')} material (word match '{m[0]}').", snippet(text, m.start(), m.end(), 160), "sensitive_terms")
            for w in col.cfg["qa"].get("watch_words", []):
                for m in re.finditer(rf"\b{re.escape(w['text'])}\b", text):
                    flag(t, "name_variant", 1, f"Guess: '{w['text']}' may be '{w['guess']}'. {w['basis']}", snippet(text, m.start(), m.end()), "watch_word")
            for chk in col.cfg["qa"]["phrase_checks"]:
                for m in re.finditer(chk["pattern"], text, re.I):
                    if m[1].lower() not in chk["expected"]:
                        flag(t, "likely_mishearing", 1, f"Guess: '{m[0]}' may be '{chk['full']}'.", snippet(text, m.start(), m.end()), "phrase_check")
    name_variants(rows, db, flag)


def name_variants(rows, db, flag) -> None:
    """Names one or two letters away from a much better attested name with the same first name."""
    known = {r[0] for r in db.execute("SELECT name FROM person")}
    pairs, where = Counter(), defaultdict(list)
    for r in rows:
        for m in FULL.finditer(r["text"]):
            key = (m[1], re.sub(r"['’]s?$", "", m[2]))
            pairs[key] += 1
            where[key].append((r, m.start(), m.end()))
    roster = {(k.split()[0], k.split()[-1]) for k in known if len(k.split()) > 1}
    firsts = defaultdict(set)
    for (f, l), c in pairs.items():
        if c >= 4:
            firsts[f].add(l)
    for f, l in roster:
        firsts[f].add(l)
    for (f, l), c in sorted(pairs.items()):
        if f in NOT_FIRST or (f, l) in roster or len(l) < 5 or c > 3:
            continue
        for cand in sorted(firsts[f]):
            weight = pairs[(f, cand)] + (5 if (f, cand) in roster else 0)
            d = distance(l.lower(), cand.lower())
            if 0 < d <= (1 if len(l) < 7 else 2) and weight >= 4 * c and l.lower().rstrip("s") != cand.lower().rstrip("s"):
                for r, a, b in where[(f, l)]:
                    flag(r, "name_variant", 2, f"Guess: '{f} {l}' ({c}x) may be '{f} {cand}' ({pairs[(f, cand)]}x{', on the project roster' if (f, cand) in roster else ''}).", snippet(r["text"], a, b), "near_name")
                break
    # A surname that appears once, close to a roster surname, e.g. "Godforson".
    singles = Counter()
    spots = defaultdict(list)
    for r in rows:
        for m in re.finditer(rf"\b{CAP}\b", r["text"]):
            w = re.sub(r"['’]s?$", "", m[0])
            if len(w) >= 7:
                singles[w] += 1
                spots[w].append((r, m.start(), m.end()))
    surnames = {l for _, l in roster if len(l) >= 7}
    for w, c in sorted(singles.items()):
        if c > 3 or w in surnames or w in {f for f, _ in roster}:
            continue
        for s in sorted(surnames):
            if w[0] == s[0] and w[-1] == s[-1] and w.rstrip("s") != s.rstrip("s") and distance(w.lower(), s.lower(), 3) <= (3 if len(s) >= 10 else 2 if len(s) >= 8 else 1):
                for r, a, b in spots[w]:
                    flag(r, "name_variant", 2, f"Guess: '{w}' ({c}x in all transcripts) may be '{s}', a surname on the project roster.", snippet(r["text"], a, b), "near_surname")
                break
