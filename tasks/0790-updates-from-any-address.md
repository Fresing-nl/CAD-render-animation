# 0790 – Updates from any address: a folder, our own server or GitHub

**Who:** worker · **Model:** Opus · effort High (installer, update, release tooling) · **Status:** running · **Branch:** `claude/compassionate-planck-mj8214`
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

- [x] the test of step 1 is green with no network, on Linux and on GitHub's Windows machine
- [x] an old installed version (0.2.16, or the oldest that still installs) updates from the new files
- [x] `[release rehearsal]` run green; both jobs shown to work against addresses that answer 404 without a key
- [x] a subagent that did not write it tried to break it: half a file, wrong checksum, a folder with an older version, a path with spaces, a server share path
- [x] tests green on GitHub, `changes/0790.md`, report below, queued for the merge train (CLAUDE.md section 2)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 21–22 Dec 2026, Opus · High – right for this task (release machinery, code already
on every PC). Branch `claude/compassionate-planck-mj8214`.

**What changed:**
- **The fault was as the lead read it.** Release files in a folder, no network: the old app read the list there and then went to
  GitHub for the zip (test red before, green now: `test_real_release_files_in_a_folder_update_without_network`).
- **The published `index.json` names the zip beside it.** The app (`core/updates.package_url`) takes it from the folder, share or
  own server it looks in – also with the list of an older release, which names GitHub. For GitHub's "latest" it asks that
  version's own release, so a newer release in between changes nothing. The assets pack's zip follows the same rule.
- **A failed download says why.** The app reads the list once more, in the background: a newer version took its place (Try again
  takes that one), the folder cannot be reached, the file is missing, incomplete, damaged or not the one named. Nothing is
  installed or left behind. A list without a checksum is refused.
- **Release jobs:** a new job "Fetch the published files back into a folder" reads the release with the workflow's key; the Windows
  check updates from that folder; "Offer the release" asks GitHub with the key (`release_tools.py offered`). A rehearsal is now
  a **draft**, which answers 404 without a key.
- **`tools/release_folder.py <version> <folder>`** (with the assets pack; checks size and SHA-256; zips first, `index.json`
  last; safe on a folder in use). `docs/COMPANY-USE.md` (+ the shipped copy), `docs/UPDATES.md`, README-install and CLAUDE.md
  corrected.

**Tested and measured:**
- **GitHub, one full run with rehearsal, green: [run 50928273788](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/50928273788)**, 15.9 min, 162 jobs, no re-run.
  Windows part u: the old build updated itself from a share (`\\localhost\D$\…\update listing é\index.json`) with every web address
  cut off. Rehearsal: "without a key … answers 404"; the installed old version updated itself from the draft's files; the
  offer check read the draft with the key; the draft is deleted again.
- **Real 0.2.16** (Linux build, real app, 4-core web machine): updated itself to this branch's build from a GitHub-like server
  (31 s) and from a folder without network (33 s): 35 of 37 checks each; the two others ask for the "Updating…" window, which
  0.2.16 does not have. This branch's old build: 74 of 74 in both ways, and 37 of 37 (folder) again after the last fixes.
- `release_folder.py 0.2.613` and `0.2.614` against the real GitHub: right (0.2.613: 4.9 s).
- **Independent check** (one subagent that did not write the code, 129 tests): held – half and wrong files, an older / the same
  version, spaces, accents, `%`, `#`, 12 spellings of a share (Windows simulated on Linux). Found and fixed, with tests: "Re-run failed
  jobs" would have left a release published but never offered (hence the job of its own); an outage was blamed on "a newer
  version"; Try again froze the window up to 12 s and could install another version than the one confirmed; odd lists gave a
  traceback; `index.json?key=…`, `Index.json` and the folder's own address; two people filling one folder at once.

**Open points / follow-up tasks:**
- **Apps already installed, once in a while:** a version from before this one asks "latest" for the zip. When a newer release came
  between its check and Update now, the download fails with "HTTP 404" and nothing is installed; Try again fails too, until
  Help > Check for Fresing Render updates or a restart. It cannot be fixed from here; it ends with the first update to a
  version that has this task.
- Not shown by a rehearsal: `gh release edit --latest` itself (a rehearsal must not become the newest). The first real release after the merge
  shows it, in "Offer the release to the apps".
- A real company server and a mapped drive were not tried; the share was the test machine's own (`\\localhost`).
- An app from before this version that looks at its own server with a query in the address (`…?key=1`) does not find the zip of
  the new lists; no such PC is known.
- `--no-pack` leaves an older `assets.json` in the folder as it is, and says so.
