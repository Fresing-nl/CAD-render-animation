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

# 0935 – A 3D print never spoils the last good one

**Files:** `core/print_model.py`, `blender/print_model.py`, `ops_print_model.py`; guide.
1. **0933a 1 •:** pieces, plates and sheet are written one by one into the folder, so Esc or a full disk leaves new pieces beside the old sheet. Write the whole set in a folder beside it, check it, then put it in place at once; stopped at any moment (also Esc at 97 %, a file open in the slicer on Windows): the old set is complete, or the new one. Never a mix, and one line says which.
2. **0933a 6:** a cable whose ends go with a moving part (guide, boom, crane) is left out as the guide says, with its name in the list.
3. Look round: two models with the same name in one folder; another scale into the same folder says so before it starts.
**Done when** also: a machine with four track sets that tilt, a boom, a guide and five cables goes through at 1 : 100 without a hand in between.

# 0936 – Two cranes, sea and slewing: the numbers agree

**Files:** `core/lifting_multi_sheet.py`, `core/lifting_multi_sea.py`, `blender/lifting_multi_plan.py`, `lifting_multi_table.py`, `lifting_multi_sea.py`, `winch_sea.py`, `lifting_deck.py`, `steps/joint.py`, `core/lift_place.py`. **Not:** `lifting_rig.py`, `lifting_path.py` (0852m, 0928, 0930b).
From 0933b: **2** (97 % and 103 % on one page) · **3** (58 % stays after the wave height changed) · **4** (a slew step misses a no-go area) · **5** (the winch line says ± 0.05 m, the hooks move ± 0.4 m) · **8** (vessel motion on after Build) · **10** (an A-frame that reaches says "no chart") · both smaller points.
**Done when** also: 200 random lifts with two cranes (ship and quay, one ship, two ships, every winch mode): panel, Check, sheet and the film's own movement give the same number to its last decimal, or the row says "out of date". A wrong number that reads green is the worst that can happen here.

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

---

## Reports
