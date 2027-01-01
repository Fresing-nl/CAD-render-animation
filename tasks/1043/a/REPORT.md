# 1043a · Rivers and waterfalls

[Owner page](../../1043_page/a/) · [Before building and photo measurements](REF.md) · [Inputs and limits](API.md)

Built from 1035z at `9f42aee40`. This is a review branch. No queue, merge, version change or full run. All pushes use the skip marker. The brief specifies GPT-6.3 Astra · High. This environment identifies Codex on GPT-6. I could not verify the picker label or effort setting. High effort suits the geometry and picture checks.

## What changed

* The old place builder calculated the loose stones and wood but left them out of the picture. They now appear as objects, with shared stone shapes. A remake keeps moves, material choices and deletions. The core also accepts named offsets, changes of size and deletions.
* The five channel descriptions are lowland, mountain, step pool, gorge and braided. The cut bank, sand inside a bend, islands and wood carry over. The bed now has rock ribs, slabs, more threads between bars, sediment around the bend and overhanging sedge. A stone can raise a bow wave, depress the water behind it and split the current. White water follows the estimated speed, shallows and drops.
* Ten falls follow the same channel sections. Broken rock courses with a projecting cap flank the falling water. Water narrows or spreads, divides, breaks up, hits the pool and feeds rings and drifting foam. The existing falling-water player moves the drops and cloud. Real place reads the app's wind at Make. It also picks the trees and rock in that spray.
* The moor pick uses stronger dissolved colour. [Colour samples from ten photos and the checks for all nineteen picks](REF.md#moor-water-in-numbers) distinguish bed colour from sky and froth. These are drawing estimates.

## Independent comparison

The [reference list](REF.md#sources) records 47 photographs and the opening note links three drawings. An independent reviewer compared ten pairs before the build. Its [twenty observations](REF.md#ten-comparisons-before-building) guided the changes. No other agent wrote code. First pass after building found square rock courses, painted foam, a straight comb at impact, identical jets, naked banks and a dark veil. Changed the wall profile, lighting direction, foam, mist, breakup and tufts. The second pass found raised rims, empty centre water, a red fringe, sawtooth grass, a straight toe and repeated grey facets. Added cross-channel ribs, curved the two ends of the sheet, varied the wet faces, blended the turf and adjusted the amber. The render setup now switches off the open ground that cut through the valley.

## For the world

* Keep the owner's switch decision in 1041f. Real place uses normal detail. The owner views use near detail in an invented valley with the earlier scenery generator and the app's sky, water and Cycles. The fit of the banks to arbitrary map terrain still needs checking by the world builder.
* The app samples wind and builds the rock and foliage wetting when the place is made. Changing weather later needs another Make. Moving individual pieces in Blender is visual. To recompute their wakes, pass the edits to the river builder. The old terrain stamps, burial of the terrain under a mapped cliff, changing water levels and clipping the shore of a receiving lake remain with the world fit.
* A labelled fall or edit selects a shape. Without data the automatic choice still uses dimensions. No surveyed rock, river chemistry, flood model or country-by-year geology was added. Near enough, some cliff faces still look angular, the lip can show a blue seam, and the spray is an approximation. The colours of the sky and bottom affect whether the amber looks reddish.
* The last check of main at `7731cb609` still listed 1041f as running. All work, including the progress record, stayed on the requested branch. I left the shared task list on main unchanged. The lead handles integration and release notes after the picture decision.

## Cost of one square kilometre

The same invented mixed square, in separate processes on this four-core Linux CPU, using Blender 5.2.3. The starting point includes the first river work. Reproduce in each checkout with `~/venv/bin/python tasks/1035/z/views.py whole OUT 1000`, using separate existing output folders. The view here is the original 1035z overhead camera, 640 × 360, three Cycles samples. A single elapsed time varies with host load.

| Measurement | 1035z | 1043a | Ratio |
|---|---:|---:|---:|
| Make incl. map and distant land | 49.35 s | 54.76 s | 1.11× |
| Peak resident memory through Make | 2,721.62 MiB | 2,629.80 MiB | 0.97× |
| Render and write JPEG | 6.37 s | 7.13 s | 1.12× |
| Saved Blender file | 12,400,346 B | 12,470,898 B | 1.01× |

All three requested measures are within 1.2× on this square. It includes a lowland river. The cost of a close waterfall is separate. Blender could not write its home-directory thumbnail cache here. Both saved scenes and pictures were written.

## Moving water

[Draw the fan](../../1043_page/a/draw.py) with `~/venv/bin/python tasks/1043_page/a/draw.py OUT 384 3 fan-bench`. Same bed, rocks, camera and water geometry at frame 37. The plain picture uses the river material alone. The other adds the moving water material, surface modifiers, rings, drops, splash and mist. Alternating off/on twice at 384 × 240 and three samples took 5.160 / 5.845 s and 4.335 / 5.784 s. Means were 4.75 s without and 5.81 s with effects, or 1.22×. This compares switching the effects on and off in the new close view.

[The ten-second check](../../1043_page/a/measure.py) evaluated frames 1–250 at 25 fps in Blender. All coordinates stayed finite. Each part kept moving and remained present. Evaluation took 345 s alongside other renders. This checks geometry for dropouts. It cannot certify smoothness of every rendered pixel or real-time playback.

| Fan | Minimum | Maximum | Largest change in one frame |
|---|---:|---:|---:|
| Water faces | 65,937 | 66,615 | 99 |
| Drops | 558 | 757 | 28 |
| Splash points | 195 | 300 | 34 |
| Mist faces | 44 | 62 | 4 |

## Local checks

[Near edges](EDGES.md) covers 14 settings. The widest curtain has the longest segment at 54 cm across its foot. The fork turns most sharply at 44.5°. The new island test found an abrupt 1.34 m step. A gradual slope now meets the mapped line. A second test caught a 3.4 m crest inside the lowland bend. The sand bar now stays below 45 cm there.

The local run of `test_real_rivers`, `test_joined_place`, `test_water_kinds`, `test_water_maps` and `test_water_look` passed all 158 cases. This includes the 0863a stream fixtures and 20 seeded maps with the 1020a check. The latter uses a reserved crossing in the river builder. The joined map still needs a shared way to pass all exclusion areas into that builder.

I found that the first name for the ring attribute was already in use for coolant. The compatibility scan flagged both new names until I registered them. The two river attributes now have distinct names and are marked derived. The 250-frame check and timing precede that name change. After it I repeated the 31 river tests, reproduced the edge table, checked the peat attribute in Blender and evaluated the fan at frames 1, 37 and 250.

All 18 cases in `test_compat_fields` passed on the repeat. All three `test_falls_real_place` cases passed, including remake after manually adding a weir and a fall. That makes 179 distinct local cases across the seven files. Blender warned about node APIs due to change in 6.0. No new test file or saved setting was added.

## Handoff

[Compare the views](../../1043_page/a/) · [Progress](PROGRESS.md). The lead has the branch for picture review. Wait for the owner's answer before starting the full run.
