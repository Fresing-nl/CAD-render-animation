# 0997c · Joints, drag chains, hoses and cables · 29 Dec 2026

**Follow-up needed.** At 25,000 parts a short cable Build took 20.49 s and a one-second Build with ten joints took 3.93 s. Playing the ten joints took 111 ms per sampled frame against 40 ms for 25 fps.

eafc50d44, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, 0997a cube files. Five-run medians in ms. Add independent Z rotations in joints._batch, one cube per joint. One simultaneous linear one-radian step per joint over one second at 25 fps. Time five 0.05 rad increments of the first joint with view_layer.update, one animation.bake and four repeat Builds, then frame_set at 2, 7, 12, 17 and 22. Check the last joint moves. Clear keys between counts.

| Motion · ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| 10 drag | 15.6 | 82.4 | 116.1 | 613.7 |
| 10 play | 20.4 | 50.6 | 110.6 | 702.4 |
| 10 build | 301.6 | 1,726.6 | 3,928.8 | 17,770.8 |
| 100 drag | 15.3 | 79.9 | 196.6 | 598.3 |
| 100 play | 27.1 | 96.7 | 160.9 | 590.9 |
| 100 build | 588.3 | 1,725.2 | 5,010.3 | 18,040.4 |
| 500 drag | 12.5 | 62.6 | 189.4 | 737.6 |
| 500 play | 73.1 | 71.7 | 183.7 | 686.7 |
| 500 build | 1,419.1 | 3,357.4 | 6,571.4 | 21,942.7 |

## One moving slide with a follower

Use a separate scene per row group. Plain is the slide alone. Chain and hose use flex.draw_chain and flex.draw_hose between two flat faces, 1 m apart in X and Z, on the same fixtures. Cable uses tests/test_cable_runs_over_rollers_0835d.py::carried with its two rollers and slide, plus enough cubes to reach the column count. The cable has a different mechanism, so compare it across sizes. Five 10 mm drag steps then a linear 80 mm move over 0.24 s at 25 fps. Same Build procedure. Sample frames 2 through 6. Check the slide advances.

| Motion · ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| plain drag | 20.8 | 50.6 | 120.5 | 555.1 |
| plain play | 7.0 | 61.1 | 145.3 | 482.1 |
| plain build | 679.9 | 1,902.9 | 6,367.4 | 17,371.5 |
| chain drag | 67.2 | 278.7 | 757.8 | 2,728.4 |
| chain play | 17.9 | 61.5 | 165.7 | 525.4 |
| chain build | 886.1 | 5,599.5 | 12,896.1 | 57,108.8 |
| hose drag | 54.3 | 262.2 | 639.6 | 2,446.2 |
| hose play | 19.0 | 102.1 | 116.5 | 393.8 |
| hose build | 1,337.3 | 5,514.9 | 13,618.2 | 46,653.6 |
| cable drag | 59.6 | 404.0 | 468.4 | 2,575.6 |
| cable play | 8.8 | 51.1 | 154.7 | 550.7 |
| cable build | 1,809.2 | 7,354.4 | 20,492.8 | 81,262.3 |

## Where the time goes at 25,000

Separate cProfile passes, paths in fresing_render/blender. Trial in a throwaway copy, grouping full rows of 100 stationary cubes after the first 500 cubes. The moving parts, fixtures, roller contacts and joint counts stay separate. This keeps the geometry but gives up individual picking of the grouped cubes.

| Build | Profile | Original → grouped, ms |
|---|---|---:|
| Cable | paths.py:5632 → flex.py:2388 read_steps, and animation.py:2007 → paths_rollers.py:817 → joints.py:1653 updating the whole view layer while clearing keys | 20,493 → 1,937 |
| Hose | flex.py:2243 → read_steps, chiefly setting and restoring the frame at :2469 and :2480 | 13,618 → 495 |
| Drag chain | Same read_steps calls via animation.py:2985 | 12,896 → 424 |
| 500 rotations | animation.py:2654 _bake, machine_floor.py:167 → :89 _measure walks all parts, animation.py:1940 removes old actions | 6,571 → 1,036 |
| Slide alone | animation.py:2654 _bake, same model-wide work as rotations | 6,367 → 145 |
| 100 rotations | animation.py:2654 _bake and machine_floor.py:89 | 5,010 → 296 |
| 10 rotations | Same calls | 3,929 → 177 |

**Interaction.** All seven Builds and dragging the chain, hose or cable crossed 200 ms at 25k. The drag profiles put most time in Blender's update after joints.set_value (pccheck/stress.py:1755–1756). Grouping cut the chain drag from 758 to 16 ms, hose from 640 to 21 and cable from 468 to 46. Playing 500 rotations went from 184 to 47 ms per frame, still above the 40 ms frame budget.

**Line timings.** Five more Builds at 25k with Python line timing. Medians in seconds, including native calls. These sit inside the Build totals and overlap their callers.

- Cable spent 9.79 s at paths.py:5632 reading positions and 6.12 s at animation.py:2007 clearing the old cable keys and restoring couplings.
- Hose and chain spent 5.34 / 4.19 s stepping the frames at flex.py:2469 and another 4.32 / 3.42 s restoring the old frame at :2480. The whole-scene update at animation.py:2707 added 4.24 / 4.09 s. Test keeping the short pass on just the dependencies it reads.
- For 500 rotations, animation.py:3027 spent 3.65 s updating the view layer. Measuring the unchanged support height at :2690 took 0.75 s. A scratch trial returning the previous measurement gave the same height and a 4.79 s Build. Its baseline had line timing enabled (7.65 s), so only the 0.75 s was traced to this call.

**Scaling.** Four times as many parts from 25k to 100k cost 5.3× on the ten-joint drag, 6.3× on playback and 4.5× on Build. With 500 joints, Build grew 3.3×. Chain Build grew 4.4×, cable drag 5.5× and plain slide drag 4.6×. Small differences are hard to separate from load.

**A smaller change to test first.** On the 25k cable file, warm up once. Alternate five pairs of repeat Builds, normal and with only the update from paths_rollers.after_clear left to the next Build update. Median **18.61 → 14.35 s** (23% quicker). The trial was quicker in all five pairs. At frames 1–7 compare joint values, motion world matrices and local evaluated cable vertex coordinates to the warm-up. All 1,316 numbers matched exactly every time. Keep the update on a standalone Clear. More cases need checking before changing Build, especially other mechanisms that read the restored pose before the next update.

## Resident memory

MiB from /proc/self/statm, sampled after each Build. The three joint counts ran in sequence. Fixtures were reopened between follower types, with a separate process for the roller model. These are resident sizes, not peaks.

| Build | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| 10 | 1,294 | 1,244 | 1,251 | 3,780 |
| 100 | 1,294 | 1,244 | 1,266 | 3,790 |
| 500 | 1,294 | 1,244 | 1,299 | 3,828 |
| plain | 515 | 1,284 | 1,405 | 4,108 |
| chain | 508 | 1,310 | 1,276 | 3,828 |
| hose | 512 | 1,284 | 1,334 | 3,956 |
| cable | 770 | 1,529 | 1,519 | 4,017 |

Closing the 100k scene for a one-part file and collecting garbage still left 3,809 MiB after the 500-joint series and 3,958 MiB after the cable series (end-of-run spot checks). As in 0997a, allocator reuse may explain retention.

## Limits

Synthetic cubes, shared meshes, CPU only, some measurements ran concurrently. One slide or independent rotations, one follower at a time. No Windows, UI drawing, rendered film or proof that other cable routes can skip an update. The first straight cable without a roller was rejected by the app and excluded. Codex GPT-6, exact picker variant and effort unavailable. The requested High effort suits this work.

## Suggested fixes

| Title | Files in blender/ | Size |
|---|---|---|
| Combine roller restoration with the next safe Build update | animation.py, paths.py, paths_rollers.py | M |
| Reduce full scene updates when reading short follower motions | flex.py, paths.py | L |
| Reuse support heights only while positions, geometry and visibility stay valid | machine_floor.py, animation.py | M |
| Offer a grouped preview of stationary assemblies while keeping moving parts separate | build.py, joints.py | L |
