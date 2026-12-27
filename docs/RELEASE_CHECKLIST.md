# Release checklist

Versions 1.0.0 and 1.1.0 were released on 2026-12-27 with Scott's approval. Version 1.1.0 repairs the public site's search and adds the download button. The items under "Not checked" are still open for both.

## Checked by the assistant on Scott's RTX computer

- [x] All automated tests pass (TESTING.md has the count and date).
- [x] Works offline after setup: a test blocks the internet and search and the app still work (`tests/test_offline.py`).
- [x] Nothing the user opens loads files from the internet.
- [x] `Start Explorer.sh` set up a fresh copy from nothing and opened the app in 20 seconds.
- [x] The public site builds only with an approved release filter, and held-back passages are not published.

## Not checked

- [ ] `Start Explorer.cmd` first-time setup on a Windows computer with nothing installed (tried only with setup already done).
- [ ] macOS.
- [ ] A single-file installer that needs no Python. Not built: it would take several days to make and test across systems. Python plus a launcher is the release.
- [ ] Any student use of the packets (spring 2027).

## Decisions for Scott, one at a time

1. ~~Approve the public site after previewing it~~ (approved 2026-12-27, decision 44), and give a reporting email address (consortium@crimrxiv.com, decision 45).
2. ~~Approve deploying the site (free static hosting) and pointing `ohcpexplorer.crimconsortium.com` at it~~ (approved 2026-12-27, decision 46).
3. ~~Approve making the repository public, and the licences in `LICENSE` and `DATA_LICENSE.md`~~ (approved 2026-12-27, decision 53).
4. ~~Approve tagging the release `v1.0.0` on GitHub~~ (approved 2026-12-27, decision 54).
