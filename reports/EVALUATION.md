# Evaluation by a different model

Written by `explorer review`. Counts come from ordinary code.

**What this is and is not.** phi4:14b (made by Microsoft) reviewed work done by qwen3:14b (made by Alibaba), both on Scott's RTX computer. Agreement between two models is not accuracy: they can share a mistake, and either can be wrong. Students' approved judgments (`review-3`, `coding-1`) are the reference when they arrive. Until then, these figures show where to look first.

## 1. Ask: are claims true to their quotes?

phi4:14b compared each of 162 saved claims with the exact words it rests on, using the same instructions as Ask's own second look.

| Reviewer's verdict | Claims | Ask's checks had flagged | Not flagged |
|---|---|---|---|
| same strength | 112 | 41 | 71 |
| too strong | 13 | 6 | 7 |
| not there | 37 | 19 | 18 |
| no result | 0 | 0 | 0 |

- Claims the reviewer found too strong or not there that no check had flagged: **25**.
- Claims the reviewer found fine that a check had flagged: **41**.
- Agreement between the reviewer and any check (word rules or qwen3's own second look), as Cohen's kappa: 0.12. Between the reviewer and qwen3's own second look only: 0.33.

**Weak claims no check flagged** (the reviewer's view; students judge the ones marked "in review-3"):

| Claim | Reviewer | Question | In review-3 |
|---|---|---|---|
| Marvin Wolfgang thought that violence becomes a way of life in which there's no sense of guilt about using physical violence. | not there | What did Marvin Wolfgang say about the subculture of violence? | yes |
| A speaker suggests that exposure to many ideas during training is essential for success in criminology. | not there | What do interviewees suggest for success in a criminology career? |  |
| A speaker suggests that doing what one thinks is important is key to success in criminology. | too strong | What do interviewees suggest for success in a criminology career? |  |
| A speaker suggests that caring deeply about one's work is essential for a deeply satisfying and successful career in criminology. | too strong | What do interviewees suggest for success in a criminology career? |  |
| A speaker suggests that having a career that is publicly relevant, interdisciplinary, and deals with problems is important for the success of criminology as a discipline. | not there | What do interviewees suggest for success in a criminology career? | yes |
| Terence Thornberry says measurement and sampling are worthless without each other and need a conceptual foundation. | too strong | Which researcher says measurement and sampling are worthless without each other and need a conceptual foundation? |  |
| Successful parolees may have had some technical know-how or skills that helped them. | not there | What do parolees who succeed have in common? |  |
| Successful parolees may have had the ability to work hard and persevere. | too strong | What do parolees who succeed have in common? |  |
| Network methods have been considered an area of social science that was previously unclear in terms of practical applications. | not there | Can network methods help explain how organized crime groups like the Mafia are structured? |  |
| The use of network analysis in the study of organized crime has been explored in scholarly studies combined with practical applications. | too strong | Can network methods help explain how organized crime groups like the Mafia are structured? |  |
| A request for a proposal on bringing together what's known about delinquent girls came across Margaret A. Zahn's desk. | not there | How did the Girls Study Group begin? | yes |
| A speaker whose identity is uncertain says that there were very few journals accepting theoretical pieces for many years. | not there | Was it hard to get historical research accepted by criminology journals? |  |
| Justice Quarterly would not publish any articles on criminal justice education. | not there | Did Justice Quarterly refuse to publish articles about teaching? | yes |
| Once a week, the deputy warden would get canteen booklets. | not there | How could you tell which prisoners were informers? |  |
| Sykes said he does not think it is true at many institutions that guards have incredible behavior. | not there | What were the prison guards like in Sykes's study? | yes |
| James Inciardi wrote a master's thesis about people who set fires. | not there | Who wrote a thesis about people who set fires? |  |
| Longer-term studies from the past may be more valuable now because recruiting for new studies is difficult. | too strong | Why is it getting harder to recruit people for long-term studies? | yes |
| The LEAA's funding contributed to the expansion of criminal justice education, including the establishment of graduate programs in criminology and criminal justice. | not there | How did federal money in the 1970s fuel the growth of criminal justice programs? | yes |
| Shawn Bushway was the one researcher that would show up to these meetings and be on the reentry hiring things, and he was talking to people about the problem. | not there | Which scholar testified to a federal agency about criminal records and hiring without being prepared for it? |  |
| Gary Cordner sees some difference between criminology and criminal justice. | not there | Is there a difference between criminology and criminal justice? |  |
| Larry Hoover notes that there are two separate professional organizations for criminology and criminal justice. | not there | Is there a difference between criminology and criminal justice? | yes |
| Nagin said he became interested in deterrence after that. | not there | How did Nagin get started studying crime? |  |
| Professor Jerry Dowling helped Hoover during his years at Sam Houston State. | not there | Which colleagues helped Hoover during his years at Sam Houston State? | yes |
| Program Manager Jamie Tillerson helped Hoover during his years at Sam Houston State. | not there | Which colleagues helped Hoover during his years at Sam Houston State? |  |
| John Braithwaite says that some quantitative criminologists may not be good at media interviews and that it's better for them to focus on their research rather than media engagement. | too strong | What did interviewees say about social media and online harassment? |  |


**Spot check of the reviewer by the assistant** (to be replaced by students' `review-3` judgments). Of the 25 weak, unflagged claims above:

- About 9 are real problems no check caught. Examples: answers about the speaker's own career given to a question about parolees; "worthless" where Thornberry said "you don't have a good study"; Justice Quarterly's policy stated as fact when the speaker reported one editor's position; Braithwaite's point turned nearly upside down; a claim about LEAA funding resting on words that do not mention it.
- About 5 are borderline, such as "essential" for "one needs to".
- About 11 are the reviewer's own mistakes. Most are claims that name the speaker, or say who "he" is, from the surrounding turns: the name is not in the quoted words, so the reviewer said "not there". One is word for word the same as its quote.

So the reviewer finds real misses, and also raises many false alarms. Neither model's checks can be relied on alone. A likely improvement, not yet made, is to give the checks the speaker's name and the question; it should be tested on claims students have judged, not on these.

Two kinds of mistake no check looks for: an answer that is true but beside the point of the question, and a claim resting on the speaker's words about something else.

## 2. Coding: does a second model code the same way?

Run A `pilot-v1-20261227-1342-41e9`; run B `pilot-v1-20261227-1413-f469`. Same codebook version, same turns. Only turns where both said present or absent are compared.

| Code | Compared | A present | B present | Both present | Agree | Cohen's kappa | Left out (uncertain or failed) |
|---|---|---|---|---|---|---|---|
| school: Names a school attended | 130 | 23 | 11 | 10 | 116 of 130 | 0.54 | 0 |
| mentor: Names a mentor or influence | 111 | 39 | 42 | 34 | 98 of 111 | 0.75 | 19 |
| career: Gives career advice | 117 | 52 | 50 | 44 | 103 of 117 | 0.76 | 13 |

A low kappa means at least one model is unreliable on that code; a high one does not mean either is right. For schooling, phi4 marked half as many turns present as qwen3 and agreed on 10 of its 11; the assistant's spot check had found about half of qwen3's schooling calls wrong. For mentors and career advice, the two agree well (kappa 0.75 and 0.76), yet the spot check found qwen3 over-coding both, so the two models may share the same mistakes.

## 3. Search

See [the search test](SEARCH_TEST.md). One known failure is not yet fixed: very short turns can outrank the answer (KNOWN_ISSUES.md). The fix waits for Scott because it changes the results students are judging in `review-2`.
