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

## Report 0943

**Result:** uninstall, a repair and a new assets pack leave every file of the user's. All findings (1–4, 9, 11's half)
happened on `main`: the same tests on the old scripts gave 22 failed of 26. Now they pass.

**What changed**
- **Uninstall** knows what is the app's (Blender's files by a list the installer now writes, the app's by place and name)
  and removes only that; one line says how many of the user's stay and where. Links and junctions are never entered.
- **Repair:** a damaged Blender folder is renamed with the settings in it, the new one put in place, then the settings move.
  Nothing of the user's is ever in `_unpack`. What an older installer left there is taken out first. The user's files in
  Blender's folder go back to their place.
- **Pack** (one rule in install, uninstall, app): an unreadable list = every file the new pack does not have comes along;
  names go on, " (own)", " (own 2)"; a pack file the user changed counts as the user's too.
- **App:** a staged pack is checked file by file before every swap; a damaged one is thrown away and the old one stays. A
  swap that was stopped is finished or taken back. Cancel works during "Checking every file". Two apps each load and
  unpack under their own name. Online access is asked at the press, before the first byte and before the check.

**Tested on the 4-core Linux machine** (the real scripts in PowerShell 7.4.6, a small made-up install)
- Stopped at every line of the installer (Blender, pack) and the uninstaller, then run again: 612 stops, 0 lost.
- App: the swap stopped before and after its file calls, then started again: always one whole pack and both own files.
- New: `tests/test_installer_keeps_files.py` (32), 17 more in `tests/test_assets_install.py`.
- The check of a staged pack: reading 300 MB takes 0.25 s here from memory; on a cold disk it will be longer (not measured).

**On GitHub's Windows machine (Windows PowerShell 5.1), in the full run:** green (run 52430853440).
- A repair stopped after each of its 6 moves, then finished, and the state an older installer's stop left: 12 files and
  the settings there, by their SHA-256 (the pack's list was unreadable); 224 s.
- Uninstall: 8 files in the install folder and a junction stay, nothing of the app's does; every file of the pack folder with
  the unreadable list is in Documents, by its SHA-256.

**Independent check** (a subagent that did not write it): no way found to lose settings or a project by a stop. Ten points,
repaired unless named under "Left open": the app's console log stayed behind after every normal uninstall · an older Blender
without its marks stayed · the user's empty folders and `desktop.ini` went · changed pack files were dropped · files in
`Fresing Assets.new` · `installed.txt` now goes last · short refusals by a virus scan are tried again · a read-only leftover
· the pack folder as a junction.

**Outside the brief's file list:** `pccheck/lines/app.py` (three lines: the PC check's own pack test must say it is online),
`docs/COMPANY-USE.md` and its copy (what uninstall removes), guide, README-install.

**Left open**
- A project saved inside the installed extension's `data/` folder counts as the app's. Other extensions' folders go with the
  settings.
- A folder the user names exactly like the installer's own (`blender-5.2.3-windows-x64.old`) loses its Blender files at the
  next Install.bat; own files and settings in it stay.
- Paths over 260 characters with Windows' long paths off: uninstall says "in use, restart" (the default folder is far below).
- The Windows job i takes 11.5 min now (planned 6.3); `WIN_INSTALL` in `tools/ci_layout.py` was not touched (its limit still fits).

**Runs:** two full runs. The first was red: the PC check's stored copy was not written again (mine) · a stopped swap left a file
that only an administrator can read, on Linux only (mine, found because GitHub is no administrator) · a stopped pack install
left `_assets_unpack` (mine, found by the Windows job, re-run alone) · 16 Windows jobs waited more than 15 min for the build
(GitHub short of machines) · `test_nasty_rails` 5.09 against 5.0 (slow machine) · Defender's own service did not answer once
(0x800106ba; the check asks again now). The second was green. **Model:** Opus · High, right for this.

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

### 0947 – The guide says what the app does

Repeated all eight findings on Linux with Blender 5.2.3. Changed eight guide files, the **Render again** and **Moves the water** tooltips, five search questions and What's new. Only the two tooltip strings differ in the Python files.

- **7–8.** With a start set for 22:00, both jobs waited after **Render again** and no renderer started. **Start now** starts all waiting jobs. The 896 × 896 m terrain at 0.5 m gave 401,408 triangles without texture baking. The guide now calls 400,000 a target.
- **9–10.** The sea moved round the machine with Detailed surroundings and terrain. One part kept its wet band at 80,000 triangles below the top of the band and lost it at 80,001. Foam is separate.
- **11–12.** Both menus ended at pose 39. Search in the left panel found pose 40. Saved scenes was second and open in All functions. With 20,001 scene objects the app asked for **Build & play**.
- **13–14.** At 28.6° and 20 °/s the panel said 1.68 s. At 25 frames/s it warned at 1.66 s and accepted 1.67 s. Milling ends with **Take it apart** at step 14. Both missing lessons are in the list.

Eight temporary checks failed on the old words and passed on the new ones. The 55 guide tests passed (Chromium through Playwright for the browser check after the command-line browser stalled), as did 23 focused tests including the sea film. Built and checked the HTML, checked both tooltips in Blender and ran the strict tooltip check and precheck. After the fix on main, all three bus-note tests passed too.

One `[full run]` requested with this report. No behaviour change or further fix proposed. GPT-6, one builder, no subagents. Low effort suits the wording. The checks took most of the time.
- Merged `main` and kept 0937’s rules for restarting a film alongside the timing for **Render again**, **Start later** and **Start now**.
- Added “does render again wait for the queue” to `SEARCH-WORDS.md`. `#queue-stop` moved from fourth to first in the app. All 20 app search and 147 guide tests passed locally (Chromium through Playwright on localhost).
