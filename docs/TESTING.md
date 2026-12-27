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
| Exact quotes | 200 real passages pass; the same passages with one word changed are refused |
| Search | Filters, phrases, odd input, context order, and a limit per interview |
| Question set | Every test question points to an interviewee's turn, and keyword search finds at least 33 of 44 |
| Asking | With a pretend AI: false IDs, typed quotes, hidden instructions and broken replies never reach the screen; interviewer speech is never evidence |
| Subculture of violence | Wolfgang's answer is evidence and credited to him; Adler's question is not used |
| Wrong label | The answer printed under "Freda" appears in search as in doubt, and Ask lists it without using it |
| Local app | Refuses other computers and other websites; no switch from local to outside AI; a key is never returned |
| Label forms | Each printed style is read correctly, on made-up text |

## Results

| Date | Computer | Result |
|---|---|---|
| 2026-12-27 | Cloud workspace, Linux, Python 3.14 | 25 passed |
| 2026-12-27 | Scott's Windows laptop (ASUS ProArt PX13), Python 3.12.16 | 25 passed; build took 5.4 seconds; QA report, flags and inventory identical to the cloud copies |
| 2026-12-27 | Cloud workspace, with class review added | 32 passed; packet C01 completed, saved and reloaded in Chromium |
| 2026-12-27 | Same Windows laptop, with class review added | 32 passed; a browser-saved file read through `Class review.cmd` (option 2 only; the menu and option 3 were not run by hand) |
| 2026-12-27 | Cloud workspace, Phase 2 | 73 passed; `review-2` packet C01 completed and saved in Chromium, then read back |
| 2026-12-27 | Same Windows laptop, Phase 2 | 73 passed; one search took 0.4 seconds from a cold start; `Class review.cmd` read both assignments (menu not run by hand) |
| 2026-12-27 | Cloud workspace, Phase 3 | 110 passed; search, quote copying, a full question, the class screen and phone width checked in Chromium |
| 2026-12-27 | Same Windows laptop, Phase 3 | 109 passed, before one test was added; `Start Explorer.cmd` opened the app in 2 seconds with setup already done. Its first-time setup has not been run from nothing |

The search comparison, including search by meaning, ran in the cloud workspace and not on Scott's computers. Building the meaning index took 10 minutes there on two processors.

**Local AI.** Nothing has been run on Scott's RTX computer, and qwen3:14b has not been run at all. In the cloud workspace only, a much smaller model (qwen3:1.7b, two processors, no graphics card) was used to try the connection. It credited Wolfgang's words to Gerhard Mueller, and the rules flagged that. It also gave an unrelated claim to a question the transcripts do not answer. This says nothing about the quality or speed of the intended model.
