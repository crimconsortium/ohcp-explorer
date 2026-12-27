# Testing

Run `pytest`. The first run downloads the source.

| Test | Promise |
|---|---|
| Every file rebuilt | All 144 transcripts are rebuilt character for character |
| Every ID | Each turn ID returns the exact source text |
| IDs fixed | No ID has moved since the saved index |
| Nothing missed | Every file is listed; no paragraph lacks a speaker |
| Wolfgang | The answer labeled "Freda" is flagged and left unchanged |
| Missing colons | Martin Schwartz's answers are credited to him |
| Joint interview | Stored once, with two interviewees |
| Word counts | Close to the published count for each of 146 recordings |
| Release | Public building is blocked without approval |
| Core | No collection name appears in the core code |
| Label forms | Each printed style is read correctly, on made-up text |

## Results

| Date | Computer | Result |
|---|---|---|
| 2026-12-27 | Cloud workspace, Linux, Python 3.14 | 25 passed |

Local-model tests: none run yet.
