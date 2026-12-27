# Known issues

- **Wrong labels.** Eleven turns need a decision (quality report, part 1). Swaps that leave no pattern in the text will be missed.
- **Mixed turns.** A missing label can hide two speakers in one turn, as may happen at `michaellbenson:t0075`.
- **Don Gottfredson page.** The interview is introduced at turn 137, after a passage that sounds like an ending. The order may be wrong, or there may be two tapes. Not changed.
- **Two witnesses.** Harold Becker is listed as George Felkins's interviewer but gives first-hand memories. He counts as an interviewer for now.
- **No video moments.** Timestamps mark mostly unintelligible words, so a turn cannot link to a moment.
- **Three bonus recordings** have no transcript: Geis, Radzinowicz and Chesney-Lind.
- **Recital and citation tags** are approximate. Only two award citations were found at the end of interviews; others may sit inside opening recitals.
- **Sensitive material** is found by word patterns and will be incomplete.
- **Search misses reworded ideas.** Keyword search missed 9 of the 44 drafted answers in its first ten results. Students' judgments will show how many other good passages it found instead.
- **Search questions are the assistant's.** They are provisional until students judge them.
- **The intended local AI is barely tested.** One question with qwen3:14b on the RTX computer took 47 seconds, ran fully on the graphics card, and gave six claims: three matched, two overstatements were flagged, and one small rewording was not (TESTING.md). Quality is not measured.
- **The brief says Windows; the RTX computer runs Ubuntu 24.04.** The app works there (110 tests passed). `Start Explorer.cmd` is Windows only; on Ubuntu use the commands in the README. A Linux launcher is not built.
- **A claim can be wrong without a note.** The rules look for certain words. They do not understand meaning. In the cloud trial, the small model called a book "a significant contribution". The quoted words do not say that, and neither check noticed.
- **An AI can answer beside the point.** In a trial, a small model gave an unrelated claim to a question with no answer.
- **Ask depends on search.** If search misses a passage, the AI never sees it.
- **Windows launcher.** `Start Explorer.cmd` needs Python installed first. A simpler installer is planned for Phase 7.
- **Is Gerhard Mueller a panelist or an interviewer?** In the Franco Ferracuti interview he counts as a panelist, so his words are used as evidence, yet at least one of his turns is a question. Not changed. It belongs with the speaker rules awaiting Scott (decision 6).
