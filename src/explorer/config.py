"""Load a collection folder. The core never hard-codes any one collection."""
from __future__ import annotations
import csv
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


class Collection:
    def __init__(self, name: str = "ohcp", root: Path | None = None):
        self.root = Path(root or ROOT)
        self.dir = self.root / "collections" / name
        self.cfg = tomllib.loads((self.dir / "config.toml").read_text(encoding="utf-8"))
        self.id = self.cfg["id"]
        self.commit = self.cfg["source"]["commit"]
        self.data = self.root / "data" / name
        self.source = self.data / "source" / self.commit
        self.db_path = self.data / f"{name}.sqlite3"
        self.lock = self.dir / "source.lock.json"
        self.reports = self.root / "reports"

    def approved_aliases(self) -> list[dict]:
        path = self.dir / "name_aliases.csv"
        if not path.exists():
            return []
        with path.open(encoding="utf-8", newline="") as f:
            return [r for r in csv.DictReader(f) if r.get("approved_by")]
