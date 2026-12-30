# 1011c – Sea and water
**No. Keep 0850a on main. Hold the other four tips for the fixes below.**  
First 0843b after the speed warning and own vessel files work.  
Then 0838d after the fast effects follow the driven boat.  
Next 0862e after the river conflicts, fall warning and copy setting are settled.  
Last 0863c after Make checks for the user's falls. It already has 0850a.

## Findings

### 1. Making the place again silently removes work · 0863c with 0850a

Use Real place with an invented coast and a 4 m wide river, 60 m long on a 20% slope. It offers a rapid (12 m drop). Add just that rapid with `maker_falls.add` at Simple detail. Four objects appear. `ops_real_place.replaces` still gives **[]**. Make the same place again. The saved choice and all four objects are gone. Blender Undo restored them. Editing the river's levels first *does* trigger the warning, which hides this case in an ordinary waterfall test.

`blender/ops_real_place.py:344–365` only asks if the list has rows. `blender/make_place.py:565–570,695–699` and `core/place_fit.py:308–324` compare terrain stamps, buildings and planting. The choice lives separately on the falls collection (`blender/maker_falls.py:120–129`). The terrain goes at `make_place.py:464–466`. Include the choices in the check before replacing it. This is reachable through 0850a's API now, before the 0850b buttons.

### 2. A 40.2 kn boat gets a 78.2 kn warning · 0843b

Drive straight in still water, end the take at speed and leave a tail. At 25 fps the last sample of my 17 s take was 20.69334 m/s. That is 40.225 kn. Build said “ends while she still makes 78.2 kn”. A second take at 39.33 kn said 76.5 kn. This can send the user back to change a good speed. `blender/drive_sea.py:359–361` divides by `KNOT` before `core/vessel_track.py:663–664` formats the speed from m/s using `core/units.py:125–127`. Pass m/s once.

### 3. Drive misses the user's fast boat · 0843b

Copy the built-in RIB as “Fast 45” with cruise 32 and top 45 kn. Save with `vessel_kinds.save`, add that directory under Locations for vessels and call `drive_sea.know()`. The file loads with zero notes. Drive logs **'tuple' object has no attribute 'towed_by'** and its own-kind list is empty. The stock RIB tops out at 38 kn. This blocks an ordinary 40 kn test from that file.

`core/vessel_kinds.py:511,565–569` returns the kind **and notes**. `blender/drive_sea.py:53–67` passes the pair to `core/drive_vessel.py:600–602` and stops reading the folder. Unpack each file and keep reading. For the 40 kn measurements I registered the validated RIB settings directly in memory. Those runs bypass the broken file picker.

### 4. Spray stays at the start, even with one driven boat · 0838d with 0843b

Use the quarter-size hull below. Add it as a vessel with Vessel motion initially off, so it has its own new rig. Drive the **built-in RIB** straight 460 m at a requested 36 kn. Put the panel on Ahead 40 to enable the fast effects. At frame 324 the actual speed was 29.27 kn, the model and ship pivot had moved +120.85 m, but **all 17,075 evaluated spray vertices** still lay between x = −1.75 and +6.84 m. The 3D wake export with sailing enabled returned one MAP. The spray is left behind in Blender.

`blender/wake_fast.py:337–344` connects the hollow and spray to the generic vessel pivot, which stayed at x = 0 (`blender/vessel_sail.py:1055–1063`). Trim at 695–702 also requires `sh.own`. Use the same ship as `blender/drive_sea.py:466–475` for all three.

### 5. The same drive can lose the fast effects altogether

Use the quarter-scale public test hull from `tests/test_wake_fast_app.py`, water at 1 m, bow +X, Vessel at work set to Still. Drive as a copy of the RIB with top speed 45 kn and cruise 32 kn, straight 800 m at 40 kn. Build at 25 fps. Frame 487 gave 39.295 kn on both the drive and `fr_vw_ahead`, but `wake_fast.top_speed` returned 0. No fast boat, hollow modifier or spray. Clear and rebuild with the panel on Ahead 40. Same track, same speed, now one modifier and one spray object. The unrelated panel setting changes the film.

`blender/drive_sea.py:529–560` supplies the keyed speed but `blender/wake_fast.py:59–64,159–180` only looks for panel and Vessel at work speeds when deciding to install the effects. `blender/wake.py:588–596` can therefore show a mapped wake without them. **0838d with 0843b** should select the driven carrier and its actual speed range before rig and sea setup.

### 6. Paste forgets “Counts as” · 0862e

Import the public thrusters model on open sea, add it as a vessel, tick Moves the water, explicitly pick One hull. Paste the model beside itself with `copy.paste`. The two entries are **HULL, AUTO**. Undo leaves HULL. Redo brings back AUTO on the copy. A user who closed an open hull explicitly loses that choice. `blender/copy.py:861–862` passes only objects. `blender/moving_water.py:282–294,328–330` guesses again. Preserve the source choice on the new tick (`blender/moving_water_settings.py:52–61`).

### 7. A moving hull hides the waterfall warning · 0862e merge

On the mapped river below, start the 24 × 6 m barge at (26, 100) and drive to (102, 100) at 2 m/s. Tick Moves the water and Build. The sheet covers x = 6…150 m. It overlaps the foot of the fall. The 432 × 96 cell travelling window has `patch.whole.cut=True` but `patch.cut=False` and **no warning** in `rt.left`. A user sees no explanation for the loss of hull response there. `blender/moving_water.py:1223–1224` reads the wrapper. `core/moving_water_hulls.py:336–355,476–478` keeps the sheet separately. Read the cut from the same base as the mesh. This line merges cleanly and still needs attention.

## Conflicts in train order

Detached copy of main `979f138ee`, 30 Dec 2026. Fetched 0850a `5ee84016b` (already in `b85603f85`), 0843b `d4d635135` (reports after the queued `ab5fc1b2a`), 0838d `b4bd9caa7`, 0862e `9b1abddf9`, 0863c `4407de191`. The middle two unqueued tasks still awaited picture or clip approval at the tips read. All line numbers refer to the combined tree under `fresing_render/`.

Plain Git stopped in `TASKS.md` each time. Use the train's row merge throughout and regenerate the shared lists from the combined source. Dump names below are under `tests/data/`.

- **0843b** – combine `docs/SEARCH-WORDS.md` and both ends of `guide_questions.json` (true colours and steering). Regenerate `steps_0585g/dump.json.gz` and `tour_dump_0585d3.json`.
- **0838d** – `pccheck_dump_0585d1.json` and the steps dump. Git combines the sailing code cleanly.
- **0862e** – combine the guide questions and regenerate the tour dump. Two source files need decisions.
  1. `blender/moving_water.py:1003–1006` – keep 0850a's `pieces` lookup, 0862e's hull fade setting and its key including size and free space. Append pieces to that key.
  2. At 1011–1017 keep 0862e's class choice, call 0850a's `patch.leave(pieces)` on the **whole** sheet immediately after laying it, then wrap it with `CH.going` when needed. The mesh reads the whole sheet at 114–127. Putting the cut only on the travelling window misses it.
  3. `core/moving_water.py:243–250` – take 0862e's optional non-default fade in the hash, then 0850a's conditional update for pieces, before the arrays. Otherwise old water can be reused after a change.
- **0863c** – functions, PC-check and tour dumps only besides the task rows. Already contains 0850a's water refresh hooks.
