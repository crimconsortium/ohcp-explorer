# Class review: instructor guide

Students check the transcripts, add their own categories and send you one file each. The tool compares their answers and shows you what the class agreed on. You approve, and the approved answers improve the tool.

Students need only a web browser. They do not install anything, create accounts or see the software's suggestions.

## What each student does

| Part | Passages | What it improves |
|---|---|---|
| Who is speaking? | 21 | Wrong names on answers |
| Is this the same name? | 8 | Searching for misheard names |
| Your categories | As needed | The categories offered next time |
| Four short questions | 4 | The software's rules, and your view of their thinking |

Everyone checks the same 23 passages, so you can compare the whole class. Each student also gets 6 more, shared with neighboring codes. (There is no question about what the public site should show: every passage is published, as decided on 2026-12-27.) Any class size up to 25 works.

Set aside about an hour and a half. That is an estimate; nobody has timed it yet. Try packet C01 yourself first.

## Two assignments

| Name | Students | Improves |
|---|---|---|
| `review-1` | Check speakers and names | The transcripts and the notes on the public site |
| `review-2` | Judge whether passages answer a question | Search |

The table above and the text below describe `review-1`. For `review-2`, see "The search assignment" at the end. They can be given in either order.

## Before class

1. Give each student a code: C01, C02 and so on, in order, with no gaps. Neighboring codes share passages.
2. Keep the list of names and codes in your own private file. Never put it in the project folder or on GitHub.
3. Unzip the packets. Give each student only the packet with their code.
4. Post the assignment text below.

## Assignment text to paste

```
Class review: checking oral history transcripts

You will check passages from the Oral History of Criminology Project, add your own categories, and submit one file.

1. Download the packet with your code. Open it in Chrome, Edge or Firefox on a computer.
2. Read the Start page. Then work through the three sets of passages. Give a reason for each answer.
3. When the given categories do not fit, add your own. Give each one a name, a definition and a limit.
4. Answer the four questions on the Finish page.
5. Choose "Save my file". Submit the file that ends in _complete.csv. Do not put your name in it.

Work on your own. We will compare answers in class. "Can't tell" is an acceptable answer when you explain why.

Some passages mention suicide, sexual assault, harassment, illness and death. You may skip any passage without giving a reason.

You choose whether your answers may be used to improve the tool. Your choice does not affect your grade.
```

## When files come back

On Windows, open `Class review.cmd` in the project folder and choose the assignment.

1. Press 1. Put the students' files in the folder that opens.
2. Open it again, choose the same assignment and press 2. The results folder opens.
3. Read `CLASS_REPORT.md`. It shows who did what, what the class agreed on, what to discuss, the new categories and the students' written answers.
4. After discussion, open `decisions.csv`. Agreed answers already say `yes`. Change any you reject, and add `yes` to any you accept.
5. To adopt a student category, write its name under `adopt_as` in `student_categories.csv`. Give similar categories the same name to merge them.
6. Save both files as CSV. Open `Class review.cmd` and press 3.

On a Mac or Linux, use `explorer class read`, then `explorer class adopt --by "Your Name"`, then `explorer build`.

An answer counts as agreed when at least two students answered and at least two thirds chose the same thing. Nothing changes until you press 3. The printed transcript never changes; an approved answer is stored beside it.

## Grading

The report shows passages answered, skips, length of reasons, use of recordings, categories added and memo answers. Suggested standards:

- **Complete:** every passage answered or skipped, and all four questions answered.
- **Reasoned:** reasons point to words in the passage or a time in the recording.
- **Categories:** each has a definition and a limit another person could apply.

Do not grade on matching the class. A student who disagrees may be right. The file shows the work submitted, but it cannot prove who did it.

## Privacy and permission

- Student work is an education record in the United States (FERPA). The tool keeps returned files in `data/`, which is never sent to GitHub. Approved answers are stored without student codes. A private file in `data/` notes which codes worked on them, so students who want public credit can have it: see [Credit for students](teaching/CREDIT_CHOICE.md).
- If you plan to publish about the students' answers, ask your ethics board first. Using them to correct the tool is a different purpose, and your board decides whether it needs review.
- Students who answer "No" to the last question still get credit. Their answers and categories stay out of the class results.

## The search assignment

`review-2` teaches relevance judging, which is how search tools are tested. Each student sees six questions. For each, they read several passages and decide whether each one answers it, answers part of it, or does not. They sort the reasons into categories and can add their own.

- Two questions go to everyone, for class discussion. The other four are shared with neighboring codes.
- Twenty students cover every question. A smaller class covers fewer.
- Students are told an AI assistant drafted the questions. They are not told how a passage was found or which answer was expected.
- After you approve, run `explorer evaluate`. The search test is scored again against the class's answers.

Assignment text to paste:

```
Class review: judging search results

You will test a search tool built for the Oral History of Criminology Project.

1. Download the packet with your code. Open it in Chrome, Edge or Firefox on a computer.
2. Read each question, then each passage. Decide whether the marked turn answers the question, and give a reason.
3. When the given categories do not fit, add your own. Give each one a name, a definition and a limit.
4. Answer the four questions on the Finish page.
5. Choose "Save my file". Submit the file that ends in _complete.csv. Do not put your name in it.

Work on your own. "Can't tell" is an acceptable answer when you explain why.

Some passages may mention violence, abuse, illness or death. You may skip any passage without giving a reason.

You choose whether your answers may be used to improve the tool. Your choice does not affect your grade.
```

## The coding assignment

Coding teaches how qualitative codes are applied and tested. Each student codes passages one code at a time, decides present, absent or can't tell, and gives a reason. They can propose new codes as their own categories.

1. Freeze the codebook: `explorer code freeze pilot --by "Your Name"`.
2. Run the AI on a set of interviews: `explorer code run --codebook pilot --interviews 5`.
3. Make packets from that run: `explorer code packets RUN --name coding-1 --students 25`.
4. Collect the files, then `explorer class read --name coding-1`. The report gives agreement among students and between the class and the AI, code by code.
5. In `decisions.csv`, approve agreed answers. For a disagreement, write your answer in `class_answer` and approve it. Then `explorer class adopt --name coding-1 --by "Your Name"`.
6. `explorer code report RUN` now compares the AI with those decisions.

- Each student codes 4 shared passages and 8 shared with one neighbor, for 3 codes: 36 answers.
- Half the passages were ones the AI marked present, so students see enough examples. They are not told which, and never see the AI's answers.
- Students appear as C01 to C25. Keep the list of names on your own computer.

The assignment `coding-1` is made from the pilot run. See the [coding handout](teaching/CODING_HANDOUT.md) for students and the [session plan](teaching/CODING_SESSION.md).

Assignment text to paste:

```
Class coding: applying a codebook to oral history interviews

You will apply three codes to passages from the Oral History of Criminology Project, the same way a research team does.

1. Read the coding handout.
2. Download the packet with your code. Open it in Chrome, Edge or Firefox on a computer.
3. For each passage and code, decide Present, Absent or Can't tell, and give a reason that points to the speaker's words.
4. When a definition does not settle a case, say so. If a passage fits a code that does not exist yet, define it as your own category.
5. Answer the four questions on the Finish page.
6. Choose "Save my file". Submit the file that ends in _complete.csv. Do not put your name in it.

Work on your own. An AI coded the same passages; you will not see its answers, and your answers are used to check it.

Some passages may mention violence, illness or death. You may skip any passage without giving a reason.

You choose whether your answers may be used to improve the tool. Your choice does not affect your grade.
```

## The AI answers assignment

`review-3` teaches how to check an AI summary against its sources. Each student judges 14 real claims from Ask, each shown beside the highlighted words it rests on. Made with `explorer class claims --name review-3`. See the [handout](teaching/AI_ANSWERS_HANDOUT.md) and [session plan](teaching/AI_ANSWERS_SESSION.md).

Assignment text to paste:

```
Class review: judging AI answers

An AI answered questions about the Oral History of Criminology Project. You will check whether its claims say only what the speakers said.

1. Read the handout on judging AI answers.
2. Download the packet with your code. Open it in Chrome, Edge or Firefox on a computer.
3. For each claim, decide whether the highlighted words support it, support something weaker, or do not support it. Give a reason that points to the words.
4. When the given categories do not fit, add your own.
5. Answer the four questions on the Finish page.
6. Choose "Save my file". Submit the file that ends in _complete.csv. Do not put your name in it.

Work on your own. The highlighted words are always the speaker's real words; the question is whether the claim stays true to them.

Some passages may mention violence, illness or death. You may skip any passage without giving a reason.

You choose whether your answers may be used to improve the tool. Your choice does not affect your grade.
```
