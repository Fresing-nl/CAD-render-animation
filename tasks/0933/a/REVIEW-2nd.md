# Review of task 0933a – Digging and laying cable (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. Follow-up needed. Reviewed main at `a20266d8c` with Blender 5.2.3 on Linux.

- Protect the previous print first. An interruption left half-size pieces beside the old dimensions.
- A submerged deck can read clear. A soil change can leave that reading stale. One pair of tracks can sink all eight.
- A moving cable can lose its depth line. A restarted render can keep an old one.
- Build twice, jumps, reopen and undo matched at frame 216. A fresh render passed the still comparison.
- 458 selected tests passed. I checked the deep slot separately pending 0920.

## Faults, worst first

Source paths start in `fresing_render/blender`. Test and guide paths start at the repository root.

1. **Stopping a second print can spoil the first.** Write the block in `tests/test_print_model.py:99–110` at 1 : 100 then 1 : 200 to one folder. I raised `InterruptedError` in the 97% progress callback of `write` (“Drawing the picture sheet”). The old sheet and listing remained. The listing said **100 × 50 × 20 mm**. Both STL and 3MF now measured **50 × 25 × 10 mm**. Esc kills the worker, the folder ignores scale and files are replaced individually (`ops_print_model.py:159–168`, `print_model.py:407–424,491–502`, `../core/print_model.py:849–886`).

2. **A submerged deck can read clear.** Pitch the test deck box (x ±5.2, y ±3.4, z 4.40–4.54 m) +5° about Y. `wading_machine.py:141–150,198–201` takes the four lowest corners now for the whole drive. All nine underside samples have x = +5.2, including two top corners. Pass these to `../core/wading.py:389` for one pose at −5°, z = −4.3 m in still water at 0. Result **0.536 m clear**. Take the corners from level and repeat that same pose. Result **0.370 m under**, as the submerged end gives directly.

3. **Changing soil can leave the old clearance.** On `test_wading.step`, run `wading_example.set_up(seconds=8, before=0.30)`. Read `wading_machine.words` on gravel then mud. Both said **3.5 m** (3.464 m). Clear only `_DEEP` and the same mud drive gives **3.4 m** (3.414 m). The key misses the change from 10 to 60 mm of sink (`wading_machine.py:164–168,215–222`, `track_soil.py:17–39`).

4. **One pair pressing in mud pulls six other tracks under.** On `test_tracksets.step`, run `ops_track_ride.example`, tick Presses only on TRACK SET.ASM #1, choose mud and drive 1.5 m straight. Build and prepare Live ground. At the end the lowest vertices of 1A/B agreed with `soil.height_at` within 0.008 mm. 2A through 4B ended at −40.9 mm under a surface at +19.1 mm, **60 mm buried without a print**. One tick sets one depth for all (`track_soil.py:3–7,21–64`, `track_ride.py:1128–1134`).

5. **Depth line misses moving cables in a bend.** Build `ground_cable_example.set_up_test` with SHARE digging, the root carrying the cut, Length 11 m and Line at 62%. Select each cable with `ops_ground_cut.give` at frames 260, 320, 400 and 480. Just **4 of 20** checks had dimension vertices (`gm_k = 1`). At 320, Cable 3 was about 0.71 m down and 0.398 m across. The ray went down at 0.138 m for every cable. It misses this 60 mm cable. `ground_cut.py:169–178` skips generated cables without a model root. `ground_cut_marks.py:436–441,457` uses one fallback offset. `ground_cut_example.py:110–117` counts the staff too, masking a missing line.

6. **Print includes cables across a moving joint.** In case 5 at 320, tick Guide depth for printing and call `print_model.collect`. The guide was body 1, all cables body 0, omissions empty, span 90.81 m including loose cable. `print_model.py:122–125` checks only wheels. The guide carries the ends (`paths_ground.py:1244`). The guidebook promises to omit such cables (`docs/guide/060-import.md:445`). The solver also refused the slide without cables, so I cannot attribute that refusal to them.

7. **Render again can keep an old depth.** Use `tests/test_ground_cut_queue.py:21–39`. Run `queue.render_animation` for frame 6 alone. Turn off Depth line and rerun with the same job ID and folder. The dimension went from 30 vertices to zero. The PNG kept its timestamp and yellow reading. A fresh ID rendered without the line. Restart keeps the ID and the comparison misses the marks modifier (`queue.py:2518–2540,3124–3147,3309–3344`).

8. **A raised share can remove the cut.** Before Build in the film below, refresh the travelling cut with the flat bottom of SHARE above ground. The app warns correctly about SHARE. The calculation for the front of the opening divides by zero (`ground_cut.py:307–311,515–520`). Both ends read −3.40 × 10³⁸ m. Body and marks had zero vertices. Lower SHARE 1.5 m and refresh. Ends 41.925 and 48.925 m, body 3,120 vertices.

## Smaller points

- **Metres stay after switching to feet.** In case 5, Cable 1 at 320, set distance to ft, call `units_choice.commit(write=False)` and update the view layer. `ground_cut_marks.unit` gave 0.3048 and ft. The modifier kept 1 and m until `ground_cut.refresh` (`units_choice.py:196–212`, `ground_cut_marks.py:406,457–459`).
- **False warning about hand edits.** Build `ground_cut_example.set_up_test(6)`, turn off Depth line, halve both steps’ starts and durations and Build again. Frame 151 correctly became 76 but I got “Kept your own change to the keys of 'FR ground cut window'”. No warning with the timing change alone. The combined film’s second Build also gave this warning without a key edit. Build records its keys before the cut writes its own (`animation.py:1114–1123,2998–3008,3031–3032`, `ground_cut.py:541–573`).

## Combined film and repeat checks

I used 266 invented parts. Add OVERHEAD and GUIDE from `make_test_ground_cables` without its second SHARE to `make_test_wading`. Put the arm of `make_test_chains` on the tool at (3100, 0, 730) mm. Use `wading_example.set_up(seconds=8, before=0.25)`, five example cables, wet sand, dust 40%, sight 2 m and North Sea force 3. Set a 7 m travelling cut on the machine, SHARE digging, Cable 1 at 62%. Drive 9.6 m at 24 fps. Lower Tool 1.35 m at 0 s and Guide 0.9 m at 0.1 s, both over 1.6 s. Run the cutter at 90 m/min for 3 s.

- At frames 1, 108 and 216 the terrain under the machine origin was +0.154, −0.285 and −0.592 m relative to still water. At 216 the machine was pitched 4.2°, the chain had run 4.5 m and SHARE had cut down 0.85 m. Prints, wet ground, crumbs and cloud were present. Build warned of tight bends, cables up to 0.29 m above the bottom and water using the largest cutter shape.
- I jumped straight to 216, played 1–216, jumped 1 → 108 → 216, saved, built again and reopened the saved film. I switched off the cut and used Blender Undo. I repeated reopen and Undo in a fresh Blender process. Every check at 216 exactly matched the first jump for the machine transform, SHARE position, one link per track, cutter vertices, all five cables’ ring centres, 120 bed samples, moving water heights and cut-mark vertices.
- First Build 31.9 s plus 97 s to save and prepare soil and water. Second Build 125.9 s plus 0.6 s to prepare. First jump 49.2 s. The next 215 frame changes took **1.96 s median**, 4.05 s at the 95th percentile and 5.22 s worst. I timed `frame_set` without screen drawing on four shared CPU cores with other checks running.
- **Fresh render.** The background queue took 97.3 s to render frame 216. Against the app’s still from the same camera at 270 × 270, mean absolute RGB channel difference 0.91/255, maximum 39. No pixel exceeded the queue test’s 40 threshold. This camera shows the waterline and open ground. I checked the buried cables numerically.
- **Slot outside the app.** I took the cutter’s 5,752 vertices at 216 in machine coordinates and ran their convex hull over level wet sand for 216 steps along 9.6 m with `soil.Slot(hold=3, within=2, shuts=1)`. At the guide exit 4.2 m back, the 0.25 m chain width left both outer cable centres outside. At 1 m all five centres fitted, bottom 0.868 m down. The sample 0.1 m from the start had closed.

## Done when, by task

458 tests passed in the selected slot, cable laying and lifting, track, cutting, marks, wading, chain and printing suites. I also checked the task commits and regenerated all seven public STEP models. Geometry matched after ignoring spacing and assembly occurrence numbers. I found no private equipment.

| Task | Checks and report evidence |
| --- | --- |
| 0861b, c | Digging, pressing, wet sand and cloud ran together. Reports cover the bucket, stress model, Heavy check, five soils and pictures. See the 0861c review for cost and dust. |
| 0868a, b | Eight tracks and made cutter ran on the drive. Reports give ramp and beach gaps, 9.2 s for 142 s of driving, pictures and automated clicks in 1–4 s. 0868a also changed an unrelated workshop timing test. |
| 0869a, b | Slot tests, sheet and soil interface present. Travelling cut and marks tested above. The 0869b review covers styles, layers, guide and clip. |
| 0870a, b, c | Five cables, three diameters and moving guide. At 320 changing Tool to Typed 1.5 m then undoing restored Tool and the example’s deepest reading (0.829 → 1.519 → 0.829 m). The timed 1,500-picture lay and 300-picture lift tests passed. Reports cover clicks, tour, clip, interfaces and pictures. |
| 0871 | Collection, motion, dimensions and interrupted output tested. Report covers both scales, joint travel, PrusaSlicer, guide, tour and PC check. |
| 0874, 0922a | Shorter beach drive and partial Presses tested here. Reports cover the 20 s film, stones, plank and rocky beach. The full machine had 28 links per track. Only the chain calculation had 90. |

## What I could not check

- No 0920 slot control, 0870d crane placement or later 0842c, 0879b or 0925 work in this revision. I left out known points in the 0861c, 0869b and 0874 reviews.
- Headless Linux CPU run. I did not repeat manual clicks, long approval clips, stress-machine timings, CI, slicing or a physical print. No Windows, owner’s GPU or interactive viewport comparison here.
- Blender warned that the shore net lacked a group output. I could not establish its effect on surf in either image.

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
