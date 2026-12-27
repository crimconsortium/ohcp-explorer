"""Optional search by meaning. Runs on this computer with a small open model; nothing is sent anywhere after the one-time download.

Install with: pip install -e ".[meaning]"
"""
from __future__ import annotations
import json
import sqlite3

from .config import Collection

MODEL = "BAAI/bge-small-en-v1.5"
WINDOW, STEP = 180, 130     # words; long answers are cut into overlapping pieces so their endings count too


def pieces(text: str) -> list[str]:
    w = text.replace("*", "").split()
    out = [" ".join(w[i:i + WINDOW]) for i in range(0, max(1, len(w) - (WINDOW - STEP)), STEP)]
    return out or [""]


def files(col: Collection):
    return col.data / "meaning.npy", col.data / "meaning.json"


def build_index(db: sqlite3.Connection, col: Collection, threads: int | None = None) -> int:
    import numpy as np
    from fastembed import TextEmbedding
    todo = sorted(((r["id"], p) for r in db.execute("SELECT id, text FROM turn WHERE words>=5 ORDER BY id") for p in pieces(r["text"])), key=lambda x: len(x[1]))
    vec = np.array(list(TextEmbedding(MODEL, threads=threads).embed([p for _, p in todo], batch_size=32)), dtype="float32")
    npy, meta = files(col)
    np.save(npy, vec)
    meta.write_text(json.dumps({"model": MODEL, "source_commit": col.commit, "turns": [t for t, _ in todo]}), encoding="utf-8")
    return len(todo)


class Meaning:
    def __init__(self, col: Collection):
        import numpy as np
        from fastembed import TextEmbedding
        npy, meta = files(col)
        if not npy.exists():
            raise SystemExit("No meaning index yet. Run: explorer meaning")
        m = json.loads(meta.read_text(encoding="utf-8"))
        if (m["model"], m["source_commit"]) != (MODEL, col.commit):
            raise SystemExit("The meaning index is out of date. Run: explorer meaning")
        self.vec, self.turns, self.model = np.load(npy), m["turns"], TextEmbedding(MODEL)

    def ranked(self, query: str, allow: dict[str, str], depth: int = 1000) -> list[tuple[str, str]]:
        """allow maps each permitted turn to its interview. A turn scores as its best piece."""
        score = self.vec @ next(iter(self.model.query_embed(query)))
        out: dict[str, str] = {}
        for k in (-score).argsort():
            t = self.turns[k]
            if t in allow and t not in out:
                out[t] = allow[t]
                if len(out) == depth:
                    break
        return list(out.items())


def fuse(*lists: list[tuple[str, str]], k: int = 60) -> list[tuple[str, str]]:
    """Combine rankings by position (reciprocal rank fusion), so scores on different scales never need comparing."""
    score, where = {}, {}
    for rows in lists:
        for n, (t, i) in enumerate(rows, 1):
            score[t] = score.get(t, 0) + 1 / (k + n)
            where[t] = i
    return [(t, where[t]) for t in sorted(score, key=lambda t: (-score[t], t))]
