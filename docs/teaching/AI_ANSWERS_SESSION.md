# Judging AI answers: session plan for the instructor

The assignment is `review-3`. Packets: `data/ohcp/class/review-3/OHCP_review-3_student_packets.zip` on the computer that made them. Each student judges 14 claims: 6 everyone judges and 8 shared with one neighbor. The time it takes is not yet known; try packet C01 first.

## After the files come back

1. Put the files in `data/ohcp/class/review-3/returns/` and run `explorer class read --name review-3`.
2. Section 6 of `CLASS_REPORT.md` shows how many claims the class found too strong or unsupported, how many of those the software had flagged, and lists the ones it missed.

## Discussion (about 45 minutes)

1. **The six shared claims (15 min).** For each, ask a student who chose "Supported" and one who chose "Too strong" to read the words they relied on.
2. **Misses (15 min).** Go through the claims the class found wanting that the software did not flag. What rule would have caught each one?
3. **False alarms (10 min).** Claims the class found supported that the software flagged. Is the rule too broad, or did the class miss something?
4. **The bigger question (5 min).** The quote was always real. Is that enough for a researcher to trust a summary? What else would you need?

## Afterwards

Approve answers in `decisions.csv`, then run `explorer class adopt --name review-3 --by "Your Name"`. The judgments go into `collections/ohcp/claim_judgments.csv`, which the evaluation phase uses to measure the checks. Student-proposed rules from the memo questions go to the next version of the checks.

## When an AI checks an AI (20 minutes, after the class's own judgments)

A second model, phi4:14b, reviewed the same claims (`reports/EVALUATION.md`). Show it only after students have submitted, so it cannot sway them.

1. Put three answers side by side for the shared claims: the class, Ask's own checks, and phi4.
2. Find claims where phi4 said "not there" only because the claim named the speaker or filled in who "he" was. Ask: is that the claim's fault or the checker's?
3. Ask: if two AIs agree, does that make them right? What would you need before trusting either?
