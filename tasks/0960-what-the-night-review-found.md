# 0960 – 0969 – What the review of the night of 29 December found, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0959/a` to `d/REVIEW-2nd.md`. The numbers below are the findings' numbers there; steps, files and lines stand there and are not copied here.
**Holds for all builds:** read your section and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look once in the same function for its brothers. Only the files of your section.
No new look, so no OK of the owner needed: one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0960 | Uninstall, repair and a new pack never lose a project | worker · Opus · High | now |
| 0961 | Transporters and two cranes: no overload without a warning | **second AI builds**, the lead checks | now |
| 0962 | A saved lift is checked by today's rules; the beam stands on the bed | worker · Opus · Medium | when 0930b is on `main` (same files); before 0858e |
| 0963 | A machine in the sea: a moved deck, the wash, a wire's load | worker · Opus · Medium | now |
| 0964 | A film that goes on never mixes old and new pictures | **second AI builds**, the lead checks | now |
| 0965 | A 3D print never deletes a file of yours | worker · Opus · Medium | when 0953 is on `main` (`print_model.py`); before 0949a, **used from 4 January** |
| 0966 | Stop reaches the right render server | second AI builds, the lead checks | when 0945 is on `main` (same files) |
| 0967 | Shuffle and Remove keep what moves | **second AI builds**, the lead checks | now |
| 0968 | Vehicle page: save over the right one, logos that travel, a drum that keeps turning | worker · Opus · Medium | when 0905b is on `main` (same files) |
| 0969 | Ships keep their ramps' and cranes' movement; ramps reach the quay | worker · Opus · Medium | now; 0890f needs it |

Elsewhere: 0959a 6, the third case (a picture that cannot be removed) → 0952 · 0959c 10 → 0932.

# 0960 – Uninstall, repair and a new pack never lose a project

**Files:** `installer/Install-FresingRender.ps1`, `Uninstall-FresingRender.ps1` and its copy in `fresing_render/installer_files/`, `core/assets_install.py`, `tools/ci_windows_install.ps1`; `tests/test_installer_keeps_files.py`, `test_assets_install.py`.
0959d, 1 – 7 and the link. One rule for all three paths instead of seven patches: **what is deleted is a list made and checked once; whatever is not on it stays**, a folder that could not be read is kept whole and named, and a file is looked at again just before it goes (size, time). A missing or unreadable list of Blender's files means "keep", never a guess by folder. **5 •:** only names the app itself makes.
**Done when** also: 300 random installs with files of the user's in every folder, a refusal or a stop at a random step, then the same action again, for all three paths: every file of the user's is there or in Documents, and what is kept is named.
**Independent check: yes** (a subagent that did not write it tries to lose a file). Windows PowerShell 5.1 runs only on GitHub: the hardest five cases go into the Windows job.

# 0961 – Transporters and two cranes: no overload without a warning (the second AI builds)

**Branch:** `task/0961-no-overload-unsaid`. **Files:** `blender/transporter_load.py`, `transporter_ways.py`, `ui_transporter.py`, `transporter.py` (not `become`: 0938 works there), `blender/lifting_multi_table.py`; their tests, `tests/two_cranes_agree.py`; guide; `changes/0961.md`. One commit a point.
1. **0959b 3 •, 8 •:** each load is weighed once, and on the beds that stand under it: the beds Build finds for the movement are the ones that count, a load across two is shared by where its middle lies. The panel names the line with the most.
2. **0959b 4:** an estimated weight is worked out again when the load's size changed, before Build and in the panel. A typed weight stays.
3. **0959b 9:** nothing rides along: it is said, with the load's name.
4. **0959b 2 •:** between two samples the colour is never better than the use it is shown with, for every bar. No new sum: the colour follows from the shown number and its limit, or the worse neighbour.
**Done when** also: 200 random loads on one and two beds against a plain sum by hand; every bar at 200 slider places against the exact reading: never green or amber where that is red.

# 0962 – A saved lift is checked by today's rules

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

**Files:** `core/print_set.py`, `core/print_model.py` (only the last flush), `blender/print_model.py`; their tests.
**0959a 1 •:** only files the app wrote go: a set of ours is known by its own mark, not by any list of files; a `.3mf.part` only when it is ours. **2 •:** a flush that fails is a failed set, the last one stays. **10:** a stopped exchange is put right before Make begins, not at the end.
**Done when** also: 200 random folders with files of the user's, stops and full disks: none of his is gone, one whole set is always there.

# 0966 – Stop reaches the right render server (the second AI builds)

**Branch:** `task/0966-stop-per-server`. **Files:** `server/sender.py`, `blender/server_link.py`; tests. **0959a 8:** a stop that waits belongs to its server and user; another server's "no such run" does not take it off the list.

# 0967 – Shuffle and Remove keep what moves (the second AI builds)

**Branch:** `task/0967-shuffle-keeps-what-moves`. **Files:** `blender/vehicle_sets.py` (what counts as changed by hand), `blender/vehicle_loads.py`; tests; `changes/0967.md`. Not `vehicle_combos.py`, `combo_live.py` (0938).
1. **0959c 1 •:** a driver makes a vehicle the user's, as an action does; also drivers on what belongs to it.
2. **0959c 6 •:** 1 mm sideways and up is seen however far along the queue the vehicle stands: the room for float32 counts for each axis by itself.
3. **0959c 5 •:** a load with keys that hung on a constraint keeps its place at every frame, as one with a parent does.
**Done when** also: 100 random loads (parent or constraint, keys, driver, bare), the vehicle moved, then Remove or Shuffle: the same place to 1 mm at five frames.

# 0968 – Vehicle page: the right file, logos that travel, a drum that keeps turning

**Files:** `core/vehicles/page.py`, `own.py`, `bodies/mixer.py`, `blender/ops_truck_page.py`, `ui_truck_page.py`, `vehicles.py`, `vehicle_loads.py` (after 0967); tests; guide.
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
