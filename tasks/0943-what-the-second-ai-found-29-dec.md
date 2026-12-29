# 0943 – 0948 – Installer, updates, server, guide: what the second AI found, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0942/a, b, c/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for all:** read your section and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look round once in the same function for its brothers. Only the files of your section. No new look, so no OK of the owner needed:
one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0943 | Uninstall, repair and a new assets pack never take the user's files | worker · Opus · High | now |
| 0944 | An update ends with the right version or the old one, and asks the network only when it may | worker · Opus · High | now |
| 0945 | The render server loses no picture and sends no other | worker · Opus · Medium | when 0937 is on `main` (`server/sender.py`, `ops_server.py`) |
| 0946 | Restore keeps your work; a crane's load chart keeps its warning and its settings; the lifting guide | **second AI builds** (`tasks/SECOND-AI.md`), the lead checks | now |
| 0947 | The guide says what the app does | **second AI builds**, the lead checks | now |
| 0948 | A lifted cable's clash check misses nothing thin | **second AI builds**, the lead checks | when 0870d is on `main` |

# 0943 – Uninstall, repair and a new pack

**Files:** `installer/*.ps1`, `fresing_render/installer_files/Uninstall-FresingRender.ps1` (the same file twice: keep them equal), `core/assets_install.py`, `blender/assets_install.py`, `tools/ci_windows_install.ps1`, their tests. **Not:** `core/updates.py`, `update_helper.py`, `blender/updates.py` (0944).
From 0942b:
1. **1 •:** Uninstall deletes the whole install folder, also a project somebody saved in it, while it says "Your projects, renders and backups are kept". It removes only what the installer and the app put there; anything else stays where it is, the folder with it, and one line says what stayed.
2. **2 •:** a repair moves the only `portable` folder into `_unpack`, and the next try deletes `_unpack` first. The settings are never only in a folder that the next run throws away; a stop at any line, then a repair: settings there.
3. **3 •, 4 •:** a pack list that cannot be read counts nothing as the user's own, and the old folder goes; a second file of the same name overwrites the first " (own)". Not readable: everything the new pack does not have is carried over. Names go on counting. The same rule in all three places (install, uninstall, app).
4. **9:** a staged pack is checked file by file before the old one goes, at every start that swaps. Smaller points: a swap that was interrupted, Cancel during "Checking every file", two Blenders that load the same pack.
5. **11, the pack's half:** online access is asked again at the press of the button and before the first byte.
**Independent check: yes** (a subagent that did not write it: Windows, and the user's files). It reads the PowerShell line by line for Windows PowerShell 5.1 and looks for a stop between any two lines.
**Done when** also: the Windows job of the `[full run]` tries: a project in the install folder at uninstall · a repair stopped after each move · an unreadable pack list. All files there afterwards, by their sum.

# 0944 – An update ends with the right version or the old one

**Files:** `fresing_render/update_helper.py`, `core/updates.py`, `blender/updates.py`, `selftest.py` (only its check for updates), `docs/COMPANY-USE.md` and its copy in `licenses/` (only the lines on updates and registry keys), their tests.
From 0942b:
1. **7:** no backup, no update: it stops before anything is touched, says why (disk full) and starts the app that was there.
2. **8 •:** any readable version counts as success for throwing the backup away. Only the expected one does; else the backup goes back, layout too.
3. **10:** an update address that was set but cannot be read now stops the check with one line. It never falls back to GitHub by itself: a company set it on purpose.
4. **11 •:** `preflight` does not ask for online access. Asked again at the press and before the first byte, at every way in (start, Check now, Update now, self-test). What "off at start" leaves on is said in the company guide.
5. Smaller points: a second Blender started while it waits for the first · a template folder that cannot be written is reported, not "updated" · one download name per process (`core/updates.download`; 0943 uses it for the pack).
**Independent check: yes** (Windows-only paths, the user's installation).
**Done when** also: every step of the helper made to fail once, one after the other: afterwards the app starts with the old or the new version, never plain Blender, and its window says which.

### Report 0944 (29 Dec)

**Result.** An update ends with the expected version or with the old one, its layout too, and the app says which. All points of the
brief are built. The new tests (53 of 54 in `tests/test_update_end_0944.py`, 7 of 7 in `test_updates_blender.py`) fail on the code of
before – some of them only because a function they call is new.

**What changed**
- **No safety copy, no update** (7): nothing is touched, the message says why (disk full: how much room), the app starts.
- **Only the expected version counts** (8): anything else, a half-deleted folder too, gives way to the safety copy.
- **A set address that cannot be read** (10) stops the check with one line; never GitHub instead.
- **Online access** (11) is asked at the press, before every request and at every piece of a download. The company guide says what
  "off at start" leaves on and names both registry places.
- **Smaller points:** a second Blender is waited for · a layout that cannot be written is said · one download name per process.
- **Every step made to fail once** (3 kinds of update × 3 kinds of error, each more than 25 steps): always one start of the app, always
  a whole old or whole new version, and its words fit.

**Independent check** (a Claude subagent that did not write it, two rounds, with real Blender 5.2.3). All my own tests had passed; it found:
- a new version that cannot start was called "Updated": Blender's second try does not switch it on and says OK;
- two updates at once took both versions away; · a stalled installer blocked every later update;
- after a put-back that failed, the next update threw the only whole copy away, and "still works" was said about mixed files;
- round two, in my repair: an old version that cannot start could not be updated any more; two gaps in the new notes.
All mended with a test each; its real-Blender scenes repeated afterwards: right each time.

**Measured** (4-core Linux test machine): real app updated in its window: "save" 37 of 37, "without saving" 37 of 37 checks ("save" was run before
the check's repairs, "without saving" between its two rounds; the full run repeats them).

**GitHub: two full runs.** The first (52416581157) was red: with online access off, "Update now" named that before a delayed queue
start (old test, order put right), and the PC-check record needed writing again – both could have been found locally: `test_queue_safety.py`
names `preflight`, `test_pccheck_split.py` guards every PC-check line. Its nine red Windows jobs never tested anything: one hung in the code fetch, eight gave up after 15 min
waiting for the build job (`tools/ci_wait_build.py` got HTTP 403 in all eight, while the build was done); r35 hung in the
code fetch too. The second (52431425770) is green, the Windows in-app update with it, after one re-run of "test suite 19": all its
tests had passed, but it reached the 15-minute limit in its clean-up.

**Left open**
- **For 0943** (`blender/assets_install.py`, not touched): `check` / `download` there should pass `allowed=updates.may_ask`, use
  `core.own_name` + `clear_downloads`, and never `offer.get("index_url") or DEFAULT_INDEX_URL` on an empty address.
- An add-on or driver that kills Blender while it closes, before its words are written: the old version comes back at every update.
  Rare; the message names Install.bat.
- A config folder that is away as a whole (a share) still counts as "no address set". Rare, by reading only.
- **Windows:** the time limit's `taskkill`, read-only files and the read of a held file were only read, not tried there.
- **For the lead, CI:** `ci_wait_build.py` does not say *why* GitHub refuses (403, probably its request limit when many runs go at
  once) and gives up the whole job for it; "test suite 19" ran 14.3 min of tests against 7.9 planned for the job.
- Small edits outside the listed files: `update_window.py`, `blender/prefs.py` (one label), `pccheck/lines/app.py` (one argument),
  `docs/UPDATES.md`, `docs/guide/050-start.md`.

**Model:** Opus · High was right: the hard part was what the author's own tests did not see.

# 0945 – The render server loses no picture and sends no other

**Files:** `server/farm.py`, `share.py`, `sender.py`, `receiver.py`, `store.py`, `blender/server_link.py`, `ops_server.py`, `docs/COMPANY-USE.md` and its copy (only the lines on the server), their tests.
From 0942b: **5 •** (a manifest that cannot be read now is no broken one: the run stays, tried again) · **6 •** ("Saved …" only when the file is on this PC, checked by its sum; the server keeps the run until then) · **12** (only the pictures the film uses) · **13** (deleting that failed is said and tried again) · disk reserve · whose cache is cleared.
**Done when** also: 100 films with a random fault each (no read right, stop of server, sender or a worker, disk full): every picture ends on the PC, or the job says which is missing.

# 0946 – Restore and load charts keep what was yours (the second AI builds)

**Branch:** `task/0946-restore-and-charts`. **Files:** `blender/backups.py`, `ops_backups.py`; `blender/ui_lifting.py`, `ops_lifting_make.py`, `core/lifting_library.py`; their tests; `docs/guide/020-start-here.md`, `130-lifting.md`, `160-lifting-equipment.md`; `changes/0946.md`. One commit a point.
From 0942c:
1. **1 •:** a project never saved: Restore says the work is kept, and keeps nothing. Write the backup first, in the folder of unsaved work; if that fails, do not restore. The words afterwards say where it is.
2. **2 •:** Enter your chart takes SAMPLE off an A-frame whose load table (per tilt) is still the sample's. For an A-frame the radius buttons go away and Load per tilt is named; the mark goes only when the table that is used has changed. A lost warning on a lift is the worst that can happen here.
3. **3 •:** a chart read from CSV loses "hook block included" and the wind limit. Kept from the chart it replaces (same configuration); where there is none, or they differ, asked before writing. No capacity changes.
4. **4, 5, 6, 15:** the guide's lines only (the calculation with two winches, which files can be placed, pick first, the kinds of format 1.1).

# 0947 – The guide says what the app does (the second AI builds)

**Branch:** `task/0947-guide-says-what-it-does`. **Files:** `docs/guide/` without the three files of 0946; tooltips in `blender/ops_queue_pc.py`, `blender/ops_moving_water.py`; `changes/0947.md` only when a tooltip changed.
From 0942c: **7 – 14.** Words only, short, in the guide's own tone (`docs/guide/README.md`): the behaviour stays. Where the behaviour itself is wrong in your eyes, one line in the report, no change. New questions in `tests/data/guide_questions.json` only where a reader would now ask something else.

# 0948 – A lifted cable's clash check misses nothing thin (the second AI builds)

**Branch:** `task/0948-lifted-cable-between-its-points`. **Files:** `blender/cable_lift.py` (`lifted_lines`), `blender/paths_ground.py` (the check of a cable against parts); their tests; `changes/0948.md`.
**0942a, 1 •:** the check measures at points up to 35 cm apart, so a 10 cm part between two of them is cut through and nothing is said. The distance to the line between the points counts, for lifted and for laid cables alike. Only near a part (its box first): the check of the lift film may take at most 1.2 × as long (measured).
**Done when** also: a 5 cm cube at 200 random places along the cable, touching or 20 mm off: every hit found, none invented.

---

## Reports
