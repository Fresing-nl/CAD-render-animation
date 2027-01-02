# 1050b – A town stays quick

2 January 2027 · `task/1050b-town-stays-quick` · Second AI

**10,000 houses and an 11,000-part crane** took 19.86 s to make the street and 3.87 MB to save the complete project. Both met the aims of 60 s and 150 MB. The median comparisons met both speed aims, though the first individual pair missed both. Off-camera opening was 0.08 s slower in the medians.

[Pictures and progress](PROGRESS.md) · [Camera coverage](path.jpg) · [10,000 houses](town.jpg) · [Working square](tile.jpg)

## What changes

- The default `blender.buildings.street` uses tiles from 100 houses. Small streets, explicit levels and explicit joined streets keep their previous behaviour. The first call draws for the current camera. **Build** repeats the choice after the animation keys are ready. Each house keeps one drawing throughout the film. Changes of shot, zoom, upright framing and moving parents are included.
- 126 pictures needed 20 light houses and 526 blocks. The other 9,454 had no objects. The nearest distance to a visible padded box sets the detail, with breaks at 3, 16 and 70 m. This checks the camera volume, including near and far clipping. It allows hidden houses behind other houses and can miss shadows or reflections from outside the shot. Without a camera all houses start as blocks.
- Each 100 m square holds the original plans with gardens. Identical generated drawings link one mesh. A hand-drawn or edited plan gets its own. The style, seed and colour come from the same plan at every distance. Far surfaces omit fine wear, and street-distance rooms share one amount of window dust while keeping the window lighting. Full and close drawings use the existing finishes.
- Pause over a square outside camera view, within 100 m view distance, to see the rest of that square. One house per timer tick. Additional meshes stay out of the picture and save. Undo keeps the collection. Run Build again after a camera change.
- This covers the 1036g street drawing path. No new UI or shapes. Real place uses Workshop shells separately. The early 1050a reading of 142 s for a 4 km² airport (`897c3a756`) measures a different workload. No speed claim for those maps.

## Measurements

Linux Cloud machine, Intel Xeon Platinum 8573C, 16 GiB, a quota of four CPUs, Blender Python 5.2.3. Public test crane with linked small parts added to reach 11,000, alternating static and moving. Ten 1036g rows of ten varied Dutch thirties houses repeated on a grid with 4 m front gardens. This measures repeated designs. Performance with 10,000 unique designs remains untested. Camera moves 14 m, 36 mm lens, 350 m far clip.

| Street | Houses | Make s | Open s | Save s | Play ms/frame | Picture s | Peak MiB | File MB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Old | 0 | 0.00 | 4.33 | 1.27 | 183.82 | 31.10 | 1,505 | 1.70 |
| Old | 500 | 113.73 | 12.32 | 3.19 | 517.54 | 153.49 | 2,230 | 10.89 |
| Old | 2,000 | 245.65 | 18.11 | 4.98 | 438.01 | 204.98 | 3,332 | 28.85 |
| Old | 10,000 | 1970.66 | 71.34 | 24.80 | 353.67 | 71.51 | 8,904 | 124.89 |
| Tiled | 0 | 0.00 | 2.17 | 0.70 | 61.15 | 15.73 | 1,508 | 1.70 |
| Tiled | 500 | 16.79 | 4.51 | 1.23 | 135.63 | 23.88 | 1,641 | 2.94 |
| Tiled | 2,000 | 25.22 | 5.09 | 1.10 | 100.54 | 19.61 | 1,662 | 3.17 |
| Tiled | 10,000 | 19.86 | 3.84 | 1.01 | 177.12 | 23.96 | 1,668 | 3.87 |
| Off camera | 10,000 | 10.59 | 14.91 | 2.69 | 464.06 | 21.08 | 1,518 | 2.57 |

The old path draws every house at light detail. Each row starts a fresh process with the same baked crane. Make includes plan generation and drawing, open is a warm reopen in that process, memory is peak process RSS through rendering and MB are decimal compressed file sizes. Play is median headless frame evaluation, three spans of 25 frames, with five spans of 100 for the original smaller controls. Picture is frame one, Cycles CPU at 640 × 360, three samples, denoised, including JPEG write. No interactive frame-rate or GPU measurement.

The host load varied sharply during overlapping jobs. The old smaller rows ran without CPU pinning. Large runs and the final rows used two logical CPUs apiece. The single 10,000 row divided by the single crane row gives 2.90× play and 1.52× picture. The off-camera picture matched the crane-only pixels exactly. [Three more trials](compare.py) alternated the order and started each open from the same crane in memory. Median results follow, with 25 consecutive frames per trial.

| Project | Open s | Play ms/frame | Picture s |
|---|---:|---:|---:|
| Crane | 2.53 | 72.98 | 17.19 |
| 10,000 houses 5 km away | 2.61 | — | — |
| 10,000 houses in town | 3.48 | 89.40 | 18.02 |

That gives **1.22× play** (aim ≤1.25×) and **1.05× picture** (aim ≤1.30×). The off-camera town added no objects or materials. Its opening times overlapped the control, 2.52–3.08 s against 2.35–3.19 s. Equal opening speed is unproven. [Timing chart](timings.jpg)

To repeat in an existing empty OUT directory, use `PYTHONPATH=.:tests ~/venv/bin/python tasks/1050/b/bench.py OUT before 500` and vary the count and mode. Use `before` and `town` at 0, 500, 2000, 10000 and `away` at 10000. Then run [compare.py](compare.py) as described at its top.

## Checks and handoff

The 500-house case behind the camera first failed, then passed. The first combined run passed 106 tests across houses, dated buildings, twins and towns. The final town file passed 11 tests, including the registered Build with a kilometre cut, camera matrices against Blender, tile edges, sharing, changed plots, skipped decoding, save and reopen. The timer test uses simulated windows, including playback and settling, with real Blender meshes. The save test simulates a lost runtime flag. A live Ctrl+Z session remains unchecked. All 18 compatibility checks passed after recording and classifying the five fields. The guide built with the new paragraph.

### GitHub

Two full-run pushes. The [first](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53330225946) stopped at a missing time for the new test file. The local precheck had passed before the full-run commit. Ran the repository timing tool with the Blender environment, all 11 passed again, and the timing check passed for the full run.

[Second run on f137acfc5](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53331083244) **finished red**. 178 jobs passed. Four Linux groups failed, plus the verdict. The [earlier join-b run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53311730463) shows the same failing test names.

| Group | Failure |
|---|---|
| 52 | `test_world_handoff` page actions, list index out of range |
| 80 | `test_joined_place` bridge remake, two changed parts. The earlier run stopped on a different error in that test. I reproduced this exact refusal on untouched `3c7e87b13` locally. |
| 81 | `test_make_place` outdoor pieces, missing key r9 |
| 88 | `test_world_ai` undo and offline cards, both building comparisons |

Left these to 1041f round 3 per the brief. Started on `origin/lead/join-b` at `3c7e87b13`, brought main in again through `3c63a3075` before the full run. Version 0.2.759 landed on main while the run was in progress. No queue or merge into main.

Brief setting GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6. The exact picker label and effort are unavailable here. High was appropriate for file safety, camera maths and measurements. No subagents.

READY FOR THE LEAD: 1050b
