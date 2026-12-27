# Phase 4 plan: manifest coding (HOLD until Scott approves)

**What it adds.** The third mode, Systematic analysis. A frozen list of codes is applied to every eligible passage. Each passage gets present, absent, uncertain, failed or not processed for each code. Only this mode gives counts. "Manifest" means what is said outright. Latent coding, meaning what is implied, is not part of this phase.

**Unit.** One interviewee turn. Eligible means the speaker is an interviewee, the speaker is not in doubt, and the release status allows it. Measured on the RTX computer: 4,883 interviewee turns of 20 or more words, 986,914 words. Whether turns under 20 words count is a choice for Scott; either way the count states what it is out of.

**Codebook.** Versioned and frozen before a run. Each code has a definition, include and exclude rules, and examples. Pilot codes, taken from Scott's test questions: (A) names a school the speaker attended, (B) names a mentor or influence, (C) gives career advice. Scott, or students under the class guide, can add codes. A changed code means a new version and a new run, never edits to old results.

**AI pass.** qwen3:14b codes each turn. For "present", it picks the sentence, and software shows the exact text, as in Ask. Every result records the model, its digest, the prompt, the codebook version and the source commit. Measured speed for three codes: 0.57 seconds per turn, so about an hour for the whole collection. Picking evidence will make it slower, and the pilot will measure by how much.

**Human coding, alone or as a class.** `explorer class make` writes coding packets. Each student codes in a browser with no account, never sees the AI's answer, and returns one file. Coders appear as C01, C02; the name key stays on Scott's computer. Disagreements go to an adjudication screen. Scott, or someone he names, decides, and no decision is ever overwritten. Agreement between people and with the AI is reported as Cohen's kappa and Krippendorff's alpha. These are tested first on made-up data, including a simulated class of 25.

**Pilot.** Interviews are chosen at random (Scott's decision). Until students hand-code a check sample, after 2 January, every AI count says "not yet validated".

**Results.** Counts by ordinary code, each with its denominator, clicking through to the passages. Export as CSV and JSONL. REFI-QDA (.qdpx) only if time allows; it is the first thing to cut.

**Tests.** Every eligible turn ends up with a status; no silent gaps. Counts match a hand count on fixtures. Human decisions survive a rerun. Kappa and alpha match published worked examples.

**Not in this phase.** Latent coding. The search fix in KNOWN_ISSUES, which needs its own go-ahead.

**Budget.** Target about $150. The report will ask Scott for both credit numbers.
