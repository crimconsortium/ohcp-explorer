# Data dictionary

## Units
- **Page:** one transcript file. There are 144: 142 interviews and 2 panels.
- **Transcript:** a distinct conversation text. There are 143, because one joint interview appears on two pages.
- **Recording:** one video. A page can have several.
- **Turn:** everything one speaker says before the next label. This is the unit for search and coding.

## Tables in use

| Table | One row is | Main fields |
|---|---|---|
| collection | the collection | source version, license |
| source_file | every file | fingerprint, status (processed, excluded, unresolved), reason |
| interview | a page | name, type, address, `duplicate_of` |
| recording | a video | interviewers, year, published words, whether it has a transcript |
| person | a named person | name |
| interview_person | a person's role on a page | interviewee, interviewer, panelist, subject |
| speaker | a printed label on a page | original label, person, role, how it was matched, reviewed label |
| turn | a speaker turn | ID, order, exact text, start and end position, words, section |
| segment | a piece of the file | kind, start, end; together they rebuild the file |
| flag | a possible problem | type, priority, reason, evidence, decision |

Positions count characters from the start of the file, beginning at 0.

**Section** is `talk`, `interviewer_recital` (reading out a career summary) or `award_citation`.

**Role** is `interviewee`, `interviewer`, `panelist`, `other` (crew or unnamed) or `unresolved`.

## Tables ready for later
run, codebook, code (manifest or latent), coder, assignment, coding, adjudication. A changed coding or decision adds a row that points to the one it replaces, so history is kept.
