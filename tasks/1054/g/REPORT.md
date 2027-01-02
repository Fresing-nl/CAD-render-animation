# 1054g – Playing, scrubbing and Build

## Result

Every object matrix matched on all 4,107 frames in the six before-and-after film pairs. The clearest gain came from skipping redraws between mouse events. On the coast crane, 25 quick movements took 0.76 s through the next evaluation, down from 18.40 s. An edited truck Build on the coast took 16.67 s, down from 25.28 s in the single-core repeat. The crane was slower in that repeat. **The cloud measurements fall short of 25 fps on the coast.** A live window on the owner's card remains to be measured.

## What changed

- In the time line the latest mouse position wins at the next redraw. Both the step and States handles still hold the other motion at the start of the step. Release evaluates the exact whole frame. Esc restores the old frame. A second window taking over or entering Client view releases the held keys first. No playback quality setting, frame rate or render setting changes.
- Build can reuse camera samples from the last plain joint motion. It checks the evaluated values at the frames the camera uses, the parenting, transforms, joint driver and scene. It reads bounds again at frame one. An edit to the return after a camera ride needs just that one frame. Changing the angle during the ride reads the path again. Uncertain inputs such as constraints, remapping on a keyed joint or a rigid body world take the full path.
- Reuse of the wheel and spring solution requires the same motion, vehicle, controls and ground under the wheels. Build still reads the ground to see an edited ridge. Four recent drives at most, with size limits. A previous drive's moving springs and hand steering at a stop are solved afresh. Results are copied before the other steps use them.
- To find where a moving machine meets the water, read exactly the frames already used by the water calculation, including the last one. A rigid body world, a shared read or a combined water pass keeps the full read. On the coast drive this cut the separate pass from 455 frame evaluations to 92. The wave calculation uses the same numbers at every time and camera position, with the parsed table kept until the wave text changes.
- Measurement labels in renders keep their line splines and boxes when the geometry is unchanged. Check the actual coordinates and text on each update so moving the part or the camera, undo and loading another file still take effect. Text bounds and overlap placement are still checked.

## Method

The reference is 3272e3df3 on task/1041f-world-3. Blender 5.2.3 as a Python module on the cloud AMD EPYC 9V74, four CPU cores of quota and 16 GiB. Other tests shared the CPU. Single timings can vary markedly with scheduling. These figures cannot predict the owner's Ryzen 9 and RTX 3090.

The small public demo from tests/demo_made.py keeps its vessel and wind park. The crane is test_crane_a.step with a lift, camera ride and return. The Full town truck drives from (−40, 170) through (0, 175) to (40, 180) at a requested 8 m/s. The coast follows the 1054b workload using the public tests/far_world.py coast with a steep rise, 1 km², 2 m grid, far land, 41 buildings, 34 gardens, 5,186 trees, the 33-part test_car.step and 108 light copies, and one Full truck. The drive uses that truck. The small cases omit the added place. The data are generated locally, with no owner or client file.

For each pair open the same saved unbuilt project. Time Build, then extend the first joint step by 0.2 s or shift the start of the drive to 0.2 s and Build again. Time the first 100 consecutive frame changes, then take the median of 30 jumps spaced by 47 frames modulo the length. Profile the next 30 frame changes. Read the 16 single-precision world matrix entries for **every** scene object at every frame after the edit. Compare the ordered per-frame SHA-256 digests of the raw bytes. This checks positions, rotations and scales, including indirectly driven parts. It does not compare shader pixels or deformed vertices. Time the actual Add joint step and Move up operators separately.

## Independent check

The independent tester ran a separate Blender process with actual undo, redo and project reload. The second window was simulated by another drag and a workspace switch on the shared scene. The tester reproduced the boom stuck on the first frame when Client view took over during a drag. After the fix the boom reached 29.9704° at frame 50, the camera matched and no curve stayed muted. Five camera frames in each of 14 cases agreed with forced fresh reads, maximum absolute matrix error 0. The cases included edits, retiming, delta transforms, parent inverse, constraints, frame remapping, undo and reopening. The tester also prompted the guarded frame-one bounds read and the shared-table fallback in the generator. No merge or post-merge work.

## Before and after

Arrows show the reference followed by the change. These are elapsed times on the shared machine. Eval fps measures Blender evaluating each new frame without drawing a window. The separate drawing trial below includes Workbench. All films have the same frame counts. On both coast demo Builds the saved Overview restored its water level, depth and clarity, with the same warning on both revisions.

| Film | Eval fps | Jump ms | First Build s | Edited Build s | Add ms | Move ms | Poses matched |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Crane | 6,599.94 → 1,082.02 | 0.13 → 0.11 | 0.06 → 0.31 | 0.04 → 0.61 | 18.53 → 58.21 | 0.88 → 0.70 | 106 / 106 |
| Crane on coast | 1.82 → 0.87 | 476.27 → 688.20 | 3.93 → 9.89 | 5.36 → 14.26 | 416.81 → 629.43 | 1.98 → 10.13 | 106 / 106 |
| Truck | 13.26 → 17.20 | 47.51 → 53.79 | 3.19 → 10.94 | 5.97 → 5.88 | 77.85 → 62.76 | 20.47 → 1.12 | 462 / 462 |
| Truck on coast | 16.80 → 17.23 | 34.93 → 84.50 | 23.20 → 29.73 | 26.42 → 21.74 | 317.22 → 413.78 | 1.57 → 34.60 | 455 / 455 |
| Demo | 5.55 → 3.46 | 327.21 → 308.53 | 154.59 → 227.89 | 145.54 → 181.34 | 394.96 → 98.63 | 2.15 → 1.17 | 1,489 / 1,489 |
| Demo on coast | 1.94 → 2.63 | 596.11 → 612.23 | 236.39 → 238.29 | 157.25 → 152.21 | 298.53 → 322.21 | 2.25 → 2.42 | 1,489 / 1,489 |

### Repeat with the same single CPU core

To check the effect of contention I also ran the crane and truck cases in succession on CPU 4. Same project and edit, 30 consecutive frames and 30 jumps. The CPU quota and the host were still shared. The truck on the coast needed less Build time in this repeat. The crane with the place was slower after the edit. The small-change camera test above edits a later return. This benchmark changes the lift itself, so the ride must be sampled afresh. These results do not establish an overall speed-up or 25 fps. In one further single-core coast crane run after other local jobs stopped, evaluation was 2.76 → 2.39 fps, jump 374 → 335 ms, first Build 3.49 → 3.52 s and edited Build 3.94 → 4.39 s. The crane slowdown warrants another measurement on the target PC.

| Film | Eval fps | Jump ms | First Build s | Edited Build s | Add ms | Move ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Crane | 3,811.43 → 19,742.62 | 0.09 → 0.11 | 0.41 → 0.20 | 0.91 → 0.07 | 2.43 → 17.14 | 0.50 → 0.72 |
| Crane on coast | 2.00 → 0.82 | 502.69 → 767.50 | 9.21 → 8.37 | 8.05 → 15.13 | 1,040.90 → 464.64 | 1.39 → 1.93 |
| Truck | 13.79 → 20.79 | 45.01 → 54.82 | 3.09 → 2.94 | 2.79 → 2.63 | 116.39 → 28.98 | 3.04 → 0.94 |
| Truck on coast | 15.05 → 16.18 | 52.64 → 58.90 | 28.63 → 18.94 | 25.28 → 16.67 | 644.92 → 565.41 | 1.20 → 1.27 |

### Plain drawing

Blender's Python module runs without a window. A compatible standalone Blender could not be downloaded here. Workbench in solid shading at 3,050 × 1,820 with FXAA, warm up on picture one, then time pictures two to four. The truck has a test camera. Workbench printed EGL fallback warnings and saved every requested picture. The small demo uses the supplied built film for this drawing trial. Each call includes frame change, render startup and readback. A real viewport reuses more work between pictures. These rates are **offscreen renders per second**. Live window speed and the user's PC are unmeasured.

| Film | Before fps | After fps | Different pixels in frame 1 |
| --- | ---: | ---: | ---: |
| Crane | 0.525 | 0.246 | 0 |
| Crane on coast | 0.166 | 0.074 | 0 |
| Truck | 0.268 | 0.137 | 48 |
| Truck on coast | 0.117 | 0.079 | 994 |
| Demo | 0.040 | 0.054 | 0 |
| Demo on coast | 0.069 | 0.068 | 0 |

Frame 1 comparisons use decoded JPEG pixels out of 5,551,000. Repeating the original coast truck render alone changed 233 pixels. The two revisions differed by more than ten levels in seven pixels on the coast and none without the place. I checked the actual evaluated geometry at frame 1 of both truck cases as well. Vertex coordinates and normals, loop vertex indices and polygon material assignments matched byte for byte for 129 meshes without the place and 812 with it (9,642,792 vertices on the coast). The cause of the residual raster differences is unproven.

### Dragging a single step

Three trials per version on the same core on the coast. Press the lift handle, send 25 mouse positions for frames 2 through 26 before the next redraw, evaluate the requested frame and release. Median elapsed time for those events including the preview evaluation fell from 18.40 s to 0.76 s. The new requests alone took 0.47 ms and release took 0.55 s. Drawing the viewport is excluded. One slow frame can still hold up the view. In a separate detailed check every preview matrix matched. After release three entries of the animation camera matrix differed by at most 5.96 × 10⁻⁸. The earlier scrub wrote the held matrix back at every move. Both results were stable on another evaluation. This check is separate from the complete film comparison.

![Scrubbing on the coast](burst.jpg)

## What runs on a frame

Inclusive microseconds per frame from cProfile, 30 consecutive evaluations on each coast film. Both pre and post callbacks are included. These times can include a pause while another job runs. They account for only a small fraction of the slowest frames. Blender's native dependency evaluation and drawing are outside the callback table.

| Frame callback | Crane µs | Truck µs | Demo µs |
| --- | ---: | ---: | ---: |
| `machining._on_frame` | 77.0 → 64.5 | 61.4 → 635.3 | 67.7 → 125.3 |
| `coolant._on_frame_pre` | 18.1 → 21.5 | 25.0 → 47.2 | 16.5 → 20.8 |
| `liquid._on_frame_pre` | 21.4 → 107.9 | 305.3 → 125.1 | 33.2 → 26.8 |
| `liquid_lab._on_frame_pre` | 8.5 → 15.1 | 10.1 → 8.9 | 29.3 → 15.5 |
| `floaters._on_frame` | 18.1 → 471.7 | 60.3 → 24.4 | 21.3 → 27.3 |
| `jets._on_frame` | 12.9 → 14.6 | 20.3 → 20.7 | 27.8 → 28.0 |
| `moving_water._on_frame_pre` | 3.7 → 3.3 | 2.9 → 3.0 | 2.8 → 3.0 |
| `soil._on_frame` | 11.1 → 23.7 | 11.2 → 10.9 | 10.8 → 12.8 |
| `measure._frame_changed` | 24.8 → 64.3 | 55.3 → 113.0 | 122.6 → 68.5 |
| `hide_later._on_frame` | 12.9 → 26.0 | 31.0 → 11.7 | 33.7 → 22.4 |
| `coolant._on_frame` | 38.5 → 80.8 | 61.6 → 489.9 | 136.0 → 85.7 |
| `hover._on_frame` | 26.7 → 41.1 | 103.8 → 80.5 | 91.4 → 147.3 |
| `water_contact._frame` | 61.8 → 67.7 | 247.8 → 190.0 | 192.3 → 170.0 |
| `underwater._on_update` | 1072.1 → 2148.2 | 1055.9 → 1076.8 | 1164.4 → 919.0 |
| `flex._on_frame` | 41.1 → 39.5 | 237.5 → 31.4 | 87.1 → 65.1 |
| `paths._on_frame` | 28.5 → 138.8 | 37.6 → 42.3 | 48.0 → 40.1 |
| `lifting_zones._bump` | 2.7 → 2.3 | 3.8 → 1.9 | 7.8 → 2.5 |
| `soil._after_frame` | 11.4 → 8.7 | 28.9 → 16.1 | 17.2 → 17.8 |

- Built joints follow animation curves and drivers. Wheels and springs are keyed at Build. People follow the baked motion. No new solve per picture for these.
- The hose and cable callbacks still check for hand-keyed motion. Built motion uses the prepared paths and shapes. Machining, coolant, fluid, soil and contact callbacks still check whether the feature is active.
- The camera and water positions and time still matter at every frame. Parsing the same wave table again was avoidable. The underwater check remains one of the larger Python costs.
- The wind, sea and planted geometry can cost Blender time evaluating nodes even when the terrain is still. They are outside the Python totals. I did not disable or simplify them. No claim about the precise native cost of each group.
- Measurement labels normally have nothing to do. When enabled for renders they used to rewrite the geometry on every change of frame. The new regression checks that a stationary box survives and that moving its part still moves its line.

## Checks and boundaries

- The time line and Client selection passed 33 tests. The measurement and new playback selection passed 18. The overlapping seven new checks also passed when timed by tools/ci_status.py. Six selected vehicle, Build and wading checks passed. I stopped a longer combined run in the detailed underwater tests after 15 passes. Its remaining tests are left to CI.
- The guide built and the new text is in its HTML. Local precheck passed. No saved field, version, installer or queue change. The base had no 1054g row to mark as running. Work and progress stayed on task/1054g-quick-play.
- One [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53355929349) on `45e88a885` passed. GitHub reported 184 successful jobs and 8 skipped, 48.5 minutes in all.
- The requested model and effort were GPT-6.3 Astra · High. This environment identifies the builder as Codex on GPT-6 and does not expose a more precise picker name or effort. High was appropriate for the cross-window and stale-result checks. The independent tester did no implementation.
- Left open for the lead and 1054a/b are real window playback on the owner's card, native evaluation and drawing of the moving coast, and the remaining single-frame delay. Build still checks the current ground and dependencies, writes keys and runs full passes where reuse cannot be proved. The demo and the changed lift are examples where work remains. No train entry and no merge.

## Repeating the trials

Use the repository's Blender Python environment. Run `tests/demo_made.py` with `DIR/demo` first. From the repository root set `PYTHONPATH` to `.:tools:tests`. Run `tasks/1054/g/bench.py` with `DIR place`, then with `DIR crane,truck,crane_place,truck_place,demo,demo_place`. This saves the unbuilt projects. Supply a third argument as the result label to run the trials on those same files. For the reference, put the directory holding fresing_render from 3272e3df3 first on PYTHONPATH. The optional fourth argument `repeat` runs the shorter timing, `draw` measures Workbench, `provided` draws the supplied demo, and `solid` includes drawing after the full sweep. Compare the poses arrays in the two JSON files for each film. The .frame and .build files open in pstats.
