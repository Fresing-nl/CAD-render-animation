# 0997c · Joints, drag chains, hoses and cables · 29 Dec 2026

**Follow-up needed.** At 25,000 parts even a one-second Build with ten joints took 3.93 s. Playing it took 111 ms per sampled frame against 40 ms for 25 fps.

eafc50d44, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, 0997a cube files. Five-run medians in ms. Add independent Z rotations in joints._batch, one cube per joint. One simultaneous linear one-radian step per joint over one second at 25 fps. Time five 0.05 rad increments of the first joint with view_layer.update, one animation.bake and four repeat Builds, then frame_set at 2, 7, 12, 17 and 22. Check the last joint moves. Clear keys between counts.

| Motion · ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| 10 drag | 15.6 | 82.4 | 116.1 | 613.7 |
| 10 play | 20.4 | 50.6 | 110.6 | – |
| 10 build | 301.6 | 1,726.6 | 3,928.8 | – |
| 100 drag | 15.3 | 79.9 | 196.6 | – |
| 100 play | 27.1 | 96.7 | 160.9 | – |
| 100 build | 588.3 | 1,725.2 | 5,010.3 | – |
| 500 drag | 12.5 | 62.6 | 189.4 | – |
| 500 play | 73.1 | 71.7 | 183.7 | – |
| 500 build | 1,419.1 | 3,357.4 | 6,571.4 | – |

## One moving slide with a follower

Use a separate scene per row group. Plain is the slide alone. Chain and hose use flex.draw_chain and flex.draw_hose between two flat faces, 1 m apart in X and Z, on the same fixtures. Cable uses tests/test_cable_runs_over_rollers_0835d.py::carried with its two rollers and slide, plus enough cubes to reach the column count. The cable has a different mechanism, so compare it across sizes. Five 10 mm drag steps then a linear 80 mm move over 0.24 s at 25 fps. Same Build procedure. Sample frames 2 through 6. Check the slide advances.

| Motion · ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| plain drag | 20.8 | – | 120.5 | – |
| plain play | 7.0 | – | 145.3 | – |
| plain build | 679.9 | – | 6,367.4 | – |
| chain drag | 67.2 | 278.7 | 757.8 | – |
| chain play | 17.9 | – | 165.7 | – |
| chain build | 886.1 | – | 12,896.1 | – |
| hose drag | 54.3 | – | 639.6 | – |
| hose play | 19.0 | – | 116.5 | – |
| hose build | 1,337.3 | – | 13,618.2 | – |
| cable drag | 59.6 | 404.0 | 468.4 | 2,575.6 |
| cable play | 8.8 | 51.1 | 154.7 | – |
| cable build | 1,809.2 | 7,354.4 | 20,492.8 | – |

## Where the time goes at 25,000

Separate cProfile passes, paths in fresing_render/blender. Trial in a throwaway copy, grouping full rows of 100 stationary cubes after the first 500. The moving parts, fixtures, roller contacts and joint counts stay separate. This keeps the geometry but gives up individual picking of the grouped cubes.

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

