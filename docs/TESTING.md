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
| 2026-12-27 | Scott's RTX computer: Ubuntu 24.04.4, AMD Ryzen 7 7700X, 30 GB memory, NVIDIA RTX 5070 Ti (16 GB, driver 580.196.07), Python 3.12.3, Ollama 0.32.5 | 110 passed in 37 seconds; fetch verified the source commit; build gave 144 interviews and 14,572 turns |

The search comparison, including search by meaning, ran in the cloud workspace and not on Scott's computers. Building the meaning index took 10 minutes there on two processors.

**Local AI.** First run of qwen3:14b, on Scott's RTX computer, 2026-12-27. While it answered, `ollama ps` showed `100% GPU`, so the November problem of running on the processor did not recur.

Question: "What did Marvin Wolfgang say about the subculture of violence?" Command: `explorer ask "..." --model qwen3:14b`. Times: search 0.01 s, answer 45.16 s, wording check 1.53 s, total 46.71 s. The model read 12 passages (2,343 words, one shortened) from 8 interviews, out of 422 matching turns in 99 interviews; 4,975 tokens (word pieces) in, 263 out.

It made six claims. Every quote was shown by the software from the source, all credited to Marvin Wolfgang, none to an interviewer. My own reading, to be checked by students:
1. "Began to think about the subculture of violence after the end of his first book" (Ferracuti t0026). He says the end of the book, meaning its closing pages, prompted the idea. Slightly reworded; no note. Arguably a misreading.
2. Values where violence is a ready resort (Wolfgang t0012). Matches.
3. Violence as a way of life with no guilt (Wolfgang t0012). Matches.
4. Children who grow up with violence are "more likely" to be violent (t0012). The passage does not say "more likely". Flagged by the wording check, correctly.
5. The subculture of violence is "a major topic in criminology" (Ferracuti t0026). Not what the passage says. Flagged as too strong, correctly.
6. The book he feels most strongly about (Wolfgang t0054). Matches.

So three of six matched, two overstatements were caught, and one small rewording was not. One question says little about quality; a student judging packet is the way to measure it.

Earlier, in the cloud workspace only, a much smaller model (qwen3:1.7b, no graphics card) credited Wolfgang's words to Gerhard Mueller, which the rules flagged, and gave an unrelated claim to an unanswerable question.
