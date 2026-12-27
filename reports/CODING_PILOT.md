# Systematic analysis: pilot version 1

**AI coding. Not yet validated against human coding.**

Run `pilot-v1-20261227-1342-41e9`. Model qwen3:14b (local, digest bdbd181c33f2), prompt code-1, source commit `72f5b65d83ad7080e012f2e3fc302d48a18c701b`.
Scope: 5 interviews chosen at random (seed 2027): alexrpiquero, danglaser, davidweisburd, leonradzinowicz, robertbursik. Eligible: interviewee turns of 20 or more words, not recitals or award readings, speaker not in doubt.
Started 2026-12-27T18:42:14+00:00, finished 2026-12-27T18:45:14+00:00.

Counts come from ordinary code. "Present" means the AI marked the code and pointed to sentences, which are shown in `results.csv` exactly as in the source.

| Code | Present | Absent | Uncertain | Failed | Not processed | Out of (turns) | Interviews with it present |
|---|---|---|---|---|---|---|---|
| school: Names a school attended | 23 of 130 (18%) | 107 | 0 | 0 | 0 | 130 | 5 of 5 |
| mentor: Names a mentor or influence | 46 of 130 (35%) | 81 | 3 | 0 | 0 | 130 | 5 of 5 |
| career: Gives career advice | 58 of 130 (45%) | 72 | 0 | 0 | 0 | 130 | 5 of 5 |

**Speed.** 130 turns coded, 1.34 seconds per turn on average, 2.9 minutes in all.

**Human decisions.** None yet for this codebook version.
Human decisions come from class coding approved with `explorer class adopt`. They are in `coding_decisions.csv` in the collection folder and are never changed by an AI run.

## Spot check by the assistant (to be replaced by student coding)

Six "present" calls per code, chosen at random (seed 3). These are the assistant's reading, not a measurement.

| Code | Clearly right | Borderline | Wrong | Typical mistake |
|---|---|---|---|---|
| school | 2 (Glaser t0010, Radzinowicz t0008) | 1 (Radzinowicz t0024: countries, not schools) | 3 | A job interview, a center run by a college, someone else's university |
| mentor | 2 (Radzinowicz t0030, Bursik t0018) | 2 (a course with Burgess; advice from a friend's relative) | 2 | A person only mentioned, or a phrase someone coined |
| career | 4 (Piquero t0070, Weisburd t0014, t0060, t0064) | 1 (Weisburd t0054: an argument for experiments) | 1 | A story about helping a colleague |

Full results: `data/ohcp/coding/pilot-v1-20261227-1342-41e9/results.csv` on the RTX computer (not committed; rebuild with `explorer code run`).
