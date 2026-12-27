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
| Class review | Packets, returned files, a simulated class of 25, agreement figures and approved answers |
| Label forms | Each printed style is read correctly, on made-up text |

## Results

| Date | Computer | Result |
|---|---|---|
| 2026-12-27 | Cloud workspace, Linux, Python 3.14 | 25 passed |
| 2026-12-27 | Scott's Windows laptop (ASUS ProArt PX13), Python 3.12.16 | 25 passed; build took 5.4 seconds; QA report, flags and inventory identical to the cloud copies |
| 2026-12-27 | Cloud workspace, with class review added | 32 passed; packet C01 completed, saved and reloaded in Chromium |
| 2026-12-27 | Same Windows laptop, with class review added | 32 passed; a browser-saved file read through `Class review.cmd` (option 2 only; the menu and option 3 were not run by hand) |

Local-model tests: none run yet.
