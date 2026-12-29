"""Command line: explorer fetch | build | report | turn <id> | search | quote | meaning | evaluate | class make|read|adopt"""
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
    s = sub.add_parser("search", help="find passages, best first")
    s.add_argument("query", help='words, or "an exact phrase", or -word to leave out')
    s.add_argument("--interview", action="append", default=[], help="page name, as in the web address; repeat for more")
    s.add_argument("--person", default="", help="who is speaking")
    s.add_argument("--interviewer", default="")
    s.add_argument("--everyone", action="store_true", help="include interviewers and others")
    s.add_argument("--from", dest="year_from", type=int)
    s.add_argument("--to", dest="year_to", type=int)
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--per-interview", type=int, default=3, help="most results from one interview; 0 for no limit")
    s.add_argument("--context", type=int, default=0, help="turns to show before and after")
    s.add_argument("--how", choices=("keyword", "meaning", "both"), default="keyword")
    u = sub.add_parser("quote", help="check that words are exactly in a turn")
    u.add_argument("id")
    u.add_argument("text")
    sub.add_parser("meaning", help="build the optional index for search by meaning")
    o = sub.add_parser("app", help="open the app in your browser")
    o.add_argument("--port", type=int, default=8765)
    o.add_argument("--no-browser", action="store_true")
    q = sub.add_parser("ask", help="answer a question with a model on this computer")
    q.add_argument("question")
    q.add_argument("--model", default="qwen3:14b")
    e = sub.add_parser("evaluate", help="compare searches on the test questions")
    e.add_argument("--make-review", metavar="NAME", help="choose passages for students to judge")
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
    x = k.add_parser("claims", help="write packets for judging saved AI answers")
    x.add_argument("--name", default="review-3")
    x.add_argument("--model", default="qwen3:14b")
    x.add_argument("--students", type=int, default=25)
    c = sub.add_parser("code", help="systematic analysis with a frozen codebook").add_subparsers(dest="step", required=True)
    x = c.add_parser("freeze", help="fix a codebook version so runs can use it")
    x.add_argument("codebook")
    x.add_argument("--by", required=True, help="your name")
    x.add_argument("--note", default="")
    x = c.add_parser("run", help="code every eligible turn with a model on this computer")
    x.add_argument("--codebook")
    x.add_argument("--model", default="qwen3:14b")
    g = x.add_mutually_exclusive_group()
    g.add_argument("--interviews", type=int, help="this many interviews chosen at random")
    g.add_argument("--interview", action="append", default=[], help="page name, as in the web address; repeat for more")
    g.add_argument("--all", action="store_true", help="every interview")
    g.add_argument("--resume", metavar="RUN", help="carry on a run that stopped")
    g.add_argument("--same-turns", metavar="RUN", help="code exactly the turns of an earlier run, for example with another model")
    x.add_argument("--seed", type=int, default=2027)
    x.add_argument("--limit", type=int, help="code at most this many turns now")
    c.add_parser("runs", help="list runs")
    x = c.add_parser("report", help="write counts and exports for a run")
    x.add_argument("run")
    x = c.add_parser("packets", help="write student coding packets from a run")
    x.add_argument("run")
    x.add_argument("--name", required=True, help="assignment name, such as coding-1")
    x.add_argument("--students", type=int, default=25)
    x.add_argument("--per-block", type=int, default=4, help="passages each student shares with one neighbor")
    x.add_argument("--shared", type=int, default=4, help="passages every student codes")
    v = sub.add_parser("review", help="evaluation by a different model").add_subparsers(dest="step", required=True)
    x = v.add_parser("claims", help="a second model reviews every saved Ask claim")
    x.add_argument("--model", default="phi4:14b")
    x.add_argument("--answered-by", default="qwen3:14b")
    x = v.add_parser("report", help="write reports/EVALUATION.md")
    x.add_argument("--model", default="phi4:14b")
    x.add_argument("--runs", nargs=2, metavar=("RUN_A", "RUN_B"), help="two coding runs on the same turns")
    x = sub.add_parser("site", help="the free public site").add_subparsers(dest="step", required=True)
    x = x.add_parser("build", help="build it in data/<collection>/site, after the release filter")
    x.add_argument("--no-index", action="store_true", help="skip the search index (Pagefind)")
    x.add_argument("--topics", action="store_true", help="show abstracts, keywords and subjects even if site.toml has them off; for a test copy")
    x = sub.add_parser("credit", help="who improved the tool").add_subparsers(dest="step", required=True)
    x.add_parser("publish", help="rewrite CONTRIBUTORS.md from the students' choices")
    y = x.add_parser("add", help="credit someone by hand, for example for a report or an idea")
    y.add_argument("--name", required=True)
    y.add_argument("--did", required=True, help="what they did, in a few words")
    y.add_argument("--link", default="", help="their own page")
    y.add_argument("--where", default="", help="link to the change or report")
    x = sub.add_parser("sync", help="bring every copy in step with the dataset, which is the master").add_subparsers(dest="step", required=True)
    y = x.add_parser("check", help="say whether the dataset agrees with itself; change nothing")
    y.add_argument("--data", type=Path, required=True, help="a clone of the dataset")
    y = x.add_parser("dataset", help="check it, then bring PDFs, counts and the correction log up to date")
    y.add_argument("--data", type=Path, required=True)
    y.add_argument("--accept", default="", help="page names, separated by spaces, whose large change a person has looked at; or: all")
    y = x.add_parser("explorer", help="move Explorer and its public site to the dataset's current version")
    y.add_argument("--data", type=Path, required=True)
    y.add_argument("--site", type=Path, required=True, help="a clone of the public site's files")
    y.add_argument("--accept", default="", help="as above")
    x = sub.add_parser("follow", help="look at the old site for edits made there by mistake; nothing is copied from it")
    x.add_argument("--check", action="store_true", help="only say what is different; record nothing")
    x.add_argument("--accept", action="append", default=[], metavar="PAGE", help="leave this page's old-site wording alone; repeat for more")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "follow":
        from .follow import default_home, run
        r = run(default_home(a.collection), tuple(a.accept), a.check)
        print(json.dumps(r, indent=1, ensure_ascii=False))
        return 1 if r["stopped"] else 0
    col = Collection(a.collection)
    if a.cmd == "sync":
        from . import sync as Y
        try:
            if a.step == "check":
                bad = Y.problems(col, a.data)
                print("\n".join(bad) or "The dataset agrees with itself.")
                return 1 if bad else 0
            print(json.dumps(Y.sync_dataset(col, a.data, tuple(a.accept.split())) if a.step == "dataset" else Y.sync_explorer(col.root, a.data, a.site, tuple(a.accept.split())), ensure_ascii=False))
            return 0
        except Y.Stop as e:
            print(e)
            return 1
    from . import build as B, source as S
    if a.cmd == "fetch":
        S.fetch(col, a.archive)
        if a.write_lock:
            S.write_lock(col)
        S.verify(col)
        print(f"Source verified at commit {col.commit}")
    elif a.cmd == "build":
        old = B.earlier(col) if a.write_index else None
        db = B.build(col, old)
        if a.write_index:
            B.write_turn_index(db, col)
        print(json.dumps({k: db.execute(f"SELECT count(*) FROM {k}").fetchone()[0] for k in ("source_file", "interview", "turn", "flag")}))
    elif a.cmd == "report":
        from .report import write_reports
        write_reports(B.connect(col), col)
        print(f"Reports written to {col.reports}")
    elif a.cmd == "search":
        from .search import TESTIMONY, Filters, context, search
        f = Filters(a.interview, () if a.everyone else TESTIMONY, a.person, a.interviewer, a.year_from, a.year_to, True)
        try:
            d = search(B.connect(col), col, a.query, f, a.limit, a.per_interview or None, a.how)
        except ValueError as err:
            raise SystemExit(str(err))
        print(f"{d['matching_turns']} turns in {d['matching_interviews']} interviews match these words. Showing {len(d['results'])}. This is not a count of views.\n")
        for n, r in enumerate(d["results"], 1):
            print(f"{n}. {r['printed_label'] if r['speaker_in_doubt'] else r['person'] or r['printed_label']} ({r['role']}), {r['interview']} page, {r['id']}" + ("  [speaker in doubt]" if r["speaker_in_doubt"] else ""))
            for x in context(B.connect(col), r["id"], a.context, a.context) if a.context else [r]:
                print(f"   {'> ' if a.context and x['match'] else ''}{x['printed_label']}: {x['text']}")
            print()
    elif a.cmd == "quote":
        from .quotes import check
        r = check(B.connect(col), col, a.id, a.text)
        print(f"Exact. {r.person or r.label} ({r.role}), characters {r.start} to {r.end}:\n{r.text}" if r.ok else f"Refused. {r.reason}")
        return 0 if r.ok else 1
    elif a.cmd == "meaning":
        from .semantic import build_index
        print(f"Indexed {build_index(B.connect(col), col)} pieces of text on this computer.")
    elif a.cmd == "app":
        from .app import serve
        db = B.connect(col) if col.db_path.exists() else None
        if not db or db.execute("SELECT source_commit FROM collection").fetchone()[0] != col.commit:
            print("The transcripts have been updated. Rebuilding; this takes a minute.")
            if not col.source.exists():
                S.fetch(col)
            B.build(col)
        serve(col, a.port, not a.no_browser)
    elif a.cmd == "ask":
        from .ask import ask
        from .models import LocalModel, ModelError
        try:
            print(json.dumps(ask(B.connect(col), col, a.question, LocalModel(a.model)), indent=1, ensure_ascii=False))
        except ModelError as err:
            raise SystemExit(str(err))
    elif a.cmd == "evaluate":
        from . import evaluate as V
        db = B.connect(col)
        if a.make_review:
            print(len(V.plan_review(db, col, a.make_review)["items"]), "passages chosen. Now run: explorer class make --name", a.make_review)
        else:
            print(json.dumps(V.report(db, col)))
    elif a.cmd == "class":
        from . import classwork as W
        db = B.connect(col)
        if a.step == "claims":
            from .judging import make as make_claims
            print(f"Packets written to {make_claims(db, col, a.name, a.model, a.students)}")
        elif a.step == "make":
            print(f"Packets written to {W.make(db, col, a.name, a.students)}")
        elif a.step == "read":
            print(f"Results written to {W.report(db, col, a.name, a.folder)}")
        else:
            print(json.dumps(W.adopt(db, col, a.name, a.by)), "Now run: explorer build")
    elif a.cmd == "code":
        from . import coding as K
        db = B.connect(col)
        if a.step == "freeze":
            f = K.Codebook(col, a.codebook).freeze(a.by, a.note)
            print(f"Codebook {f['codebook']} version {f['version']} frozen by {f['frozen_by']} at {f['frozen_at']}.")
        elif a.step == "run":
            from .models import LocalModel, ModelError
            m = LocalModel(a.model, context=8192)
            if a.resume:
                rid = a.resume
            else:
                if not a.codebook:
                    raise SystemExit("Name the codebook with --codebook, or carry on a run with --resume.")
                cb = K.Codebook(col, a.codebook)
                cb.check_frozen()
                if a.same_turns:
                    old = K.store(col).execute("SELECT scope, eligible FROM run WHERE id=?", (a.same_turns,)).fetchone()
                    if not old:
                        raise SystemExit(f"There is no run called '{a.same_turns}'.")
                    scope = json.loads(old[0]) | {"same_turns_as": a.same_turns}
                    scope["description"] = scope.get("description", "") + f" (same turns as {a.same_turns})"
                    turns = json.loads(old[1])
                elif a.all:
                    scope, slugs = {"description": "every interview"}, None
                elif a.interview:
                    scope, slugs = {"description": "chosen interviews: " + ", ".join(a.interview), "interviews": a.interview}, a.interview
                else:
                    n = a.interviews or 5
                    slugs = K.pick_interviews(db, cb, n, a.seed)
                    scope = {"description": f"{len(slugs)} interviews chosen at random (seed {a.seed}): " + ", ".join(slugs), "interviews": slugs, "seed": a.seed}
                if not a.same_turns:
                    turns = K.eligible(db, cb, slugs)
                try:
                    rid = K.start_run(db, col, cb, m, scope, turns)
                except ModelError as err:
                    raise SystemExit(str(err))
                print(f"Run {rid}: {len(turns)} eligible turns. {scope['description']}")
            r = K.run(db, col, rid, m, a.limit, lambda n, of: print(f"  {n} of {of}", end="\r", flush=True))
            print(f"\nCoded {r['coded_now']} turns now; {r['left']} left. Report: explorer code report {rid}")
        elif a.step == "runs":
            for r in K.store(col).execute("SELECT id, model, started_at, finished_at, json_array_length(eligible) FROM run ORDER BY started_at"):
                print(f"{r[0]}  {r[1]}  {r[4]} turns  started {r[2]}  {'finished ' + r[3] if r[3] else 'not finished'}")
        elif a.step == "report":
            print(f"Written to {K.write_results(db, col, a.run)}")
        else:
            print(f"Packets written to {K.make_packets(db, col, a.name, a.run, a.students, per_block=a.per_block, shared=a.shared, blocks=a.students)}")
    elif a.cmd == "credit":
        from . import credit
        if a.step == "add":
            credit.add(col, a.name, a.did, a.link, a.where)
            print(f"{a.name} is in CONTRIBUTORS.md. Commit and push to publish.")
        else:
            r = credit.publish(col)
            print(f"CONTRIBUTORS.md now names {r['people']}. Commit and push to publish.")
            if r["waiting"]:
                print(f"No choice recorded yet, so not named: {', '.join(r['waiting'])}. Fill in {credit.folder(col) / 'choices.csv'}")
    elif a.cmd == "site":
        from .site import build_site
        r = build_site(B.connect(col), col, index=not a.no_index, topics=True if a.topics else None)
        print(f"Built {r['interviews']} interview pages in {r['folder']}: {r['published']:,} passages shown, {r['with_note']:,} with a note, {r['held_back']:,} held back.")
    elif a.cmd == "review":
        from . import review as V
        from .models import LocalModel
        if a.step == "claims":
            r = V.review_claims(col, LocalModel(a.model), a.answered_by)
            s = V.claims_summary(r["claims"])
            print(f"{s['claims']} claims reviewed: {dict(s['verdicts'])}. Saved in {r['path']}")
        else:
            p = col.data / "reviews" / f"claims_{a.model.replace(':', '-')}.jsonl"
            rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []
            (col.reports / "EVALUATION.md").write_text(V.write_report(B.connect(col), col, rows, tuple(a.runs) if a.runs else None), encoding="utf-8", newline="\n")
            print(f"Written to {col.reports / 'EVALUATION.md'}")
    else:
        r = B.get_turn(B.connect(col), col, a.id)
        print(f"{r['id']}  {r['original_label']} ({r['role']})  {r['source_path']}\n\n{r['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
