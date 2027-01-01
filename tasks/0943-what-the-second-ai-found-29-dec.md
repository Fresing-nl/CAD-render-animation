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

**After the train sent it back** (0943 landed first; only `docs/COMPANY-USE.md` and its copy conflicted): `main` 0.2.713 merged, a third
full run (52475663760) green after one re-run of three pieces – r11 and r31 had hung in the code fetch, "test suite 26" had run out of time.
Read against 0943's uninstaller: its rules take what an update can leave behind (`.fresing_render-back`, `-failed`, `.new`, `fresing_update/`).

**Left open**
- **The assets pack** (`blender/assets_install.py`, 0943, on `main` since 0.2.712): asks online access at the press and before the
  first byte, not all through the download (`allowed=` of `core.download` would do that). With an address that cannot be read it
  asks nobody (tried after the merge).
- An add-on or driver that kills Blender while it closes, before its words are written: the old version comes back at every update.
  Rare; the message names Install.bat.
- A config folder that is away as a whole (a share) still counts as "no address set". Rare, by reading only.
- **Windows:** the time limit's `taskkill`, read-only files and the read of a held file were only read, not tried there.
- **For the lead, CI:** `ci_wait_build.py` does not say *why* GitHub refuses (403, probably its request limit when many runs go at
  once) and gives up the whole job for it; "test suite 19" ran 14.3 min of tests against 7.9 planned for the job.
- **For the lead, soon:** "test suite 26" passed with 14.9 of its 15 minutes (planned 8.7), so it can stop anybody's run:
  `test_two_cranes_agree_0936_b.py` has no time in `tools/ci_times.json`, and on the first, slow machine most of its files took 2 to 4
  times theirs.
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

**Starts from** `claude/youthful-wright-2bzrhs` (0870d, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first.
**Branch:** `task/0948-lifted-cable-between-its-points`. **Files:** `blender/cable_lift.py` (`lifted_lines`), `blender/paths_ground.py` (the check of a cable against parts); their tests; `changes/0948.md`.
**0942a, 1 •:** the check measures at points up to 35 cm apart, so a 10 cm part between two of them is cut through and nothing is said. The distance to the line between the points counts, for lifted and for laid cables alike. Only near a part (its box first): the check of the lift film may take at most 1.2 × as long (measured).
**Done when** also: a 5 cm cube at 200 random places along the cable, touching or 20 mm off: every hit found, none invented.

---

## Reports

### Report 0945 (29 December 2026)

**What changed** (each finding was first repeated on the old code; the new tests fail there: 28 of 29 – a few only
because a function they ask did not exist –, and all four quarters of the 100 films: 20 said "Saved" with a picture, the video or
the note beside them not on the PC)

| Finding | Before | Now |
| --- | --- | --- |
| 5 • | a list the server could not read for a moment: the whole render was thrown away | "not there", "cannot be read now" and "damaged" are three answers; it stays and is tried again every 5 s; a damaged one keeps its pictures 7 days |
| 6 • | "Saved …" while a picture or the video had never arrived; the server deleted its copy | Saved only when every file is on this PC, compared by checksum; the server keeps the render until then. What it cannot give after 3 minutes: the job fails and names it ("Not here: pictures 3, 5–7 of 1–12"); Render again brings the rest |
| 12 | a 2-frame project with a row of 1,000 pictures sent all of them | only the numbers its films and pictures show (start, length, offset, cyclic as Blender counts: compared with Cycles renders), and the one the project names |
| 13 | a render that could not be deleted: nothing said, never tried again | the job says so; tried again every 5 s, also after a new start |
| disk reserve | a part that stands twice in a file counted once; a copy of a finished frame was not counted | both count |
| whose cache | "Delete it there at once" cleared the user's other projects too | this project's files only |

**100 films, a random fault each** (no read right, server, sender or a card's Blender stopped, disk full here or there; seeds 94500–94599, about
1 minute in all): every picture is on the PC, or the job names the missing ones and Render again brings them. Under heavy load
(14 films at once, twice 100) as well. **They found a fault of my own:** deleting and a project coming in could wait for each other,
and the server stood still for ever. Mended, with a test.

**Tested:** server suites (old and new), the film on the server against the PC's (same pictures), the panel; the old app with
the new server and the new app with the old server (90 of 90 each). All on Linux, with a stand-in for Blender on the server but for
the film test. **Not tested:** a server with graphics cards, the sender on Windows, a real network share.

**Outside the brief's file list:** `server/client.py` (few lines: a file that arrives damaged is told apart from a refusal),
`docs/guide/120-queue.md`, `tasks/0878/SERVER-API.md`.

**Left open**
- Pictures in Blender's own video editor, rows with an animated number and rows in Geometry Nodes are still sent whole: the app
  cannot know which it needs.
- The server needs the new version too to get all of this; until then both sides go on together as before (`PROTOCOL` stays 1).
- 0966 (Stop reaches the right server) can start when this is on `main`.

**Runs:** one full run (52481412051), green after two pieces were run again alone: a Windows machine that hung fetching the code,
and a slow Linux machine (test suite 8, over its 15 minutes).

**After train 0.2.717 (red for 0945 alone, "Fifth part"):** 0870d's step **Lift a cable over** came to `main` meanwhile and can make a
film longer at Build too. It stands in `server_link.LONGER` now, its file in the test's list; a new test does each of the four such
steps: a row of pictures then goes whole. Its full run (52500145224) is
green after two pieces that ran over their 15 minutes (truck and cable-window tests, not of this task) were run again alone.

**Model:** Opus · Medium, right for this.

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

### 0946 – Restore and load charts

Built on `task/0946-restore-and-charts` from `5a6a8a047`. All seven findings reproduced. Four commits, with failing checks before each fix.

1. Restore now writes **before Restore** in Unsaved projects, checks that Blender finished and wrote a non-empty copy, then opens the chosen backup. The message names the folder. The later edit was in the copy on reread. Cancelling the save left the edit open.
2. On the test A-frame a radius CSV removed SAMPLE while the upright rating stayed 20 t. The library now points to **Load per tilt**. Both radius buttons refuse the frame even when called directly. Only the tilt tables count for the mark.
3. Re-entering 10 t at 3 m now keeps the 9.8 m/s limit and 85% use with the hook block included (previously 89.5%). Matching set-ups keep both settings even in a different order. New or differing settings bring up **Check chart settings** before writing. A changed file cancels the write. Only the popup inventory changed in the Client view test. Access stayed the same.
4. The guide now uses 26 falls per rope for efficiency and 52 in all for the AT-500 example (7.99 t per line, 63.9%). It gives the pick order, STEP extensions for placement and all eleven format 1.1 kinds.

**Checks.** 465 distinct local tests passed across the backup, lifting, form, registration, Client view, undo and guide files. Linux, Blender 5.2.3 as a module. The guide built and the browser check passed with Playwright running Chromium Headless Shell for 8 seconds of real time after Chromium's virtual clock stalled. Tooltip check found none missing. Local precheck passed without the GitHub release lookup.

**For the lead.** One `[full run]` requested with this report. This environment allows Git over HTTPS for the repository but blocks the Actions API. Check the verdict on GitHub. No desktop Blender check here (the 5.2.3 download returned HTTP 403). The panel and confirmation tests used simulated layouts. No queue or merge.

GPT-6, default effort (sufficient), no subagents.

### 0948 – Thin parts between cable points

Built on `task/0948-lifted-cable-between-its-points` from `82262397b`. This main already contained 0870d (`72fe7993f`).

**Repeated 0942a, finding 1 first.** Short lift, Cable 2, frame 464 alone, Check hoses on, 1 mm clash depth. Both positions of the 100 mm cube cut 44 face pairs. The new test failed on main with one clash at the sample and zero between samples. Both now give one.

The check keeps the lifted cable’s drawn points, including bends and the length beyond the old 40 m cut. For lifted and laid cables it checks the part’s box across frames, then each nearby segment against the mesh. It narrows the search where the distance could cross a warning threshold or improve the reported depth by 0.05 mm.

**50 mm cube.** At 200 seeded random positions on Cable 2 (100 during the lift and 100 after release), the old check called only 12 of the 200 overlaps clashes. With the fix, all 200 overlaps of 2 mm were clashes. All 200 exact touches gave a near warning with warnings set to 10 mm. All 200 gaps of 20 mm stayed clear. The 1 mm clash setting still applies.

**Timing.** Linux, AMD EPYC 9V74 with a limit of four CPUs, Blender 5.2.3 LTS as a Python module. Same saved short lift, 984 frames, 310 parts, 1 mm, near warnings off. One full clash check each took 202.48 s before and 193.73 s after (0.96 ×, limit 1.2 ×), both with zero clashes. The cable check alone on the same recorded poses took 17.73 s before and 3.58 s after (medians of three each). Other local work ran alongside these timings.

**Distance check.** The corner test distinguishes 0.99 mm from 1.01 mm of overlap and checks a crossing with a repeated point. Separately, a local comparison against the signed distance to a 50 mm cube, minimised along 3,000 seeded random segments, agreed at both thresholds. The largest error in warning range was 0.0498 mm or less.

**For the lead.** 50 local tests passed in `test_cable_lift_app.py` and `test_paths_ground.py` (49 together plus the corner test separately). Local precheck passed without the GitHub release lookup. One `[full run]` requested with this report. Please check the verdict on GitHub as the cloud environment blocks the Actions API. Kept the single push for this branch, leaving the running row on main untouched. No queue.

GPT-6, default effort (sufficient), no subagents.
