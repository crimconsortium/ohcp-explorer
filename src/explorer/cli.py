"""Command line: explorer fetch | build | report | turn <id> | class make|read|adopt"""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path

from .config import Collection


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="explorer")
    ap.add_argument("--collection", default="ohcp")
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch", help="download the pinned source and check it")
    f.add_argument("--archive", type=Path, help="use a zip already on this computer")
    f.add_argument("--write-lock", action="store_true", help="record file fingerprints for a new pinned commit")
    b = sub.add_parser("build", help="build the local database")
    b.add_argument("--write-index", action="store_true", help="record turn fingerprints after a reviewed parser change")
    sub.add_parser("report", help="write the inventory and QA reports")
    t = sub.add_parser("turn", help="show one turn exactly as printed in the source")
    t.add_argument("id")
    k = sub.add_parser("class", help="student review packets").add_subparsers(dest="step", required=True)
    for step, text in (("make", "write the student packets"), ("read", "read the returned files and report"), ("adopt", "record the approved answers")):
        x = k.add_parser(step, help=text)
        x.add_argument("--name", default="review-1", help="which assignment")
        if step == "make":
            x.add_argument("--students", type=int, default=25)
        if step == "read":
            x.add_argument("--folder", type=Path, help="where the returned files are")
        if step == "adopt":
            x.add_argument("--by", required=True, help="your name, as the person approving")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    col = Collection(a.collection)
    from . import build as B, source as S
    if a.cmd == "fetch":
        S.fetch(col, a.archive)
        if a.write_lock:
            S.write_lock(col)
        S.verify(col)
        print(f"Source verified at commit {col.commit}")
    elif a.cmd == "build":
        db = B.build(col)
        if a.write_index:
            B.write_turn_index(db, col)
        print(json.dumps({k: db.execute(f"SELECT count(*) FROM {k}").fetchone()[0] for k in ("source_file", "interview", "turn", "flag")}))
    elif a.cmd == "report":
        from .report import write_reports
        write_reports(B.connect(col), col)
        print(f"Reports written to {col.reports}")
    elif a.cmd == "class":
        from . import classwork as W
        db = B.connect(col)
        if a.step == "make":
            print(f"Packets written to {W.make(db, col, a.name, a.students)}")
        elif a.step == "read":
            print(f"Results written to {W.report(db, col, a.name, a.folder)}")
        else:
            print(json.dumps(W.adopt(db, col, a.name, a.by)), "Now run: explorer build")
    else:
        r = B.get_turn(B.connect(col), col, a.id)
        print(f"{r['id']}  {r['original_label']} ({r['role']})  {r['source_path']}\n\n{r['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
