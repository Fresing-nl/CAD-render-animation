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

# 0937 – What changed is seen

**Files:** `blender/film_check.py`, `clash.py`, `route_help.py`, `queue.py`, `ground_cut_settings.py` (only what the queue compares), `ops_server.py`, `server/sender.py`, `server/parts.py`.
1. **0933b 7 •:** the clash check's record knows a part by its mesh name and its number of points only; a new model with a longer arm goes through. Its shape counts. **6:** a wire's warning is asked anew when a joint's axis changes.
2. **0933d 3 (0878a):** a picture file with other content makes the pictures rendered before old, on the PC and on the server. **0933a 7:** so does every setting of the cut and its marks. Look for others the comparison leaves out.
3. **0933d 4:** Stop now, pressed twice while the server is away: it stops at the next contact, as the button says. **7:** two long names never become one on the server.
**Done when** also: 60 kinds of change after a render of 3 of 6 pictures (material, picture file, lamp, cut, water, camera, unit, step …): each either renders again or does not matter for the picture. Comparing takes less than 1 s with 500 pictures of 4k in the project (measured).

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
