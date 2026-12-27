# Requirements

Condensed from the Master Build Prompt, version 3. If the two differ, the prompt wins.

| # | Requirement | How it is checked | Status |
|---|---|---|---|
| 1 | Evidence first. The model picks passage IDs; software shows the text. The model never types a displayed quote. | `test_quotes.py`, `test_ask.py` | Working |
| 2 | Every displayed quote matches its source exactly, allowing only spacing and curly quotes. Failures are blocked and reported. | `test_quotes.py` | Working |
| 3 | Keep the speaker's own terms for amounts, causes and certainty. A second pass flags overstatement for a person to judge and is never called "verified". | `test_ask.py` | Built: plain rules plus a second AI pass. How much they miss is not measured |
| 4 | Always show the speaker. Interviewer speech is never credited to an interviewee. | `test_corpus.py`, `test_ask.py` | Working; 11 labels await review |
| 5 | Three modes: Find evidence, Ask and summarize, Systematic analysis. Only the last reports frequencies, over every eligible unit. | `test_ask.py`; Phase 4 tests | All three working; a Systematic analysis run starts from the command line and its results are in the app |
| 6 | Counts come from ordinary code, with denominators, and click through to evidence. | `test_coding.py` | Working: each count in the app opens the passages behind it |
| 7 | Basic, Local AI and Connected AI settings. Connected is opt-in with no hidden fallback. Response times are measured. | `test_ask.py`, `test_app.py` | Built. Local AI tried once with qwen3:14b on the RTX computer: 47 seconds. Connected AI tested only for its safeguards |
| 8 | No accounts, subscriptions or tracking. Works offline once installed. | `test_offline.py` | Working: search and the app run with the internet blocked; no page loads outside files |
| 9 | Source version and stable IDs on everything. | `test_corpus.py` | Working |
| 10 | AI coding is reviewable, reversible and versioned. Human decisions are never silently overwritten. | `test_coding.py` | Working: runs are versioned and kept apart; decisions only grow |
| 11 | A release filter Scott approves runs before any public page, index or download. AI use is disclosed. | `test_corpus.py`, `test_site.py` | Working: filter approved by Scott for the beta; the site cannot build without it |
| 12 | Transcript text is data, never instructions. | `test_ask.py` | Working: instructions in a transcript cannot put unsupported text on the screen |
| 13 | Coders appear as C01, C02. The name key stays on the lead's computer. | `.gitignore`, `test_coding.py` | Working: coding packets use C01 codes only |
| 14 | The core never names a collection. | `test_core_never_mentions_this_collection` | Working |
| 15 | The source is never modified. | File fingerprints in `source.lock.json` | Working |
| 16 | Manual checking is designed as student work, with submitted evidence, and approved answers and categories improve the tool. | `test_classwork.py` | Working for transcript review and search judging |
