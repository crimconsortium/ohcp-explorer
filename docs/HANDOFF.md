# Handoff

**Where things stand.** Phases 0 to 3 are built, and the Phase 4 pilot (manifest coding) is built and tested. Phase 3 was tried once with qwen3:14b on Scott's RTX computer, which runs Ubuntu 24.04, not Windows (TESTING.md). Two class assignments are ready: `review-1` (transcripts) and `review-2` (search). Neither holds up the build.

**Standing rule:** make teaching materials at every step students can learn from, at the same time as the step (list in `docs/teaching/README.md`). **Standing rule:** design manual checking as work for graduate students. Make a packet, collect evidence of the work, and feed approved answers and student categories back into the tool. Scott approves; he does not do the checking.

**Waiting on Scott**
1. Read the usage page after the first local AI test (his "before" figure: 2,142 used) and confirm which credits the work draws on.

**Waiting on students:** returned files for `review-1`, `review-2`, `review-3` and `coding-1`. See `CLASS_GUIDE.md`.

**When decisions arrive**
1. Speaker, release and name answers go through `explorer class adopt`, which records them with his name and date.
2. The printed label and text never change.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` `explorer evaluate` and `pytest`.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; keep the repository private until he approves.

**Next.** Scott reviews the pilot codebook definitions (decision 23); then a third assignment, `coding-1`, from the pilot run. Remaining Phase 4 work: an app screen for Systematic analysis. Then Phase 5 (evaluation), which needs a different model to review the checks.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. For search by meaning: `pip install -e ".[meaning]"`, `explorer meaning`, then `explorer evaluate`. If a parser change is intended, review it, then run `explorer build --write-index`.

**Coding:** `explorer code freeze`, `explorer code run`, `explorer code report`, `explorer code packets`. AI runs live in `data/ohcp/coding.sqlite3`; human decisions in `collections/ohcp/coding_decisions.csv`.
