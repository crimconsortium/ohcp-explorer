"""The local app. It answers only this computer, keeps everything here, and contacts nothing unless the user connects an AI service."""
from __future__ import annotations
import re
import threading
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import classwork as W
from .ask import ask
from .build import connect
from .config import Collection
from .models import ConnectedModel, LocalModel, ModelError
from .quotes import check
from .search import TESTIMONY, Filters, context, search

WEB = Path(__file__).parent / "web"


class Where(BaseModel):
    interviews: list[str] = []
    everyone: bool = False
    interviewer: str = ""
    year_from: int | None = None
    year_to: int | None = None

    def filters(self, doubtful: bool = False) -> Filters:
        return Filters(self.interviews, () if self.everyone else TESTIMONY, "", self.interviewer, self.year_from, self.year_to, doubtful)


class Find(Where):
    query: str = Field(max_length=1000)
    limit: int = Field(20, ge=1, le=200)
    how: str = Field("keyword", pattern="^(keyword|meaning|both)$")


class Ask(Where):
    question: str = Field(min_length=3, max_length=1000)
    kind: str = Field(pattern="^(local|connected)$")
    model: str = ""
    how: str = Field("keyword", pattern="^(keyword|meaning|both)$")


class Connect(BaseModel):
    base_url: str
    model: str
    key: str
    agree: bool = False


class Words(BaseModel):
    turn_id: str
    text: str = Field(max_length=100000)


def create(col: Collection, port: int = 8765) -> FastAPI:
    app = FastAPI(title="Explorer", docs_url=None, redoc_url=None, openapi_url=None)
    app.state.connected, busy = None, threading.Lock()
    hosts = {f"127.0.0.1:{port}", f"localhost:{port}"}

    @app.middleware("http")
    async def only_this_computer(request: Request, go):
        # Another website open in the same browser must not be able to read or use this app.
        if request.headers.get("host") not in hosts:
            return JSONResponse({"detail": "This app answers only on this computer."}, 403)
        if request.method == "POST" and request.headers.get("x-explorer") != "1":
            return JSONResponse({"detail": "Request refused."}, 403)
        r = await go(request)
        r.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'"
        r.headers["X-Content-Type-Options"] = "nosniff"
        r.headers["Referrer-Policy"] = "no-referrer"
        r.headers["Cache-Control"] = "no-store"
        return r

    @app.exception_handler(ModelError)
    async def model_failed(_, e):
        return JSONResponse({"detail": str(e)}, 502)

    @app.exception_handler(ValueError)
    async def bad_value(_, e):
        return JSONResponse({"detail": str(e)}, 400)

    def meaning_ready() -> bool:
        from importlib.util import find_spec
        return (col.data / "meaning.npy").exists() and find_spec("fastembed") is not None

    @app.get("/api/info")
    def info():
        db = connect(col)
        one = lambda q: db.execute(q).fetchone()[0]
        return {"id": col.id, "name": col.cfg["name"], "site": col.cfg.get("site"), "attribution": col.cfg["attribution"], "license": col.cfg["data_license"], "source_commit": col.commit, "source_repo": col.cfg["source"]["repo"],
                "examples": col.cfg.get("search", {}).get("examples", []),
                "interviews": [dict(r) for r in db.execute("SELECT slug, name FROM interview ORDER BY name")], "transcripts": one("SELECT count(*) FROM interview WHERE duplicate_of IS NULL"), "turns": one("SELECT count(*) FROM turn"),
                "years": list(db.execute("SELECT min(year), max(year) FROM recording").fetchone()), "in_doubt": one("SELECT count(DISTINCT turn_id) FROM flag WHERE decision IS NULL AND ((priority=1 AND type LIKE 'label_%') OR type IN ('speaker_unresolved','speaker_uncertain'))"),
                "meaning": meaning_ready()}

    @app.post("/api/search")
    def find(q: Find):
        if q.how != "keyword" and not meaning_ready():
            raise ValueError("Search by meaning is not set up on this computer.")
        return search(connect(col), col, q.query, q.filters(doubtful=True), q.limit, how=q.how)

    @app.get("/api/context")
    def around(turn_id: str, before: int = 2, after: int = 2):
        try:
            return context(connect(col), turn_id, min(max(before, 0), 20), min(max(after, 0), 20))
        except KeyError:
            raise HTTPException(404, "There is no such turn.")

    @app.post("/api/quote")
    def quote(w: Words):
        return check(connect(col), col, w.turn_id, w.text).__dict__

    @app.get("/api/ai")
    def ai():
        try:
            models, problem = LocalModel().available(), ""
        except ModelError as e:
            models, problem = [], str(e)
        c = app.state.connected
        return {"local": models, "problem": problem, "suggested": "qwen3:14b", "connected": {"host": c.host, "model": c.name} if c else None}

    @app.post("/api/connect")
    def connect_ai(c: Connect):
        if not c.agree:
            raise ValueError("Tick the box to confirm that text will leave this computer.")
        if not c.key.strip() or not c.model.strip():
            raise ValueError("Give a model name and a key.")
        app.state.connected = ConnectedModel(c.base_url.strip(), c.model.strip(), c.key.strip())
        return {"host": app.state.connected.host}

    @app.post("/api/disconnect")
    def disconnect_ai():
        app.state.connected = None
        return {}

    @app.post("/api/ask")
    def question(a: Ask):
        if a.how != "keyword" and not meaning_ready():
            raise ValueError("Search by meaning is not set up on this computer.")
        model = LocalModel(a.model) if a.kind == "local" else app.state.connected
        if model is None:
            raise ValueError("No AI service is connected.")
        if not busy.acquire(blocking=False):
            raise HTTPException(409, "Another question is still being answered.")
        try:
            return ask(connect(col), col, a.question, model, a.filters(), how=a.how)
        finally:
            busy.release()

    # ---------- class or team ----------
    def named(name: str) -> str:
        if not re.fullmatch(r"[\w-]{1,40}", name) or not W.plan_path(col, name).exists():
            raise HTTPException(404, "There is no such assignment.")
        return name

    @app.get("/api/class")
    def assignments():
        out = []
        for p in sorted((col.dir / "assignments").glob("*.json")):
            a = W.load_plan(col, p.stem)
            tasks = list(dict.fromkeys(i["task"] for i in a["items"].values()))
            back = col.data / "class" / p.stem / "returns"
            out.append({"name": p.stem, "parts": [W.TASKS[t]["title"] for t in W.TASKS if t in tasks], "passages": len(W.coder_items(a, "C01")), "most": len(a["blocks"]), "returned": len(list(back.glob("*.csv"))) if back.exists() else 0})
        return out

    @app.get("/api/class/{name}/packets")
    def packets(name: str, students: int = 25):
        most = len(W.load_plan(col, named(name))["blocks"])
        if not 1 <= students <= most:
            raise ValueError(f"Choose between 1 and {most} students.")
        z = W.make(connect(col), col, name, students)
        return FileResponse(z, filename=z.name)

    @app.post("/api/class/{name}/return")
    async def returned(name: str, request: Request):
        raw = b""
        async for part in request.stream():
            raw += part
            if len(raw) > 5_000_000:
                raise HTTPException(413, "That file is too large.")
        r = W.read_return(connect(col), col, W.load_plan(col, named(name)), raw)     # refused unless it belongs to this assignment
        folder = col.data / "class" / name / "returns"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{r['coder']}_{re.sub(r'[^0-9]', '', r['saved'])[:17]}.csv").write_bytes(raw)
        return {"coder": r["coder"], "answered": len(r["answers"]), "assigned": r["assigned"]}

    @app.post("/api/class/{name}/results")
    def results(name: str):
        db = connect(col)
        d = W.read_all(db, col, named(name))
        W.report(db, col, name)
        return {"files": len(d["returns"]), "refused": d["refused"], "students": [{"code": c, "answered": len(r["answers"]), "assigned": r["assigned"], "categories": len(r["categories"]), "memo": sum(bool(v) for v in r["memo"].values())} for c, r in sorted(d["returns"].items())],
                "answered": len(d["results"]), "agreed": sum(r["settled"] for r in d["results"]), "discuss": sum(r["status"] == "Discuss" for r in d["results"])}

    @app.get("/api/class/{name}/file/{which}")
    def result_file(name: str, which: str):
        files = {"report": "CLASS_REPORT.md", "decisions": "decisions.csv", "categories": "student_categories.csv"}
        p = col.data / "class" / named(name) / files.get(which, "none")
        if not p.exists():
            raise HTTPException(404, "Read the returned files first.")
        return FileResponse(p, filename=f"{name}_{p.name}")

    # ---------- systematic analysis (read only; runs start from the command line) ----------
    from . import coding as K

    def run_named(rid: str) -> str:
        if not re.fullmatch(r"[\w.-]{1,80}", rid) or not K.store(col).execute("SELECT 1 FROM run WHERE id=?", (rid,)).fetchone():
            raise HTTPException(404, "There is no such run.")
        return rid

    @app.get("/api/coding")
    def runs():
        return [dict(r) for r in K.store(col).execute("""SELECT id, codebook, version, model, kind, started_at, finished_at, json_array_length(eligible) AS turns, scope
            FROM run ORDER BY started_at DESC""")]

    @app.get("/api/coding/{rid}")
    def counts(rid: str):
        d = K.results(connect(col), col, run_named(rid))
        checked = sum(c["human_checked"] for c in d["codes"])
        r = d["run"]
        return {"run": {k: r[k] for k in ("id", "codebook", "version", "model", "kind", "digest", "source_commit", "started_at", "finished_at")} | {"scope": __import__("json").loads(r["scope"])},
                "label": K.NOT_VALIDATED if not checked else "Compared with human decisions below.", "codes": d["codes"], "values": list(K.VALUES)}

    @app.get("/api/coding/{rid}/rows")
    def coded(rid: str, code: str, value: str, offset: int = 0):
        if value not in K.VALUES:
            raise ValueError("Unknown value.")
        rows = [x for x in K.results(connect(col), col, run_named(rid))["rows"] if x["code"] == code and x["value"] == value]
        return {"total": len(rows), "offset": offset, "rows": rows[max(offset, 0):max(offset, 0) + 50]}

    @app.get("/")
    def home():
        return FileResponse(WEB / "index.html")

    app.mount("/web", StaticFiles(directory=WEB), name="web")
    return app


def serve(col: Collection, port: int = 8765, browser: bool = True) -> None:
    import socket
    import webbrowser
    import uvicorn
    if not col.db_path.exists():
        raise SystemExit("The database has not been built yet. Run: explorer fetch, then explorer build")
    url = f"http://127.0.0.1:{port}"
    with socket.socket() as s:
        if s.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"Something is already running at {url}. If it is this app, open that address. Otherwise choose another with --port.")
    if browser:
        threading.Timer(1.0, webbrowser.open, (url,)).start()
    print(f"Open {url} in your browser. Keep this window open while you work. Close it to stop.")
    uvicorn.run(create(col, port), host="127.0.0.1", port=port, log_level="warning")
