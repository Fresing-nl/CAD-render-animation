# 1035g · Canals and waterways

[Pictures for approval](../../1035_page/g/README.md) · [For 1035z](../g-API.md) · [Sources](../REF-g.md)

Built on 1031b at 7fcb2ac4c, as directed. The shared brief and task row exist only on main in this checkout, so this is the branch report. No version, queue or merge. Only the running row, reference list and handoff note went to main.

## What is there

* Ten requested sections plus river and stream, nine bank finishes, near, normal and far detail. The country profile, age and map tags guide the guesses. A named edit can override them. The same seed and edits rebuild the same geometry.
* All four lock sizes, both pairs of gates and their rising paddles, two signals, chamber, ladders, bollards, house and side weir. One control runs from 0 to 100. The two outside levels stay fixed. A canal holds its level between locks. A river can fall between them.
* Sluice, pump, siphon, flood gate and all twelve kinds of marks and waterside works. CEMT and explicit dimensions feed the clear width and required bridge underside. Existing quays stay with their makers.

## What I checked

* The new test failed on the missing modules before the build. 45 passing waterway checks on Linux, including all 101 positions of the control, mesh checks at six positions per lock size, levels at successive locks, repeatability, moves, removals and map precedence. The ten 0863a inputs went through the map reader and their river lines through the new sweep. 20 seeded layouts supplied actual marker feet and water outlines to 1020a, with a road and a deliberately bad overlap as a control. The existing nasty-map and world-check suites passed 135 tests. Local precheck passed. Timed the new file with main's --time in a separate copy of the 1031b tree, which predates that command.
* One full run requested on the final push. Its result cannot be part of the commit that starts it. No Windows or GPU measurement here.
* 27 photographs opened, links only. The independent photo checker compared two rounds with the references. Round one found a gap beside the cottage, short balance beams, a bare horizon, black paving and repeated houses. I added bank ground, longer beams with white tips, leaf clusters, separate cap faces, shutters and balconies. Round two confirmed those changes and still saw suspended houses, trees in the channel and seams beside the approaches. I grounded the far buildings, added a bank below the trees and matched the approach edges. The overhead check also caught a missing wedge of water at the spillway and a skewed lock before a bend. Both have regression tests.
* Blender 5.2.3 CPU, 22 review images. Run `render.py` in the page folder with bpy. The staging buildings, background trees and lighting are for judging scale and reflections. They are simple and repeated.

## Cost on invented 1 km² maps

Linux cloud machine, four CPU cores available. Run `measure.py town off`, then `town on`, and the same for `mountain` in separate processes with OPENBLAS_NUM_THREADS=1. These measurements include making the real place and retaining all the new normal-distance meshes. Peak is process RSS. Rendering and final app integration are outside this check.

| Map | CPU seconds off / on | Extra mesh step | Peak MiB off / on |
| --- | --- | --- | --- |
| Town, 4 waters | 12.491 / 11.577 | 0.026 s | 286.1 / 287.1 |
| Mountain, 16 waters | 1.531 / 1.676 | 0.129 s | 280.3 / 281.3 |

The lower town total reflects variation between runs. On the first mountain run the extra step alone took 1.085 s. Spacing reed clumps farther apart at normal distance brought the total to 1.09 times the baseline. Both final measurements fit the 1.15 time and memory limits.

## Remaining work for the lead

Picture approval and 1035z. The caller still joins split map ways, pairs gate nodes, supplies upstream levels and clears the surroundings. Use the edit dictionary on every rebuild. This part adds no buttons, saved fields or shared maker changes. The test layouts exercise dry markers against road, water and each other. Final checks with every neighbouring building and crossing need the assembled place. Dimensions without a measurement are visual estimates. These locks and bridge clearances are for drawing.

The task table assigns GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose the exact picker or effort. High was appropriate for the geometry and the two independent picture checks. The photo checker did no writing. No other agents built any part.
