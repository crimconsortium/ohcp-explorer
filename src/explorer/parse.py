"""Split a transcript into segments that cover the file exactly, then into speaker turns.

Offsets count Unicode characters from the start of the file. Joining every segment in order
gives back the file, character for character. Nothing is corrected here.
"""
from __future__ import annotations
import re
from dataclasses import dataclass, field

NAME = r"[^\W\d_][\w.'’\- ]{0,48}?"
LABELS = [  # (name of the form, pattern). The label sits before the spoken text.
    ("bold", re.compile(r"\*\*(?P<n>[^*\n:]{1,60}?)\s*:+\s*\*\*:?[ \t]*")),             # **Name:** text
    ("bold_colon_outside", re.compile(r"\*\*(?P<n>[^*\n:]{1,60}?)\s*\*\*\s*:[ \t]*")),  # **Name**: text
    ("timestamp_in_label", re.compile(r"\*\*(?P<n>\[\d\d:\d\d:\d\d\][^*\n:]{1,40}?)\s*:\s*\*\*[ \t]*")),
    ("half_bold", re.compile(rf"(?P<n>{NAME})\s*\*\*\s*:\s*\*\*[ \t]*")),                # Name**:** text
    ("bold_runs_on", re.compile(rf"\*\*(?P<n>\??{NAME})\s*:[ \t]*(?=[^*\n]*\*\*)")),     # **Name: [unintelligible]** text
]
BOLD_NO_COLON = re.compile(rf"\*\*(?P<n>{NAME})\*\*[ \t]+(?=\S)")                        # **Name** text
MID_BOLD = re.compile(r"\*\*(?P<n>[^*\n:\[\]]{1,60}?)\s*:?\s*\*\*\s*:?")                    # ... **Name:** text
MID_PLAIN = re.compile(rf"(?<=[.?!\]] )(?P<n>{NAME}):[ \t]+(?=\S)")                         # ... Name: text
PLAIN = re.compile(rf"(?P<n>{NAME})(?:[ \t]*\[continued\])?[ \t]*:[ \t]+(?=\S)")         # Name: text


@dataclass
class Segment:
    kind: str            # front_matter | header | divider | turn | page_note | unlabeled | gap
    start: int
    end: int


@dataclass
class Turn:
    order: int
    recording: int       # 0-based position among the page's recordings
    label: str           # speaker label exactly as printed, without markup
    label_form: str
    start: int           # start of label
    text_start: int
    text_end: int        # end of spoken text
    text: str = ""
    paragraphs: int = 1


@dataclass
class Parsed:
    front: dict
    segments: list[Segment] = field(default_factory=list)
    turns: list[Turn] = field(default_factory=list)


def front_matter(block: str) -> dict:
    """Read the small, regular YAML header used by the source. Not a general YAML parser."""
    out: dict = {"recordings": []}
    rec = None
    for line in block.splitlines():
        m = re.match(r'^(\s*)(- )?(\w+):\s*(.*)$', line)
        if not m:
            continue
        indent, dash, key, val = len(m[1]), m[2], m[3], m[4].strip()
        if val.startswith('"') and val.endswith('"') and len(val) > 1:
            val = val[1:-1].replace('\\"', '"')
        elif val == "null":
            val = None
        elif val.isdigit():
            val = int(val)
        if dash:
            rec = {}
            out["recordings"].append(rec)
        if indent and rec is not None:
            rec[key] = val
        elif key != "recordings":
            out[key] = val
            rec = None
    return out


def match_label(par: str, known: set[str]):
    for form, rx in LABELS:
        m = rx.match(par)
        if m:
            return form, m["n"].strip(), m.end()
    for form, rx in (("bold_no_colon", BOLD_NO_COLON), ("plain", PLAIN)):
        m = rx.match(par)   # Accept these loose forms only for a name already used as a label here.
        if m and m["n"].strip() in known:
            return form, m["n"].strip(), m.end()
    return None


def parse(text: str, dividers: list[str], header_note: str) -> Parsed:
    m = re.match(r"---\n.*?\n---\n", text, re.S)
    if not m:
        raise ValueError("no front matter")
    out = Parsed(front_matter(m[0]))
    segs = out.segments
    segs.append(Segment("front_matter", 0, m.end()))
    pars = [(p.start(), p.end()) for p in re.compile(r"[^\n](?:.*?[^\n])?(?=\n\s*\n|\s*\Z)", re.S).finditer(text, m.end())]
    # A label in the middle of a paragraph starts a new turn if that name is a label in this file.
    known = {lab[1] for a, b in pars for lab in [match_label(text[a:b], set())] if lab}
    bold_known = known | {k.split()[0] for k in known}   # "**Martin**" when the full label is "Martin Schwartz"
    split = []
    for a, b in pars:
        cuts = [a] + sorted(a + m.start() for rx, ok in ((MID_BOLD, bold_known), (MID_PLAIN, known))
                            for m in rx.finditer(text[a:b]) if m.start() and m["n"].strip() in ok)
        ends = [a + len(text[a:c].rstrip()) for c in cuts[1:]] + [b]
        split += list(zip(cuts, ends))
    pars = split
    div = [re.compile(d) for d in dividers]
    rec, seen_div, pos, cur = 0, 0, m.end(), None

    def close():
        nonlocal cur
        if cur:
            cur.text = text[cur.text_start:cur.text_end]
            out.turns.append(cur)
            segs.append(Segment("turn", cur.start, cur.text_end))
            cur = None

    for a, b in pars:
        par = text[a:b]
        lab = match_label(par, bold_known)
        is_div = any(d.match(par) for d in div)
        is_rule = bool(re.fullmatch(r"-{5,}.*?-{5,}", par))
        head = not out.turns and cur is None and not lab and not is_div
        is_note = par.startswith("# ") and not head   # page headings after the talk, e.g. "# Bonus Material"
        if lab or is_note or is_div or is_rule or head or cur is None:
            prev_end = cur.text_end if cur else pos
            close()
            if a > prev_end:
                segs.append(Segment("gap", prev_end, a))
        if is_div or is_rule:
            if is_div:
                rec = seen_div
                seen_div += 1
            segs.append(Segment("divider", a, b))
        elif lab:
            form, name, off = lab
            cur = Turn(len(out.turns) + 1, rec, name, form, a, a + off, b)
        elif cur:
            cur.text_end = b
            cur.paragraphs += 1
        else:
            segs.append(Segment("header" if head else "page_note" if is_note or segs[-2].kind == "page_note" else "unlabeled", a, b))
        pos = b
    close()
    if pos < len(text):
        segs.append(Segment("gap", pos, len(text)))
    return out


WORD = re.compile(r"[^\W_]+(?:['’\-][^\W_]+)*")


def spoken_words(text: str) -> int:
    """Word count using the published dataset's rule: bracketed notes are not speech."""
    return len(WORD.findall(re.sub(r"\[[^\]]*\]", " ", text)))
