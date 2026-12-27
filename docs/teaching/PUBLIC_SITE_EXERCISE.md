# Class exercise: using and improving the public beta

About 40 minutes, in class or at home. Needs only a browser. Until the site is live, the instructor runs it from the lab computer (see "Running it before it is live").

## What students learn

- To read an oral history passage in its context, not as a snippet.
- To check a transcript against the recording before quoting it.
- To cite an interview precisely, with a link to the exact passage.
- That a public research tool is made better by careful users, and how to report a problem so it can be fixed.

## Steps

1. **Search (10 minutes).** Pick a theme from the course, such as mentors, funding or a first job. Search for it, then try a quoted phrase (for example `"first job"`). Write down one search that worked and one that did not, and why you think so.
2. **Read in context (10 minutes).** Open three results. On each interview page, read the passages just before and after. Does the passage mean the same thing in context?
3. **Check the recording (10 minutes).** For one passage, use "Watch the video" and find the spot. Note any word the transcript got wrong, and any passage where the named speaker seems wrong.
4. **Cite (5 minutes).** Copy "Link to this passage" and write a citation: speaker, interview, year, Oral History of Criminology Project, the link, and the licence (CC BY-NC-SA 4.0).
5. **Report (5 minutes).** If you found a problem, write it as a report: the passage link, what is wrong, what you heard or think is right, and how sure you are. Hand it in with this sheet. Do not send it from the site during class; the instructor collects reports so the class can check them first.

## What happens to the reports

Reports become evidence in the next student packet (decision 32): other students check them, and Scott approves any change. A fix then reaches the site at the next rebuild. Students should see their own report travel this path.

## Discussion questions

- The site publishes every passage, as the original site does, because the narrators agreed to publication. A search box makes a passage about someone who was not interviewed far easier to find than it was in a long transcript. Does that change anything? Who should decide?
- The search found a known answer for 32 of 44 test questions. What would you need to know before trusting that number?
- What would make you trust a quote you found here enough to put it in a paper?

## Running it before it is live

On the lab computer: `explorer site build`, then `python3 -m http.server 8801 -d data/ohcp/site`, then open http://127.0.0.1:8801 in a browser.
