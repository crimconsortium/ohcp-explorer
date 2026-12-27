# Architecture

```
source repository (fixed version)
   -> fetch      download and check every file's fingerprint
   -> parse      split into speaker turns with exact positions
   -> speakers   who each label refers to, and their role
   -> qa         flags, never changes
   -> SQLite     one local database file
        -> search, ask, coding            (Phases 2 to 4)
        -> release filter -> public site  (Phase 6)
```

**Core and collection.** `src/explorer/` works for any collection. `collections/ohcp/` holds everything about this one: version, label rules, notes, aliases and release decisions.

| File | Job |
|---|---|
| `source.py` | Download the fixed version and compare fingerprints |
| `parse.py` | Split text into segments that rebuild the file exactly |
| `speakers.py` | Match labels to people using page metadata, then written rules |
| `build.py` | Fill the database; look up a turn from the source file |
| `qa.py` | Raise flags with a type, priority and reason |
| `release.py` | Decide publish, notice or withhold; block unapproved builds |
| `report.py` | Write the inventory and reports |
| `schema.sql` | All tables, including those later phases will fill |

**Stable IDs.** `ohcp:marvinwolfgang:t0062` is collection, page and turn number. `turn_index.csv` stores a fingerprint of every turn. If a code change would move an ID, a test fails.

**Technology.** Python 3.11 or later and SQLite. Nothing else is needed so far. Planned: SQLite's built-in text search, FastAPI for the local screen, Ollama for local AI, Pagefind for the public site.
