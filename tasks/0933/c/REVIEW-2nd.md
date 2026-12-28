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

- **New obstacles leave old bays open** (0895a/c). In `tests/test_car_parks_blender.py` use the example deck. Add a 1 × 1 × 1.5 m post centred on bay 1 to the STEP and run `reimport.update_model`. The new post spans x = 1–2, y = 5.15–6.15, z = 3–4.5 m. The planner still gets the bay at (1.50, 5.65, 3) m inside the post. Both the update notes and the park problem list were empty. `blender/maker_car_park.py:590–604,663–688` checks obstacles when first laying out bays, then only remaps the part.
- **Bays jump back when a moved deck goes missing** (0895c). In the same test move the whole model +7 m in X and +1 m in Z before updating without the pontoon. The message says “they stay where they were”. Bay 1 went from (8.50, 5.65, 4) back to (1.50, 5.65, 3) m. The painted lines moved back too. `blender/maker_car_park.py:103–113,452–457` saves the last drawing position. Moving the deck by its parent leaves that value behind.

## Fix rows

| Title | Files under fresing_render | Size |
| --- | --- | --- |
| Ask about unsaved edits before switching test vehicles | blender/ops_test_drive.py | S |
| Check both vehicles before conversion and roll back failed coupling | blender/vehicle_combos.py, blender/ops_vehicle_combos.py | M |
| Keep carried vehicles, keys and outside links when putting a trailer on wheels | blender/vehicle_combos.py, blender/vehicles.py | M |
| Check bays against the revised model and remember the last world position before replacement | blender/maker_car_park.py, blender/reimport.py | M |
