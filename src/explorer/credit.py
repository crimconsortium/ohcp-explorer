"""Credit for the people who improve the tool.

GitHub already records who proposed and approved each change to the code. Class work arrives under codes such as C07,
so two private files on the instructor's computer connect approved work to people:

  data/<collection>/credit/ledger.csv   which code worked on which approved item (written when answers are adopted)
  data/<collection>/credit/choices.csv  each student's choice about public credit (filled in by the instructor)

Only people who said yes reach contributors.csv and CONTRIBUTORS.md, and only as totals: never codes, answers or grades.
Everyone who reviewed an approved item is counted, whether or not they agreed with the result.
"""
from __future__ import annotations
import csv
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

from .config import Collection

LEDGER = ["on", "assignment", "code", "kind", "item"]
CHOICES = ["code", "assignments", "credit", "show_as", "link"]
PUBLIC = ["name", "link", "did", "where", "assignment", "added_on"]
BEGIN, END = "<!-- people: written by `explorer credit publish` -->", "<!-- end of people -->"


def rows(p: Path) -> list[dict]:
    if not p.exists():
        return []
    with p.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write(p: Path, head: list[str], data: list[dict]) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=head, lineterminator="\n")
        w.writeheader()
        w.writerows(data)


def folder(col: Collection) -> Path:
    return col.data / "credit"


def record(col: Collection, assignment: str, answered: list[dict], approved: set[str], categories: list[str]) -> int:
    """After an adoption: note which codes worked on what was approved. Running it twice adds nothing twice."""
    p = folder(col) / "ledger.csv"
    have = rows(p)
    seen = {(r["assignment"], r["code"], r["kind"], r["item"]) for r in have}
    new = {(assignment, r["code"], "answer", r["item_id"]) for r in answered if r["item_id"] in approved}
    new |= {(assignment, code, "category", name) for code, name in categories}
    today = date.today().isoformat()
    add = [dict(zip(LEDGER, (today, *k))) for k in sorted(new - seen)]
    write(p, LEDGER, have + add)
    c = folder(col) / "choices.csv"
    known = {r["code"] for r in rows(c)}
    codes = sorted({k[1] for k in new} - known)
    if codes or not c.exists():
        write(c, CHOICES, rows(c) + [{"code": x, "assignments": "all", "credit": "", "show_as": "", "link": ""} for x in codes])
    return len(add)


def clean(s: str) -> str:
    """Names are typed by people and shown on a public page."""
    return re.sub(r"\s+", " ", re.sub(r"[|<>\[\]`*]", "", s or "")).strip()


def safe_link(s: str) -> str:
    s = (s or "").strip()
    return s if re.fullmatch(r"https?://[^\s()<>|\"]+", s) else ""


def from_classes(col: Collection) -> tuple[list[dict], set[str], list[str]]:
    """Public rows for students who said yes, the assignments they come from, and codes still without a choice."""
    ledger, out, waiting = rows(folder(col) / "ledger.csv"), [], []
    picks = rows(folder(col) / "choices.csv")
    work: dict = defaultdict(lambda: defaultdict(int))
    for r in ledger:
        work[(r["code"], r["assignment"])][r["kind"]] += 1
    for (code, name), n in sorted(work.items()):
        mine = [c for c in picks if c["code"].strip() == code and (c["assignments"].strip().lower() == "all" or name in c["assignments"].split())]
        c = mine[-1] if mine else None        # a later line, for one assignment, overrides an earlier one
        say = c["credit"].strip().lower() if c else ""
        if say not in ("yes", "no"):
            waiting.append(f"{code} ({name})")
            continue
        if say == "no":
            continue
        who = clean(c["show_as"])
        if not who or re.fullmatch(r"C\d\d", who):
            raise SystemExit(f"{code} said yes to credit, but show_as in choices.csv is empty or is the code. Write the name they chose.")
        parts = [f"reviewed {n['answer']} approved item{'s' if n['answer'] != 1 else ''}"] if n["answer"] else []
        parts += [f"proposed {n['category']} adopted categor{'ies' if n['category'] != 1 else 'y'}"] if n["category"] else []
        out.append({"name": who, "link": safe_link(c["link"]), "did": "; ".join(parts).capitalize(), "where": "", "assignment": name, "added_on": date.today().isoformat()})
    return out, {r["assignment"] for r in ledger}, waiting


def page(root: Path, people: list[dict]) -> None:
    p = root / "CONTRIBUTORS.md"
    text = p.read_text(encoding="utf-8")
    by: dict[str, list[dict]] = {}
    for r in people:
        by.setdefault(r["name"], []).append(r)
    lines = ["| Who | What they did |", "|---|---|"]
    for name, rs in by.items():
        link = next((r["link"] for r in rs if r["link"]), "")
        did = ". ".join(clean(r["did"]).rstrip(".") + (f" (class assignment {r['assignment']})" if r["assignment"] else "") + (f" ([see it]({r['where']}))" if safe_link(r["where"]) else "") for r in rs)
        lines.append(f"| {f'[{name}]({link})' if link else name} | {did}. |")
    a, b = text.index(BEGIN) + len(BEGIN), text.index(END)
    p.write_text(text[:a] + "\n" + "\n".join(lines) + "\n" + text[b:], encoding="utf-8", newline="\n")


def publish(col: Collection) -> dict:
    """Rewrite the public credit from the current choices. Someone who changed their mind disappears from the page."""
    p = col.root / "contributors.csv"
    mine, assignments, waiting = from_classes(col)
    people = [r for r in rows(p) if r["assignment"] not in assignments] + mine      # credit from other computers stays
    write(p, PUBLIC, people)
    page(col.root, people)
    return {"people": len({r["name"] for r in people}), "waiting": waiting}


def add(col: Collection, name: str, did: str, link: str = "", where: str = "") -> None:
    if not clean(name) or not clean(did):
        raise SystemExit("Give a name and what they did.")
    p = col.root / "contributors.csv"
    r = {"name": clean(name), "link": safe_link(link), "did": clean(did), "where": safe_link(where), "assignment": "", "added_on": date.today().isoformat()}
    write(p, PUBLIC, rows(p) + [r])
    page(col.root, rows(p))
