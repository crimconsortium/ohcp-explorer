# What already exists, and what we will reuse

Checked December 27, 2026, from each project's own pages. None was installed or tested.

**Recommendation:** build one small coding screen, and export to other tools for everything else. None of the tools reviewed was found to combine who-said-it, exact-text checks, blind student packets without a server, and counts with stated denominators. That screen is the only coding interface we should build.

| Tool | License | What it offers | Several coders or a class | Decision |
|---|---|---|---|---|
| [QualCoder](https://github.com/ccbogel/QualCoder) | LGPL-3.0 | Mature desktop coding, coder comparison, optional AI, and REFI-QDA exchange files ([manual](https://qualcoder.org/doc/en/)) | One coder at a time, then merge | **Interoperate** by export |
| [AQDA](https://github.com/tseidl/aqda) | MIT | Local web app using Ollama; refuses a quote it cannot place exactly once | Sharing in turns | **Borrow** the exact-placement rule |
| [quallmer](https://github.com/quallmer/quallmer) | [GPL-3](https://cran.r-project.org/web/packages/quallmer/index.html) | R package: codebooks, agreement statistics, audit trail, Ollama | Statistics only, no screen | **Interoperate** by CSV; copy no code |
| [Taguette](https://www.taguette.org/faq.html) | BSD-3-Clause | Simple, friendly highlighting | Live teamwork needs a server; [no agreement statistics](https://librarycarpentry.github.io/lc-qualitative-taguette/aio.html) | **Ignore**, except its simplicity |
| [Kotaemon](https://github.com/Cinnamon/kotaemon) | Apache-2.0 | Document question-answering with citations | Not for coding; not aware of speakers | **Borrow** ideas for showing sources |
| [TACIT](https://github.com/NYCU-FUN-TECH-LAB/TACIT) | MIT | Speaking units, blinded samples, coder sheets, several agreement measures, local models | Yes, by file | **Borrow** the design for packets; new and little used |
| [ACE](https://github.com/usyd-soles-edu/annotation-coding-environment) | MIT | Local files, agreement, Windows installer, no accounts | Yes, by file | **Borrow** the classroom flow |
| [Potato](https://github.com/davidjurgens/potato) | GPL-3.0 | Large annotation projects, agreement | Yes, on a server | **Ignore**; copy no code |

**Rules**
- MIT, BSD and Apache code may be reused with credit. No GPL or LGPL code goes into this MIT project.
- We exchange data with other tools through CSV first. A [REFI-QDA export example](https://pypi.org/project/qualcoder-mcp/0.12.0a0/) exists if time allows.
- From our own abstract tool, we reuse the ideas of checking repeated labels, matching short labels to full names, and judging the speaker from the content. They were rewritten and tested here.
