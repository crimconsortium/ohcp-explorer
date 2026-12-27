# Decisions

| # | Decision | Why | Status |
|---|---|---|---|
| 1 | Build one small coding screen; exchange files with other tools for the rest | See REUSE.md | Recommended |
| 2 | The turn is the unit for search and coding | It keeps the speaker attached | Made |
| 3 | Store the Simon and Feeley transcript once | The text is identical | Made |
| 4 | Read damaged labels when the name is already used on the page | Otherwise answers go to the wrong person | Made |
| 5 | Withhold sensitive and doubtful turns from the public site by default | A 30-minute review cannot cover 1.24 million words | Made: approved by Scott for the beta, 2026-12-27 (62 turns held back) |
| 6 | Speaker rules in `speakers.toml` | Nicknames, spelling differences and unlisted interviewers | Awaiting Scott |
| 7 | Keyword search is the default. Search by meaning is an optional extra | On the 22 held-back questions, keyword found 17 answers, meaning 13, both together 15. See `reports/SEARCH_TEST.md` | Made; revisit after students judge `review-2` |
| 8 | Do not ignore formatting marks such as italics. A quote that leaves them out is refused, and the reason says so | The brief allows only spacing and curly quotes. Loosening it needs Scott's approval | Made; Scott can loosen it |
| 9 | If time runs short, drop REFI-QDA export and reranking first | Least effect on the core | Awaiting Scott |
| 10 | Manual checking is class work wherever possible: packets for students, results for Scott to approve | Scott, 2026-12-27: the project is partly a class project, so students learn and contribute | Made |
| 11 | The Phase 1 review moves to students and no longer holds up Phase 2. The release filter stays unapproved, so nothing public can be built | Same | Made |
| 12 | Students do not see the software's or the assistant's suggestion | Otherwise agreement would partly measure copying | Made |
| 13 | Agreed means at least two answers and at least two thirds alike | A simple rule students can check | Proposed |
| 14 | At most three results from one interview | Long interviews would otherwise fill the page | Made |
| 15 | Student judgments on search go in their own file and never change a transcript or release decision | They answer a different question | Made |
| 16 | Search shows turns whose speaker is in doubt; Ask leaves them out and lists them | 15 turns with an interviewer's label, 1,875 words, were otherwise skipped without notice | Made |
| 17 | Show none of the AI's own remarks beyond its claims | A trial model typed a quotation and an unsupported statement in them | Made |
| 18 | Never switch between local and outside AI automatically | Text would leave the computer without consent | Made |
| 19 | AI coding runs are kept in `data/ohcp/coding.sqlite3`, apart from the rebuilt database | `explorer build` starts the database afresh; runs must survive it | Made |
| 20 | Human coding decisions go in `collections/ohcp/coding_decisions.csv`, which only grows; the latest row wins | Versioned in Git, reviewable, never changed by an AI run | Made |
| 21 | Half the passages in a coding packet are ones the AI marked present for some code, half random. Students are not told which | Codes like schooling are rare, so a purely random sample would give too few examples to measure agreement | Made; the report says these figures overstate how often codes appear |
| 22 | Adjudication happens in `decisions.csv`: the lead writes the final answer and approves it. No separate screen yet | Reuses the class review steps; a screen can follow | Made; revisit |
| 23 | The pilot codebook was frozen by the assistant as a draft. Scott will not review it first: students test and improve it, whatever its starting quality | Scott, 2026-12-27: checking the codes with students is part of the purpose. Version 1 is a training round. Agreement measured on one version is never claimed for another, and the final check of a revised version uses passages not used to revise it | Made |
| 24 | Very long turns are coded in pieces of up to 1,500 words; a code is present if any piece has it | The longest interviewee turn is 3,427 words | Made |
| 25 | The AI may only mark a code present by pointing to sentences. Without valid sentences it counts as failed, never present | Same rule as Ask: no evidence, no claim | Made |
| 26 | Teaching materials are made at every step students can learn from, at the same time as the step | Scott, 2026-12-27: they are essential to the project and easy to forget | Made |
| 27 | phi4:14b, made by Microsoft, is the second model for evaluation; qwen3:14b, made by Alibaba, does the work | The brief asks for a different model; it is already on the RTX computer and costs nothing | Made |
| 28 | Agreement between models is reported, never called accuracy. Students' approved judgments are the reference | Two models can share a mistake | Made |
| 29 | The checks are not changed in response to these results yet. A change is tested on claims students have judged | Changing the checks on the same claims used to find their faults would make them look better than they are | Made |
| 30 | Beta site: approved by Scott. Release filter approved for the beta: flagged and speaker-in-doubt passages are held back by default (decision 5 settled) | Scott, 2026-12-27: release early as a beta, say what is limited and how it will improve, so people are motivated to contribute | Made |
| 31 | Very short turns score lower in keyword search | Fixes one-word replies outranking answers; improved both question sets slightly. `review-2` passages were chosen before this change, which its scoring will note | Made |
| 32 | Public error reports go into the next student packet as evidence; students check; Scott approves | Keeps students learning and Scott signing off, and gives the public a real job | Made; needs a reporting email address |
| 33 | The public site is static pages plus a search that runs in the visitor's browser. No AI, no server, no accounts, no tracking | Costs nothing to host, cannot leak anything beyond what is published, and keeps Ask and coding local | Made |
| 34 | Search on the site indexes each passage separately and ranks with our own script (rare words count more; quoted phrases must all appear), using a Pagefind index | Pagefind's own page-level search found a known answer for 1 to 3 of 44 test questions; this finds 32 of 44 | Made |
| 35 | Passages under 8 words are shown on interview pages but not indexed for search | They crowded out answers, as in the local app (decision 31) | Made |
| 36 | Held-back passages are replaced by a one-line note on the interview page and never reach the page code or the search index | Decision 30; tested | Made |
| 37 | Links in transcript text are kept only if they are web or site links | Stops a transcript from becoming a script on the page; found by a test | Made |
| 38 | Problem reports go by email until a project address is chosen; the site says reporting is not open yet | No address yet (decision 32) | Made: consortium@crimrxiv.com (decision 45) |
| 39 | No single-file installer for 1.0. Python plus a double-click launcher is the release | A bundled installer needs days of building and testing on each system; the launcher set up a fresh copy in 20 seconds | Made; revisit after the spring class |
| 40 | Version 1.0.0rc1 is the release candidate; `v1.0.0` is tagged only on Scott's approval | Phase 7 is a hold for final review | Made |
| 41 | The site uses the CrimConsortium family's colours, fonts and light/dark switch, and links to its dashboards and tools | Scott, 2026-12-27. The family's bright orange is 2.4 to 1 as text on light paper, below the 4.5 to 1 readability minimum, so light-mode link text uses the family's darker orange (5.5 to 1); every text colour is 4.5 to 1 or better | Made |
| 42 | The fonts (Source Serif 4, Inter; SIL Open Font License) are served from the site's own files, not Google | Loading them from Google would tell Google about every visitor, breaking "no tracking" | Made |
| 43 | Publish every passage. Nothing is held back for content; passages whose speaker is in doubt are shown with a note. Students are no longer asked what the site should show, so `review-1` was remade with speaker and name questions only (it had not been given) | Scott, 2026-12-27: "Don't censor the data, keep it simple." The interviews are already published with the narrators' agreement. Replaces the hold-back part of decisions 30 and 36. The hold-back machinery stays, tested with a saved copy of the old rule | Made |
| 44 | The public site is approved as previewed on Scott's computer | Scott, 2026-12-27: "Approved." Approval covers the site's content and look only; deploying it and pointing `ohcp.crimconsortium.com` at it each still need their own approval | Made |
| 45 | Problem reports go to consortium@crimrxiv.com | Scott, 2026-12-27 | Made |
| 46 | Deploy the site and put it at `ohcpexplorer.crimconsortium.com` (not `ohcp.`) | Scott, 2026-12-27: "put the site at ohcpexplorer.crimconsortium.com." Hosted free on GitHub Pages from a separate public repository, `crimconsortium/ohcp-explorer-site`, that holds only the built pages, the way the other CrimConsortium sites are hosted; the source repository stays private (checklist item 3). DNS is a Cloudflare CNAME to `crimconsortium.github.io`, set to DNS only so GitHub can issue the HTTPS certificate (the sister sites are proxied). A TXT record, `_github-pages-challenge-crimconsortium.ohcpexplorer`, proves ownership to GitHub; keep it | Made |
| 47 | Text on the public site runs to the page's right margin, transcripts included, unless there is a functional reason not to; light-mode gray text is darker; the headline is "Search the stories of the people who wrote criminology's history." | Scott, 2026-12-27. The site icon is a speech bubble with quotation marks (Scott: "sure use that icon"). Published the same day on his "push it" | Made |
