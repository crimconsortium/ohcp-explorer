# Proposed release filter

This decides what the future public site may show. It is a proposal. The software refuses to build public files until the filter is marked approved.

| Decision | Turns | What the visitor sees |
|---|---|---|
| Publish | 14,355 | The turn as printed |
| Publish with a notice | 163 | The turn as printed, plus a note such as "speaker uncertain" |
| Withhold | 54 | "Passage withheld pending review", with a link to the original interview page |

**Withheld by default:** possible off-the-record remarks; health and death; family; third parties and victimization; a speaker's own arrests or drug use; and turns whose speaker is in serious doubt.

**Limits**
- It covers only the new site. The same words are already public in the source repository and on the interview pages.
- It relies on word patterns and will miss some sensitive passages.
- Clearing or withholding a turn is recorded in `collections/ohcp/release_filter.toml`, with history in Git.
