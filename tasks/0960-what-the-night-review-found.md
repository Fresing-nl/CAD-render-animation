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
