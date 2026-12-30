# Handoff

**Where things stand.** Phases 0 to 7 are built; versions 1.0.0 and 1.1.0 were released on 2026-12-27 (RELEASE_CHECKLIST.md lists what is still untested). Phase 6, the public beta site, is live at ohcpexplorer.crimconsortium.com from the public repository `crimconsortium/ohcp-explorer-site` (built pages only, decision 46); this source repository is public (decision 53). Phase 4 lacks only the optional REFI-QDA export. Phase 5's figures wait on student judgments. Four class assignments (`review-1`, `review-2`, `review-3`, `coding-1`) and a public-site exercise are ready; none holds up the build.

**Standing rule:** make teaching materials at every step students can learn from, at the same time as the step (list in `docs/teaching/README.md`). **Standing rule:** design manual checking as work for graduate students. Make a packet, collect evidence of the work, and feed approved answers and student categories back into the tool. Scott approves; he does not do the checking.

**Waiting on Scott**
1. ~~Approval to tag the release `v1.0.0`~~ (approved 2026-12-27, decision 54).
2. Credit readings at each phase report.

**Coordination (2026-12-30).** The OHCP Data Manager session is planning, with Scott, one optional OHCP sign-in shared across the tools, by a code sent by email: no ORCID, no passwords (Scott, 2026-12-30). That session designs it; Explorer builds none. When it is added, the "No accounts" wording in `collections/ohcp/site.toml` needs changing; the Data Manager will say when. Explorer builds no account system. Reading and searching stay open without an account; if the shared sign-on later handles suggestions or codes, "Report a problem" (decision 38) and class packets should use the same route, keeping C01-style anonymity. Recorder names follow that session's rules; Explorer shows none.

**Waiting on students:** returned files for `review-1`, `review-2`, `review-3` and `coding-1`. See `CLASS_GUIDE.md`.

**When decisions arrive**
1. Speaker, release and name answers go through `explorer class adopt`, which records them with his name and date.
2. The printed label and text never change.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` `explorer evaluate` and `pytest`.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; never commit student codes, names or returned files.

**Deploying a new build:** `explorer site build`, then copy `data/ohcp/site` into a clone of `crimconsortium/ohcp-explorer-site` (replace everything but `.git`), commit and push; GitHub Pages republishes.

**Next.** Work through RELEASE_CHECKLIST.md with Scott, one decision at a time. When `review-3` and `coding-1` come back, rerun `explorer review report`.

**Public site:** `explorer site build` (needs Node for the search index; `--no-index` skips it), then `python3 -m http.server 8801 -d data/ohcp/site`. Wording lives in `collections/ohcp/site.toml`.

**Research brief:** `brief/?q=word` on the public site (decisions 58 and 59). The generator writes it only when `site.toml` has a `[brief]` table. The page runs the search itself (`site-brief.js`, using `rank` and `table` from `search.js`), counts (`site-brief-count.js`) and draws (`site-brief-draw.js`); none of it touches the transcripts. `tests/brief_count.mjs` runs the counting outside a browser.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. For search by meaning: `pip install -e ".[meaning]"`, `explorer meaning`, then `explorer evaluate`. If a parser change is intended, review it, then run `explorer build --write-index`.

**Following the dataset (decision 61):** `crimconsortium/criminologystories` is the master. Its workflow `Keep every copy in step` runs on each change and once a day. It runs `explorer sync check | dataset | explorer` from this repository's `main`, so a fault pushed to `main` here can stop the updates: run `pytest` first. Always `git pull` before editing, because the workflow commits here too. Never edit `turn_index.csv`, `passage_changes.csv` or `versions.csv` by hand. A held transcript is let through by running the workflow by hand with its page name in the accept box.

**Watching the old site:** Scott's RTX computer looks at criminologystories.com daily at 6:30 (systemd timer `ohcp-follow.timer`, folder `~/.local/share/ohcp-follow`, set up by `follow/install.sh`). It reports pages edited there and copies nothing. `explorer follow --accept PAGE` stops a report. When the domain moves to the new site, set `watch_old_site = false` in `config.toml` and turn the timer off.

**Credit:** `explorer class adopt` notes privately which codes worked on approved items; `explorer credit publish` names students who said yes; `explorer credit add` credits anyone else. See `docs/teaching/CREDIT_CHOICE.md`.

**Coding:** `explorer code freeze`, `explorer code run`, `explorer code report`, `explorer code packets`. AI runs live in `data/ohcp/coding.sqlite3`; human decisions in `collections/ohcp/coding_decisions.csv`.

**Evaluation:** `explorer review claims --model phi4:14b`; `explorer code run --codebook pilot --same-turns RUN --model phi4:14b`; `explorer review report --runs RUN_A RUN_B`.
