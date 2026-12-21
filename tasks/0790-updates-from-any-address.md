# 0790 – Updates from any address: a folder, our own server or GitHub

**Who:** worker · **Model:** Opus · effort High (installer, update, release tooling) · **Status:** open – can start · **Branch:** `task/0790-updates-from-any-address`
**Area:** `core/updates.py`, `core/assets_install.py` (addresses only), `tools/release_tools.py`, `tools/ci_update_test.py`, `tools/ci_windows_install.ps1` (`-UpdateFrom`), the jobs `release-check` and `release-latest` in `.github/workflows/tests.yml`, `docs/COMPANY-USE.md`, `docs/UPDATES.md`, their tests

## Goal

The app updates itself from the place it is told to look in, whatever that place is. The release check no longer depends on GitHub answering without a key.

## Background (lead, read in the code, not run)

- `release_tools.prepare` writes the full GitHub address into the published `index.json`; `updates.archive_url` keeps a full address. So a PC pointed at a company folder (`Install.bat -UpdateUrl`, `docs/COMPANY-USE.md` "Holding one approved version") reads the folder's `index.json` but **fetches the zip from GitHub**. The guide says "never on GitHub": wrong for release files as published.
- Relative names (`./x.zip`) are already understood by the app (`archive_url`) and by Blender.
- `release-check` and `release-latest` read `github.com/…/releases/…` without a key.

## Do

1. **Show the fault first:** real release files in a folder, `-UpdateUrl` to it, network off: a test that fails today.
2. Published `index.json` and `assets.json` work from where they lie. Check what that means for `releases/latest/download/` when "latest" changes between reading the list and fetching the zip (size and SHA-256 must refuse, in plain words, and a second try must work), and for apps already installed (0.2.16 and newer).
3. The two release jobs fetch with the workflow's own key, or from a folder made in the job, so they pass without public access. What they prove today stays proved: an installed old version updates itself, and the newest release is offered.
4. `tools/release_folder.py <version> <folder>`: puts the files of one release into a folder, ready for `-UpdateUrl`.
5. Correct both documents.

## Not in this task

How our own PCs get their updates later (the owner's choice), keys inside the app, the front page.

## Done when

- [ ] the test of step 1 is green with no network, on Linux and on GitHub's Windows machine
- [ ] an old installed version (0.2.16, or the oldest that still installs) updates from the new files
- [ ] `[release rehearsal]` run green; both jobs shown to work against addresses that answer 404 without a key
- [ ] a subagent that did not write it tried to break it: half a file, wrong checksum, a folder with an older version, a path with spaces, a server share path
- [ ] tests green on GitHub, `changes/0790.md`, report below, queued for the merge train (CLAUDE.md section 2)

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
