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
| Research brief | The page is built only when the collection asks for one; its wording comes from `site.toml`; its code names no collection, loads nothing from elsewhere and keeps nothing. Run with Node, its totals and its split by interview match a second count written in Python, on the real passages for four words (the passages are picked by a plain text match, not by the site's search). Made-up passages test names, titles, places, long lists, short words, a final s, accents, two names searched together, renamed and joined rows, and headlines that must not overstate a share. Skipped when Node is not installed |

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

**Fuller Ask trial, qwen3:14b, RTX computer, 2026-12-27.** Five questions, one of them unanswerable, plus two re-runs for timing. Full replies are in `reports/ask_trial_2026-12-27/`. Judgments below are the assistant's reading and should go to students.

| # | Question | Seconds (answer + check) | Result |
|---|---|---|---|
| 1 | Where did Travis Hirschi go to school? | 3.8 | Said no answer. Wrong: his opening turn (t0001) says "I did my undergraduate work at the University of Utah". Search ranked his one-word turns ("Yes?", "Yes.") first, so the model never saw it |
| 2 | What do interviewees suggest for success in a criminology career? | 8.2 | 7 claims from 5 people. Five match. "Strong motivation" adds "strong" (unflagged). Zahn's quote is about the success of the discipline, not a career (off the point; the claim says so) |
| 3 | What did Freda Adler say about women and crime? | 4.9 | 4 claims, all hers. One turns "we were seeing" into "are coming" (tense, unflagged). The turn with a doubtful "Freda" label was listed and left out, as designed |
| 4 | How did Joan Petersilia's work influence policy on probation and parole? | 1.5 | Said no answer. Too cautious: she says agencies across California "will have known of my work" (t0026), but that passage was not among the 12 read |
| 5 | What did interviewees say about cryptocurrency and blockchain fraud? (unanswerable) | 2.1 | Correctly said no answer. No claim invented |

**Speed.** Once loaded, answers took 1.5 to 8.6 seconds. After unloading the model, the next question took 3.9 seconds, so reloading costs about 2 seconds. The very first question of the day took 46.7 seconds; the cause was not measured.

**Same question, different answer.** The Wolfgang question asked again gave 8 claims instead of 6, with four notes instead of two, although the settings ask for fixed output (temperature 0, seed 1). Answers should not be treated as repeatable.

**Tally across all six answered runs.** 29 claims. No quote was typed by the model, every quote matched its source, and no interviewer was credited. The rules or the second check flagged the clearest overstatements; small rewordings got through.

**Coding speed, qwen3:14b, RTX computer, 2026-12-27.** Script: `reports/ask_trial_2026-12-27/coding_speed.py`. 40 random interviewee turns of 20 or more words (seed 20261227), three trial codes per request, answer only present, absent or uncertain. Mean 0.57 seconds per turn, median 0.45, longest 3.88; 3.2 seconds per 1,000 words. At that rate the 4,883 eligible turns (986,914 words) would take about 0.9 hours. This measures speed only: the answers were not checked, and real coding also picks evidence passages, which will be slower.

**Phase 4 pilot, RTX computer, 2026-12-27.** `pytest`: 119 passed, including 9 new coding tests (published worked examples for kappa, 0.4, and Krippendorff's alpha, 0.743; a pretend AI that fails, gives sentences that do not exist and claims codes without evidence; a hand count; a long turn in pieces; and a simulated class of 25 coding, reported, adopted, overruled and re-run). The AI run on 5 random interviews (seed 2027) coded 130 eligible turns for 3 codes in 2.9 minutes, 1.34 seconds per turn, none failed. Results and a spot check: `reports/CODING_PILOT.md`. A student coding packet was opened in Firefox and looked right.

**Ask over all test questions, qwen3:14b, RTX computer, 2026-12-27.** The 44 questions in `questions.csv` plus 4 new ones took 3.5 minutes, 1 to 10 seconds each. 41 got claims; 7 got none, including 2 of the 4 new questions, which the transcripts cannot answer (Hirschi's pets, Blumstein on the 2020 election). A question about online harassment got 8 claims that were mostly about news media or harassment in general: real quotes, beside the point. Together with the earlier trial, 54 questions gave 157 claims resting on one turn each, 65 of them flagged by the checks. These became the student assignment `review-3`, which will measure how well the checks work.

**Systematic analysis screen, 2026-12-27.** Opened in headless Chromium on the RTX computer at desktop and phone widths: counts table, a count opened to its 23 passages, and a passage expanded to its neighbors. No page errors. The menu scrolls sideways on a phone.

**Phase 5, evaluation by a different model, RTX computer, 2026-12-27.** phi4:14b (Microsoft) reviewed qwen3:14b (Alibaba). It reviewed all 162 saved Ask claims in 49 seconds and coded the 130 pilot turns in 2.4 minutes. Results: `reports/EVALUATION.md`. Agreement with Ask's checks was low (kappa 0.12 with any check, 0.33 with qwen3's own second look). On coding, the two models agreed with kappa 0.54 (schooling), 0.75 (mentors) and 0.76 (career advice). The assistant's spot check of the reviewer found it both catching real misses and raising many false alarms.

**Public beta site, RTX computer, 2026-12-27.** `pytest`: 125 passed (three new site tests: nothing builds without an approved release filter; held-back passages appear in no page and no search record; transcript text cannot become page code). `explorer site build`: 143 interview pages, 14,355 passages shown, 155 with a note, 62 held back. The site's own search, run in headless Chromium on the 44 test questions: a known answer in the first ten for 32 (test set 16 of 22, average reciprocal rank 0.55; tuning set 16 of 22, 0.46). Pagefind's built-in page search, tried first, found 1 to 3. Screens checked at 1280 and 375 pixels wide: home, results, an interview page opened at a passage, a page with held-back passages, the list of interviews; no browser errors.

**Release candidate 1.0.0rc1, RTX computer, 2026-12-27.** `pytest`: 127 passed in 83 seconds, including two offline tests (search and the app work with the internet blocked; no page loads outside files). `Start Explorer.sh` on a fresh copy of the repository: set up, downloaded and verified the transcripts, built the database (144 interviews, 14,572 turns) and answered at the app's address in 20 seconds. Not run: `Start Explorer.cmd` setup from nothing on Windows, and macOS.

**Publish everything, RTX computer, 2026-12-27.** `pytest`: 128 passed. `explorer site build`: 14,396 passages shown, 176 with a note, 0 held back. The hold-back tests now run on a saved copy of the earlier, stricter rule.

**Search repair and download, cloud computer, 2026-12-27.** Every check opened a fresh page, because a page that has already searched hides missing index files. On the 44 test questions a known answer was in the first ten for 34 (32 before): tuning set 18 of 22, average reciprocal rank 0.52 (16 and 0.46 before); test set 16 of 22, 0.51 (16 and 0.55 before). For a sample of 133 words, no passage holding the exact word was missed. Of the 24,314 distinct words in the searchable passages, 6 number fragments (such as "3rds") are wrongly reported as not found. Quoted phrases, alone and with other words, returned exactly the passages that hold them in five searches. Downloads matched the count on screen and the database text. Remaining: one question (Q42) gives slightly different results on a fresh page and a used one, because of loosely related longer words.

**Release 1.1.0, cloud computer, 2026-12-27.** Run after combining the search repair with version 1.0.0 and its corrected transcripts (`cec81acc3fb9`). `pytest`: 140 passed in 142 seconds. The 44 test questions gave the same results as in the entry above: 34 with a known answer in the first ten. Downloads matched the count on screen for four searches at 1280 and 375 pixels wide, with no browser errors. Not run: the launchers, Windows and macOS.

**Research brief, cloud computer, 2026-12-27.** `pytest`: 149 passed in 161 seconds. On a local build of the site, in Chromium: "scott" gave 38 mentions in 27 passages, with 41 results left out as matching only the speaker's name, the same figures as the brief Scott made by hand; the picture was 2,160 by 2,700 pixels and saved. Also tried: Wolfgang, Sutherland, Chicago, mentor, drug courts, "broken windows", Williams, a word found nowhere and an empty search; at 375 pixels wide and in dark mode. No page error and no sideways scrolling. The search page's download still worked. Testing found and fixed one fault: "Williams" had counted every "William" (decision 59). A review of the code by a second AI model, which also ran the site's own search in Node, found more, now fixed and tested: two names searched together were treated as one person; renamed and joined rows were not recorded in the note; a headline could say "All" for 199 of 200; and the picture could be saved a moment before it had been redrawn. A third AI model then tried to break the page in a browser. Its findings, now fixed: "José" counted nothing where the search finds "Jose"; "Berkeley" was called a person; leaving out every row drew an empty picture under a false headline; the Back button skipped a search made on the brief page; "a O'Malley". It could not inject a script through the search or any box, and its hand counts for "scott", "self-control" and "Williams" matched. Left as they are: small tap targets in the site's menu, and the second finding naming only the two largest kinds of speaker. Not tested: a real phone, Safari and Firefox.
