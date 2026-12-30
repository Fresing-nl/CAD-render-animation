# 1011c – Sea and water
**Do not land the group as tested. Keep 0850a on main.**\
First fix 0843b's speed, takes, vessel files and open-sea wake on terrain.\
Hold 0863c until Make checks for the user's falls.\
Then 0838d once the fast effects follow the driven vessel.\
Last 0862e after the conflicts, propeller failure, shore recursion, copy and fall warning.

## Findings

### 1. Making the place again silently removes work · 0863c with 0850a

Use Real place with an invented coast and a 4 m wide river, 60 m long on a 20% slope. `maker_falls.places` offers a rapid (12 m drop). Add just that rapid with `maker_falls.add` at Simple detail. Four objects appear. `ops_real_place.replaces` still gives **[]**. Make the same place again. The saved choice and all four objects are gone. Blender Undo restored them. Editing the river's levels first *does* trigger the warning, which hides this case in an ordinary waterfall test.

`blender/ops_real_place.py:344–365` only asks if the list has rows. `blender/make_place.py:565–570,695–699` and `core/place_fit.py:308–324` compare terrain stamps, buildings and planting. The choice lives separately on the falls collection (`blender/maker_falls.py:120–129`). The terrain goes at `make_place.py:464–466`. Include the choices in the check before replacing it. This is reachable through 0850a's API now, before the 0850b buttons.

### 2. A hull with propellers stops river preparation · 0862e with main and 0843b

Run `python -m pytest -q tests/test_moving_water_hulls_app.py::test_her_propellers_push_a_river_but_not_the_app_s_sea`. Import the public thrusters model, set DP to port at 0.8 thrust, lay the river, tick the hull and prepare frames 1–30. At line 303 preparation raises **ValueError, too many values to unpack (expected 3)**. It fails in the group and on its own, before the first propeller push. The plain barge in the combined film has no such thruster rows.

`blender/moving_water.py:852,1167,1910` calls `blender/moving_water_hulls.py:377,345`. That loop expects kind, u, v as on 0862e alone. Main already adds diameter and depth (0838c). Combined `blender/vessel_work.py:175–185` still gives five fields. Read rows through `core/vessel_work.py:111–118` as at `blender/vessel_work.py:230` so old and new layouts both work. Git gives no conflict here.

### 3. The river hull sends shore setup into recursion · 0862e with 0863c

In background Blender, open the combined scene with the barge ticked, switch the sea from Simple to Detailed and call `shore_maps.sync`. I also saw this on redo of Detailed with just the coast, river, fall and driven barge. The console repeatedly said **“the waves on the shore are left out of this render: maximum recursion depth exceeded”**. The call catches the error. A later sync did succeed, so this is a failed setup attempt and a delay, with no confirmed crash or permanent loss of surf.

A call trace repeated this loop inside `blender/`. `shore_maps.py:391,358,203` applies the shore. `surroundings.py:559,3091,3103,3053` asks for the waterline. `wading.py:108` → `moving_water.py:1290` → `moving_water_hulls.py:277,194,140,153` reads the water to find hull names. `wading.py:120–122` immediately asks for the same shore sync at `shore_maps.py:395–399`. Resolve the names without applying the shore again.

### 4. A 40.2 kn boat gets a 78.2 kn warning · 0843b

Drive straight in still water, end the take at speed and leave a tail. At 25 fps the last sample of my 17 s take was 20.69334 m/s. That is 40.225 kn. Build said “ends while she still makes 78.2 kn”. A second take at 39.33 kn said 76.5 kn. This can send the user back to change a good speed. `blender/drive_sea.py:359–361` divides by `KNOT` before `core/vessel_track.py:663–664` formats the speed from m/s using `core/units.py:125–127`. Pass m/s once.

### 5. The mapped coast switches off the driven ship's wake · 0843b with 0862e

Drive the quarter-size public test model alone as the stock RIB on a straight 60 m line at 12 kn. Build. Clear, put a 240 × 200 m terrain under the sea (south half at −5 m, north at +2 m), refresh the outline with `surroundings.outline_again` and Build again. Repeat after removing the terrain. The water stayed at z = 0.2875 m. No Build warnings in any run.

| | Open sea | With terrain | Terrain removed |
| --- | --- | --- | --- |
| Propellers in sea layout | 2 | no layout | 2 |
| Blender wake | map | none | map |
| Web wake available | yes | no | yes |

The old layout can survive until the outline is measured again. On the Real place coast with both ships driven, both hulls straddled z = 0. The waterline list was empty even after reopen. Build said Fast had the wake. At frame 420 the channel read **40.0008 kn** but no sea layout existed. Adding a third, moored model brought the driven wake back.

`blender/wading.py:99–108` excludes **every drive** when terrain exists, even an unticked open-sea vessel. `blender/surroundings.py:3127,3186–3196,3935–3951` then requires a remaining outline for work and wake. Keep the driven open-sea carrier eligible. Exclude only the hulls whose local water owns that effect.

### 6. Drive misses the user's fast boat · 0843b

Copy the built-in RIB as “Fast 45” with cruise 32 and top 45 kn. Save with `vessel_kinds.save`, add that directory under Locations for vessels and call `drive_sea.know()`. The file loads with zero notes. Drive logs **'tuple' object has no attribute 'towed_by'** and its own-kind list is empty. The stock RIB tops out at 38 kn. This blocks an ordinary 40 kn test from that file.

`core/vessel_kinds.py:511,565–569` returns the kind **and notes**. `blender/drive_sea.py:53–67` passes the pair to `core/drive_vessel.py:600–602` and stops reading the folder. Unpack each file and keep reading. For the 40 kn measurements I registered the validated RIB settings directly in memory. Those runs bypass the broken file picker.

### 7. A short drive into station keeping is accepted and then skipped · 0843b

On a 40 m public hull, select Platform supply vessel. Hold Up for 3 s, press Space once, allow 12 s to stop. Keep the take and Build. The take reports 0.941 m in 8.5 s. Its recorded track goes from x = 25.000 to 25.941 m. Only a wait survives in its piece list. Build says “has no path – draw a new one” and the vessel has no trip. This loses the approach in the film. Up for 6 s worked.

`core/drive_fit.py:350–395,484–490` can put a short movement into wait samples. `blender/drive.py:589–598` insists on a drive piece and `blender/drive_sea.py:432–440` skips the take. Keep playable recorded movement or explain the refusal before accepting it.

### 8. Spray stays at the start, even with one driven boat · 0838d with 0843b

Use the quarter-size hull below. Add it as a vessel with Vessel motion initially off, so it has its own new rig. Drive the **built-in RIB** straight 460 m at a requested 36 kn. Put the panel on Ahead 40 to enable the fast effects. At frame 324 the actual speed was 29.27 kn, the model and ship pivot had moved +120.85 m, but **all 17,075 evaluated spray vertices** still lay between x = −1.75 and +6.84 m. The 3D wake export with sailing enabled returned one MAP. The spray is left behind in Blender.

`blender/wake_fast.py:337–344` connects the hollow and spray to the generic vessel pivot, which stayed at x = 0 (`blender/vessel_sail.py:1055–1063`). The fault here is spray drawn at an empty spot. Use the same ship as `blender/drive_sea.py:466–475` or suppress the spray if its rig is unsupported.

### 9. Following Build’s advice removes the fast effects · 0838d with 0843b

Build the combined film below with Fast as the scene’s own ship and Ahead 40. `blender/vessel_sail.py:1348–1351` warns that the water runs past her twice and says to set Vessel at work to Still. Open the saved film, clear keys, do that and Build again. The warning goes away. At frame 420 the same ship still has **40.0008 kn** on `fr_vw_ahead` and the same mapped wake. But `wake_fast.top_speed` falls from 40 to 0, the hollow modifier is gone and the spray object count falls from one to zero. A single 800 m drive at frame 487 gave the same split at 39.295 kn.

`blender/drive_sea.py:529–560` supplies the speeds. `blender/vessel_work.py:664–668,682–687` uses the driven commands in place of the panel commands. The warning assumes both count. `blender/wake_fast.py:59–64,159–180` only checks panel and Vessel at work speeds to install effects. Use the driven speed range and check which commands actually run before warning.

### 10. Paste forgets “Counts as” · 0862e

Import the public thrusters model on open sea, add it as a vessel, tick Moves the water, explicitly pick One hull. Paste the model beside itself with `copy.paste`. The two entries are **HULL, AUTO**. Undo leaves HULL. Redo brings back AUTO on the copy. A user who closed an open hull explicitly loses that choice. `blender/copy.py:861–862` passes only objects. `blender/moving_water.py:282–294,328–330` guesses again. Preserve the source choice on the new tick (`blender/moving_water_settings.py:52–61`).

### 11. A moving hull hides the waterfall warning · 0862e merge

On the mapped river below, start the 24 × 6 m barge at (26, 100) and drive to (102, 100) at 2 m/s. Tick Moves the water and Build. The sheet covers x = 6…150 m. It overlaps the foot of the fall. The 432 × 96 cell travelling window has `patch.whole.cut=True` but `patch.cut=False` and **no warning** in `rt.left`. A user sees no explanation for the loss of hull response there. `blender/moving_water.py:1223–1224` reads the wrapper. `core/moving_water_hulls.py:336–355,476–478` keeps the sheet separately. Read the cut from the same sheet as the mesh. This line merges cleanly and still needs attention.

## Combined scene

Blender 5.2.3 as a Python module on Linux. Only public geometry. I used the Real place builder with invented local map data as in `tests/test_make_place.py:46–56`. The 360 m square has a coast along y = 0, sea to the south and one map river from (−170, 100) to (170, 100), width 24 m, depth 4 m. On that same river insert two points at (0, 100), levels 5.6 and 3.6 m. Pick Simple waterfall through the falls API. The open barge in `blender/moving_water_harbour.py` goes from x = 26 to 72 m at 2 m/s.

Use the public thrusters model at ¼ scale for Fast (origin −110, −85, 0.2875 m) and full size for Hold (0, −35, 0 m), bow +X. Hold Up on the fast boat for 502 ticks at 30 Hz, then keep the take. Run the supply ship into Space to hold position. Start the three drives together at 25 fps with 1 s tail, 654 frames. To exercise every effect despite the faults above, leave a third hull moored, make Fast the scene's own vessel, and set Ahead to 40. The warning that the other ship sails without a wake is expected.

## What held

- **Holding position.** With Up for 6 s, Space and 26 s left to settle, the live ship finished 2.3 mm from her hold target. In the saved film her centre x at 1, 8, 16, 18.5, 23 and 26 s was 20.010, 23.526, 26.393, 26.427, 26.427 and 26.427 m, y = −35 m throughout.
- **One river.** After reopening at frame 416, `tests/test_maker_falls.py:348–368` found exactly one covering water mesh at 717/717 points (seed 42, 800 uniform points x = −26…65, y = 91…109, omit x = −4…6 where the sheet curls). All 97 moving edge vertices were within 0.050 mm of river height. Four waterfall objects, one moving river mesh, 36,763 used points.
- **Drawing order.** The sea's Horizon, Waves, Shore, Fast boat modifiers ran in that order. `blender/surroundings.py:2854–2876` combines offshore whitecaps with breakers, then takes the maximum with wake and propeller white. `blender/wake.py:409–437,636–650` folds fast foam into the wake and takes the first answering track. `vessel_work.py:635–641,664–687` keys commands and invokes the wake. `web3d_wake.py:47–79` exported one MAP (6,464 bytes) with sailing on and none with it off. I found no second web wake drawn on the Blender sea.
- **Save, open, copy.** Saved the combined film as a Blender project, reopened it, used Save Copy and opened the copy. The three ship entries and their ownership, drive presets and take counts, HULL setting, waterfall choice and four objects, baked animation, 654 frames, sea level, mapped wake and one spray object matched. I registered Fast 45 again in the test process.
- **Undo and Redo.** Used Blender undo steps around individual edits. Checked object and entry counts after Make, level edit, fall, barge, barge drive, tick and Detailed. In a separate run with the two sea drives I also checked keeping each take, adding the film and building it. On the reopened copy I compared the state above, speeds, piece counts, seed and object count after pasting Fast, shuffling the fall, changing HULL to PARTS, changing Ahead, Build, clearing keys and changing Drive speed. Each undo matched the preceding state and each redo the changed state. Counts alone do not verify the levels. See 3 for the shore error and 10 for a copy that was wrong before Undo.

## Time and memory with everything on

The 654-frame Build at Simple sea detail took 28.73 s, then moving water preparation took 9.06 s. I switched to Detailed, synced the shore, saved and reopened the scene. The first jump from frame 1 to 414 cost 33.93 s. The following times include advancing the scene, syncing water, rendering and writing a PNG. Peak is the running high-water mark of the Blender process.

| Frame | Camera | Seconds per picture | Peak RSS (MiB) |
| --- | --- | ---: | ---: |
| 417 | Fast | 15.72 | 1,550 |
| 418 | Fast | 15.44 | 1,609 |
| 419 | Fast | 13.05 | 1,643 |
| 420 | Fall and barge | 9.51 | 2,011 |

Mean **13.43 s per picture**. Cycles CPU, 384 × 216, four samples, no denoising, Xeon Platinum 8573C, four CPU quota shared with other checks. These are small local checks. The moving river, Simple fall, shore, mapped wake and spray stayed enabled for both views. At 420 the 16,081 spray vertices spanned x = 77.83…95.04 m around Fast's origin at 88.77 m. The river passed the same 717 samples there. Going back to 416 took 1.52 s and reproduced the position data of the moving river and all four fall meshes.

## Conflicts in train order

30 Dec 2026. Replayed on detached main `10a51a0b1` after 0863c queued. 0850a `5ee84016b` already in main via `b85603f85` → 0843b `d4d635135` → 0863c `4407de191` → 0838d `b4bd9caa7` → 0862e `9b1abddf9`. The first two incoming tips differ from their train commits `ab5fc1b2a` and `a24ecc694` only in task notes. The last two awaited picture or clip approval at the tips read. Tests ran on the earlier order on `979f138ee` with 0863c last. The replay gave identical `fresing_render/` and Python test files. Source references use the combined tree under `fresing_render/`.

Plain Git stopped in `TASKS.md` each time. Use the train's row merge throughout and regenerate the shared lists from the combined source. Dump names below are under `tests/data/`.

- **0843b** – combine `docs/SEARCH-WORDS.md` and both ends of `guide_questions.json` (true colours and steering). Regenerate `steps_0585g/dump.json.gz` and `tour_dump_0585d3.json`.
- **0863c** – tour dump. Already contains 0850a’s water refresh hooks.
- **0838d** – `pccheck_dump_0585d1.json` and the steps dump. Git combines the sailing code cleanly.
- **0862e** – combine the guide questions and regenerate the functions, PC-check and tour dumps. Two source files need decisions.
  1. `blender/moving_water.py:1003–1006` – keep 0850a's `pieces` lookup, 0862e's hull fade setting and its key including size and free space. Append pieces to that key.
  2. At 1011–1017 keep 0862e's class choice, call 0850a's `patch.leave(pieces)` on the **whole** sheet immediately after laying it, then wrap it with `CH.going` when needed. The mesh reads the whole sheet at 114–127. Putting the cut only on the travelling window misses it.
  3. `core/moving_water.py:243–250` – take 0862e's optional non-default fade in the hash, then 0850a's conditional update for pieces, before the arrays. Otherwise old water can be reused after a change.

## Checks and limits

- Locally exercised `test_wake_fast_app.py`, `test_drive_sea.py`, `test_maker_falls.py`, `test_moving_water_hulls_app.py` and `test_make_place.py`. **76 passed, 1 failed, 1 skipped** in 18 min 17 s. The hull failure in 2 also reproduced alone. The skipped falls test needs the standalone Blender 5.2.3 executable, which was absent. Its script `tests/falls_undo_child.py` passed all 75 checks in a fresh Blender 5.2.3 Python process.
- Used the app's Python functions and Blender's Undo stack. I checked the saved project and a copy by reopening each. Opening starts a fresh Undo history. No manual UI test, live map download, GPU run, browser playback or full-length render. The web check stops at the exported wake data. No GitHub run.
- Second AI · Codex (GPT-6). Assignment in 1011 was GPT-6.3 Astra · High. High was appropriate for checking geometry and lost work. The exact model picker label and runtime effort were unavailable to verify.

## Fix rows for the lead

| Finding | Task chat | Fix | Files under `fresing_render/` | Size |
| --- | --- | --- | --- | --- |
| 1 | 0863c | Warn before removing a chosen fall | `blender/make_place.py`, `core/place_fit.py` | Small |
| 2 | 0862e | Read both thruster layouts | `blender/moving_water_hulls.py` | Small |
| 3 | 0862e | Break the shore and waterline call loop | `blender/wading.py`, `blender/moving_water_hulls.py`, `blender/shore_maps.py` | Medium |
| 4 | 0843b | Pass the final speed in m/s | `blender/drive_sea.py` | Small |
| 5 | 0843b with 0862e | Keep the driven sea hull in the outline on a coast | `blender/wading.py`, `blender/surroundings.py` | Medium |
| 6 | 0843b | Unpack vessel files and their notes | `blender/drive_sea.py` | Small |
| 7 | 0843b | Keep the short approach to a hold | `core/drive_fit.py`, `blender/drive.py`, `blender/drive_sea.py` | Medium |
| 8–9 | 0838d with 0843b | Use the chosen ship and driven speed for fast effects and warnings | `blender/wake_fast.py`, `blender/drive_sea.py`, `blender/vessel_sail.py` | Medium |
| 10 | 0862e | Copy the explicit hull choice | `blender/copy.py`, `blender/moving_water.py` | Small |
| 11 | 0862e with 0850a | Preserve both settings in the merge and report the whole sheet’s cut | `blender/moving_water.py`, `core/moving_water.py` | Small |
