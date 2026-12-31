# 0934 – 0941 – What the second AI's large reviews found, mended

**Started by:** lead, 29 Dec 2026, from `tasks/0933/a – d/REVIEW-2nd.md`, `tasks/0869b`, `0874` and `0861c/REVIEW-2nd.md`. The numbers below are the findings' numbers there; the steps to repeat, files and lines stand there and are not copied here.
**Holds for all:** read the brief here and only the findings it names. **Repeat each one first;** one that does not happen on today's `main` goes in the report with what you saw. A test that fails before for each. Look round once in the same function for its brothers. Only the files of your section. No new look, so no OK of the owner needed:
one green `[full run]`, `changes/<task>.md`, report at the end of this file under your number, queue (second AI: "READY FOR THE LEAD:" instead).
The lead read the lines of the ones marked •; the others are the second AI's word with its steps.

| Task | What | Who · model | Can start |
| --- | --- | --- | --- |
| 0934 | A machine in water, mud and dust says and shows the truth | worker · Opus · Medium | now |
| 0935 | A 3D print never spoils the last good one | worker · Opus · Medium | now, **first: used from 4 January** |
| 0936 | Two cranes, sea and slewing: the numbers agree | worker · Opus · Medium | now |
| 0937 | What changed is seen: pictures rendered before, clash check, the server's Stop | worker · Opus · Medium | now |
| 0938 | Coupling and changing vehicles loses nothing of the user's | worker · Opus · Medium | when 0931 and 0929 are on `main` (`vehicle_combos.py`, `transporter.py`) |
| 0939 | Six small ones: STEP scale, real speed, accents, music, Follow, water | **second AI builds** (`tasks/SECOND-AI.md`), the lead checks | now |
| 0940 | Vehicles: room, dock, drive time, bays, soft tyres | second AI or worker · Opus · Medium | when 0938 and 0847d are on `main` |
| 0941 | The look into the ground reads the right depth | worker · Opus · Medium | when 0925 is on `main`; **first of all then: the digging film shows these numbers** |

# 0934 – A machine in water, mud and dust

**Files:** `core/wading.py`, `blender/wading_machine.py`, `wading_look.py`, `track_soil.py`, `track_ride.py`, `core/soil_air.py`, `blender/soil_air.py`. **Not:** `soil.py`, `soil_draw.py` (0920), the shore (0842c).
1. **0933a 2:** the deck's whole underside, not the four corners that are lowest now. **3:** another ground, another clearance. **0874 1:** a wave at a short dip is found; and the distance of the first contact stays when the deck goes under later.
2. **0933a 4:** only the tracks marked Presses sink; the others stand on the ground as it is.
3. **0874 2:** the wet mark belongs to the part, also when it turns over in the air (a track link).
4. **0861c 1:** no dust lost because another source lies much deeper. **2:** a cloud under water stays under the water, waves too.
**Done when** also: a beach-to-sea drive with a tool dug 6 m deep beside dry dust, in the view and rendered, shows both clouds; time per picture before and after.

## Report 0934

**Every finding was seen on `main` before it was mended**, and each has a test that fails on the old code (17 of the 79 tests in the four files are red there; a few of them only because a function has a new form).

| Finding | Before | Now |
| --- | --- | --- |
| 0933a 2 deck | the four corners lowest at the start: a pitched deck read wrong | the whole underside of the deck's box (9 points), at every place |
| 0933a 3 ground | gravel and mud gave the same 3.258 m | the ground's live state is part of the key: worked out again |
| 0874 1 wave | 5 minutes were looked at in 24 stops: "no wave"; in truth one after 51 m | every place up to the first hit; 0.02 s (was 0.5 s); the first contact stays when the deck goes under later |
| 0933a 4 tracks | one track set ticked: all eight tracks sank 60 mm, six of them without a print | only ticked tracks sink, the others stand on the ground as it is |
| 0874 2 wet mark | the edge followed "up": it wandered when a part turned over | the mark is kept in the part's own axes; each link of a track has its own |
| 0861c 1 dust | the render's block was 4.5 m high: beside a source 6 m deep the dry dust was gone | larger cells before anything is cut off |
| 0861c 2 cloud | was drawn above the water too | ends one cell under the water, waves too; dust stays over it |

**Found beside them, same function (0861c 1 sideways):** where dust spread wider than the block, the block went as near the camera as it could, also where there was no dust: **the picture was empty**. The film of "Done when" showed it: 2,086 puffs, none drawn. Now the block lies round the dust nearest to the camera, and a camera far away gets larger cells. Three tests.

**The film** (wading example, beach to sea, tool driven to 6.5 m, a box dragged through dry sand beside it; 4-core web machine): both clouds are in the block of the render (24 × 96 × 96) and of the view (16 × 48 × 48), before: neither. Time per picture (median of the last 40): **0.58 s before, 0.45 s after**; Build 13.6 / 14.6 s; Cycles picture 121 / 128 s. Rendered with thick dust, left without and right with the clouds, below with the sea hidden: `tasks/img/0934_clouds.jpg`.

What the film does not show: the view was checked by its block's numbers, not by a screenshot. The film's cloud reaches 0.8 m under the water, because the soil the tool throws up starts near the bed, not at the tool's tip; a source really 6 m deep beside a dry one is checked by a test, not by the film.

**Files outside the list:** `core/track_ride.py` (a track's own ground; finding 0933a 4 cannot be mended without it), `tasks/0874/WADING-API.md`, `tests/data/compat/fields.json` (new field `fr_wet_way`, worked out by Build, nothing the user chose).

**Open**
- A made chain (one object that repeats a link, no CAD links) has one wet mark for the whole chain, as before.
- A film built before keeps its old numbers for the wet mark until Build is pressed again (said in What's new).
- With the camera far away and dust spread wide, the cloud is drawn in larger cells; when a camera flies in, the cell size changes once.

**Runs:** one full run on `048b1f182` (52415635853), green after its failed jobs were run once more: two hung while fetching the code, one Windows job waited too long for the build, one test piece hung (its three files take 45 s here and use none of the changed files). **Model:** Opus · Medium was right.

# 0935 – A 3D print never spoils the last good one

**Files:** `core/print_model.py`, `blender/print_model.py`, `ops_print_model.py`; guide.
1. **0933a 1 •:** pieces, plates and sheet are written one by one into the folder, so Esc or a full disk leaves new pieces beside the old sheet. Write the whole set in a folder beside it, check it, then put it in place at once; stopped at any moment (also Esc at 97 %, a file open in the slicer on Windows): the old set is complete, or the new one. Never a mix, and one line says which.
2. **0933a 6:** a cable whose ends go with a moving part (guide, boom, crane) is left out as the guide says, with its name in the list.
3. Look round: two models with the same name in one folder; another scale into the same folder says so before it starts.
**Done when** also: a machine with four track sets that tilt, a boom, a guide and five cables goes through at 1 : 100 without a hand in between.

## Report 0935 (28 Dec 2026)

*(Here and not at the end of the file: parts that all write at the end conflict, and the train keeps one side only.)*

**Repeated first, on `main` 0.2.707:** both happen. Point 1: 1 : 100, then 1 : 200 stopped at 97 %: the list said 100 × 50 × 20 mm, the piece
measured 50 × 25 × 10. Point 2: five cables through a guide that slides were all printed with the chassis, the model 61 m long instead
of 10.3 m.

**What changed**
1. New files are written into a folder of their own beside the last set, read back (now also the gap test and the sheet) and
   flushed to the disk; then the two folders change places by two renames (`core/print_set.py`). The app does that itself after the
   program has ended, so Esc never falls in between. A power cut between the two renames is mended at the next Make.
   - Folder or file open in another program (Windows): the last set stays, the new one goes into "… (2)", one line says so.
     The same when a file of the new set failed its check.
   - The user's own files in the folder (a slicer project) move over; a name the new set needs becomes "… (yours)".
2. A cable counts what its two ends go with as well as its wheels: left out and named, with what rides on it. One with all its ends on
   one moving part is now printed with that part (it was printed with the chassis); hoses too.
3. The window has two lines above "At this size": the folder, and what is replaced there ("Another scale: replaces the 1 : 100 of …").
   Another project with that name, or a folder with other files, is left alone: "… (2)". A set made before this version has no mark
   of its project and counts as this project's.

**Tested (4-core web machine):** cut before and after every single rename and delete of the change: always one whole set and the user's
own file; the real program killed 12 times; full disk; folder that cannot be moved; two projects; real app 22/22. The
invented machine (four track sets, digging boom, crane, guide) plus five cables through a second, sliding guide at 1 : 100 with one press:
46 pieces in 41 s, ten joints work, five cables named, every file passes. New: `tests/test_print_set.py`, `tests/test_print_cables.py`;
the PC check's print line changes the set once with a file held open, so GitHub's Windows run and the owner's PC try the real refusal.
**GitHub:** first full run 52407597774 red in one test only, `test_bus_note` (a wrong note on `main`, mended there); `main` merged, second full run 52416287760 green on its second attempt: 16 Windows jobs had given up waiting for the build job, one Linux job hung in the checkout and one ran out of its 15 minutes on a slow machine; only those were run again, no new push. The Windows PC-check line `view.print_model` (the set swapped while a file in it is held open) is OK there, 12.4 s.

**Open**
- Only the owner can try it with his slicer open on the files.
- In that machine the *sliding* guide is printed stiff and named ("there is no face where the two sides lie against each other"): the
  invented model has none there. Its guide on a pivot works.
- Cables that lie on the ground stay in the print when nothing of their guide is ticked, with their whole loose length (as before).
- A project renamed or moved outside the app counts as another one: its next model gets "… (2)"; the window says so before.

Model: Opus, as the table says; right for this.

# 0936 – Two cranes, sea and slewing: the numbers agree

**Files:** `core/lifting_multi_sheet.py`, `core/lifting_multi_sea.py`, `blender/lifting_multi_plan.py`, `lifting_multi_table.py`, `lifting_multi_sea.py`, `winch_sea.py`, `lifting_deck.py`, `steps/joint.py`, `core/lift_place.py`. **Not:** `lifting_rig.py`, `lifting_path.py` (0852m, 0928, 0930b).
From 0933b: **2** (97 % and 103 % on one page) · **3** (58 % stays after the wave height changed) · **4** (a slew step misses a no-go area) · **5** (the winch line says ± 0.05 m, the hooks move ± 0.4 m) · **8** (vessel motion on after Build) · **10** (an A-frame that reaches says "no chart") · both smaller points.
**Done when** also: 200 random lifts with two cranes (ship and quay, one ship, two ships, every winch mode): panel, Check, sheet and the film's own movement give the same number to its last decimal, or the row says "out of date". A wrong number that reads green is the worst that can happen here.

## Report 0936 (29 Dec 2026)

**All findings happened on `main` of 28 Dec and are mended**; each has a test that failed before (`tests/test_two_cranes_agree_0936.py`).

| Finding | Was | Now |
| --- | --- | --- |
| 2 | 97 % beside "103 % of its chart" on one page | the row "The load at sea" prints its own share and use (2.98 t, 103 %); one sentence on each sheet says that the curves, events, drawings and other checks are as on a still sea |
| 3 | 58 % stayed after another wave height | the bars know all that decides them: waves, counterweight, outriggers, hook, file, load mass, contingency, slings, CoG, joints the lift leaves alone. 58 % becomes 108 %, red |
| 4 | a slew step missed a no-go area | it starts where the steps before leave the joint (also lead motions, poses; not steps switched off), else where Build starts; the warning stays when the limits' warning shows too |
| 5 | line ±0.05 m, film ±0.4 m | the numbers of this crane's own hook with the rope the winch really gives; "while the load hangs" when it waited before that |
| 8 | vessel motion on after Build: old film stayed "up to date" | asks for Build again |
| 10 | an A-frame that reaches: "no chart" | its capacity and use |
| smaller | wave column 1.2 m named, 1.5 m read | the column that was read |
| smaller | two motions of the hooks on one sheet | one, always with the load half way; panel, Check and sheet read the same sum |

**200 random lifts** (`tests/two_cranes_agree.py`, seeds 20 – 23): 80 ship and quay, 80 one ship, 40 two ships, every winch mode (83 with a winch line held against the film); load, waves, winch numbers and slider at random. Panel, Check, sheet, share bars and the film's hooks (read from Blender's own places) agree: 0 differ. After Build something was changed in each (sea, winch, vessel motion): each film that no longer fits says "out of date". Compared to the last digit shown; the film's hook within half of it and the 0.5 mm of its keys. An earlier round found 3 mm (the line counted one moment before and one after the film): mended, then all 200 again. Seven of these lifts run in every full run.

**Files outside the section's list:** `core/lifting_sea.py` (the words of the winch's line and two numbers it needs); guide, notes (`tasks/layout/0936.md`).

**Open**
- **Check and the sheet in a built film** read a crane's joints that the lift does not move at the frame shown (`lifting_multi.py`, not in this section). With a film that also moves such a joint, press them at the first frame. The share bars no longer do this.
- For 0928: `winch_sea._work` has two new arguments (`mine`, `given`).
- `test_deck_cranes_independent.py::test_undo_and_redo_at_every_step` cannot run on a chat machine (the real Blender there has no `manifold3d`); it runs on GitHub.

**Runs:** one `[full run]` (52412536531), green. Two pieces were stopped at their 15 minutes, neither from this change (one hung fetching the code, one passed its 1061 tests too late); both green when run again. **Opus · Medium** was right.

# 0937 – What changed is seen

**Files:** `blender/film_check.py`, `clash.py`, `route_help.py`, `queue.py`, `ground_cut_settings.py` (only what the queue compares), `ops_server.py`, `server/sender.py`, `server/parts.py`.
1. **0933b 7 •:** the clash check's record knows a part by its mesh name and its number of points only; a new model with a longer arm goes through. Its shape counts. **6:** a wire's warning is asked anew when a joint's axis changes.
2. **0933d 3 (0878a):** a picture file with other content makes the pictures rendered before old, on the PC and on the server. **0933a 7:** so does every setting of the cut and its marks. Look for others the comparison leaves out.
3. **0933d 4:** Stop now, pressed twice while the server is away: it stops at the next contact, as the button says. **7:** two long names never become one on the server.
**Done when** also: 60 kinds of change after a render of 3 of 6 pictures (material, picture file, lamp, cut, water, camera, unit, step …): each either renders again or does not matter for the picture. Comparing takes less than 1 s with 500 pictures of 4k in the project (measured).

### Report 0937 (29 Dec 2026, Opus · Medium)

**All five findings happened on `main`; all are mended.** Branch `claude/hopeful-carson-b3mycr`. Two full runs. The first was red for
  a list and a test of mine (the colour list, a weather test) and for 16 Windows jobs that gave up waiting for the installer (0956). In
  the second two Linux pieces were stopped after 15 minutes and re-run alone, green: a checkout that hung, and piece 26 (twice):
  `test_tour_go_8.py` took 854 s and `test_tour_clash_8.py` 783 s against 161 s and 146 s in `tools/ci_times.json`. Three of its sets take
  the same on `main` as here, so the recorded times are old: for 0956.
- **Pictures rendered before (0933d 3, 0933a 7).** The queue compared a list of settings somebody had written down. Of 52 kinds
  of change tried on the old code 35 went unseen: a picture file, a packed picture, lamps, units, and 25 of the 29 settings of the
  cut and its marks. Now everything the scene shows is read as Blender keeps it, with the content of the files
  (`blender/film_stamp.py`, `core/file_marks.py`); only what no picture shows is on a list. A setting made tomorrow counts by itself.
- **Clash check (0933b 7).** A part counts by its shape. The panel too says "not checked since" after such a model update.
- **Wire (0933b 6).** The warning depends on whether the load's joint goes up and down now.
- **Stop now twice (0933d 4).** The run is noted and the server is told at the next contact, also after the app was closed.
- **Long names (0933d 7).** A name that is cut gets a sum of the whole name. Tiles, rows of pictures and companion files keep
  what they are found by.

**Tested.** `test_film_stamp_0937.py`: 82 kinds of change that show, each starts the film again; 14 that do not, each with the
last picture rendered and compared with the one before. The real queue and a real server on this machine: film stopped after 3 of 6
pictures, a picture file with other content, same name and time: all six new, on both. The new tests for the arm, the wire
and the pictures fail on the old code. Every tour project with a film (about 100): the comparison gives the same answer twice, after playing through and
after saving at another picture (it found eight things the app draws from the picture shown last; those are left out).

**Measured (4-core test machine).** 500 picture files of 5 MB (4k as JPEG): first time 0.9 s, after that 0.2 s. A scene of 25,000 parts
(5,000 shapes): 1.0 – 1.3 s, once at the start of a job. The clash check's shapes for the same scene: 0.7 s, once after a Build.
**Over the 1 s asked:** 500 pictures packed *inside* the project (2.5 GB): 1.7 s, because Blender hands them over only as a copy.

**Open.**
- A film half rendered with an older version starts again once (in What's new).
- Changing a setting that is off (a colour that is not in use) also starts the film again: safe, never wrong, sometimes unneeded.
- `underwater._numbers` takes the sun of the picture shown last, so the beams can differ with where a project was saved. Seen on the
  way, not my file; left out of the comparison.
- Not tested: one film rendered half on a Windows PC and half on the Linux server; a graphics card.
- 0945 (same files) can start.

Opus · Medium was right. No subagents.

# 0938 – Coupling and changing vehicles loses nothing

**Files:** `blender/vehicle_combos.py`, `ops_vehicle_combos.py`, `combo_live.py`, `ops_test_drive.py`, `transporter.py` (only `become`; after 0929).
1. **0933c 1 •:** Another vehicle asks whenever there is something unsaved, with or without a kept drive.
2. **2 •:** `_of_the_app` takes a van on a trailer for the trailer's own lamp or wheel, and it is deleted. What belongs to a vehicle is what it made itself; everything else of the user goes along. **5 •:** the same for what hangs on a transporter's bed (`become` deletes all below it), undo and redo too.
3. **3:** check everything before changing anything: a refused coupling leaves the scene as it was. **4 •:** keys, and other things that point at the trailer (Track To, a camera's aim, a drive), go over to the new one.
4. **6:** Backspace over the moment of coupling, then drive on: it couples again; closing after that leaves no half pair.
**Done when** also: 100 random trailers with things on them (bare part, own vehicle, lamp, camera, empty with keys), coupled, uncoupled, changed, undone, redone: nothing gone, nothing moved.

### Report 0938 (29 Dec 2026, Opus · Medium)

**Repeated first, on `main` b0c3a099** (the new tests on the old code: 15 of 18 red).

| Finding | On `main` before | Now |
| --- | --- | --- |
| 0933c 1 question | no kept drive: work of your own was thrown away without a word | asks whenever something is not saved |
| 0933c 2 van on a trailer | **did not happen any more**: the van went along (0931 had most likely mended it); the test passes on the old code too | the guess by kind (`_of_the_app`) is gone; what the vehicle made itself is its own, the rest goes along |
| 0933c 5 bed | what hung on a transporter's bed was deleted with it | hangs on the new bed, at the same place; undo and redo too |
| 0933c 3 refused | the trailer stood in parts, the built film was gone | both vehicles are worked out first; nothing changes before all checks passed |
| 0933c 4 keys, pointers | keys gone, a Track To and a camera aim pointed at nothing | keys, NLA, drivers and every pointer go over to the trailer on its wheels |
| 0933c 6 Backspace | the truck drove through the trailer; Esc left a half pair | couples again; Esc leaves neither a pair nor new wheel sets |

**Found beside them, same functions:** a trailer that could not be coupled stopped the whole drive (now the view says why and the drive goes on); a transporter took the body of a vehicle on
its bed for its own; a user's joint on the bed was lost when the bed changed (now refused in words); refusing twice in a row gave an error.

**Tested (4-core web machine):**
- 126 random vehicles in the test, and 100 with other seeds by hand, each about one in five a transporter: things on them and things that look at them, coupled, uncoupled, changed, Ctrl+Z, Ctrl+Shift+Z in the real Blender: 0 gone, 0 moved.
- Real app: trailers 18/18, test drive 22/22 (one new check: work of your own is asked about without a kept drive), drive with the keys 43/43.

**Good to know**
- A test drive counts as unsaved once it has started, so Another vehicle is expected to ask nearly every time, also when nothing was done (read from the code, not tried).
- Not seen by an independent tester; the second AI's review follows after the merge.
- Fetching a trailer: a way that cannot be drawn is only found once the built film is taken off; then the film has to be built again.

**Files outside the list:** `blender/vehicle_sets.py` (one condition: a transporter's wheels stood on their own load while that was loose), one line in `tests/test_vehicle_keeps.py`, the guide's
test drive page, `tools/ui_test_test_drive.py`.

**Runs:** one full run on `b593ac4c` (52483175032), green after two jobs were run once more: one hung while fetching the code, one was cut off on a slow machine (all its files took 2 to 4 times their
usual time, those this task never touched too). **Model:** Opus · Medium was right.

# 0939 – Six small ones (the second AI builds)

**Branch:** `task/0939-six-small-ones`. **Files:** `blender/ops_parts_own.py`, `blender/key_states.py`, `blender/real_speed.py`, `core/look_words.py`, `blender/film_extras.py`, `blender/camera_moves.py`, `blender/scene_keys.py`; their tests; `changes/0939.md`.
From 0933d, one commit each, so that one can be taken out again:
1. **STEP export and scale •** (a 6 m beam became 3 m): the same scale in all directions is written as it stands; different ones or mirrored: refused with a sentence, nothing written.
2. **A replaced pose at real speed:** the ghost shows the new travel time, and Build makes what the ghost showed.
3. **Accents:** the exact spelling wins; without one, both are named and nothing is painted unasked.
4. **Music:** the ghost ends where the film ends.
5. **Two Follow steps** each keep their own warning.
6. **A scene dropped on deck or quay** says that the water is left behind, as on the sea.
**Done when** also: a plain line in What's new for each. An open question about how it should behave: choose what the guide says, else the safer one, and name it in the report.

# 0940 – Vehicles: room, dock, drive time, bays, soft tyres

From 0933c: **7** and the smaller point about a moved post (the load counts for the room it needs) · **8** (spacers in the line estimate) · **9** (the last 9 cm at the dock) · **10** (drive time after another top speed) · **11, 12** (bays on a changed or missing deck) · **13** (soft tyres on shared wheels; where it cannot work, one line).
**Files:** `blender/combo_room.py`, `vehicle_combos.py`, `vehicle_presets.py`, `drive.py`, `vehicle_drive.py`, `maker_car_park.py`, `vehicle_tyres.py`, `core/drive_swept.py`, `drive_back.py`, `vehicles/spmt_frame.py`, `vehicles/trailer_space.py`.

# 0941 – The look into the ground reads the right depth

**Files:** `blender/ground_cut.py`, `ground_cut_marks.py`, `ground_cut_settings.py`, `ground_cut_example.py`, `units_choice.py`, in `animation.py` only what Build records of the cut.
1. **0933a 5:** the depth line follows the chosen cable wherever it lies across the slot, in every picture (4 of 20 had a line). **0869b 1:** a cable just under the ground reads its top, not its underside.
2. **0869b 2, 3:** "behind everything" finds a long part between its corners, and works itself out again when the opening changes.
3. **0933a 8 •:** a tool above the ground: no division by zero, the opening stays with the machine. Both smaller points: the unit changes at once; no "you changed the keys by hand" when nobody did.
**Done when** also: over the whole digging film of 0920, seen from both sides, each of the cables in turn: depth line and `soil.height_at` agree to 1 cm in every fifth picture.

## Report 0941 (30 Dec 2026)

**Every finding happened first, on 1006c's branch** (0933a 5, 8 and its two smaller points, 0869b 1 – 3); each has a test that fails on that code (`tests/test_ground_cut_depth.py`; the unit's sits in the
five-cable test, which stops on the old code before it gets there).

| Finding | Was | Now |
| --- | --- | --- |
| 0933a 5 cable across the slot | one look straight down at one place: 16 lines in 130 checks, off by up to 6.6 cm | the cable's mesh cut by the plane across the line, its highest point: every line right |
| 0869b 1 shallow cable | 42 cm for a top 2 cm deep | its top. No room for a line on so little: none is drawn |
| 0869b 2 long part | not found, the face 0.28 m behind the middle | found along its edges: 0.98 m. Also cables and hoses the app made |
| 0869b 3 another opening | the old result stayed | worked out again; looked for where the opening is, not round the deepest place |
| 0933a 8 tool over the ground | both ends at −3.4 × 10³⁸ m, nothing drawn | the opening stays with the machine |
| unit | metres until something else changed | feet at once |
| "Kept your own change" | said at the second Build | not said: the cut's own keys are no hand edits |

**Done when** (web machine; every fifth picture, from both sides; `tests/data` models):

| Film | Checks | With a line | Furthest from the cable's own mesh |
| --- | --- | --- | --- |
| 0920's deep slot, 1,538 pictures, one cable | 616 | 388 | 4 mm (3 more: see below) |
| Five cables in a bend, 502 pictures | 1,010 | 735 | 2 mm |

- At the pictures where the live ground was worked out too (4, down to 9.6 m), the line and `soil.height_at` (less what was dug there) agree to 1 mm. The other pictures were
  held against the terrain's height, not the live ground's.
- **Three checks in the deep slot differed by 1.0 – 6.2 cm.** They lie within a few cm of a corner of the bent line, where the cable goes down steeply: there my check took the neighbouring
  piece of the line. Two were worked out again on the line's own piece: the same number to 1 mm.
- **No line** where no cable lies at that place yet, where the line had to make way for the scale to a place without cable, or where it lies less deep than 1.2 times the text's height (0.96 m in a pit made for 10 m; smaller text shows it).
- The face stood behind every cable in every picture looked at. A picture costs the same (marks 1.0 ms, was 0.9 ms); working the cut out too (5.4 – 7.6 s before and after).

**Changed besides:** a part that comes up through the ground is read at its foot (a tool), a cable the app made not at all there. The number counts from the undug ground over the cable, not from the
ground at the cut face. The tour's and the PC check's own number counted the scale as well, so a missing line went unseen: both now ask for the line.

**Files outside the list:** `core/ground_cut.py`, `ground_cut_draw.py` (version of the trees), the guide, the tour set and the PC check's line.

**Built on** 1006c's branch; `main` (0.2.735) merged once. This clone holds only part of the history and git took a wrong common ancestor (19 conflicts): merged with the right one, asked from GitHub – two conflicts, both in task lists.

**Runs on GitHub:** two full runs. The first (52750551232) was red in one test of all: the PC check's frozen list did not have the line I had changed – written again. The second (52754150873, 18 min) is green.

**A unit change is an undo step of its own** when it redraws the marks (the undo rule's test found it missing). When an organisation's set-up changes the unit, not the user's own click, the marks
follow only at the next change of the cut: that path also runs while the queue saves the project, so nothing is redrawn there.

**Open:** nothing for the owner to try. Not looked at as rendered pictures: the check is by numbers. **Model:** Opus · Medium was right.

---

## Reports

### 0939 – Six small ones

GPT-6, second AI, from `main` at `b20bf19d8`. All six reproduced there with failing tests. One commit per fix.

- **STEP** – Where it stands keeps uniform scale. A 3 m beam came back from STEP at 6 m and at 1.5 m, within 0.01 mm. Uneven, mirrored or zero scale stops the export before it touches the old file. Unticked still means as drawn.
- **Real speed** – replacing Lifted with Low reach now shows Home ending at 10.854 s instead of 5.25 s. Build agrees. We keep the next fixed arrival at 14 s and start its move later. If no time remains for that move, the drop is refused and the old pose stays.
- **Accents** – an exact spelling wins regardless of case. Without one, both names are shown and neither is painted. An unclear exception also stops “everything” from painting both.
- **Music** – the 4 s track dragged to 5 s shows 5–6 s in the 6 s film. Dragging it back restores the full length. An end card counts towards the video.
- **Follow** – only the second of two steps on the boom says it stood still, also after updating crane A to B.
- **Water** – the drop names the sea state left out on deck and quay as it does on the open sea.

Linux, Blender 5.2.3 as a Python module. 646 tests passed across STEP export, key states, real speed, dragging from the list, looks from words, film extras and camera steps. The guide already describes the behaviour these fixes restore. Six lines in What’s new.

One `[full run]` requested. The lead needs to check the GitHub verdict before queueing. No merge or queue by the builder.
