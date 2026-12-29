# How to help

You do not need to write code. Reports of mistakes are as useful as fixes.

| You found or want | Do this |
|---|---|
| A wrong word or speaker in a transcript | Use the [transcript correction form](https://github.com/crimconsortium/criminologystories/issues/new?template=transcript-correction.yml). Transcripts are corrected in [the dataset](https://github.com/crimconsortium/criminologystories) first, and this tool follows. Please do not edit transcript text here |
| Something in the tool that is broken or misleading | [Report a problem](https://github.com/crimconsortium/ohcp-explorer/issues/new?template=problem.yml) |
| An idea, a code or a category | [Suggest it](https://github.com/crimconsortium/ohcp-explorer/issues/new?template=idea.yml) |
| To change the code or the documents | Open a pull request, described below |
| No GitHub account | Write to consortium@crimrxiv.com |

## Proposing a change

1. Read the [architecture](docs/ARCHITECTURE.md) and [known issues](docs/KNOWN_ISSUES.md).
2. Fork the repository, make one change, and run `pytest`.
3. Open a pull request. Say what changes for the person using the tool, how you checked it, and whether AI helped.

Scott Jacques reviews and approves every change. Some rules do not bend: transcript text is never edited, every quotation is copied by software from its source, AI results are labeled as unchecked until people check them, and student records never enter this repository.

## Credit

GitHub records your part in every merged change. [CONTRIBUTORS.md](CONTRIBUTORS.md) names everyone who helped, in code or not, and explains how to choose your name or stay unnamed.

By contributing you agree that code is shared under the [MIT license](LICENSE), and that material drawn from the transcripts is shared under [CC BY-NC-SA 4.0](DATA_LICENSE.md).
