# Findings C – sea, vessel, ground (0350c, 0404, 0554, 0405, 0578, 0403, 0627a–b)

Reviewer C (independent, wrote none of this code). Everything was measured on the 4-core web machine, shared with two
other reviewers, so times are noisy. The venv's bpy module was used unless "real Blender" is said. Line numbers are on
`main` at 492a75f1c. Scripts and their output: `proofs/C/README.md`.

Severity: W wrong result · C crash · S slow · L Client view · U undo · K cosmetic/words · T test that tests nothing · M missing entry

## 0403 vessel, wake, sea cables follow the ocean type (0.2.479)
1. **S** `fresing_render/blender/surroundings.py:2118` (`_wake_shader` → `vessel_work.drift_nodes`)
   - What goes wrong: changing between an ocean type with a current and one without adds or removes the wake's drift
     nodes. North Sea has 0.6 m/s; Baltic and Atlantic have 0. 0554's "numbers in place" replay is then refused ("node
     886 is not a ShaderNodeMapRange"). The whole water material (~1,840 nodes) is made from nothing.
   - Input: invented 60 m hull, types North Sea → Baltic → Atlantic → North Sea.
   - Proof: `proofs/C/s1_type_change_rebuilds_water.py`.
     - Main: 7.1 s / 1.5 s / **11.1 s**.
     - The same script on 0.2.462's files: 1.3 / 1.4 / 1.1 s.
   - Proof: `m2_type_change_profile.py`, North Sea → Baltic.
     - With 0 extra parts: 0.2.412 1.53 s · 0.2.434 1.46 s · 0.2.462 1.57 s · **0.2.479 10.76 s** · main 9.4 s.
     - With 25,000 extra objects on main: **17–22 s**; 0554 had 1.7–2.3 s.
   - Effect: 0554's promise breaks for every type pair where one has a current and the other not, and the default type
     has one.
   - Fixed later? no.
   - Fix idea: always build the drift nodes, with a current of 0 as values that do nothing.
2. **K** (reading) 0403's report says projects whose bow points to +x see their type's sea turned by 180° once.
   - That is an old project's look changing by itself, and CLAUDE.md 6 asks that this never happens, also before the
     baseline.
   - The report puts it down to the owner's Q1 pick. Listed so the lead can confirm.

## 0405 sea follows the camera, curved horizon (0.2.434)
3. **W** `surroundings.py:1840` (`_surface_sum`) and `:1649` (`_horizon_group`)
   - What goes wrong: the dense rings and drawn waves now go round the camera instead of the machine. They fade out
     between near and 1.6 × near from it; near = max(40 m, 5 × the model's size).
   - A camera farther than that from the vessel (a long-lens shot) sees it on flat water. Vessel motion still heaves,
     pitches and rolls it, and the hull foam lies flat too.
   - Input: 60 m hull, North Sea, Detailed, camera 30 m up at 100 / 400 / 700 / 1,500 m.
   - Proof: `proofs/C/c3_waves_flat_at_ship_far_camera.py`.
     - Sea points within 80 m of the hull: 5,379 / 217 / 9 / 3.
     - Wave height std there: 0.46 / 0.16 / **0.000 / 0.000 m**.
   - Fixed later? no.
4. **W** `core/sea.py:131` (`SKY_BELOW` = 0.5°) together with `core/surroundings.py:71` (`SEA_RADIUS` = 20 km)
   - What goes wrong: the sea mesh ends 20 km from the camera, short of the true horizon for any camera above ~60 m.
   - Above ~145 m the mesh's far edge lies more than 0.5° below the horizontal. Between the sky's end and the sea's edge
     the world's grey ground shows again.
   - The report's "up to ~240 m" is true for the true horizon, not for the 20 km mesh.
   - Proof: `proofs/C/c2_horizon_high_camera.py`, using the task's own test geometry. Grey band:
     - 60 m and 120 m: none.
     - 150 m: 0.014°.
     - 200 m: 0.158°.
     - 240 m: 0.272°, about 10 px in a 1440 px picture with a 40° view.
   - The task's own test only tries 2 / 14 / 28 / 60 m.
   - Fixed later? no.
5. **K** (reading) The rings are polar, so moving the centre is not a symmetry of the mesh.
   - With the 0.5 m snap, a moving camera makes the far rings re-sample the waves in steps.
   - "The points do not swim" holds only for moves under 0.5 m.

## 0554 Hs / Tp up front, typing instant on big projects (0.2.412)
6. **W** `surroundings.py:2442` (`_waterline_key`)
   - What goes wrong: the kept waterline is used by the hull foam, wake, bow spray and bow direction. Its key only
     includes the model roots' `matrix_basis`, joint values, frame, object count and the Still marks.
   - A part moved inside a model, or a model hidden by the app (`hide_render`), keeps the old outline.
   - This survives a full `world.apply`. Before 0554 every sea build measured again.
   - Proof: `proofs/C/c1_waterline_stale.py`.
     - Workboat hull part moved +40 m: kept x max 135.0 after Hs typed and after `world.apply`; a fresh measure gives
       175.0.
     - Workboat hidden: 2 outlines still kept, a fresh measure gives 1.
   - Fixed later? no (0578 only added the Still marks to the key).
7. **S** Measured on main with 25,000 extra objects: `proofs/C/m1_hs_typing_25k.py`.
   - Hs 2.5 → 2.28 s, Tp 8 → 2.50 s, Hs 3.0 → 2.09 s. 0554 reported 1.15 s and 1.6–1.9 s.
   - No part is read and the values are set in place; the time goes into the material's values.
   - Ocean type → Baltic: 22.2 s (finding 1).
8. **M** `core/functions/scene.py:101` – `scene.sea_more` still has `prop="hs"` in the More fold.
   - Hs moved to the main rows in 0554 (`ui_sea.py`), so a lesson or "Show me" points at a setting that is not in that
     fold.
   - Left open by 0554 for 0405; 0405 did not do it. Fixed later? no.

## 0404 the fine sea, Quality Medium / High (0.2.397)
9. **W** `blender/ops_sea.py:119` (no `cancel()`) and `blender/sea_detail.py:35` (`_STATE`)
   - What goes wrong: opening another project while "Make the fine sea" runs ends the modal job, but
     `_STATE["running"]` stays True.
   - "Make the fine sea" stays greyed and Cancel does nothing until the app restarts.
   - Proof, real Blender 5.2.3 under xvfb: `proofs/C/c4_fine_sea_stuck_after_open.py`.
     - Prints `running=True progress=0.02` while making, after the open, 2 s later and after Cancel.
     - Prints `Make can be pressed: False`.
   - Fixed later? no.
   - Fix idea: add a `cancel()` and a `load_pre` reset.
10. **K** (reading) `sea_detail.project_id` keeps one random folder name per project (`FRSea.bake_project`).
    - A "Save as" copy shares it, so Delete in one project deletes the other's fine seas, which then draw as Low.

## 0627b the Outdoor tab (0.2.474)
11. **W** `blender/maker_terrain.py:666` (`take_the_floor`) and `:490` (`remove`)
    - What goes wrong: Make terrain turns the background's floor off and makes a studio background the sky. Remove
      leaves both, so the machine stands on nothing. Only Ctrl+Z restores them.
    - Proof: `proofs/C/c5_terrain_remove_keeps_floor_off.py` prints `COLOR SHADOW` before, `SKY NONE` with the terrain,
      `SKY NONE` after Remove.
    - Fixed later? no.
12. **S** (0627b's own report, not re-measured) A brush dab with 25,000 objects takes ≈ 200 ms; the 15 ms target holds
    only on a plain project.

## 0578, 0627a, 0350c – checked and fine
- **0578:** the grouping is right whenever it is measured (FOAM_GAP, PILE_DEPTH, HULL_MAX, scenery, Still). Its only
  fault is the stale key in finding 6.
- **0350c:** removes only pre-baseline upgrade code. Its test opens a 0.2.153 project without a crash.
- **0627a:** not attacked again; the task's independent tester already ran 490 attacks.

## Checked and fine (all merges)
- `tools/compat_fields.py` → OK. `fields.json` has 0404's `quality` / `foam_fade` / `bake_project`, 0403's
  `trail_from` and 0627b's Outdoor fields.
- Client view: the fine-sea and terrain operators declare no `fr_client_view`, so the Client view refuses them. Hs and
  Tp are get / set settings under their old names, so an older project reads the same.
- Scripts off: the Horizon group reads the camera with the Active Camera node, with no driver and no handler.
- Undo: the terrain brush pushes one step per stroke and has no UNDO flag. Make, Remove, Grow and Hills have UNDO. The
  fine-sea modal swallows Ctrl+Z while it runs.

## Measurements
| What | Where | Number |
| --- | --- | --- |
| Type North Sea → Baltic, 0 extra parts | bpy, 0.2.412 / 0.2.434 / 0.2.462 / 0.2.479 / main | 1.53 / 1.46 / 1.57 / 10.76 / 9.4 s |
| Same, 25,000 extra objects | bpy, main | 17.4–22.2 s |
| Hs / Tp typed, 25,000 extra objects | bpy, main | 2.1–2.3 / 2.5 s |
| First North Sea build, 25,000 extra objects | bpy, main | 18.5 s |
| Grey band under the 20 km sea | camera 150 / 200 / 240 m | 0.014 / 0.158 / 0.272° |
