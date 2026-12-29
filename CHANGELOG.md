# Changelog

## Unreleased
- Public site: counts people, not pages ("interviews with 142 criminologists, plus two panel discussions"). A joint interview is listed under each person's name, and its page is titled with both.
- The dataset on GitHub is now the master copy. A change there rebuilds Explorer and its public site by itself (`explorer sync`); before, a computer copied changes from criminologystories.com once a day. That daily check now only watches the old site for edits made there by mistake.
- Explorer reads the dataset's shared abstracts, keywords and keyword list. The public site can show them on each interview and limit the interviews or a search to one subject. On since December 29, 2026 (`[topics]` in `site.toml`).
- Public site: the look of the project's website, in black and white, from the files in `collections/ohcp/design/` (`[design]` in `site.toml`), with a line of links to the project's other sites. One beta notice, across the top.
- Research brief: the picture uses the site's own colours (the CrimConsortium family's paper, ink and orange) in place of the dark blue bars on off-white.
- Public site: a search has a "Make a research brief" link beside the download button. It opens a page that counts how often the word or name is said in the passages and sets the count out as a one-page picture to save. The visitor chooses how the count is split, can rename, join or leave out rows, and can edit the headline and the other sentences; the brief's note records what was counted and what was left out. Everything runs in the visitor's browser. Awaiting Scott's approval (decision 58).
- Public site: the message during a search reads "Searching..." instead of "Searching."
- Public site: downloaded results put each passage on one line, with a space where a paragraph break was, so Excel no longer makes some rows very tall.

## 1.1.0 (2026-12-27)
- Public site: a word found in no passage is now reported as not found; before, the search quietly used a shorter word ("bitcoin" found "bit").
- Public site: Pagefind updated from 1.3.0 to 1.6.0. Before, a search on a freshly opened page could miss passages ("schools" missed "school"). Very short words no longer match the start of longer ones ("go", "good").
- Public site: a quoted phrase is now required even when the search has other words too; before, the quotation marks were ignored.
- Public site: a search has a button to download all of its results, including those not on screen, as a CSV file. The result count is now complete for very common words (it used to stop at 3,000 for each word).

## 1.0.0 (2026-12-27)
- Credit for contributors: a public contributors page, a written choice for students, a private record linking approved work to codes, and forms for reports and ideas.
- Transcripts follow the official site: a daily check brings corrections into the dataset, the PDFs, Explorer and the public site; passage numbers stay put; changed passages are logged with old and new words; anything that looks wrong waits for a person.
- Every passage is now published; 176 carry a note where the speaker's name or a word may be wrong. `review-1` no longer asks what the site should show.
- Public site restyled in the CrimConsortium colours and fonts, with a light/dark switch and links to the CrimConsortium dashboards and tools.
- Public site: text runs to the page's right margin, darker gray text in light mode, a new headline, and a site icon (a speech bubble with quotation marks).
- Phase 7: launcher for Ubuntu and macOS, offline test, user guide, student setup sheet, release checklist.
- Not yet tested: use by students, macOS, and first-time setup on a Windows computer with nothing installed.

## 0.1.0 (development, never released)
- Phase 0: compared existing tools and decided what to reuse.
- Phase 1: pinned source, exact parser, speaker roles, quality checks, inventory, proposed release filter, tests, documents.
- Class review: offline student packets, a reader for returned files, agreement results, and approved answers and categories feeding back into the tool.
- Phase 2: keyword search with filters and context, exact-quote checker, optional search by meaning, a 44-question comparison, and a second class assignment for judging search results.
- Phase 3: local app with search, Ask and a class screen, rules that check every AI claim, and a Windows launcher. Search now shows turns whose speaker is in doubt.
- Phase 4 (pilot): frozen, versioned codebooks; AI coding of every eligible turn with a status for every code; counts with denominators; CSV and JSONL exports; student coding packets; Cohen's kappa and Krippendorff's alpha; approved class answers recorded as human decisions that AI runs never change. A Systematic analysis screen shows each count and the passages behind it.
- Phase 6: static public beta site with a beta banner, limitations and roadmap, help and about pages; 143 interview pages with a link to every passage; held-back passages never published; passage search in the browser that finds 32 of 44 test questions; class exercise for using it. Live at https://ohcpexplorer.crimconsortium.com since 2026-12-27.
- Class assignment `review-3`: students judge real AI claims against the quoted words.
