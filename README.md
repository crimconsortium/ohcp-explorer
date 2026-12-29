# OHCP Explorer (working name)

Ask questions of interview transcripts and see the exact words, and who said them, behind every claim. Then code the transcripts, with or without AI, and get counts you can check.

It runs on your own computer. There are no accounts, subscriptions or tracking, and nothing you do is sent anywhere unless you turn on a connected AI yourself.

## Two ways to use it

- **Working on my own.** Search, ask, code and count by yourself.
- **Running a class or team.** Send coding packets to students as files, collect the files they return, compare their coding, and settle disagreements. No server and no student accounts.

## What works today

This is an early build. The table says what exists, not what is planned.

| Part | Status |
|---|---|
| Transcript database with speakers, exact positions and stable IDs | Working |
| Quality checks, file inventory and proposed release filter | Working, awaiting human review |
| Search with filters and surrounding turns | Working |
| Exact-quote checker | Working |
| Student packets for checking transcripts and search | Working, not yet tried by a student |
| Asking questions, with an AI on your computer or one you connect | Working; tried with qwen3:14b on an RTX 5070 Ti |
| Local app in your browser | Working |
| Coding, alone or as a class | Pilot built: frozen codebooks, AI coding of every eligible turn with counts and denominators, student coding packets, agreement figures. Runs start on the command line; results, with the passages behind every count, are in the app |
| [Public beta website](https://ohcpexplorer.crimconsortium.com/) | Live. Follows the [dataset](https://github.com/crimconsortium/criminologystories) by itself |

## Try it

You need Python 3.11 or later. **On Windows, open `Start Explorer.cmd`; on Ubuntu or macOS, run `./"Start Explorer.sh"`.** The first time, it sets everything up. See the [user guide](docs/USER_GUIDE.md).

Search works without an AI. To ask questions, install [Ollama](https://ollama.com/download) and run `ollama pull qwen3:14b`, which suits a graphics card with 16 GB of memory.

To use the command line instead:

```
python -m venv .venv
.venv\Scripts\activate          (Windows)
source .venv/bin/activate       (macOS or Linux)
pip install -e ".[dev]"
explorer fetch                  downloads the transcripts at a fixed version
explorer build                  builds the local database, in seconds
explorer turn ohcp:marvinwolfgang:t0062
explorer search "drug courts"    finds passages, best first
explorer app                    opens the app in your browser
explorer code run --codebook pilot --interviews 5   codes turns with a frozen codebook
explorer code report RUN        counts, with what they are out of
explorer report                 writes the reports folder
pytest
```

## The first collection

It starts with the [Oral History of Criminology Project](https://www.criminologystories.com). Everything specific to that collection sits in `collections/ohcp/`, so another collection needs a new folder, not new code.

## Read next

[Quality report](reports/QA_REPORT.md) · [Search test](reports/SEARCH_TEST.md) · [User guide](docs/USER_GUIDE.md) · [Class guide](docs/CLASS_GUIDE.md) · [Teaching materials](docs/teaching/README.md) · [Project](docs/PROJECT.md) · [Requirements](docs/REQUIREMENTS.md) · [Architecture](docs/ARCHITECTURE.md) · [Data dictionary](docs/DATA_DICTIONARY.md) · [Methodology](docs/METHODOLOGY.md) · [Testing](docs/TESTING.md) · [Decisions](docs/DECISIONS.md) · [Known issues](docs/KNOWN_ISSUES.md) · [Roadmap](docs/ROADMAP.md) · [Reuse check](docs/REUSE.md) · [Budget](docs/BUDGET.md) · [Handoff](docs/HANDOFF.md) · [Release checklist](docs/RELEASE_CHECKLIST.md) · [Changelog](CHANGELOG.md)

## Help improve it

Report a mistake, suggest an idea or propose a change: see [how to help](CONTRIBUTING.md). Everyone who improves the tool can be credited in [CONTRIBUTORS.md](CONTRIBUTORS.md).

## Licenses

Code: [MIT](LICENSE). Transcripts and material derived from them: [CC BY-NC-SA 4.0](DATA_LICENSE.md).

This software was built with AI assistance under human direction.

## Using it with a class

Students check passages in a browser, add their own categories and return one file. They need no accounts or installation. `explorer class make` writes the packets. See [the instructor guide](docs/CLASS_GUIDE.md).

## Public site (beta)

```
explorer site build
python3 -m http.server 8801 -d data/ohcp/site
```

Then open http://127.0.0.1:8801. Every passage is published; passages whose speaker or wording is in doubt carry a note. A search can be downloaded as a CSV file or turned into a one-page "research brief" that counts how often the word is said. The live site is at [ohcpexplorer.crimconsortium.com](https://ohcpexplorer.crimconsortium.com/).
