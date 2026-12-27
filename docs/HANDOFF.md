# Handoff

**Where things stand.** Phases 0 and 1 are built. The Phase 1 review is now a class assignment (`review-1`). It does not hold up Phase 2.

**Standing rule:** design manual checking as work for graduate students. Make a packet, collect evidence of the work, and feed approved answers and student categories back into the tool. Scott approves; he does not do the checking.

**Waiting on Scott**
1. The credit balance.
2. Before Phase 3: connect the computer with the RTX card.

**Waiting on students:** returned files for `review-1`. See `CLASS_GUIDE.md`.

**When decisions arrive**
1. Speaker, release and name answers go through `explorer class adopt`, which records them with his name and date.
2. The printed label and text never change.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` and `pytest`, then start Phase 2.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; keep the repository private until he approves.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. If a parser change is intended, review it, then run `explorer build --write-index`.
