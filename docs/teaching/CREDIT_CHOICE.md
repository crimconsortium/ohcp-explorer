# Credit for students

Students' approved work improves a public tool, so they can be named for it. Naming a student makes part of an education record public, so it is their choice, in writing.

## Text to paste

```
Public credit for your work (optional)

Work you did for this class may improve OHCP Explorer, a free public tool. If it does, you can be named on the project's public contributors page.

The page would show the name you choose and totals, such as "Reviewed 14 approved items; proposed 1 adopted category." It would not show your answers, your grade or whether you agreed with the class.

Choose one:
[ ] Yes, use my real name: ____________
[ ] Yes, use this other name: ____________
[ ] No public credit

Optional link to your own page, such as ORCID or LinkedIn: ____________

This is not part of your grade, and there is no penalty for any choice. You can change your mind at any time by telling me. I will then remove your name from the page, but earlier versions stay in the project's public history and others may have copies.

Signed: ____________   Date: ____________
```

## For the instructor

1. Ask after grades are in, if you can. Students then have no reason to think the choice matters to you.
2. Keep the signed answers with your own class records, not in the project folder. Check with your university whether it has its own release form.
3. Adopt the class's answers as usual. The tool notes privately which codes worked on what was approved.
4. Open `data/ohcp/credit/choices.csv`. For each code, write `yes` or `no` under `credit`, and the chosen name under `show_as`. This file is never sent to GitHub.
5. Run `explorer credit publish`. Read `CONTRIBUTORS.md` before you commit it. Anyone without a recorded choice is left out and listed for you.
6. If a student changes their mind, change the line and run it again.

If codes are reused in another course, add a line for each person and name the assignments it covers in the `assignments` column, for example `review-1 coding-1`.

A student who asked that their answers not be used to improve the tool has no work in it, so there is nothing to credit publicly. That does not affect their coursework.
