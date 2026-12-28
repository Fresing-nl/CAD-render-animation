# Review of task 0933a – Digging and laying cable (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. Follow-up needed. Reviewed main at `a20266d8c` with Blender 5.2.3 on Linux.

- Protect the previous print first. An interruption left half-size pieces beside the old dimensions.
- A submerged deck can read clear. A soil change can leave that reading stale. One pair of tracks can sink all eight.
- The moving cable can lose its depth line. A restarted render can keep an old one.
- I ran one beach drive with all the available controls. The deep slot still needs 0920 to connect it to the app.

## Faults, worst first

1. **Stopping a second print can spoil the first set of files.** Use the block in `tests/test_print_model.py:99–110`. Write at 1 : 100, then at 1 : 200 to the same folder. I interrupted `write` at its 97% “Drawing the picture sheet” callback. The listing still said **100 × 50 × 20 mm**. Both the STL and 3MF now measured **50 × 25 × 10 mm**. The first sheet stayed there. The folder ignores scale. Esc kills the worker (`blender/ops_print_model.py:159–168`, `blender/print_model.py:407–424,491–502`). The writer replaces files one by one (`core/print_model.py:849–886`).
2. **A tilted machine can show clear water under a submerged deck.** In `blender/wading_machine.py:141–150,198–201` the four lowest corners **now** stand for the underside on the whole drive. Use the test deck box (x ±5.2, y ±3.4, z 4.40–4.54 m). Read `_underside` while pitched +5° about Y. All nine points have x = +5.2, including two top corners. Pass them to `core/wading.py:389` (`how_deep`) for a later −5° pose at z = −4.3 m in still water at 0. Result **+0.536 m clear**. Read the box level and repeat that same pose and the result is **−0.370 m**, as the submerged end gives directly. This uses one pose and no waves.
3. **Changing soil can leave the old deck clearance.** Import `test_wading.step`, run `wading_example.set_up(seconds=8, before=0.30)`. With tracks pressing, read `wading_machine.words` on gravel, switch to mud and read again. Still **3.5 m** (3.464 m). Clear only `_DEEP` and read the same mud drive again. **3.4 m** (3.414 m). The key misses the change from 10 to 60 mm of sink (`blender/wading_machine.py:164–168,215–222`, `blender/track_soil.py:17–39`).
4. **One pair pressing in mud pulls six other tracks under.** Import `test_tracksets.step`, run `ops_track_ride.example`, tick only TRACK SET.ASM #1 as Presses, choose mud and drive 1.5 m straight. Build, prepare Live ground and compare the lowest world vertex of each track with `soil.height_at` there at the end. 1A/B agreed within 0.008 mm. 2A through 4B ended at −40.9 mm under a surface at +19.1 mm, **60 mm buried without a print**. No warning. Despite the rule at `blender/track_soil.py:3–7`, the first tick gives the whole rig one depth (`blender/track_soil.py:21–64`, `blender/track_ride.py:1128–1134`).
5. **The cable depth line disappears in a bend.** Build `ground_cable_example.set_up_test` with SHARE digging, the model root carrying the opening, Length 11 m and Line at 62%. Select each cable for the depth line in turn. At frames 260, 320, 400 and 480 only **4 of 20** checks had any dimension vertices (`gm_k = 1`). At 320, Cable 3 was about 0.71 m under the terrain, 0.398 m across the cut. The ray went down at 0.138 m for **every** cable. The 60 mm cable cannot be hit there. `blender/ground_cut.py:169–178` skips all five drawn cables because they have no model root. `blender/ground_cut_marks.py:436–441,457` then uses one fixed offset. The example check at `ground_cut_example.py:110–117` measures the staff as well, so it can pass with the line missing.
6. **The moving guide is missed when deciding which cables to leave out of a print.** Build `ground_cable_example.set_up_test`, go to frame 320, tick Guide depth for printing, call `print_model.collect`. The guide was body 1, all five cables went into body 0 and the omissions list was empty. The window counted a 90.81 m span including loose cable. `blender/print_model.py:122–125` checks the wheels alone. The ends belong to the guide (`blender/paths_ground.py:1244`). This breaks the promise in `docs/guide/060-import.md:445`. The print solver joined cable groups and refused the slide. It also refused the slide without the cables, so I cannot blame them for the refusal.
7. **Render again can leave the old cable depth on screen.** Use the set-up in `tests/test_ground_cut_queue.py:21–39`. Run `queue.render_animation` for frame 6 alone. Turn off Depth line and run again with the same job ID and folder. The dimension went from 30 vertices to zero in the scene. The PNG kept its timestamp and the yellow cable reading. With a fresh ID the same picture lost that line as it should. Restart keeps the ID. The comparison misses the marks modifier and skips the old frame (`blender/queue.py:2518–2540,3124–3147,3309–3344`).
8. **A raised share can remove the whole cut.** Before Build in the combined case below, with the flat bottom of SHARE above ground, refresh the travelling cut. The warning about the raised share is right. But `blender/ground_cut.py:307–311,515–520` divides by zero when neither end is underground. Both ends of the 7 m window read −3.40 × 10³⁸ m. Body and marks had zero vertices. Lower SHARE 1.5 m and refresh. The ends were 41.925 and 48.925 m. The body had 3,120 vertices.

## Smaller points

- **The cut keeps metres after switching to feet.** In case 5, Cable 1, frame 320, set distance to ft, call `units_choice.commit(write=False)` and update the view layer. `ground_cut_marks.unit` gave 0.3048 and ft. The marks modifier still had Unit 1 and Word “ m”. Only after `ground_cut.refresh` did these become 0.3048 and “ ft”. Both number and suffix stay metric together. See `blender/units_choice.py:196–212` and `blender/ground_cut_marks.py:406,457–459`.
- **Changing Depth line is reported as hand-edited keys.** With `ground_cut_example.set_up_test(6)`, Build, turn off Depth line, halve both steps’ starts and durations and Build again. Frame 151 correctly became 76 but I got “Kept your own change to the keys of 'FR ground cut window'”. I touched no keys. The same timing edit alone gave no warning. Build records its keys before the cut writes its own (`blender/animation.py:1114–1123,2998–3008,3031–3032`, `blender/ground_cut.py:541–573`).

## Combined film and repeat checks

266 invented parts. Start with `make_test_wading`, add the OVERHEAD and GUIDE groups of `make_test_ground_cables` without its second SHARE and put the arm of `make_test_chains` on the tool at (3100, 0, 730) mm. Use `wading_example.set_up(seconds=8, before=0.25)` and the five example cables. Use a 7 m travelling cut with SHARE as digger, the machine as carrier and Cable 1 at 62%. Set 24 fps, a 9.6 m drive, Tool down 1.35 m at 0 s, Guide depth down 0.9 m at 0.1 s, both over 1.6 s. Run the arm chain at 90 m/min for 3 s. Wet sand, dust 40%, sight 2 m, North Sea force 3.

- At frames 1, 108 and 216 the terrain under the machine origin went from 0.154 m above still water to 0.285 and 0.592 m below. At frame 216 the chain had run 4.5 m. The machine was pitched 4.2°. The bed along SHARE was cut down by up to 0.85 m. Prints, wet ground, crumbs and cloud were present. Build warned of tight bends, up to 0.29 m above the slot bottom and the water using the chain’s largest shape. This is a stress test.
- I jumped straight to 216, played 1–216, then jumped 1 → 108 → 216. Exact matches at 216 for the machine and SHARE, one link per track, cutter vertices, all five cables’ ring centres, 120 bed samples, moving water heights and cut-mark vertices.
- First Build 31.9 s. Soil and water preparation took another 97 s including the save. First jump 49.2 s. The next 215 frame changes took 1.96 s apiece at the median, 4.05 s at the 95th percentile and 5.22 s at worst. Four shared CPU cores with other checks running, timed around `frame_set` without screen drawing.
- **Slot check outside Blender’s controls.** Put the convex hull of those 5,752 chain vertices in machine coordinates through `core/soil.py` on level wet sand, 216 steps along 9.6 m, `Slot(hold=3, within=2, shuts=1)`. At the guide exit 4.2 m back, the 0.25 m chain width left both outer cable centres outside. With width 1 m all five centres were inside, bottom 0.868 m down. At 0.1 m from the start the slot had shut. This checks sizing on level ground with the final cutter pose held fixed.

## Done when, by task

| Task | What I could establish |
| --- | --- |
| 0861b, c | Live digging, pressing, wet sand and the cloud ran together. The reports cover the bucket, stress model, Heavy check, five soils and pictures. The earlier 0861c review covers cost and dust. |
| 0868a, b | Eight tracks tilted with the machine. The made chain ran on the lowering tool. The reports give 9.2 s for 142 s of driving, the ramp and beach gaps, pictures and automated clicks in 1–4 s. The change to an unrelated workshop timing test is recorded in 0868a. |
| 0869a, b | Slot tests, sheet and soil interface are present. I tried the travelling cut and the marked cable. The separate 0869b review covers the styles, layers, guide and clip. |
| 0870a, b, c | I tried the five-cable bend, three diameters and moving guide. At 320, changing Tool to Typed 1.5 m and undoing restored both Tool and the example’s deepest reading (0.829 → 1.519 → 0.829 m). The reports include the set-up clicks, tour, clip, laying and lifting interfaces and pictures. |
| 0871 | I checked collection, moving parts, dimensions and interrupted output. The report records both scales, joint travel and closed pieces in PrusaSlicer, plus guide, tour and PC check. |
| 0874, 0922a | The shorter combined drive crossed the waterline and dug. I tested uneven tick choices separately. The reports cover the 20 s film, stones, plank and rocky beach. The reported full machine had 28 links per track. Only the chain calculation had 90. |

I checked the task commits and the public test models against their generators. I found no private equipment.

## What I could not check

- No 0920 slot control, crane placement from 0870d or later changes from 0842c, 0879b or 0925 in this revision. I read the 0861c, 0869b and 0874 reviews and left their findings out.
- No Windows or owner’s graphics card here. I used the Blender Python module and CPU rendering. I did not repeat hand clicks, the full-length approval clips, stress-machine timings, CI, slicing or a physical print.

## Suggested fixes

| Task | Files in `fresing_render/blender` unless shown | Size |
| --- | --- | --- |
| Keep the last complete print until the replacement passes | ../core/print_model.py, print_model.py | M |
| Use the deck’s whole underside and refresh when track support changes | wading_machine.py, track_soil.py | M |
| Apply sink only at the tracks marked Presses | track_soil.py, track_ride.py | M |
| Follow the selected cable at each depth mark | ground_cut.py, ground_cut_marks.py | M |
| Include the guide when checking what moves in a print | print_model.py | S |
| Check cut settings before reusing rendered pictures | queue.py, ground_cut_settings.py | S |
| Keep the window in place with a raised tool | ground_cut.py | S |
| Refresh the cut labels when units change | units_choice.py, ground_cut_marks.py | S |
| Recognise the cut window’s own keys on Build | animation.py, ground_cut.py | S |
