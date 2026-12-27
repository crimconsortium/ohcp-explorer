# Handoff

**Where things stand.** Phases 0 and 1 are built. Work is stopped at the Phase 1 hold.

**Waiting on Scott**
1. Decisions on `reports/QA_REPORT.md`, parts 1 to 4, and the proposed release filter.
2. The credit balance.
3. Before Phase 3: connect the computer with the RTX card.

**When decisions arrive**
1. Record label decisions in `collections/ohcp/`, dated and with his approval. Keep the printed label.
2. Add approved aliases to `name_aliases.csv`.
3. Update `release_filter.toml`; set `status` to approved only when he says so.
4. Run `explorer build`, `explorer report` and `pytest`, then start Phase 2.

**Rules that are easy to break:** never edit source text; never report a local-model result that was not run on his computer; never estimate credits; keep the repository private until he approves.

**Rebuild:** `explorer fetch`, `explorer build`, `pytest`. If a parser change is intended, review it, then run `explorer build --write-index`.
