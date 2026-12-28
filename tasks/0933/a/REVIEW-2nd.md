# Review of task 0933a – Digging and laying cable (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. Follow-up needed. Review in progress on main at `a20266d8c`.

## Faults, worst first

1. **Stopping a second print can spoil the first set of files.** Use the block in `tests/test_print_model.py:99–114`. Write at 1 : 100, then at 1 : 200 to the same folder. I interrupted `write` at its 97% “Drawing the picture sheet” callback. The listing still said **100 × 50 × 20 mm**. Both the STL and 3MF now measured **50 × 25 × 10 mm**. The first sheet stayed there. The folder ignores scale and Esc kills the worker (`blender/print_model.py:407–424,491–502`). It writes over good files before the new set is complete (`core/print_model.py:849–886`).
2. **A tilted machine can show clear water under a submerged deck.** In `blender/wading_machine.py:141–150,198–201` the four lowest corners **now** stand for the underside on the whole drive. Use the test deck box (x ±5.2, y ±3.4, z 4.40–4.54 m). Read `_underside` while pitched +5° about Y. All nine points have x = +5.2, including two top corners. Pass them to `core/wading.how_deep` for a later −5° pose at z = −4.3 m in still water at 0. Result **+0.536 m clear**. Read the box level and repeat that same pose and the result is **−0.370 m**, as the submerged end gives directly. This uses one pose and no waves.
3. **The displayed deck clearance survives a change of soil.** Import `test_wading.step`, run `wading_example.set_up(seconds=8, before=0.30)`. With tracks pressing, read `wading_machine.words` on gravel, switch to mud and read again. Still **3.5 m** (3.464 m). Clear only `_DEEP` and read the same mud drive again. **3.4 m** (3.414 m). The key misses the change from 10 to 60 mm of sink (`blender/wading_machine.py:164–168,215–222`, `blender/track_soil.py:17–39`).
4. **One pair pressing in mud pulls six other tracks under.** Import `test_tracksets.step`, run `ops_track_ride.example`, tick only TRACK SET.ASM #1 as Presses, choose mud and drive 1.5 m straight. Build, prepare Live ground and compare the lowest world vertex of each track with `soil.height_at` there at the end. 1A/B agreed within 0.008 mm. 2A through 4B ended at −40.9 mm under a surface at +19.1 mm, **60 mm buried without a print**. No warning. Despite the rule at `blender/track_soil.py:3–7`, the first tick gives the whole rig one depth (`:21–64`, `blender/track_ride.py:1128–1134`).
5. **The cable depth line disappears in a bend.** Build `ground_cable_example.set_up_test` with SHARE digging, the model root carrying the opening, Length 11 m and Line at 62%. Select each cable for the depth line in turn. At frames 260, 320, 400 and 480 only **4 of 20** checks had any dimension vertices (`gm_k = 1`). At 320, Cable 3 was about 0.71 m under the terrain, 0.398 m across the cut. The ray went down at 0.138 m for **every** cable. The 60 mm cable cannot be hit there. `blender/ground_cut.py:169–178` skips all five drawn cables because they have no model root. `blender/ground_cut_marks.py:436–441,457` then uses one fixed offset. The example check at `ground_cut_example.py:110–117` measures the staff as well, so it can pass with the line missing.
6. **The moving guide is missed when deciding which cables to leave out of a print.** Build `ground_cable_example.set_up_test`, go to frame 320, leave Guide depth ticked, call `print_model.collect`. The guide was body 1, all five cables went into body 0 and the omissions list was empty. The window counted a 90.81 m span including loose cable. `blender/print_model.py:122–125` checks the wheels alone. The ends belong to the guide (`blender/paths_ground.py:1244`). This breaks the promise in `docs/guide/060-import.md:445`. The print solver joined cable groups and refused the slide. It also refused the slide without the cables, so I cannot blame them for the refusal.
7. **Render again can leave the old cable depth on screen.** Use the set-up in `tests/test_ground_cut_queue.py:21–39`. Run `queue.render_animation` for frame 6 alone. Turn off Depth line and run again with the same job ID and folder. The dimension went from 30 vertices to zero in the scene. The PNG kept its timestamp and the yellow cable reading. With a fresh ID the same picture lost that line as it should. Restart keeps the ID. The comparison misses the marks modifier and skips the old frame (`blender/queue.py:2518–2540,3124–3147,3309–3344`).
8. **A raised share can remove the whole cut.** Before Build in the combined case below, with the flat bottom of SHARE above ground, refresh the travelling cut. The warning about the raised share is right. But `blender/ground_cut.py:307–311,515–520` divides by zero when neither end is underground. Both ends of the 7 m window read −3.40 × 10³⁸ m. Body and marks had zero vertices. Lower SHARE 1.5 m and refresh. The ends were 41.925 and 48.925 m, the body had 3,120 vertices.

## Smaller point

**The cut keeps metres after switching to feet.** In case 5, Cable 1, frame 320, set distance to ft, call `units_choice.commit(write=False)` and update the view layer. `ground_cut_marks.unit` gave 0.3048 and ft. The marks modifier still had Unit 1 and Word “ m”. Only after `ground_cut.refresh` did these become 0.3048 and “ ft”. Both number and suffix stay metric together. See `blender/units_choice.py:196–212` and `blender/ground_cut_marks.py:406,457–459`.

## Combined check in progress

Combined test model in temporary storage only. Start with `make_test_wading`, add the OVERHEAD and GUIDE groups of `make_test_ground_cables` without its second SHARE and put the arm of `make_test_chains` on the tool at (3100, 0, 730) mm. Use `wading_example.set_up(seconds=8, before=0.25)` and the five example cables. Use a 7 m travelling cut with SHARE as digger, the machine as carrier and Cable 1 at 62%. The deep slot is a numerical test until 0920 lands.

## Suggested fixes

| Task | Files under fresing_render | Size |
| --- | --- | --- |
| Keep the last complete print until the replacement passes | core/print_model.py, blender/print_model.py | M |
| Use the deck’s whole underside and refresh when track support changes | blender/wading_machine.py, track_soil.py | M |
| Apply sink only at the tracks marked Presses | blender/track_soil.py, track_ride.py | M |
| Follow the selected cable at each depth mark | blender/ground_cut.py, ground_cut_marks.py | M |
| Include the guide when checking what moves in a print | blender/print_model.py | S |
| Check cut settings before reusing rendered pictures | blender/queue.py, ground_cut_settings.py | S |
| Keep the window in place with a raised tool | blender/ground_cut.py | S |
| Refresh the cut labels when units change | blender/units_choice.py, ground_cut_marks.py | S |
