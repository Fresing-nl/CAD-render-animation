# 0933c – Vehicles and driving (second AI, GPT-6 Codex, 28 Dec 2026)

## In short

Review in progress on main at `a20266d8c`, Linux, Blender 5.2.3 as a Python module.
Of the 27 entries in part c, 0883f is still marked running. `git log --oneline --grep=0883f` finds only the start notice (`48dd6f0c5`).
Follow-up needed for lost work when switching vehicles or coupling trailers. The separate 0889c findings are excluded.

## Faults

- **Another vehicle can discard an edited project** (0916a). Start a trolley on Flat yard, stop driving without keeping a take, add a cube, choose Another vehicle → car. In Blender I recorded the argument to `_ask_or_start` and ran the new-project path when false. The file was dirty, the drive count was zero, the argument was false and the cube was gone. `blender/ops_test_drive.py:212–215,255–265` requires a drive before asking. `blender/test_drive.py:225–233` opens a fresh project.
- **Couple a trailer deletes a vehicle carried as cargo** (0884a/c). Use `one_mesh` in `tests/test_vehicle_combos_break.py` for a tractor and `semi_flat`. Parent a city van (`van_city`) to the trailer and an empty to the van. Couple. Both vanished from `bpy.data.objects`. The app takes the van's vehicle tags as proof it belongs to the trailer. The ordinary cargo test uses a bare mesh. See `blender/vehicle_combos.py:234–250,281–283`, `blender/vehicles.py:759–767`. This is a separate conversion step before removal, worth covering alongside 0931.
- **A refused coupling changes the scene** (0884c). Repeat with the trailer at scale 2. The scale warning came after the same loss. Two one-piece vehicles became two rigs with 36 joints. `blender/vehicle_combos.py:357–366,560–573` converts both before checking scale. `blender/ops_vehicle_combos.py:97–103` returns CANCELLED on this error.
- **Converting the trailer breaks links to it** (0884c). Give the same trailer a location key at frame 1 and point another object's Track To constraint at it. After coupling at normal scale, the replacement had no animation data and the constraint target was empty. `blender/vehicle_combos.py:238–275` transfers drive references and the trailer's own constraints, but deletes the object they used to point to.
- **The room check misses a load striking a post** (0884a/c). Couple `pair(scene, "semi_flat")` from `tests/test_vehicle_combos.py`. Parent a box to the trailer, 1 m long, 6 m across, local bottom z = 1.5 m, centred at local x = y = 0. Put a 0.2 m square, 3 m tall post at (10, 2.5) m. Drive from (0, 0) to (35, 0). Show the room it needs gave **2.98 m** and no red. At frame 163 the box centre was at x = 9.776 m, y = 0, so the post was inside it. Moving the post to y = 0 and recalculating did produce red. `blender/vehicle_combos.py:338–345` and `core/drive_swept.py:165–169` use the trailer's design width. The guide includes the load.
- **An overloaded eight-line transporter recommends eight lines** (0889a, core estimate). In `tests/test_spmt_frame.py` run `lay(modules=["4", ["spacer", {"length": 9}], "4"]).per_line(345)`. Empty 51.6 t plus 345 t gives 49.6 t per line against 48.8 t allowed. It says “8 lines carry it”. Without the spacer the empty weight is 41.7 t. `core/vehicles/spmt_frame.py:143–145,287–296` counts the spacer in the overload but drops it from the recommendation. I found no call displaying this recommendation in the app.
- **Back it in gives a tighter figure than the film delivers** (0884a/c). Repeat `test_vehicle_combos.py::test_back_in` at 25°, tractor at (30, 6), dock at (−30, −6) m. The message says “within 0.01 m”. At the last frame the rear projects **92 mm beyond the dock plane** at both Normal and Traffic detail. I projected the transformed trailer vertices from `vehicles.solid` onto the dock's outward normal. Build gave no warning. `blender/vehicle_combos.py:1203–1216` passes on the solver's figure (`core/drive_back.py:475–477`). The test accepts 350 mm at a reference point.
- **New obstacles leave old bays open** (0895a/c). In `tests/test_car_parks_blender.py` use the example deck. Add a 1 × 1 × 1.5 m post centred on bay 1 to the STEP and run `reimport.update_model`. The new post spans x = 1–2, y = 5.15–6.15, z = 3–4.5 m. The planner still gets the bay at (1.50, 5.65, 3) m inside the post. Both the update notes and the park problem list were empty. `blender/maker_car_park.py:590–604,663–688` checks obstacles when first laying out bays, then only remaps the part.
- **Bays jump back when a moved deck goes missing** (0895c). In the same test move the whole model +7 m in X and +1 m in Z before updating without the pontoon. The message says “they stay where they were”. Bay 1 went from (8.50, 5.65, 4) back to (1.50, 5.65, 3) m. The painted lines moved back too. `blender/maker_car_park.py:103–113,452–457` saves the last drawing position. Moving the deck by its parent leaves that value behind.

- **Soft tyres do nothing on that pair** (0847e, 0883e, 0884c). Import the example deck away from the path so Motion is available. Set both rigs to Soft, then repeat the reverse drive and Build twice. Both buttons returned FINISHED. Both Builds fitted zero tyre modifiers. Only the tractor warned about wheel 1L. `blender/vehicle_tyres.py:81–93` reads the part's own vertices, while these wheels use shared shapes. The trailer ride in `blender/vehicle_combos.py:981–993` skips the tyre calculation entirely.

## Smaller points

- **Moving an obstacle leaves a clear strip on screen** (0884c). In the post test above, moving it onto the centre line left `combo_room.old` false and the old words unchanged until I pressed the button again. `blender/combo_room.py:48–63` checks the drive and coupling, with no check for movement of obstacles.

## Fix rows

| Title | Files under fresing_render | Size |
| --- | --- | --- |
| Ask about unsaved edits before switching test vehicles | blender/ops_test_drive.py | S |
| Check both vehicles before conversion and roll back failed coupling | blender/vehicle_combos.py, blender/ops_vehicle_combos.py | M |
| Keep carried vehicles, keys and outside links when putting a trailer on wheels | blender/vehicle_combos.py, blender/vehicles.py | M |
| Include attached loads in the swept area and flag changed obstacles | blender/combo_room.py, blender/vehicle_combos.py, core/drive_swept.py | M |
| Include spacers and selected packs in the line estimate | core/vehicles/spmt_frame.py | S |
| Measure the finished trailer against the dock | core/vehicles/trailer_space.py, core/drive_back.py, blender/vehicle_combos.py | M |
| Apply tyre pressure to shared wheel shapes and towed rigs or explain the limit | blender/vehicle_tyres.py, blender/vehicle_combos.py, blender/vehicle_pieces.py | L |
| Check bays against the revised model and remember the last world position before replacement | blender/maker_car_park.py, blender/reimport.py | M |
