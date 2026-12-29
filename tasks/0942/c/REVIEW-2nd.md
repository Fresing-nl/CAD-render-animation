# Review of 0942c – The guide against the app (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. 15 findings need follow-up.
Restore can discard edits in a project that has never been saved. Save it before restoring.
An A-frame can lose its SAMPLE warning while still using the same sample loads.
Re-entering the same capacities by CSV can change crane use. The guide’s line-pull calculation can give a different warning colour from the plan.

## Findings, worst first

Guide paths start in `docs/guide/`, app paths in `fresing_render/`, tests at the repository root. Checked main `a54485115` (0.2.707).

1. **Restore promises a copy it never makes.** `020-start-here.md:931–936`, `blender/ops_backups.py:115–122`. In a new, never-saved project make backup A, add a cube, then Restore A before the next backup. The confirmation says the current work will be kept. In Blender 5.2.3 the operator finished, the cube was gone and only A and its recovered copy existed. A spy on `write_copy` counted zero calls. `blender/backups.py:496–513` saves the current state only if there is a project path. Cover the new edit in `test_restore_of_unsaved_work_opens_a_recovered_file` and keep it or stop the restore.

2. **Enter your chart can clear SAMPLE on an unchanged A-frame rating.** `160-lifting-equipment.md:11–13,31` and `130-lifting.md:1227–1237`. In a temporary library, read the public `data/deck_cranes/TEST A-FRAME` fixture, set `sample=true` in memory and use `copy_item`. The copy starts marked. **Save an empty chart** gave a 30 m boom example. Fill every blank capacity with 1 t and use **Enter your chart**. Both operators finished. On reread, SAMPLE was off, the tilt table was unchanged and `rated` still returned **20 t at 0° standing still**. This is a test item. Use **Load per tilt** for A-frames (`130-lifting.md:845–847`).

   `blender/ui_lifting.py:379–384` offers the radius buttons here. Import changes `charts` and clears the mark (`blender/ops_lifting_make.py:365–372`, `core/lifting_library.py:571–597,1191–1198`). The A-frame reads only `tilt_charts` (`blender/lifting.py:286–291`, `core/lifting_frame.py:321–337,396–417`). Block that import and keep the warning until the table in use changes.

3. **Re-entering the same capacities changes gross load.** `130-lifting.md:152–153,1159–1165,1234–1237` describes the hook block and wind settings, then gives a CSV procedure with no warning about losing them. Give a crane in your library one 10.8 m boom chart, 10 t at 3 m and 9 t at 4 m, hook block included and wind 9.8 m/s. Save the empty CSV, fill those two values, import and reread. `includes_hook_block` became `false` and `wind_max` became `None`. For 8,500 kg at 3 m with a 450 kg block, `crane_use` changed from **85% to 89.5%**. The importer replaces the whole chart (`core/lifting_library.py:829–841,1191–1198,1259–1278`, `core/lifting.py:359–360,567–575`). Require confirmation of these settings on replacement.

4. **Two winches change the C10 calculation.** `130-lifting.md:689–702` leaves the two-rope case ambiguous. Try 320 t gross on the AT-500’s 52 falls. Using 52 for N and S and the printed K of 1.02 gives 9.95 t per line, 79.6% of 12.5 t (amber). `hoist_line_pull(320000, 52, 12500, k=1.0204, ropes=2)` gave 7.99 t, 63.9% (green). Use **26 per rope** for efficiency and **52 total** for the divisor (`core/lifting.py:1128–1136`, `data/lifting/AT-500/AT-500.json:3116,3130,3154,3228`). All twelve files use 1.0204. On 14 falls it reproduces the guide’s 86.2%, whereas 1.02 gives 86.5%. These are sample inputs for C10 alone.

5. **A listed crane may be impossible to place.** `160-lifting-equipment.md:4–10` offers GLB, OBJ and FBX alongside STEP. Put the sample AT-40 JSON beside `data/test_mesh_crane.glb` named `AT-40.glb`. The library returned a valid item with no problems. Place returned “AT-40: no STEP model next to its file”. `core/lifting_library.py:65,547` finds all four formats, but `blender/ops_lifting.py:298–300` requires STEP or STP. Say which files work for placement.

6. **Pick the deck crane first.** `130-lifting.md:752–754` says Place, then pick. With an empty pick, `bpy.ops.fresing.lifting_place()` returned CANCELLED and “Pick a crane first”. Both click and execute check the pick immediately (`blender/ops_lifting.py:287–293,303–306,317–320`). Use the order at lines 30–38. The button below the list reads **Place [name]…** (`blender/ui_lifting.py:389`).

7. **Render again can wait for the scheduled start.** `120-queue.md:78–81` promises an immediate retry when idle. Schedule 22:00 with another job waiting, then retry a stopped job. With two stills in a temporary PC queue and no renderer running, I called `queue.schedule(scene, queue.seconds_until_clock(22, 0))`, then `queue_again` for the stopped row. It returned FINISHED. Both jobs were WAITING on disk, with zero calls to `queue.start`. It said “It waits again: it starts with the others at 22:00” (`blender/ops_queue_pc.py:81–89`). **Start now** would start the other jobs too.

8. **Ground alone can exceed the Web 3D maximum.** `100-scene/210-web3d.md:514–515`. At the origin, make 896 × 896 m at 0.5 m detail, tick Ground. `Terrain.new(896,896,0.5)` gave 784 tiles without a warning. I fed that grid of 65 × 65 point tiles to `Around.steps` in Blender, skipping texture baking. The output ground mesh had **401,408 triangles**, room −1,408, no omissions. `blender/web3d_around.py:199–201,334–337,355–360,422–439` reserves 512 triangles per tile and keeps all tiles even when the 400,000 allowance runs out. Describe the allowance as a target or enforce it.

## Smaller points

9. **Parts can move the sea.** `100-scene/132-moving-water.md:11,43` rules it out. Follow `090-motion/088-drive-into-sea.md:7–10,34–35` with Detailed surroundings and terrain under the sea. `tests/test_wading_app.py::test_the_sea_moves_round_it_and_ends_in_nothing` passed. At the end of the five-second film the sea had the modifier, displacement exceeded 5 mm and the rim stayed below 1 mm (`blender/moving_water.py:905–912`, `blender/wading.py:109–129`). The tooltip at `blender/ops_moving_water.py:51` also leaves out the sea.

10. **Even one floating part can lose the wet band.** `100-scene/135-let-it-float.md:27–28` gives only the 20-item limit. Repeat a triangle spanning z = −0.10 to +0.10 m in array `q`. Calling `_band(q, q[:,:,2], 0.15)` returned a mesh at 80,000 triangles and `None` at 80,001. It counts triangles reaching below the top of the band. The foam ring is separate (`blender/float_wet.py:24,122–133,213–217`).

11. **The time line omits the 40th pose.** `110-animation/012-add-to-the-animation.md:24–27,43–44` promises the same list. Add Pose 1 through Pose 40. Drawing Add here → Poses gave the CAD row and poses 1–39, then “1 more: Add to the animation in the left panel”. Searching there found Pose 40. Both menus stop at 40 rows (`blender/ui_add_list.py:20,196–206`). Also, `110-animation/013-scenes-and-music-on-the-time-line.md:6` sends readers to the end. In All functions, Saved scenes came second, open by default (`blender/ops_key_states.py:153–169`, `blender/ui_add_list.py:152–154`).

12. **Automatic Build counts objects.** `110-animation/012-add-to-the-animation.md:50` says 20,000 parts. With a stand-in scene of 20,001 objects (for example 20,000 parts plus one camera), `build_after` returned “Build & play to see it”. The guard uses `len(scene.objects)` (`blender/animation.py:435–436`, `blender/ops_key_states.py:279–287`, `blender/ops_anim_bars.py:37,449–450`).

13. **The boom example rounds differently.** `110-animation/010-steps-together.md:45–54`. For exactly 28.6° at 20°/s, `core/real_speed.py:121–127` gives 1.68235 s on Machine. With that result at 25 fps the panel helper still said “At real speed: 1.68 s (Boom)” at 1.67 s, and warned at 1.66 s. It allows half a frame (`blender/real_speed.py:193–216`). The 1.69 s in the guide works for the test’s **0.5 radians** (`tests/test_real_speed.py:31`).

14. **Milling continues after the picture.** `030-learn.md:66–72` ends at step 13. In Learn → Milling a slot, the registered lesson has 14 steps. “A picture of the cut” is followed by “Take it apart” (`blender/lessons/mill.py:479–485`). The same list sends the remaining samples to View only. Two more have lessons, **The second end over the quadrant** and **A lay as a client film** (`blender/lessons/second_end.py:305`, `blender/lessons/lay_film.py:297`, guide lines 157 and 163).

15. **Three format 1.1 kinds are missing.** `160-lifting-equipment.md:19,31` lists eight kinds and later gives the A-frame fields. Run `version_for({"kind": k})` in `core/lifting_library.py:60–63,393–397`. I got 1.1 for three more kinds, `a_frame`, `heave_unit` and `sling_standard`, and 1.0 for `mobile_crane`.

## Done when, line by line

- **Scope.** Compared the guide changes from 0.2.650 through 0.2.707 first (68 reader files). Scanned bold labels across all 109 reader files against the code, then checked selected promises, steps, units and limits with source and cases above. No private material spotted in the changes examined.
- **Proof.** Linux, Blender 5.2.3. Checked 13 sample lessons, generated geometry for all 160 examples across 80 kinds in `070-structure.md`, and refilled the radius templates for all 12 library cranes. Their rated rows matched. See 2–3 for what that comparison misses.
- **Checks.** Across runs, 137 of 138 tests passed in `test_guide_source.py`, `test_guide_search.py`, `test_user_guide.py` and `test_parts_guide.py`. The two targeted wading and real-speed tests also passed. Findings above are in risk order. Limits and fix rows follow.

## What I could not check

- The remaining browser test timed out. This environment blocked local file URLs. The same built HTML loaded in memory in Chromium passed the search, keyboard, navigation and layout assertions. Opening the installed guide on Windows remains unchecked.
- I sampled instructions and UI paths. I did not compare every sentence, screenshot or workspace, or test Windows Excel, a GPU render or other machines. The terrain check stopped at mesh generation. I did not run the delayed render.
- Only public fixtures and invented loads. No verification of real equipment ratings or lift safety. No unmerged branches.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| 1 Keep current edits before Restore in a new project | `blender/backups.py`, `blender/ops_backups.py`, `tests/test_backups_blender.py`, `020-start-here.md` | M |
| 2 Keep A-frame SAMPLE tied to its tilt loads and direct users to Load per tilt | `blender/ui_lifting.py`, `blender/ops_lifting_make.py`, `core/lifting_library.py`, `tests/test_lifting_frame.py`, `130-lifting.md`, `160-lifting-equipment.md` | M |
| 3 Show and confirm hook block and wind settings on chart replacement | `blender/ops_lifting_make.py`, `core/lifting_library.py`, `tests/test_lifting_library.py`, `130-lifting.md` | M |
| 4 Give the per-rope calculation and exact K | `130-lifting.md` | S |
| 5, 6, 15 State placement formats, pick order and 1.1 kinds | `130-lifting.md`, `160-lifting-equipment.md` | S |
| 7 Explain the scheduled start exception in Help and the tooltip | `120-queue.md`, `blender/ops_queue_pc.py` | S |
| 8 Explain the ground minimum per tile and when the total exceeds 400,000 | `100-scene/210-web3d.md` | S |
| 9, 10 Link the sea instructions and give the wet band limit | `100-scene/132-moving-water.md`, `blender/ops_moving_water.py`, `100-scene/135-let-it-float.md` | S |
| 11–13 Show the menu limit, group order, object count and half-frame tolerance | `110-animation/010-steps-together.md`, `110-animation/012-add-to-the-animation.md`, `110-animation/013-scenes-and-music-on-the-time-line.md` | S |
| 14 Update the milling steps and the sample list | `030-learn.md` | S |
