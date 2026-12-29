"""The dataset's abstracts and keywords, read as they are. Explorer keeps no list of its own."""
from __future__ import annotations
import csv

from .config import Collection

TABLES = ("videos_csv", "other_recordings_csv", "interviews_csv", "abstracts_csv", "keywords_csv", "keyword_list_csv")


def tables(col: Collection) -> dict[str, str]:
    """The dataset files this collection uses, apart from the transcripts themselves."""
    return {k: col.cfg["source"][k] for k in TABLES if k in col.cfg["source"]}


def split_keywords(s: str) -> list[str]:
    return [k.strip() for k in s.split(";") if k.strip()]


def catalog(col: Collection) -> dict:
    """Each page's abstract, keywords and subject areas. Empty for a collection whose dataset has none."""
    t = tables(col)
    if "keywords_csv" not in t:
        return {"pages": {}, "subjects": []}
    read = lambda k: list(csv.DictReader((col.source / t[k]).open(encoding="utf-8-sig", newline="")))
    names = set(col.cfg.get("catalog", {}).get("name_groups", []))
    subject = {r["Keyword"].strip(): r["Subject"].strip() for r in read("keyword_list_csv") if r["Subject code"].strip() not in names}
    text = {r["Slug"].strip(): " ".join(r["Abstract"].split()) for r in read("abstracts_csv")}
    pages = {}
    for r in read("keywords_csv"):
        ks = split_keywords(r["Keywords"])
        pages[r["Slug"].strip()] = {"abstract": text.get(r["Slug"].strip(), ""), "keywords": ks, "subjects": sorted({subject[k] for k in ks if subject.get(k)})}
    return {"pages": pages, "subjects": sorted({s for p in pages.values() for s in p["subjects"]})}
