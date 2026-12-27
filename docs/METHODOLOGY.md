# Methodology

**Transcripts are evidence of what was transcribed.** They are not a check on what was said, or on whether it is true.

**Reading labels.** Labels come in several printed forms, some damaged. A loose form, such as a name without a colon, counts only when that name is already a label on the page. Joining all segments must give back the original file exactly.

**Deciding who spoke.** Labels are matched first to the names in the page's metadata, then to written rules in `speakers.toml`, each with its reason. Anything else stays unresolved. A suspected wrong label is flagged and keeps its printed form until a person decides.

**Interviewer speech** is never testimony by the interviewee. Career recitals and award citations are tagged as well, by rule: a long interviewer turn, near the start or end, containing several career or award words.

**Flags are questions.** Priority 1 needs a person first, 2 comes next, 3 is for reference. Name guesses compare spellings inside the collection only. No outside knowledge corrects a name.

**Searching.** Search covers speaker turns by interviewees and panelists unless you ask for everyone. Words are matched by their stem, so "gangs" finds "gang". A phrase in quotation marks must appear. The interviewee's name and the question being answered also count, with the question given less weight. At most three results come from one interview unless you change it. Results are passages to read, never a count of how many people hold a view.

**Speakers in doubt.** Some turns carry an interviewer's label but may be the interviewee's answer. The app's search shows them, marked "Speaker in doubt", because a wrong label would otherwise hide an answer. Ask does not use them as evidence. If one ranks as high as a passage the AI read, the answer lists it for you to read.

**Asking.** Search picks up to 12 passages and 5,000 words, at most three from one interview. A turn over 600 words is read in part, and the page says so. The AI returns claims and the ID numbers of the sentences behind them. The software looks up those sentences and shows them. A claim is held back if it points to nothing, points to a passage the AI was not given, or contains a typed quotation. Interviewers' questions go along as background only. The AI's other comments are never shown.

**Checking the wording of claims.** Plain rules look for words of proof, cause, amount or totality that the passage lacks, for doubts the claim drops, and for a named person who is not the speaker. A second AI pass compares each claim with its words. Both only ask you to look. Neither can clear a claim, and a claim with no note may still be wrong.

**Exact quotes.** A quote is shown only if its words are in the turn it names. Two differences are allowed: spacing, and curly versus straight quotation marks. Capital letters, punctuation, dashes and formatting marks must match. The text shown is always copied from the source. A quote that fails is refused with a reason and is never repaired. This checks wording, not whether the quote supports a claim or whether the transcript is right.

**Testing search.** An AI assistant wrote the questions from passages it read. Half were used to adjust keyword search and half were held back. Students judge the top results of both kinds of search without being told which found each one. See `reports/SEARCH_TEST.md`.

**Counting.** Every number names its denominator. The joint interview counts once as a transcript and twice as interviewees.

**AI use.** An AI assistant wrote this code and the "my reading" notes in the quality report. It read text only and did not listen to recordings.
