# Requirements

Condensed from the Master Build Prompt, version 3. If the two differ, the prompt wins.

| # | Requirement | How it is checked | Status |
|---|---|---|---|
| 1 | Evidence first. The model picks passage IDs; software shows the text. The model never types a displayed quote. | `test_quotes.py`; Phase 3 tests | Software half working; model half in Phase 3 |
| 2 | Every displayed quote matches its source exactly, allowing only spacing and curly quotes. Failures are blocked and reported. | `test_quotes.py` | Working |
| 3 | Keep the speaker's own terms for amounts, causes and certainty. A second pass flags overstatement for a person to judge and is never called "verified". | Phase 3 tests | Planned |
| 4 | Always show the speaker. Interviewer speech is never credited to an interviewee. | `test_corpus.py` | Working; 11 labels await review |
| 5 | Three modes: Find evidence, Ask and summarize, Systematic analysis. Only the last reports frequencies, over every eligible unit. | Phase 3 and 4 tests | Find evidence works from the command line; the rest planned |
| 6 | Counts come from ordinary code, with denominators, and click through to evidence. | Phase 4 tests | Planned |
| 7 | Basic, Local AI and Connected AI settings. Connected is opt-in with no hidden fallback. Response times are measured. | Phase 3 tests | Planned |
| 8 | No accounts, subscriptions or tracking. Works offline once installed. | Phase 7 check | Planned |
| 9 | Source version and stable IDs on everything. | `test_corpus.py` | Working |
| 10 | AI coding is reviewable, reversible and versioned. Human decisions are never silently overwritten. | Phase 4 tests | Data model ready |
| 11 | A release filter Scott approves runs before any public page, index or download. AI use is disclosed. | `test_corpus.py` | Filter proposed; public build blocked |
| 12 | Transcript text is data, never instructions. | Adversarial tests | Planned |
| 13 | Coders appear as C01, C02. The name key stays on the lead's computer. | `.gitignore`, Phase 4 tests | Ignore rule in place |
| 14 | The core never names a collection. | `test_core_never_mentions_this_collection` | Working |
| 15 | The source is never modified. | File fingerprints in `source.lock.json` | Working |
| 16 | Manual checking is designed as student work, with submitted evidence, and approved answers and categories improve the tool. | `test_classwork.py` | Working for transcript review and search judging |
