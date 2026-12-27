# Handoff

**Where things stand.** Phases 0, 1 and 2 are built. Two class assignments are ready: `review-1` (transcripts) and `review-2` (search). Neither holds up Phase 3.

**Standing rule:** design manual checking as work for graduate students. Make a packet, collect evidence of the work, and feed approved answers and student categories back into the tool. Scott approves; he does not do the checking.

**Waiting on Scott**
1. The credit balance.
2. Before Phase 3: connect the computer with the RTX card.

**Waiting on students:** returned files for `review-1` and `review-2`. See `CLASS_GUIDE.md`.

**When decisions arrive**
1. Speaker, release and name answers go through `explorer class adopt`, which records them with his name and date.
2. The printed label and text never change.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` `explorer evaluate` and `pytest`.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; keep the repository private until he approves.

**Next: Phase 3.** Build on `search.search`, `search.context`, `quotes.check` and `quotes.span`. The model returns turn IDs; `quotes.span` supplies every displayed word.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. For search by meaning: `pip install -e ".[meaning]"`, `explorer meaning`, then `explorer evaluate`. If a parser change is intended, review it, then run `explorer build --write-index`.
