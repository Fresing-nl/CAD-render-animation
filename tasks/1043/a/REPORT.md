# 1043a · Rivers and waterfalls

## Round 3 · 2 January 2027

[Six comparisons, the lip, brook and ditch](../../1043_page/a/) · [Ten seconds of water](https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/task/1043a-rivers-and-falls/tasks/1043/a/water.mp4) · [Progress](PROGRESS.md) · [Sources, measurements and both independent comparisons](REF.md)

Continued `task/1043a-rivers-and-falls` from `6b84d2062` for the 1043a part of 1050. Picture review only. All pushes carry `[skip ci]`. Awaiting the owner’s answer. No full run, queue or merge.

The brief names GPT-6.3 Astra · High. The session identifies Codex on GPT-6. I cannot verify the picker name or the effort switch. High was appropriate for the geometry, material and moving-picture comparisons.

### What changed

- **Falling water.** A mapped natural fall carries the depth at its lip into a sheet. The sheet thins with speed under gravity. Each ledge launches a new sheet. On a tall drop the first openings start at 1.15 m of descent and reach full strength at 3.05 m. Shorter drops scale these distances down. The moving material tapers the ends and separates streams. Spray uses the existing moving points. The brightest water gathers at the landings. The launch, breakup, spray sizes and cliff profile are drawing estimates.
- **The lip.** The river material follows the curve over the edge. For the tilted jet the light travels once through the water, using the water kind and thickness. The gap to the cliff no longer counts as water. The rolling sheet still reflects some sky. Mapped and hand-placed falls have distinct material keys. The checks trace both material outputs. The pictures are Cycles CPU renders.
- **The brook.** A high dissolved brown content used to take away so much green that blue overtook it. I limited green loss, tuned the stain and gave the current patches of cream foam. The shallow colour check in the previous round enforced the old green loss. I replaced that bound and added the failing mid-depth check. The photo and render samples in the reference notes show where the colours still differ.
- **The ditch.** I repeated 1043e’s bend on a flat 60 m square at 0.5 m spacing, 1.6 m wide. The fallback 8 m³/s yielded 9.75 m centre depth and **15.93 m** of vertical span across bed and banks. The new joined-place test failed there first. When a width is known, the same Manning relation now caps only the class guess at a centre depth of one quarter of the typical width. In this example that gives 0.039 m³/s, 0.40 m depth and **1.02 m** total span. The top is 0.30 m above ground and the mesh stays clear of the 1.65 m bank camera. Measurements, catchment flow and explicit edits keep priority. A second failing test showed a 40 cm drain still drew 41 cm deep because the calculation used a minimum of 10 L/s. Lowering that floor just for the width estimate gives 10 cm here. [I checked 33 flat widths](drains.jpg) between 20 cm and 1.8 m.
- **Compatibility.** Reused the existing derived mesh attributes and refreshed the procedural look and node cache keys. No added project fields, windows, map requests or release version. Updated the Real place guide and the change note.

### What the comparisons caught

I looked at the photos, section and plan drawings and sequences in the High Falls film before drawing. An independent reader who did no building judged the renders twice. First I moved rock away from the narrow jets and made more of the broken water and mist visible. The second look found rectangular holes and shelf edges. In the 44 m test the first frame kept only 2,057 of 2,112 faces. The revised sheet keeps all 2,112 at frames 1, 9 and 37 as the pattern changes. I also widened the lower launches and reduced overlapping mist after a dark rectangle appeared at the foot in motion.

### Making the pictures

Run the following from the repository root with the project Python environment, Blender 5.2.3 as a module and FFmpeg. The folders are for local output. All sites are invented public examples. The six heights follow the linked sources. Widths and flow are guesses. Photos are linked to Commons and stay there.

```sh
mkdir -p stills frames
python tasks/1043_page/a/draw.py stills 512 4 detti dynjandi shaki upper ulaan brandy upper-lip
python tasks/1043_page/a/draw.py stills 640 4 peat peat-down peat-bank-grey
python tasks/1043_page/a/film.py frames shaki 1 54 416 2
python tasks/1043_page/a/film.py frames upper 55 51 416 2
python tasks/1043_page/a/film.py frames peat 106 45 416 3
ffmpeg -framerate 15 -start_number 1 -i frames/%03d.jpg -frames:v 150 -vf "format=yuv420p,median=radius=1:planes=1:enable='between(n,54,104)'" -c:v libx264 -preset medium -crf 17 -pix_fmt yuv420p -movflags +faststart -an water.mp4
```

### Measurements

On the shared Linux x86-64 machine with an Intel Xeon Platinum 8573C, a four-CPU quota and no GPU, I measured wall time around the render calls with other work running. These numbers include contention. They do not predict the owner’s GPU times.

| Cycles still | Pixels | Seconds |
|---|---|---|
| 44 m curtain | 512 × 320 | 166.19 |
| 100 m cascade | 512 × 320 | 109.95 |
| 18 m fan | 512 × 320 | 101.49 |
| 15 m amber fall | 512 × 320 | 62.06 |
| 24 m fork | 512 × 320 | 106.77 |
| 70 m veil | 512 × 320 | 87.42 |
| Amber lip | 512 × 320 | 83.92 |
| Sunlit brook, looking down, overcast bank | 640 × 400 | 12.84, 14.77, 13.71 |

The 15 new JPEGs total 863,097 bytes, ranging from 37,818 to 159,583 bytes. The film is **10.000 s, 150 frames at 15 fps, H.264, 416 × 260, 2,000,316 bytes**, silent. The render loops took 607.67 s for the fan, 484.70 s for the amber fall and 217.75 s for the brook. I used a 3 × 3 luminance median filter on the low-sample amber shot to reduce sparkle noise above the lip. The stills are Blender output. [Frames across both cuts](film-frames.jpg). FFmpeg decoded the whole file without error. Every adjacent pair within each shot differed.

### Checks and limits

- The final focused run passed 142 cases in 178.96 s. It covered `test_real_rivers`, `test_water_kinds`, `test_water_maps`, the joined-place ditch and the moving curtain. The lip check originally found white and tearing at launch. Both are now zero there. The colour check at 40 and 55 cm, the two ditch tests and the curtain face count also failed before their respective changes.
- The standalone Blender 5.2.3 executable was absent. I ran `tests/falls_undo_child.py` in the 5.2.3 Python module. All 75 checks passed, including undo, redo, save and reopen (`DONE 0`). The sandbox prevented writing the separate review writer preference in the home folder. The guide built and the new paragraph is present in the 37,471,777-byte HTML.
- The broader local run passed 201 cases with one skip in 1,781.12 s. It covered `test_water_look`, `test_joined_place`, `test_falls_real_place`, `test_maker_falls`, `test_maker_falls_step`, `test_falls` and `test_compat_fields`. The skip was the standalone Blender check above. Pytest reported 535 warnings with warning details suppressed. This run began before the last adjustments to spray and the small drain. I also repeated the three Blender material and geometry checks on the final code, all green in 26.05 s. The runs overlap.
- Fetched main again at the end, now `3c63a3075`. The 1050 brief and 2 January owner notes are unchanged. The two branches remain separate.

### For the lead

The [six comparisons](../../1043_page/a/) and [ten-second film](https://raw.githubusercontent.com/Fresing-nl/CAD-render-animation/task/1043a-rivers-and-falls/tasks/1043/a/water.mp4) await the owner’s look. The close view shows amber continuing over the lip. The wide one still has dark reflections. The lower flights spread more, but the ledges and cliff faces are too regular, the narrow veil has less mist than its photo and the brook edge is yellower than the sunny sample. Start with the shelves if another pass is wanted. The full tests wait for the owner’s answer.

---

## Round 2 · Previous report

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
