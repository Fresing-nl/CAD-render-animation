# 0960 – 0969 – What the review of the night of 29 December found, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0959/a` to `d/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section.
No new look, so no OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0960 | Uninstall, repair and a new pack never lose a project | worker · Opus · High | now |
| 0961 | Transporters and two cranes: no overload without a warning | **second AI builds**, the lead checks | now |
| 0962 | A saved lift is checked by today's rules; the beam stands on the bed | worker · Opus · Medium | now, from 0930b's finished branch; before 0858e |
| 0963 | A machine in the sea: a moved deck, the wash, a wire's load | worker · Opus · Medium | now |
| 0964 | A film that goes on never mixes old and new pictures | **second AI builds**, the lead checks | now |
| 0965 | A 3D print never deletes a file of yours | worker · Opus · Medium | now, from 0953's finished branch; before 0949a, **used from 4 January** |
| 0966 | Stop reaches the right render server | second AI builds, the lead checks | when 0945 is on `main` (same files) |
| 0967 | Shuffle and Remove keep what moves | **second AI builds**, the lead checks | now |
| 0968 | Vehicle page: save over the right one, logos that travel, a drum that keeps turning | worker · Opus · Medium | now, from 0905b's finished branch |
| 0969 | Ships keep their ramps' and cranes' movement; ramps reach the quay | worker · Opus · Medium | now; 0890f needs it |

Elsewhere: 0959a 6, the third case (a picture that cannot be removed) → 0952 · 0959c 10 → 0932.

# 0960 – Uninstall, repair and a new pack never lose a project

**Files:** `installer/Install-FresingRender.ps1`, `Uninstall-FresingRender.ps1` and its copy in `fresing_render/installer_files/`, `core/assets_install.py`, `tools/ci_windows_install.ps1`; `tests/test_installer_keeps_files.py`, `test_assets_install.py`.
0959d, 1 – 7 and the link. One rule for all three paths instead of seven patches: **what is deleted is a list made and checked once; whatever is not on it stays**, a folder that could not be read is kept whole and named, and a file is looked at again just before it goes (size, time). A missing or unreadable list of Blender's files means "keep", never a guess by folder. **5 •:** only names the app itself makes.
**Done when** also: 300 random installs with files of the user's in every folder, a refusal or a stop at a random step, then the same action again, for all three paths: every file of the user's is there or in Documents, and what is kept is named.
**Independent check: yes** (a subagent that did not write it tries to lose a file). Windows PowerShell 5.1 runs only on GitHub: the hardest five cases go into the Windows job.

## Report 0960 (29 Dec 2026, worker, Opus · High – right: seven findings in three programs, and the check found twenty more)

(Here and not at the file's end: parts that all write at the end lose each other's reports when the train settles them.)

**Result.** Uninstall, repair and a new assets pack look at a folder **once**, make the list of what is the app's own from lists of
names and sizes, and delete only that, each file only when its size and time are still those of the look. What cannot be read
stays whole and is named; what stays is named (up to 20).

**The findings, each repeated first on `main` (f3fde89c):** 1 – 7 and the link all happened. The new tests
(`tests/test_keeps_files_findings.py`): 28 of 32 red on the old code, green now. Finding 3 needed the listing itself to fail, not only
a folder in it. A brother: a project saved in the extension's own folder went with every repair and uninstall.

**What is new**
- Lists: Blender's shipped with the app (made by `tools/make_blender_list.py`, with sizes and times), the extension's written at every
  build, and one in every folder a zip is unpacked in. No list, or one that is in use, means keep.
- The installer takes your files out of the extension's folder before Blender replaces it, and puts them back.
- The five hardest cases run in the Windows job with Windows PowerShell 5.1 (`Check-KeepsFiles`).

**300 random installs** (`tests/test_keeps_files_random.py`, 100 per path; a stop, a refusal or a folder that cannot be read at a random step,
then the same again): old code all 9 pieces red, now 9 of 9 green; a second set with other seeds (200 + 1,500 app starts) green too.

**The independent check** (a subagent that did not write it) found 20 points. Mended, each with a test where a person can meet it: an
extension from before its list lost papers and pictures; a Blender zip beside the installer was deleted when the folder names began alike;
"Y" also took files that were never shown; an empty list (power cut) stopped every repair for good; a list in use once left an app that
could not be uninstalled; a damaged Blender folder behind a link lost sight of the settings; two files for one place in Documents and a link
to a file stopped the uninstaller for good; a start picture of one's own; a folder of one's own called `_own_files`; app files left behind;
the app names what stays beside a pack. **Its attacks again on the mended code:** a stop and a refusal at every single step (122 install,
162 uninstall, 46 app) in 8 orders of the three, 1,656 runs, and 198 runs with one kind of step refused all through: **0 files lost.**

**Tests:** the four files 37 + 47 + 9 + 56 green here with PowerShell 7 on Linux; 375 of the neighbours. GitHub: **one** `[full run]`, 52496182840,
green – one real-app piece (r1) hung in the checkout's `git fetch` before any test and was run again; in Windows PowerShell 5.1 the five
hardest cases passed (9.6 s), beside the install, the stopped repair and the uninstall.

**Open, for the lead**
1. **Update now** (`update_helper.py`, 0944's file, not in this section) still replaces the extension's folder whole: a project saved
   *inside that folder* is in the safety copy after one update and gone after the second. A small task of its own.
2. In folders of **other add-ons** and Blender's caches and presets, only projects and 3D models are told apart; a picture there goes with
   the uninstall (now in the guide). The app's own Toolbox folder (`tools\nl.fresing.render`) still goes whole, as COMPANY-USE says.
3. Not told apart: a file saved over one of the extension's own with exactly the same size; a look of one's own written into the pack's
   `pack.json`; one's own text under the name of a licence file; a file ending in `.fresing-part` in the pack.
4. Between the last look and the deletion (thousandths of a second) a save can still be lost.
5. Files outside the section's list, because the lists have to be built and shipped: `tools/build_release.py`, `tools/make_blender_list.py`,
   `fresing_render/installer_files/`, `blender/assets_install.py` (one line), the guide's start page, COMPANY-USE, `tools/ci_times.json`.

Notes for later work: `tasks/layout/0960.md`.

# 0961 – Transporters and two cranes: no overload without a warning (the second AI builds)

**Branch:** `task/0961-no-overload-unsaid`. **Files:** `blender/transporter_load.py`, `transporter_ways.py`, `ui_transporter.py`, `transporter.py` (not `become`: 0938 works there), `blender/lifting_multi_table.py`; their tests, `tests/two_cranes_agree.py`; guide; `changes/0961.md`. One commit a point.
1. **0959b 3 •, 8 •:** each load is weighed once, and on the beds that stand under it: the beds Build finds for the movement are the ones that count, a load across two is shared by where its middle lies. The panel names the line with the most.
2. **0959b 4:** an estimated weight is worked out again when the load's size changed, before Build and in the panel. A typed weight stays.
3. **0959b 9:** nothing rides along: it is said, with the load's name.
4. **0959b 2 •:** between two samples the colour is never better than the use it is shown with, for every bar. No new sum: the colour follows from the shown number and its limit, or the worse neighbour.
**Done when** also: 200 random loads on one and two beds against a plain sum by hand; every bar at 200 slider places against the exact reading: never green or amber where that is red.

# 0962 – A saved lift is checked by today's rules

**Starts from** `claude/determined-ride-osupkt` (0930b, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first; queue only when it is.
**Files:** `blender/lifting_rig.py`, `lifting_path.py`, `lifting_landing.py`, `lifting_plan.py`, `lifting_film.py`, `core/lifting_path.py`; their tests; guide.
**0959b 1:** a hang worked out by an older rule is out of date ("Hang on the hook again"), as 0930b does for mixed sets: one mark for all kinds. **6:** the landing is looked at again when what it stands on moved; a gap is said. **7, 5, 10:** drawing, table and film name the same moment; the worst line pull is the largest; one film length.
**Independent check: yes** (green that should be red).

# 0963 – A machine in the sea: a moved deck, the wash, a wire's load

**Files:** `blender/wading_machine.py`, `core/wading.py`, `blender/route_help.py`; their tests; guide. Not `soil_air.py` (0920).
1. **0959a 3 •:** How deep asks again when the deck part moved against the machine: its place and shape belong to the key, and so does everything else the answer uses. Look for others in the same key.
2. **0959a 5 •:** the wash runs up the beach: ground that lies above still water but under a wave of these minutes counts for the deck. Fast as today (measured): only the strip a wave can reach is asked.
3. **0959a 4 •:** a wire's note is worked out again when the load, its hook or its joint moved.
**Left for later:** 0959a 7 (dry dust under a breaking wave), after 0920 is on `main`.
**Done when** also: 100 random poses of deck and machine on the shore: How deep the same as after closing and opening the project.

# 0964 – A film that goes on never mixes old and new pictures (the second AI builds)

**Branch:** `task/0964-film-stamp-sees-more`. **Files:** `blender/film_stamp.py`, `core/file_marks.py`; their tests; `changes/0964.md`. Not `queue.py` (0952).
**0959a 6 •:** which things are in a collection that is not rendered; the places in a shape key; a picture file changed in place whose times say nothing (Windows gives the time it was made, not changed): the app must not trust them alone. Name what else a render can see and the stamp does not, by going through the kinds of data once. **9:** settings that change nothing until a button is pressed do not count.
**Done when** also: 100 random changes to a small film, each either seen by the stamp or shown to give the same picture to the last pixel; the comparison of 500 pictures as files at most 1.5 × as long as today (0.09 – 0.11 s warm, 0.63 s first).

# 0965 – A 3D print never deletes a file of yours

**Starts from** `claude/busy-faraday-u5vxl7` (0953, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first; queue only when it is.
**Files:** `core/print_set.py`, `core/print_model.py` (only the last flush), `blender/print_model.py`; their tests.
**0959a 1 •:** only files the app wrote go: a set of ours is known by its own mark, not by any list of files; a `.3mf.part` only when it is ours. **2 •:** a flush that fails is a failed set, the last one stays. **10:** a stopped exchange is put right before Make begins, not at the end.
**Done when** also: 200 random folders with files of the user's, stops and full disks: none of his is gone, one whole set is always there.

## Report 0965 (here and not at the end, so that no other task's report clashes with it)

**All three findings happened on today's `main` and are mended.** Files: `core/print_set.py`, `core/print_model.py` (the journal and
the last flush), `blender/print_model.py`, guide, tests.

- **1 – ownership.** The list of a set now carries the app's mark and size and checksum of every file. A folder without the mark is
  somebody else's. A file goes only when it is still byte for byte what the app wrote. All else moves to the new set: `mine.3mf`,
  `mine.3mf.part`, empty folders, and a slicer project saved over the app's own plate file ("… (yours).3mf").
- **2 – full disk at the last flush.** It is a failed set now, the last one stays. Only a drive that knows no flush is let through.
- **10 – a stopped change** is put right before Make begins, so also before a Cancel. When the old folder is held, the line says
  where the last set lies instead of "as it was".
- **Brothers found while looking:** the clean-up of a set left half done deleted the whole folder, also a file of the user's in it
  (now a journal says which names are the app's); with two old folders aside, the rest of an older set could take the place of the
  last whole one, which was then cleared away; an old set of another project could be cleared away.
- **One consequence:** a set made by 0.2.716 or older has no mark. It stays, and the next Make goes into "… (2)". The guide says so.

**Tested** (4-core Linux web machine): 200 random folders with user files, stops before and after a step, full disks and refused
moves – after every step each user file and one whole set are there (7 s). Weakened on purpose (no checksum, delete `.3mf.part`,
no putting right) the random test fails; without the order of old folders its own test fails. The new tests for 1 and 2 fail
on the old code, 10 was repeated there by hand. All 50 print tests and the PC-check line pass. The checksum of 300 MB takes 0.3 s.
**Not tested:** a real power cut, a really full disk and a slicer holding files on Windows (simulated here).

**Runs:** one `[full run]`, green at the first try (run 52495362339, b76e630ee, 47 min).
Model and effort: Opus · Medium was right. No subagents.

# 0966 – Stop reaches the right render server (the second AI builds)

**Branch:** `task/0966-stop-per-server`. **Files:** `server/sender.py`, `blender/server_link.py`; tests. **0959a 8:** a stop that waits belongs to its server and user; another server's "no such run" does not take it off the list.

# 0967 – Shuffle and Remove keep what moves (the second AI builds)

**Branch:** `task/0967-shuffle-keeps-what-moves`. **Files:** `blender/vehicle_sets.py` (what counts as changed by hand), `blender/vehicle_loads.py`; tests; `changes/0967.md`. Not `vehicle_combos.py`, `combo_live.py` (0938).
1. **0959c 1 •:** a driver makes a vehicle the user's, as an action does; also drivers on what belongs to it.
2. **0959c 6 •:** 1 mm sideways and up is seen however far along the queue the vehicle stands: the room for float32 counts for each axis by itself.
3. **0959c 5 •:** a load with keys that hung on a constraint keeps its place at every frame, as one with a parent does.
**Done when** also: 100 random loads (parent or constraint, keys, driver, bare), the vehicle moved, then Remove or Shuffle: the same place to 1 mm at five frames.

# 0968 – Vehicle page: the right file, logos that travel, a drum that keeps turning

**Starts from** `claude/great-noether-tznltb` (0905b, green, on its way to `main`): when it is not on `main` yet, merge that branch into yours first; queue only when it is.
**Files:** `core/vehicles/page.py`, `own.py`, `bodies/mixer.py`, `blender/ops_truck_page.py`, `ui_truck_page.py`, `vehicles.py`, `vehicle_loads.py` (0967 is built and works there too: small additions); tests; guide.
**0959c 4:** after Random, Save over is off or asks for the vehicle one sees. **3:** a change that draws new parts carries over keys, drivers and what hangs on them to the part of the same name; what cannot be carried is said before. **8:** the logo's picture goes along in the `.frvehicle` (small; its size said), else a line at save and at bring in. **9:** only places this tank has are offered. **11:** the line about a newer app is shown.

# 0969 – Ships keep their movement; ramps reach the quay

**Files:** `core/boats/car_ramps.py`, `ship_crane.py`, `ship_parts/car_hull.py`, `blender/boats.py`; tests. The ships' other files belong to 0890c, d, e.
1. **0959c 2 •:** the parts that move keep their own thing at every level, in plain shape: Light has the ramps' and the crane's joints too (within Light's triangles), so keys and what hangs on them stay. Every ship that is there, by a test that goes through all of them.
2. **0959c 7:** a ramp set down touches the quay for every deck and quay height the page offers, no steeper than its limit; where it cannot, it says so with the number and does not claim to be down.
**Done when** also: 50 random ships with keys on every joint and a thing hung on each, through all levels and back: nothing gone, nothing moved.

---

## Reports

### 0961 – Transporters and two cranes

GPT-6, second AI, from `1e541bcea`. All five new regression cases failed there before any fixes. Four original commits and one follow-up on `task/0961-no-overload-unsaid`.

- **0959b 3 and 8.** Reversing 10 m with 200 t on Front alone gave 31.2 t per line and no warning. Now Front gives 56.2 t against 48.8. The 16 m beam listed twice gave 502.4 t. Now it counts once at 251.2 t, 37.6 t per line. Build uses the beds that actually pick up each load, splits by its middle and keeps each bed's peak through set-down. The panel names the heaviest line. A second test caught a lighter-duty rear bed over its 40 t limit while Front carried more. Both limits are checked.
- **0959b 4.** The steel box grew sixfold but stayed at 14.05 t per line and 857 frames. The panel and drive now use the current size. The box gives 53.3 t per line, an overload warning and a longer drive. Entering 40 t and resizing again kept 40 t.
- **0959b 9.** Moving the beam 40 m sideways left both warning lists empty. Build and the panel now name the beam even when both beds leave empty.
- **0959b 2.** At 1.67% and 98.33% both crane bars said 103% without red. Between samples the worse colour now stays on, with no extra lift calculation. At a sample the bar uses that sample alone.

Before a future pickup, the panel estimates from the starting positions. Build uses the actual contacts. With several loads, one typed total is divided in proportion to the estimated weights.

**Checks on Linux with Blender 5.2.3's Python module.** All 82 transporter tests and 36 crane and table tests passed. The 200 random loads matched the hand sums within 0.001 t per line. Both bars at 200 slider positions plus the two reported positions missed no red from the exact calculation. Blender reported two unfreed blocks (0.000313 MB) on exit from the transporter tests. The guide built and all 24 guide tests passed, including retries with the pinned search package and Chromium reading the page over loopback. Local checks of the test plan, counts, functions, compatibility, task list and change note passed.

**29 December, fourth part.** The panel reads the last check for the active transporter. After a load, bed, pickup or typed weight changes it shows “Checking the load…” in place of the old reading and omits the old speed. A Blender timer waits for a pause in a drag, checks once and redraws. Build and drive planning still check for themselves. The new panel test failed at the draw’s call to `on_lines` on `c6700d7e6`.

**Ten draws together, target under 10 ms.** Linux cloud machine (AMD EPYC 9V74, quota of four CPUs), Blender 5.2.3 Python module. One four-line bed carried a steel sphere of 1,000,000 triangles (500 rings of 1,000 points plus the poles). Timed the open panel’s Python `draw` with a recording layout, after a warm-up, with other tests paused.

- Median **2,400.6 ms before** (three batches) and **1.90 ms after** (ten batches, 1.33–3.97 ms). With the test layout’s extra operator checks, 3.11–4.91 ms after. With other tests running and the benchmark pinned to one CPU, one recording batch took 10.10 ms.
- The timer runs separately. The first timer check in the idle run took 190 ms, the resize check 1.28 s and the move check 5 ms. Stretching the sphere to six times its height, bottom still on the bed, changed 14.4 to 55.5 t per line and showed the overload. Moving it 20 m sideways gave “No load yet”. No click in either case. The test ran the registered timer callback by hand because the Python module has no event loop.

**Follow-up checks.** All nine 0961 transporter tests and the buttons and panels test passed on the final edit. Blender reported the same two unfreed blocks on exit. An earlier local run passed all 21 cases in `test_transporter.py` before I stopped it to use the final edit. The guide built and 30 guide and source checks passed. The browser and three search comparison checks were left to GitHub.

**Open for the lead.** The first full run’s piece 35 was unrelated, as noted in the fourth part. One more `[full run]` requested for this change. This environment allows Git only on GitHub, so the verdict is unverified. The standalone Blender 5.2.3 download returned HTTP 403, so the on-screen check is still open. No queue.

### 0967 – Shuffle and Remove keep what moves

Repeated on `main` at `6d402517f` with Blender 5.2.3 LTS on Linux. Each regression test failed before the fix.

- **0959c 1.** At frame 21 the second trailer reached Y = 20 m. After Shuffle at frame 1 all three were at zero on frame 21. The same loss occurred with a driver on the lamp glow. Shuffle now checks the vehicle and its own objects together. The app's light, beacon and beam drivers still allow a shuffle.
- **0959c 6.** On the 40–41 km queue, Shuffle lost 10 mm sideways and kept 40 mm. Each coordinate now gets its own rounding allowance. Moves of 1 mm sideways and up both survived.
- **0959c 5.** The held load on the mixer stayed at X = 3 m on Remove, then jumped to −2 and −4 m on frames 20 and 1. An empty now holds the offset for keyed or driven loads, as for a parent. The same frames gave 5 and 3 m, including with the keys in an animation strip.

**Checks.** 100 random loads on moved and turned trailers, 50 each for Shuffle and Remove. Both groups included parents and Child Of holds, with keys, a driver or neither. All 500 world positions matched within 1 mm at frames 1, 5, 10, 15 and 20.

54 local tests passed across `test_vehicle_motion_kept.py`, `test_vehicle_keeps.py`, both `test_vehicle_keeps_chance_*.py` files and `test_vehicle_sets.py` (57 warnings). Change note, test groups and counts passed the local prechecks. The guide already describes both promises.

**Handoff.** GPT-6, one worker. The three fixes fit the brief. One branch push requests `[full run]`. This workspace permits Git over HTTPS but blocks the Actions API, so the lead still needs to check the verdict. No push to main or queue entry.

### 0962 – A saved lift is checked by today's rules (29 Dec 2026)

**Repeated first:** all five findings, on the code before the change (18 of my 26 first tests failed; the 8 "nothing moved" ones
passed). The review's own three-sling lift of finding 1 was already stopped by 0930b; other hangs and saved path checks were not.

**Changed**
- **1:** one rules number in every hang's key, whatever it hangs in, and one in the saved rows of a path. Without today's number:
  "Hung by an older version, with older rules: Hang on the hook again", and not green. A test holds the numbers of seven hangs and
  fails when they change without the number being raised.
- **6:** every Build and Check looks again at what the load stands on, at both ends. Lower, higher, turned, away, sinking by keys or a driver
  of its own: a red row with the gap ("ends 0.40 m above the part BED") and Go there. A gap that is there at Propose is said at Propose.
- **7:** table, drawing and film name the same moment: the Pick is the frame at which the load comes off the ground.
- **5:** line pull without a maximum shows the largest pull of the lift. **10:** one film length for Propose, the panel and the film.
- Guide (Lifting), What's new, one sentence in `ui_lifting.py` (not in the brief's file list: the words for an older hang).

**Independent check** (one helper that did not write the code; 149 random lifts, about 35 directed ones): two lifts still green with the load
in the air (a bed moved by its own keys; the machine that held the load taken away), two false reds, one sentence said twice. All five
fixed; its 8 tests are in `tests/test_lifting_today_0962_independent.py`.

**Measured** on the 4-core web machine: one look costs 0.05 s on a small scene. Not measured on a big model.

**Left open (red or grey today, or older than this task)**
- A part on the landing spot **taller than the load** is not named by the ground row; Clearance is red (0.00 m).
- Some sentences name the wrong height when a bed was raised over the load or swapped for a taller one; the colour is right.
- Older: **Set down** of a box over a bed narrower than the box goes through the bed to the ground (it looks only under the box's
  corners), and the live row can then say a false "0.91 m above the ground".
- The lift's last step switched off by hand in 6 Animation: a message says it does not end standing, there is no red row.
- One random lift (a pipe in a basket slid in x and y): Clearance red, the ground row silent; not explained.
- At sea the live row shows what the last Build or Check found; a deck changed after that shows at the next Check.

**Tested:** the two new test files (46 tests) and the lifting files around them, locally; the full run on GitHub: one full run (52504157347), green after two re-runs of single
jobs for reasons outside this change: `test_library_keep.py::test_mine_has_the_two_folders` failed once, passed on the re-run and
locally; test suite 27 was stopped twice at its 15 minutes. **For the lead:** that group (demo vessel, nasty rails, lifting classes b,
render kit, test reach) took 13.7 to 14.6 min in runs 52500043022 and 52499319181 too; it is planned at 9 – its recorded times are
out of date, so it can stop a train.
**Model:** Opus · Medium: right.

### 0969 – Ships keep their movement; ramps reach the quay (29 Dec 2026)

**Both findings happened on `main` as described** (0959c 2 and 7), on the web machine (Linux, 4 cores, no graphics card).

**1. What moves keeps its own thing at every level.** The four ramp parts and the three of the folding crane are drawn in plain shape at Light, as parts of their own; both ships stay under Light's 8,000 triangles. Brothers found on the way, mended too:
- radars and some thrusters are thinned to nothing at Light on 14 of the 25 types: their object went, with its keys. It stays now, with nothing to see.
- a thing with keys that hung on a part that goes (a crane taken off, the ship removed) jumped at the next frame. It keeps its place at every frame.

**2. A ramp that is down lies on the quay.** Its angles are worked out from where its flaps touch: 2 cm over the quay, no leaf steeper than 10 degrees, beams and hinge clear of the quay's edge. On the usual ships the angles changed by at most 0.5 degrees. Where it cannot be, the ramp is folded up and the ship says for example: "From a car deck 9.6 m over the water the ramp over the quarter cannot lie on a quay 2.0 m high: it would be 12.8 degrees steep, 10 is the most. From there it reaches a quay of 3.5 to 8 m". When deck, quay and ramp are all chosen at once she is refused with that sentence. A car deck higher than her top deck allows is refused too.

**Tested:** `test_ship_moves.py` (48 tests; every type that is there at Close-up, Normal and Light; 6 lengths × up to 11 deck heights × 6 quays, both ramps, measured on the drawn shape), `test_ship_levels.py` (50 random ships, keys on every joint, a keyed thing on each part, through all levels and back: all there, all within 1 mm at three frames). The tests of both findings fail on the code before. The older ship tests pass.

**Outside the named files:** one number in `ship_parts/heavy_house.py` (its version), or the kept shapes without the crane's joints would be read again.

**For the lead:** the side ramp reaches fewer quays than the big one: at 200 m with the usual deck 2.0 to 3.5 m, the big one 1.0 to 4.5 m. 0890c's branch was checked by reading its joints: no other ship there loses one.
**Seen in pictures (Normal and Light side by side), there before this task and not mended here:** (a) at Light the car carrier's hull has large holes: her shape is drawn with about 8,100 triangles and thinned to 2,550. (b) `fit._box_beam` draws an upright beam as a flat sheet: the folding crane's column and most of its jib are flat at Normal and Close-up too. At Light both are boxes now; at Normal I left the look the owner has seen.
**Not done:** a ship that goes from "up" to "down" while its ramp has keys still turns by the old keys, because "0" then means the other position.
**Runs:** the first `[full run]` was replaced while its jobs still waited (the crane's flat column, seen in a picture); the second, 52484299142, is green at the first try. **Model:** Opus, right for this task.

### 0963 – A machine in the sea (29 Dec 2026)

**All three findings happened on `main` as described, and are mended.** Measured on the 4-core web machine, not on the owner's PC.

| | Before | Now |
| --- | --- | --- |
| Deck 3.5 m down (0959a 3) | "3.3 m from the water to the deck" until the project was opened again | "0.2 m under water, a wave reaches the deck after 0 m", the same as after opening |
| Low deck on the beach (0959a 5) | "Stays on dry ground" with 4 cm of wave over its underside | "Stays out of the still water · a wave reaches the deck after … m" |
| Load put back beside its wire (0959a 4) | OK | says that the wire does not reach its load |

- **The key of How deep:** the deck's underside (place and shape), where the machine stands, its front, its tracks, the still
  water, the waves as drawn. Brother found: **a plate or ramp on its way** – come, moved or gone – was not in it either.
- **Speed:** a full look took 440 ms, 410 of it the way over the ground. The way is now kept by itself, so a moved deck costs
  about 25 ms (60 – 90 ms with the window open). A redraw with nothing changed: 23 ms, before 22 (nearly all of it finding the deck).
- **The wash:** only ground lower than the wash can come is asked, and only where the sea reaches it: low ground behind a dune stays dry.
- **A wire's note:** 5,000 parts on the load's joint: 0.17 ms a redraw while nothing moves (before 0.24), 38 ms once after a move
  (before 0.9 ms, with the old answer).

**Tests:** new `tests/test_wading_moved_0963.py` (7), 4 more in `test_wading.py`, 2 more in `test_draw_wire_0851e.py`. 100 random
poses of deck and machine, with half a minute of waves each: the same as with everything kept thrown away; one pose really saved and
opened again. 40 random places of the load the same way. In the real window by hand (Linux): the line follows, the waves a moment later.

**Left open:** 0959a 7 (dry dust under a breaking wave), after 0920. The first half of the line looks at still water only: "Stays
on dry ground" also when a wave runs over the tracks but not to the deck. A thing on the way whose shape is edited inside the same box
is not noticed. Finding the deck looks through the whole scene for each part (21 ms at 488 objects): slow on a big model, as before.

**Model:** Opus · Medium asked; right for this. No subagents. **Runs:** one `[full run]` (52484321233), green on the second try: "Linux - test suite 15" stood in a download from GitHub
inside `test_site_projects.py` (the Thor project, not this task's) until its 15 minutes were over; only that job ran again.


### 0964 – Picking up a stopped film

**0959a 6, repeated on 6d402517f.** PC queue, public test crane, Boom up, six 32 × 32 draft PNGs, stopped after three.
I moved a cube into an existing collection with rendering off, moved the points of its active shape key 4 m and
overwrote a 3,172-byte red PNG with blue while keeping size and times fixed. In each separate test only frames 4–6
matched a fresh render. Now all six match. The failed removal case belongs to 0952. No change to `queue.py`.

**0959a 9, repeated on the same film.** Overlap from 10% to 20% remade three byte-identical PNGs. Now the queue
makes only frames 4–6. Stage and Overlap count through the times written by **Order by stages**. The next cable’s
kind, thickness and speed joint, and lead motion defaults for new steps and the menu also leave finished frames alone.

**How it works.** The stamp follows collection links through every view layer, including children and a second visible
link. It reads shape key points, including curve handles. Before reusing a file’s SHA-256 it checks file identity,
the change time (Windows `FileBasicInfo.ChangeTime`), and the bytes of small files or 4 KiB at each end and the middle
of a large one. Without a change time or file ID it reads the whole file. A file system reporting an unchanged,
nonzero change time could still miss an edit outside those blocks if the write time is restored too.

**Checks.** All four queue tests failed before the fix. 124 local tests passed across both film stamp files,
the queue fixes and the two file mark checks. In 100 edits of the crane film (seed 964), 90 changed the stamp and
the other 10 gave six byte-identical PNGs each. A Windows stand-in on Linux also caught a change outside
the sampled blocks and exercised the full read when the query failed. Actual Windows file handling needs the lead’s check.

**Time.** Four Linux cores, Blender 5.2.3, the crane with 500 external 3840 × 2160 JPEGs of 4.99 MB each, one node
per file. Alternating the old and new queue comparisons, medians of five empty caches and 25 warm comparisons each.
First 0.974 → 1.142 s (1.17×), warm 0.214 → 0.261 s (1.22×). Both within 1.5× here. The old code also ran slower
here than in 0959a.

**Other gaps found by reading the data types.** These still need separate render tests.
- Geometry and objects – vertex group weights, the parent link when the starting world transform stays the same,
  and point rearrangements that preserve the mean and spread of curves or generated shapes.
- Images and materials – unsaved edits to pixels of a file-backed image and geometry node modifier inputs stored as
  custom properties. Generated float images use summary values and large generated images can skip the pixels.
- Animation – sampled F-curves, easing parameters, NLA strip blending, driver target transform spaces and camera
  switches on timeline markers. Scene references in compositor nodes and sequencer strips count by name only.

**Handoff.** GPT-6. Medium effort looks right for a fix of this size. One branch push with `[full run]`. GitHub Actions status is
unavailable here. The lead checks the run and handles the task list and queue.

### 0968 – Vehicle page: the right file, logos that travel, a drum that keeps turning

**Done, 29 Dec 2026.** All five findings are mended. Repeated on the code before: 3 (the drum), 4, 9 and 11 by the new tests, which are red there. 8 was read in the code (only the
kit's name was saved), not run there.

- **4 – Save over** is off after Random, also with Half / Only mine; Back brings the file again. Random for one group keeps it: that is still the same vehicle.
- **3 – movement.** A part that the old and the new shape both have stays the same object and only gets the new mesh. So keys, drivers, NLA, a turn by hand, what hangs on it and what others read
  from it stay. A keyed place moves along with the part's new hinge. When the new shape has no such part, Change says which part and what goes, changes nothing, and does it at the second press.
- **8 – logo.** The picture goes along in the `.frvehicle`: as it is up to 140 kB, larger ones made smaller first; the line after saving gives the size. The file stays under the 200 kB
  that older apps open. At the receiver's it becomes a brand kit, "Sample (2)" when another logo has that name. From a department's folder it is used straight from the file. Missing, unreadable, or
  a file from before today: a line at save and at bring in.
- **9 – places** come from the shape itself. A logo whose last place goes with a change stands on the drum or the sides, and that is said.
- **11 – a newer app** is named when a file is brought in and when it is taken from Mine; a copy still says so to the next one.

**Tested:** `tests/test_vehicle_travels.py`, 17 tests: 40 random changes with keys and a load each time, two and three "PCs" with folders of their own. By a script, not kept: 144 vehicles in parts
(39 trucks, 58 trailers, 15 machines, 25 trains, 7 buses) turned into another one stand exactly as one made anew. Real app here: truckpage 23 of 23, vehiclespage 24 of 24.

**Open:**
- A **transporter that drives** still gets all its parts anew when its shape changes (`transporter.become`; 0938 works in that file). Not tried whether keys on its parts are lost.
- Vehicles saved before today have no logo in their file until they are saved once more (guide and What's new say so).
- "Press it again" was tried through the button's function, not by clicks in the window. Not tried on Windows by hand.

**Runs:** one `[full run]`, green the first time (52496318931: 44 min from start to end).
**Model:** Opus · Medium was asked for; the session ran on Opus.

### 0966 – Stop reaches the right render server

**0959a 8, repeated on 744edcaa0.** Two local receivers with stand-in workers shared one settings file on the PC.
After two frames I ended the sender and left a Stop for A. Testing B emptied the list. Switching users on A
also lost the Stop, even when the change came before the second press. Both tests failed before and pass now.

**Change.** The sender saves a hash of the host, port and user returned by the server before sending the run.
Both ways of leaving a Stop use that record. Testing the connection and starting a render only send matching
Stops. A missing run clears only its own entry. The app already calls the same sender code in both places,
so server_link.py needed no change. The list is locked during edits and no longer drops the oldest Stop at 51.

**Limits.** Use the same address to reconnect. A different name for the same machine counts as another server.
A replacement key for the same user works. Stops saved by older versions have only a run number and stay
unsent because there is no safe way to tell who owns them.

**Checks.** Linux, Blender 5.2.3. All 211 render server tests passed locally, including 12 app tests.
Both a connection test and the next render were checked, plus identical run IDs under two accounts and a
replacement key. Two stand-in servers now answer /hello with a user as the receiver does.

**Handoff.** One [full run] push. This environment allows Git over HTTPS only, so the lead needs to check
GitHub Actions. GPT-6. The requested GPT-6.3 Astra · Medium looks appropriate for the task. The exact model
variant and effort used here were unavailable.

**After the train sent 0966 back.** Merged main at c573abe3d. The saved run now keeps both 0952’s frame
folders and 0966’s destination. The sent summary still omits folders. A new test failed on the previous
branch with a missing folders field. A fresh sender now reads both fields after switching to server B.
Testing B leaves the Stop waiting, and A receives it. All 14 tests in test_render_server_0937.py and
three checks of folder handling and offline Stop passed locally, including Stop now twice in Blender.
One more [full run] push for the merge. The lead checks the result.
