# 0933c – Vehicles and driving (second AI, GPT-6 Codex, 28 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** Switching test vehicles can discard edits. Coupling or changing vehicles can delete things the user attached.
Reversing after Backspace can stop the drive. The room check missed a load hitting a post. Back it in reported a 1 cm tolerance. The trailer went 9 cm past the dock plane.
I checked the 26 entries on main at `a20266d8c` using Blender 5.2.3 as a Python module on Linux. 0883f was still running. All 508 selected tests passed.
Source paths start in `fresing_render/`.

## Faults

### Lost work and interrupted drives

1. **Another vehicle skips the save question** (0916a). Start a trolley on Flat yard, stop without keeping a drive, add a cube, choose Another vehicle → car. I recorded the argument to `_ask_or_start` and ran the new-project path when false. Blender flagged unsaved changes. With zero drives the argument was false. The cube was gone. `blender/ops_test_drive.py:212–215,255–265` requires a drive before asking. `blender/test_drive.py:225–233` opens a fresh project.
2. **Couple a trailer deletes a vehicle carried as cargo** (0884a/c). Use `one_mesh` in `tests/test_vehicle_combos_break.py` for a tractor and `semi_flat`. Parent a city van (`van_city`) to the trailer and an empty to the van. Couple. Both vanished from Blender. `blender/vehicle_combos.py:234–250,281–283` treats the van's tags as proof it belongs to the trailer. The ordinary cargo test uses a bare mesh.
3. **A refused coupling also changes the scene** (0884c). Repeat at trailer scale 2. The same loss occurred. The tractor and trailer became two rigs with 36 joints before the scale warning. `blender/vehicle_combos.py:357–366,560–573` converts both before checking scale. `blender/ops_vehicle_combos.py:97–103` returns CANCELLED on this error.
4. **Conversion breaks links to the trailer** (0884c). Key its location at frame 1 and aim another object's Track To constraint at it. Couple at normal scale. The replacement had no animation data and the constraint target was empty. `blender/vehicle_combos.py:238–275` repoints drives and copies the trailer's own constraints. It removes the original object without transferring its keys or incoming constraint links.
5. **Changing a transporter deletes a bed attachment** (0889a, Change vehicle). In `tests/test_transporter.py:87–92` also parent an empty to the bed. Use `vehicle_sets.change_all` to change four lines to six. One changed, no warning. The listed load stayed. The empty disappeared. With explicit undo steps, Undo restored it and Redo deleted it again. `blender/transporter.py:498–510` deletes all descendants directly. Cover this and item 2 alongside 0931.
6. **Backspace then reverse stops the drive** (0916b, 0884c). Use `tests/test_vehicle_combos.py:377–389` with `one_mesh` for a curtain trailer 4 m behind the coupling. At 30 ticks/s hold Down 7 s, Space 2 s, Backspace once, then Down. Coupling at 4.567 s replaced the mesh. `blender/combo_live.py:148,233–240` reads its old name on the next approach and raises `ReferenceError`. `blender/ops_drive_live.py:348–354` cancels. Closing just after rewinding left one pair and 36 joints. I started with no pairs and 23 joints. Rewind removes the event that cleanup needs (`combo_live.py:317–325,383–392`). The rewind test starts with both rigs already made.

### Wrong numbers and positions

7. **The room check misses a load striking a post** (0884a/c). Couple `pair(scene, "semi_flat")` from `tests/test_vehicle_combos.py`. Parent a box to the trailer, 1 m long, 6 m across, 0.5 m high, local bottom z = 1.5 m, centred at local x = y = 0. Put a 0.2 m square, 3 m tall post at (10, 2.5) m. Drive from (0, 0) to (35, 0) m at 4 m/s. Show the room it needs gave **2.98 m** and no red. At frame 163 the box was centred at x = 9.776 m, y = 0, with the post inside it. `blender/vehicle_combos.py:338–345` and `core/drive_swept.py:165–169` use the design width. The guide includes the load (`docs/guide/090-motion/089-trailers.md:69–77`).
8. **An overloaded eight-line transporter recommends eight lines** (0889a, core estimate). In `tests/test_spmt_frame.py` run `lay(modules=["4", ["spacer", {"length": 9}], "4"]).per_line(345)`. Empty 51.6 t plus 345 t gives 49.6 t per line against 48.8 t allowed. It says “8 lines carry it”. `core/vehicles/spmt_frame.py:143–144,287–296` counts the 9.9 t spacer in the overload but drops it from the recommendation. I found no app call showing that recommendation.
9. **Back it in gives a tighter figure than the film delivers** (0884a/c). Repeat `tests/test_vehicle_combos.py::test_back_in` at 25°, tractor at (30, 6), dock at (−30, −6) m. The message says “within 0.01 m”. At the last frame the rear projects **92 mm beyond the dock plane** at both light and near detail. I projected the transformed vertices from `vehicles.solid` onto the dock's outward normal. Build gave no warning. `blender/vehicle_combos.py:1203–1216` passes on the solver's figure (`core/drive_back.py:475–477`). The test accepts 350 mm at a reference point.
10. **Top speed changes leave the old drive time** (0847b). In `tests/test_vehicle_drive.py` use `fresh()`, a floor and a 100 m straight at 15 m/s, 25 fps. Change Top from 72 to 7.2 km/h. The model correctly took 2 m/s. The panel summary and step still gave 12.9 s. A fresh plan and Build both gave **50.8 s**. `blender/vehicle_presets.py:194–198` marks the animation changed. The saved plan key in `blender/drive.py:510–525` misses the rig speed.
11. **New obstacles leave old bays open** (0895a/c). In `tests/test_car_parks_blender.py` use the example deck. Add a 1 × 1 × 1.5 m post centred on bay 1 to the STEP and run `reimport.update_model`. The new post spans x = 1–2, y = 5.15–6.15, z = 3–4.5 m. The planner still gets the bay at (1.50, 5.65, 3) m inside the post. Both the update notes and the park problem list were empty. `blender/maker_car_park.py:590–604,663–688` checks obstacles when first laying out bays, then only remaps the part.
12. **Bays jump back when a moved deck goes missing** (0895c). In the same test move the whole model +7 m in X and +1 m in Z before updating without the pontoon. The message says “they stay where they were”. Bay 1 went from (8.50, 5.65, 4) back to (1.50, 5.65, 3) m. The painted lines moved back too. `blender/maker_car_park.py:103–113,452–457` saves the last drawing position. Moving the deck by its parent leaves that value behind.

### What the film shows

13. **Soft tyres do nothing on the tractor and curtain trailer in item 9** (0847e, 0883e, 0884c). Import the example deck away from the path so Motion is available. Set both rigs to Soft, then repeat the reverse drive and Build twice. Both buttons returned FINISHED. Both Builds fitted zero tyre modifiers. The only warning named wheel 1L on the tractor. `blender/vehicle_tyres.py:81–93` reads the part's own vertices, while these wheels use shared shapes. The trailer ride in `blender/vehicle_combos.py:981–993` skips the tyre calculation entirely.

## Smaller points

- **Moving the post in item 7 onto the centre line** left `combo_room.old` false and the clear strip unchanged. Recalculating produced red and named the post. `blender/combo_room.py:48–63` checks the drive and coupling, with no check for moved obstacles.
- **A copy keeps the original's place number** (0884a, Shuffle). In `tests/test_vehicle_sets.py` run `queue(scene, 3)`, duplicate the third trailer with Shift+D, move the copy 7 m sideways and shuffle. Four members remained, two with place 2. Shuffle reported three. The untouched original skipped the draw too. `blender/vehicle_sets.py:326–334,346,370` protects and counts places instead of individual vehicles.
- **Scale alone is lost on Shuffle.** In a 200-trailer queue (seed 2, `semi_curtain_long`, 6 km line), scale the second uniformly to 2. `by_hand` returned false and its replacement had scale 1. `blender/vehicle_sets.py:200–204` leaves scale out. Add this case to 0931.

## Checks across the tasks

- **0846e, 0847b/e, 0916a/b.** Simulated controller disconnect and keyboard takeover, preset on a turned and renamed model, tyre calculations, live wheels over planks and driving again from a stopped section passed. The copied car drove independently. A 100 mm longer wheelbase survived STEP update and Build. Scaled and mirrored cars passed the wheel checks.
- **0883a–e and g–l, 0903a, 0915.** Checked discovery, weights, chassis, closed, open and special bodies, crane size, paint and slot changes. Each of six cabs kept its shape key through a dirt change and read back unchanged. Four planned queues of 200 vehicles each (town truck, long round cab, curtain trailer, city van) kept their design with zero reported fit errors.
- **0884a/c, 0889a.** Repeated Build, frame jumps, coupling undo and redo passed with ready rigs. The Shift+D trailer test accepts any RuntimeError from Couple (`tests/test_vehicle_combos_break.py:184–200`), so it cannot establish that the copy works. In Blender the 200-trailer run took 87 s through placement, 16 s for the edits and Shuffle, with other tests running on a Linux machine limited to four CPUs. With one added copy the same undercount occurred. All 201 members reopened from `Créé 200.blend`.
- **0895a/c, 0905e, 0908a, 0922a.** Checked parking slots and the two STEP revisions above, rail travel and reversals, the excavator tool under a tiltrotator, tracks driven back over a stone, at scale and after reopening. The train checks cover the core. The library excavator's moving chain belongs to 0922b.
- **Public files.** I found no private equipment or client material in the reviewed changes. The deck comes from `tools/make_test_deck.py`. Both driving clips have makers using public examples.

## What I could not check

- 0883f is still marked running. `git log --oneline --grep=0883f` on main found only the start notice (`48dd6f0c5`).
- No Windows, physical controller, GPU, interactive save dialog or owner's projects here. I did not repeat the visual approvals, every combination, full CI or a coupled imported trailer's STEP replacement. I stopped two broad test batches. The 508 count covers only the five completed targeted runs (267, 94, 139, 3 and 5). Known report limitations and earlier review findings are excluded.

## Fix rows

| Title | Files under fresing_render | Size |
| --- | --- | --- |
| Ask about unsaved edits before switching test vehicles | blender/ops_test_drive.py | S |
| Check both vehicles before conversion and roll back failed coupling | blender/vehicle_combos.py, blender/ops_vehicle_combos.py | M |
| Keep carried vehicles, keys and outside links when putting a trailer on wheels | blender/vehicle_combos.py, blender/vehicles.py | M |
| Preserve attachments when the bed changes | blender/transporter.py, blender/vehicle_sets.py | M |
| Restore trailer state after rewinding or cancelling | blender/combo_live.py, blender/vehicle_combos.py | M |
| Include attached loads in the swept area and flag changed obstacles | blender/combo_room.py, blender/vehicle_combos.py, core/drive_swept.py | M |
| Include spacers and selected packs in the line estimate | core/vehicles/spmt_frame.py | S |
| Measure the finished trailer against the dock | core/vehicles/trailer_space.py, core/drive_back.py, blender/vehicle_combos.py | M |
| Recalculate drive and step time after rig speed edits | blender/vehicle_presets.py, blender/drive.py, blender/vehicle_drive.py | S |
| Recheck bays and keep their last world position on update | blender/maker_car_park.py, blender/reimport.py | M |
| Apply tyre pressure to shared wheel shapes and towed rigs or explain the limit | blender/vehicle_tyres.py, blender/vehicle_combos.py, blender/vehicle_pieces.py | L |
| Distinguish copies and scaled members on Shuffle | blender/vehicle_sets.py | S |
