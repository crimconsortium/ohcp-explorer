# Architecture

```
source repository (fixed version)
   -> fetch      download and check every file's fingerprint
   -> parse      split into speaker turns with exact positions
   -> speakers   who each label refers to, and their role
   -> qa         flags, never changes
   -> SQLite     one local database file
        -> search, exact quotes
        -> ask -> local app in the browser
        -> coding                         (Phase 4)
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
| `search.py` | Keyword search, filters, surrounding turns |
| `semantic.py` | Optional search by meaning, on this computer |
| `quotes.py` | Show a quote only when it is exactly in the source |
| `ask.py` | Choose passages, check the AI's reply, look up its evidence |
| `models.py` | Talk to an AI on this computer, or to one the user connects |
| `app.py`, `web/` | The local app. It answers only to this computer and loads nothing from outside |
| `evaluate.py` | Compare searches; choose passages for students to judge |
| `classwork.py` | Student packets, returned files, approved answers |
| `report.py` | Write the inventory and reports |
| `schema.sql` | All tables, including those later phases will fill |
| `site.py`, `templates/site*` | The public site: pages, search in the browser, the CSV download and the research brief (`site-brief*.js`). The brief is written only when the collection's `site.toml` has a `[brief]` table; it counts and draws in the visitor's browser and sends nothing anywhere |

**Stable IDs.** `ohcp:marvinwolfgang:t0062` is collection, page and turn number. `turn_index.csv` stores a fingerprint of every turn. If a code change would move an ID, a test fails.

**Technology.** Python 3.11 or later and SQLite. Nothing else is needed so far. Keyword search uses SQLite's own text index. Search by meaning is an optional add-on (`fastembed`, `numpy` and a small open model). Planned: FastAPI for the local screen, Ollama for local AI, Pagefind for the public site.
