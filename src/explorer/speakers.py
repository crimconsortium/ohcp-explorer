"""Work out who each printed label refers to, and say how sure that is."""
from __future__ import annotations
import re
import tomllib
import unicodedata

from .config import Collection


def fold(s: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9 ]", " ", s.lower().replace("-", " ")).strip()


class Resolver:
    def __init__(self, col: Collection):
        sp = col.cfg["speakers"]
        self.titles = set(sp["titles"])
        self.interviewer = [re.compile(p) for p in sp["interviewer_labels"]]
        self.other = [re.compile(p) for p in sp["other_labels"]]
        path = col.dir / "speakers.toml"
        extra = tomllib.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
        self.rules = extra.get("rule", [])
        self.nick = {}
        for a, b in extra.get("nicknames", []):
            self.nick.setdefault(fold(a), {fold(a)}).add(fold(b))
            self.nick.setdefault(fold(b), {fold(b)}).add(fold(a))

    def tokens(self, name: str) -> list[str]:
        toks = [t for t in fold(name).split() if t not in self.titles and t not in ("ii", "jr")]
        return [t for t in toks if len(t) > 1] or toks

    def same(self, label: str, name: str) -> bool:
        """True when every word of the shorter name is in the longer one, allowing listed nicknames."""
        a, b = self.tokens(label), self.tokens(name)
        if not a or not b:
            return False
        short, long = (a, b) if len(a) <= len(b) else (b, a)
        pool = set(long)
        return all(self.nick.get(t, {t}) & pool or t in pool for t in short)

    def resolve(self, slug: str, label: str, people: list[tuple[str, str]]) -> dict:
        """people: (name, role) from the page metadata."""
        clean = re.sub(r"^\[[\d:]+\]\s*", "", label).strip()
        uncertain = clean.startswith("?")
        clean = clean.strip("?: ")
        out = {"person": None, "role": "unresolved", "method": "none", "uncertain": uncertain}
        exact = [r for r in self.rules if r["page"] in (slug, "*") and r["label"] == clean]
        if exact:
            return out | {"person": exact[0]["person"], "role": exact[0]["role"], "method": "rule"}
        hits = {(n, r) for n, r in people if self.same(clean, n)}
        if len(hits) == 1:
            n, r = hits.pop()
            return out | {"person": n, "role": r, "method": "metadata"}
        if hits:
            return out | {"method": "ambiguous"}
        wild = [r for r in self.rules if r["page"] == slug and r["label"] == "*"]
        if wild:
            return out | {"person": wild[0]["person"], "role": wild[0]["role"], "method": "rule"}
        low = clean.lower()
        if any(p.match(low) for p in self.interviewer):
            names = {n for n, r in people if r == "interviewer"}
            return out | {"person": names.pop() if len(names) == 1 and low == "interviewer" else None,
                          "role": "interviewer", "method": "generic_label"}
        if any(p.match(low) for p in self.other):
            return out | {"role": "other", "method": "generic_label"}
        return out
