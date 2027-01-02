# 1055b – A whole working day without a fault

**Waiting for the lead on `task/1055b-long-day` from `338712384`.** No completed hour to count yet. The ten fixes, the verification hour under the 300 MB limit and the green full run are outstanding. Nothing queued or merged.

## How to repeat it

The one workflow for the lead to check is [`.github/workflows/long-day.yml`](../../../.github/workflows/long-day.yml). The owner approved this exception. A tasks-only push on this branch with `[long day]` asks for a ten-minute trial. Adding `[campaign]` selects twenty one-hour shifts, adding `[verify]` instead selects a single hour. The same choices are available by hand once GitHub knows the workflow on main. No schedule or supplied secrets. At most ten shifts run together, each with a 75-minute limit and read access. Only the final five-minute job can write. It publishes one bounded text file, [report.json](https://github.com/Fresing-nl/CAD-render-animation/blob/task/1055b-long-day-results/report.json), on a separate branch. Each previous result remains in that branch's history.

The installed app runs under a virtual Linux display. To repeat a shift locally with the matching Linux wheels, use the command at the top of [tools/long_day.py](../../../tools/long_day.py). The starting seeds run from 1055 through 1074, cycling through small (7), Stress (7) and place (6). The next pass in the same process adds 20 to its seed. A pass finishes at the small project even if the hour expires midway through it.

- The small model is the public test crane, revisions A and B. Stress adds the public 11,228-part STEP at Draft. The place adds a nominal 1 km² terrain with hills and 48 generated halls. The revision is of the crane in all three projects.
- The robot sends a viewport click and Esc. It uses app operators for imports, windows, preview, Client view, rendering and files, and app functions for several edits. It adds explicit undo checkpoints for the scripted edits. A seed fixes the order subject to dependencies. It cannot judge appearance or all paths through the menus.
- It checks the evaluated objects, placement, mesh counts, material slots, visibility, camera, groups, joints, animation blocks and copies after undo, redo and reopening. It skips inactive hidden sea helpers and the hidden floor. It does not compare every vertex or rendered pixel.
- Callback gaps over two seconds include redraw and the cost of the probe. They give a warning about responsiveness. Total time for a modal import can be much longer. Console matches and operator failures need inspection. Memory means the Blender process's resident size in MiB, excluding helpers. The baseline follows the crane import and first save. A positive difference alone cannot establish a leak.

## Early measurements for the lead

Linux, AMD EPYC 9V74, container quota four CPU cores and 16 GiB, CPU only, Blender 5.2.3 LTS Python module. These are exploratory runs without a window. Some overlapped. They cannot establish UI freezes, a crash-free hour or performance on the owner's PC.

| Priority | What to repeat | What happened | Where to investigate |
| --- | --- | --- | --- |
| Slow | Import Stress beside the crane, seed 1056 | 150.4 s elapsed at Draft, 11,566 objects in the scene | 1055a, STEP import |
| Slow | Revise the crane beside Stress | 43.2 s. A separate 44.85 s profile spent 40.4 s in carry-over, including 20.48 s in four whole-scene CAD poses | Model update, joints and cylinders |
| Slow | Make the 48 halls, sea and tractor, seed 1057 | 37.8 s, 31.2 s and 13.4 s respectively in the initial pass | Place and view owners to check in the window |
| Slow | Undo twice then redo twice beside Stress | 5.05, 4.39, 4.22 and 4.32 s including comparison | Measure the dependency graph and comparison separately |
| Memory | Return from the edited place three times, seeds 1057–1059 | From 624 to 1,549, 1,694 and 1,702 MiB with 26 objects, 14 meshes and 10 materials each time, even after Python collection | [Place measurements](place-returns.jpg). Above the limit, growth slowed |
| Memory | Return from edited Stress and from the small test | Stress +969 MiB once. Small +227, +238 and +250 MiB on three visits | [Stress](stress.jpg) and [small](returns.jpg). Check with a longer run |
| Different on open | Add sea and camera, save the place, switch projects and reopen | Three of three passes gained underwater specks and wall meshes with render and viewport enabled. Object count rose from 168 to 171 including hidden fog. No lost work or changed picture established | `blender/underwater.py` is active in 1052. Left for its owners |

**Control with no edits.** Opening the saved Stress project and the crane alternately six times took the small project from 536 to 1,100 MiB. Python garbage collection left the latter unchanged. A diagnostic call to glibc `malloc_trim(0)` on the last return reduced it to 548 MiB. [Six returns](switches.jpg). This identifies reusable allocator memory on this machine. It does not show the same effect in the installed app or on Windows. The robot makes no such call. Project load handlers belong to 1054c, d and e.

## Crane revision beside Stress

The [new regression test](../../../tests/test_long_day_update.py) first failed with two whole-project CAD poses during disassembly. Cylinders and joints now share one pose when no linkage mechanism needs to come off between them. The test checks the tip position, boom angle, cylinder length, new lamp and retained animation step. This removes one repeated operation. It is too early to count this as a resolved freeze.

Three readings per version from the same saved project with other tests running gave [these medians](pose.jpg). Taking the crane apart went from 8.53 to 8.25 s. The **whole update took longer**, 31.67 to 33.84 s. Those measurements do not establish an overall speed gain. Repeat in isolation before accepting this change for speed.

A second comparison isolated the joint and cylinder operations. Each pass reopened the same project. The [alternating measurements](alternating.jpg) were 4.211 s shared, 7.578 s separate, 6.706 s separate, 5.185 s shared. All four produced identical joint and cylinder records. This supports a saving in that step only.

## Checks and run history

After the change, **123 tests passed** in 302.21 s across the two long-day test files, model updates, cables, names, cylinders, joint batches, stacked joints, linkages and motion updates. Pytest reported 1,538 warnings. The two PC check split tests passed separately before the crane change.

The short line in PC check > Full ran 19 actions in 3.2 s, slowest import 1.85 s, change −57.2 MiB. The new guide section built. The PC check comparison passed after recording just the added row. Ten focused tests pass including the async reader, mismatched snapshots, replay, crash and bounded action trace.

1. [First trial](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53360895160) returned no shift records. The collector now downloads uniquely named files and has a separate fallback summary per shift. A local check recovered all 20 synthetic records with zero, ten and twenty missing artifacts. The fallback includes the headline numbers and omits the detailed trace. [Collector checks](collector.jpg).
2. [Second trial](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53361272923) stopped after two actions. The window returned `RUNNING_MODAL` on import. The robot now waits for the app to finish and checks for the boom. A test covers waiting, failure and timeout.
3. Trial requested at `bd412fb81` after the import fix. This workspace can fetch the results branch over Git. It cannot read the Actions log directly.

The brief requests **GPT-6.3 Astra · High**. This session identifies itself as Codex based on GPT-6. The exact picker label and effort are unavailable here. High is appropriate for checking undo and saved work. No other agents used.

## Handoff at the ten-minute check

At 22:47 Amsterdam the results branch still pointed to `c1718e0f2`, the previous trial. The trial push `bd412fb81` was at 22:37. Only the last job writes results, so this does not establish whether the run started. The lead can check [Long day](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/long-day.yml) for that commit. Check the trial before starting the twenty hours. The later commits add the action trace, per-shift fallback and crane change. No campaign, verification hour or full run requested yet.
