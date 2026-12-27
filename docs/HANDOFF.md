# Handoff

**Where things stand.** Phases 0 to 3 are built. Phase 3 has not been tried with qwen3:14b on Scott's RTX computer. Two class assignments are ready: `review-1` (transcripts) and `review-2` (search). Neither holds up the build.

**Standing rule:** design manual checking as work for graduate students. Make a packet, collect evidence of the work, and feed approved answers and student categories back into the tool. Scott approves; he does not do the checking.

**Waiting on Scott**
1. Connect the computer with the RTX card.
2. After the first local AI test there, confirm on the usage page which credits the work draws on.

**Waiting on students:** returned files for `review-1` and `review-2`. See `CLASS_GUIDE.md`.

**When decisions arrive**
1. Speaker, release and name answers go through `explorer class adopt`, which records them with his name and date.
2. The printed label and text never change.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` `explorer evaluate` and `pytest`.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; keep the repository private until he approves.

**Next.** Test `explorer ask` with qwen3:14b on the RTX computer and record answers and times. Then hold: Phase 4 needs a one-page coding plan with measured speed, and Scott's approval. Consider a third student packet for judging AI answers, once there are real ones.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. For search by meaning: `pip install -e ".[meaning]"`, `explorer meaning`, then `explorer evaluate`. If a parser change is intended, review it, then run `explorer build --write-index`.
