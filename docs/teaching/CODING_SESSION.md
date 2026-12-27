# Coding: session plan for the instructor

The assignment is `coding-1`. Packets: `data/ohcp/class/coding-1/OHCP_coding-1_student_packets.zip` on the computer that made them. Each student codes 36 answers: 4 passages everyone codes and 8 shared with one neighbor, for 3 codes. The time it takes is not yet known; try packet C01 first.

## Before

1. Give out codes C01 to C25 in order and keep the name list on your own computer.
2. Give each student their packet and the [coding handout](CODING_HANDOUT.md).
3. Post the assignment text in the class guide.

## After the files come back

1. Put the files in `data/ohcp/class/coding-1/returns/` and run `explorer class read --name coding-1`.
2. Open `CLASS_REPORT.md`. Section 6 gives, for each code, agreement among students and between the class and the AI.

## Discussion (about 50 minutes)

1. **The four shared passages (15 min).** Show the spread of answers. Ask a student who chose each answer to read the words they relied on.
2. **Where the class split (15 min).** Use "Discuss in class" in the report. For each, is the problem the passage, the definition, or the coders?
3. **Where the class and the AI split (10 min).** The report counts "AI present, class absent" and the reverse. What does the AI seem to misunderstand?
4. **Revise (10 min).** Agree one change per code: a tighter definition, a new include or exclude rule, or a new example. Note student-proposed codes from `student_categories.csv`.

## Afterwards

1. Approve answers in `decisions.csv` and run `explorer class adopt --name coding-1 --by "Your Name"`.
2. Write the revisions into `collections/ohcp/codebooks/pilot.toml`, raise `version` to 2, and freeze it.
3. Version 2 is checked on interviews that were not in this assignment.

## Assessing the work

The class report shows, per student, how many answers they gave, how long their reasons were, which categories they added, and how often they matched the class's top answer. Matching is not a grade: a student who disagrees may be right. Reasons that point to the speaker's words, and useful proposals for the codebook, are better evidence of learning.
