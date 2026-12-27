# Search test

Written by `explorer evaluate`. Source version `72f5b65d83ad`.

**Provisional.** An AI assistant wrote the 44 questions after reading one passage for each. Students have not checked them yet.

## Ranking change, 2026-12-27

Very short turns now score lower, so a reply like "Yes." cannot outrank an answer just because the speaker's name matches. Keyword search, measured on the RTX computer:

| Questions | Before: found in first ten | Before: MRR | After: found in first ten | After: MRR |
|---|---|---|---|---|
| Held back for testing (22) | 17 | 0.57 | 18 | 0.61 |
| Used while adjusting (22) | 18 | 0.50 | 18 | 0.53 |

Also tried and not adopted: a list of related words (school, university, college), which lowered the held-back score; ranking by paragraph, which found Hirschi's answer but lowered both scores; and combining the two rankings. The tables below are from before the change and include search by meaning, which was measured in the cloud workspace.

## Results against the drafted answers

| Questions | Search | Number | Found in first ten | Ranked first | Recall@10 | MRR |
|---|---|---|---|---|---|---|
| Held back for testing | Keyword | 22 | 17 | 11 | 0.77 | 0.57 |
| Held back for testing | Meaning | 22 | 13 | 6 | 0.59 | 0.37 |
| Held back for testing | Both combined | 22 | 15 | 10 | 0.68 | 0.54 |
| Used while adjusting | Keyword | 22 | 18 | 6 | 0.82 | 0.49 |
| Used while adjusting | Meaning | 22 | 16 | 6 | 0.73 | 0.42 |
| Used while adjusting | Both combined | 22 | 19 | 10 | 0.86 | 0.61 |
| All | Keyword | 44 | 35 | 17 | 0.80 | 0.53 |
| All | Meaning | 44 | 29 | 12 | 0.66 | 0.40 |
| All | Both combined | 44 | 34 | 20 | 0.77 | 0.57 |

**Recall@10** is the share of known answers that appear in the first ten results. **MRR** (mean reciprocal rank) is higher when the answer is nearer the top: 1 means always first, 0.5 is typical of second place.

Combined search ranked the answer higher than keyword search on 12 questions and lower on 8. Combined search ranked the answer higher than meaning search on 20 questions and lower on 3. 

## Results against the class's judgments

None yet. Students judge these passages in the `review-2` packet. Once approved, this section fills in.

## Typical time per question

| Search | Median milliseconds |
|---|---|
| Keyword | 12 |
| Meaning | 29 |
| Both combined | 44 |

Times are from the computer that wrote this report.

## How to read this

- Each question has one drafted answer. Other passages may answer it as well or better, so these figures understate all three searches.
- A question written from a passage tends to share its words. That favors keyword search.
- With this few questions, a difference of one or two is not evidence that one search is better.
- Weights for keyword search were chosen on the "used while adjusting" questions only. Judge by the held-back ones.
- Q08: Reworded after the first run, because the passage did not answer the question as first written.
- Q12: Reworded after the first run, because the passage did not answer the question as first written. Rewording Q08 and Q12 moved keyword search from 15 to 17 of the 22 held-back questions. The other two searches stayed at 13 and 15.
- Class judgments cover only the top few keyword and meaning results plus the drafted answer, so an answer that every search missed stays unknown.

## Every question

Rank of the drafted answer. "No" means it was not in the first ten.

| ID | Question | Keyword | Meaning | Both combined |
|---|---|---|---|---|
| Q01 | Which researcher says measurement and sampling are worthless without each other and need a conceptual foundation? | 3 | 1 | 1 |
| Q02 | What do parolees who succeed have in common? | 8 | 1 | 1 |
| Q03 | How did the Ford Foundation try to create criminal justice specialists in law schools? | 1 | 1 | 1 |
| Q04 | Who talks about children going to court without a lawyer, including a judge scandal in Pennsylvania? | No | No | No |
| Q05 | How does European criminology differ from American criminology? | 2 | 4 | 2 |
| Q06 | Can network methods help explain how organized crime groups like the Mafia are structured? | 1 | No | 2 |
| Q07 | How did the Girls Study Group begin? | 2 | 2 | 1 |
| Q08 | Who is puzzled by hostility toward academics who advise governments? | 7 | 1 | 1 |
| Q09 | What criticism has Giordano faced for her work on partner violence? | 1 | 3 | 1 |
| Q10 | Why was Lausanne a good place to start a criminology program? | 1 | 2 | 1 |
| Q11 | When did Dutch universities start offering degrees in criminology? | 10 | 1 | 2 |
| Q12 | Which criminologist moved into a neighborhood with gangs and ended up studying it? | 1 | No | No |
| Q13 | Was it hard to get historical research accepted by criminology journals? | No | 2 | 4 |
| Q14 | Did Justice Quarterly refuse to publish articles about teaching? | 1 | 1 | 1 |
| Q15 | How could you tell which prisoners were informers? | 2 | 8 | 1 |
| Q16 | Who worries about universities ranking professors with productivity metrics? | No | 7 | No |
| Q17 | Which scholar was robbed or threatened with a weapon as a child in New York? | No | No | No |
| Q18 | What were the prison guards like in Sykes's study? | 1 | 3 | 1 |
| Q19 | Who wrote a thesis about people who set fires? | 2 | No | 2 |
| Q20 | Why is it getting harder to recruit people for long-term studies? | 1 | 1 | 1 |
| Q21 | How did federal money in the 1970s fuel the growth of criminal justice programs? | 1 | 4 | 1 |
| Q22 | Do researchers trust self-reported delinquency too much? | 4 | No | No |
| Q23 | Can what we know about street gangs be applied to domestic terrorism? | 2 | 2 | 2 |
| Q24 | Why should students go into jails to interview people? | 1 | 1 | 1 |
| Q25 | Who dropped accounting for sociology as an undergraduate? | 2 | 3 | 2 |
| Q26 | How did Richard Quinney influence Akers? | 1 | 2 | 1 |
| Q27 | Whose work shaped Spohn's thinking about how judges decide punishments? | 2 | No | 8 |
| Q28 | Which scholar testified to a federal agency about criminal records and hiring without being prepared for it? | No | No | No |
| Q29 | Do drug courts work according to experiments? | 5 | 3 | 1 |
| Q30 | Why is there so little research on corporate offending? | 7 | 10 | 5 |
| Q31 | Is there a difference between criminology and criminal justice? | 1 | No | 6 |
| Q32 | Who realized in college that they had been through the juvenile system themselves? | No | No | No |
| Q33 | What happened when a student left C. Ray Jeffery for another dissertation advisor? | 4 | 1 | 1 |
| Q34 | How did Nagin get started studying crime? | 2 | No | No |
| Q35 | Which older scholar thinks it is time to make room for younger faculty? | No | No | No |
| Q36 | Which professional meetings did Glaser attend early in his career? | 3 | No | 2 |
| Q37 | What theory links suicide rates to how well people's social roles fit together? | 1 | 1 | 1 |
| Q38 | How did Cohen come to ask where delinquent subcultures come from? | 1 | 2 | 1 |
| Q39 | How badly were social workers paid around 1950? | 1 | 1 | 1 |
| Q40 | Which biosocial researcher had no science training at school? | 1 | 1 | 1 |
| Q41 | Who thinks of himself as a writer first and only later discovered he loved research? | No | No | No |
| Q42 | What was Krohn's neighborhood like growing up? | No | 6 | 2 |
| Q43 | Which colleagues helped Hoover during his years at Sam Houston State? | 2 | 7 | 3 |
| Q44 | What different career would Klein have had if he had gone to Michigan? | 1 | No | 8 |
