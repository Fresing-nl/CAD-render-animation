**1011d · Roads and rails · 30 Dec 2026 · No, hold the combined release.**<br>
Keep 1006b (already in 0.2.734). Follow up on wrong-level lorries and missing lanes.<br>
0904c is first, now on train 0.2.737. Hold for the cut through an existing bridge and the exposed ground.<br>
0989 follows 0904c. Require the final road height check when a railway bank reaches a pin.<br>
0629f goes last. Wait for pier and headroom checks, the owner's picture approval and the full run.

## Findings

Numbers stay fixed for the follow-ups in `tasks/answers/2026-12-30.md` and 1016a.

**7. Adding rails cuts a hole across an existing motorway bridge.** This is the most serious result. On flat 1 m ground put a GB left-hand Diamond at (0, 0), 80 km/h, 90°, “The motorway on top”, “Half up, half down”, “A railway below”. Draw a side track from (9, −330) to (9, 330), rail tops at +0.60 m. At y = 8 the asphalt is at +4.405 m at x = 6 and 12. At x = 6.1, 9 and 11.9, **both asphalt and concrete are gone**. Neither page warns. In the full scene the lorry travelling from (−50, 8) to (50, 8) gets “the ground makes a step of 4.51 m at 56 m”. At (3.4, 25) the same track's bank rises 2.15 m through the lower road.

`core/road_decks.py:683–692` combines road and bridge. `blender/maker_roads.py:656–659` passes the whole mesh into `core/rail_ways.py:93–98,118–140`. A 3.805 m difference still qualifies for the same cut as a level crossing. It should report inadequate clearance and preserve the deck. Lowering the middle stretch's rail tops to −4.40 m restored the bridge, with 7.602 m measured above both rails. The step warning disappeared.

**1. A pier passes through both rails with no collision warning.** On flat 1 m ground put a GB left-hand Stack at (0, 0), speed 80, 90°, “One road goes up”, “A railway below”. Add a straight side line from (−107.98, −38.905) to (72.02, −38.905), rail height 0.60 m. The single column of Left turn 1 at station 1045 is centred at (−17.980, −38.905). Its radius is 0.80 m. The rail centres are 0.7524 m either side. All 16 concrete sides survive `rail_ways.clip`, from −12.00 to +15.878 m. With `I.add` the only message concerns bank reach. No warning mentions the track or the column. A train would run through concrete.

`core/interchange_layout.py:727–746,800–820` tests only roads in its own layout. `core/road_decks.py:575–582` makes each side one tall face. Neither end is close enough in height for `core/rail_ways.py:93–98` to cut it. Cutting a column away would also leave the span unsupported.

**2. “A railway below” promises 7.4 m but leaves 7.0 m.** On flat 1 m ground draw a GB motorway east from (−1270, 0) to (1270, 0). Place a Diamond at (0, 0), 80 km/h, default height, “A railway below”. Lay a side line parallel to the motorway from (−300, 18) to (300, 18) with rail tops at 0.60 m. At x = 0.1 and y = 18 ± 0.752425, rays on both drawn rails give 0.60107 m and the underside 7.600 m. Only 6.999 m for the overhead line. No interchange or rail warning.

`blender/ops_maker_roads.py:641–643` quotes 7.4 m. `core/road_interchange.py:157–160,1191–1193` compares the layout allowance with the rule without measuring from the rails. This is an existing road deck over a track, independent of making new railway bridges.

**3. Lorries on a bridge appear across the motorway underneath.** In the Diamond scene, before adding tracks, name the motorway A1. Draw ordinary road B north from (1050, −470) to (1050, 470) over it. Many at once → Along a road → B, trucks only, gap 30 m, draw 5. Take the planned truck nearest y = 0 through the same placement call as the set. Blender puts its front axle reference at (1051.75, −7.7103, 0.0050), heading south on the lower east–west carriageway. The selected lane is at 6.86125 m. A lorry appears across live traffic, 6.86 m too low.

`blender/vehicle_sets.py:286–290,404–417,81–88,57–64` passes only XY and starts at terrain height for Road. The 0.4 m wheel search cannot reach the deck. Choosing the highest surface everywhere would put traffic from underneath on top.

**4. A yellow 3.00 m pin draws at 2.743 m, also after reopening.** In the Diamond scene draw a normal road beside Exit 1 through (−270, 116), (−150, 116), (−30, 116). Pin the middle at 3 m. Lay a GB side track from (−240, 122.6) to (−65, 122.6) at 0.60 m. The road profile peaks at 4.21% grade. The panel reads 3.00 m, both problem lists are empty, yet the centre of the asphalt is 2.74326 m. At y = 123 the drawn height is still only 2.92162 m. The road and bed do not overlap in plan. The bank does.

`core/roads.py:2120–2129` checks the road's own section. `blender/ops_maker_roads.py:171–173` reads that profile too. The drawn road uses the terrain after the track has cut it (`core/rail_bed.py:265–297`, `core/roads.py:1976–1987`). The 2 cm warning misses the difference.

**5. Ground shows through the outer lane beside the rail cut.** On the same motorway add a side track from (850, −340) to (850, 340), rail tops at 8 m. At (847.025, 8) the visible terrain is 7.29084 m and the road 6.99589 m. Lower the track to 1.20 m and it still happens, 0.49084 versus 0.25617 m. At 0.60 m the ground is below the road again. Measured on the evaluated tile after hiding faces, with 1 m detail. This is outside the cut, 2.975 m from the line against a 2.935 m half-bed.

`blender/maker_roads.py:656–659,761–765` clips the ribbon and unhides ground separately. `core/rail_ways.py:64–74` restores the whole cell if one corner is inside. The interpolated asphalt left over the rest of the cell can be buried. The separate absence of railway bridges and level-crossing panels is already in 0904c's report.

**6. “All roads” leaves 1.45 km of motorway empty.** Put the Diamond on A1 as in 2. Pick Along a road → All roads, trucks only, gap 30 m, draw 5. Inspect the offered lanes. A1 stops at x = −725.28, A1 (2) starts at +725.28. There is no through lane between them and no slip lane. With B, the pinned road and the lorry from 3 in the scene, the planner gave 116 placements. None fell on the central motorway or its slips. The outside pieces correctly put eastbound lorries at y = +8 and westbound at −8. Changing to three then four lanes each way moved the outer lane centres to ±11.6 and ±15.2 m on both pieces.

`core/road_interchange.py:795–831` splits A1. `blender/ops_vehicles.py:752–754` offers every road, but `blender/vehicle_sets.py:281–290,331–333` only asks for ordinary road objects. The drive test in `tests/test_road_interchange_shapes.py:253–284` supplies its own paths directly from the strips. It bypasses this list.

**8. One track takes 19 seconds to cut into the Diamond.** Repeat 7 on a 1600 × 800 m terrain. Time `rail_ways.clip(stamp, road_decks.drawn(t, iv))` with the mesh prepared before starting the timer. The 657,956-vertex mesh took 1.46 s of CPU to draw the first time and 0.28 s warm. Clipping alone took 19.04 s elapsed at +0.60 m and 19.26 s at −4.40 m. This delays redrawing the road even with enough headroom.

Linux Cloud, AMD EPYC 9V74, four CPUs of quota, OpenBLAS and OpenMP set to one thread. In a separate profile at −4.40 m, 7,645 calls to `vstack` took 11.03 s of 19.89 s. `core/rail_ways.py:165–175` grows the full vertex and attribute arrays again for every cut edge. The editor calls it at `blender/maker_roads.py:656–659`.

## Merge notes

Fetched main `979f138ee`, 1006b `03add0062` (already an ancestor), 0904c `b2677915e` (only the report differs from queued `37370491d`), 0989 `b2603e8b1` and running 0629f `3dc9b401a`. Detached copy only.

- Plain Git merge of 0904c into that main stops in two files. In `TASKS.md` keep main's running rows for 0904g and 0905e2. Keep the existing Done entries and add 0904c there once. In `tests/data/tour_dump_0585d3.json` keep main's `lift_apart` and `lifting_steel` plus the new `rail_tracks` set and stop. Recount the stops together. Choosing either whole list loses work.
- The four diffs do not all edit `fresing_render/core/roads.py`. 1006b and 0989 do. The other two meet in `blender/maker_roads.py` and in what gets drawn.
- 0989 merges into that copy with two text conflicts. In `docs/guide/100-scene/090-outdoor-terrain.md` replace the two old **Height** lines with 0989's three lines including the 2 cm warning. Keep everything from `<a id="railway-tracks">` through the end of Yard from 0904c. In `tasks/0982-what-the-large-reviews-found.md` retain Report 0984a and append Report 0989. The source change in `roads.py` merges cleanly.
- 0629f conflicts only in two generated lists. In `tests/data/compat/fields.json` take the two insertions after the file lines of `FRMaker.interchange_height` and `interchange_turn` from 0629f, preserving the rail fields elsewhere. In the tour dump regenerate from the combined sets with `tests/test_tour_split.py --write`. Keep both the track hooks and the new lane and interchange functions in `maker_roads.py` as Git did.
- Plain Git conflicts in a scratch copy are not predictions of train failures. The list helper also flagged an unrelated crane animation during 0904c settlement. Neither task edits those curves. Kept main's original `tests/data/steps_0585g/dump.json.gz`.

## Checks and limits

**Slopes, lorries and concrete.** All thirteen shapes, GB left, 80 km/h, 90°, “A railway below”, x rising 6% on a 2 m grid. Allowed the app to fit the roads to the slope. It warned about bank reach and detail. These are road-to-concrete measurements without the track. The mixed-scene rail measurements above use actual rail heads.

| Shape | Highest slip grade | Truck routes | Sampled clear metres over lower asphalt, by deck |
| --- | ---: | ---: | --- |
| Diamond | 5.97% | 4 | 7.595 |
| Trumpet | 4.98% | 4 | 7.595 |
| Cloverleaf | 4.68% | 8 | 7.595 on all 5 |
| Half across | 5.99% | 4 | 7.595 |
| Half beside | 5.99% | 4 | 7.595 |
| Two flyovers | 5.17% | 8 | Main 7.595, flyovers 7.775 each, loops 7.595 each |
| Turbine | 5.81% | 8 | Main 7.688 / 7.595 / 7.688. Turn 1 7.804 / 7.702 / 7.753. Turn 3 7.806 / 7.703 / 7.795. Turn 2 13.137 / 7.711. Turn 4 13.123 / 7.710 |
| Stack | 5.99% | 8 | Main 7.595, turns 1 and 3 each 7.632, turns 2 and 4 each 7.716 |
| Three-way | 5.41% | 4 | Turn 2 7.674, turn 1 7.718 |
| Lights | 5.99% | 4 | 7.595 |
| Roundabout | 5.98% | 8 | Both 7.595 |
| One side | 5.97% | 2 | 7.595 |
| Service area | 2.00% | 3 | No deck |

- Used `Faces.at` and `triangles` from `tests/test_road_interchange_shapes_tester.py`. Sampled 13 points across each deck at roughly 0.45 m intervals along it, in station order. Read the concrete below the upper surface and the road below that. Also sampled concrete edges at 0.28 m spacing (up to 40 divisions per edge). No concrete 0.2–4 m above a traffic surface in this sweep. The sampling can miss a narrower obstruction.
- Read grades over 10 m every 2 m on the drawn slips. The steepest was 5.9894% on Stack turn 2. The same file's `ground_faults` returned empty for all 13 before rail edits. `truck_through` from `tests/test_road_interchange_shapes.py` took the tractor and semi-trailer through 69 slip paths without folding. Least lateral tyre margin was 0.33 m on Roundabout. This checks plan widths and omits the inside of roundabouts.

**One continuous line.** Linux, Blender 5.2.3 Python module, 1 m terrain, same A1 and Diamond as 2 but motorway on top. Auto chose half up and half down. Side line through (−950, −690), (−950, 720), (9, 720), (9, −720), (950, −720), (950, 690). Length 5,466.39 m. Four yard tracks to its left at 100 m, reach 380 m. Pinned road as in 4. Using the three intersections at stations 690 / 2742.19 / 4776.39 m, hold the lower rail at 0.20 m through station 990, at 0.60 m for 300 m either side of the middle crossing, and at 8 m from station 4426.39. No rail problems reported.

- At y = 8, downward rays on the rail heads read 0.199 m at the level cut, 0.598 m under the broken deck (7) and 8.001 m at the high crossing. The last sits on a dam. A real track bridge and level panels remain 0904g and 0904e work. After lowering the middle stretch, upward rays gave +3.200 m on concrete over −4.402 m rails.
- Used `drive_plan.plan`, `drive.Underfoot` and `drive.places` at 4 fps with the tractor preset and the placed truck's measured footprint. Drove the two outer lanes in opposite directions and the pinned road. The high crossing takes the truck up the dam. In the first scene also drove the Diamond bridge, its four slip paths and B. Extending the raw slip paths into the roundabout centres raised step warnings there. I did not verify a routed turn around each island. Approaching B on its own road works (6.875 m near midspan). A truck put straight there fails (3). At y = ±8 and ±4.4 the underside of B at x = 1051.75 is 5.6425 m, lower asphalt 0.005 m, clear 5.6375 m.
- The first mixed scene kept all eight track records and the measured pin error after save and reopen. Used only generic scenes. No private model or equipment found in the changes reviewed.

**Local regression checks.** 558 passed, 360 warnings in 18 min 40 s with `OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python -m pytest -q tests/test_{maker_rails,rail_draw,maker_interchange,road_interchange*,lanes_cabs_bogies,places_0989,roads}.py --disable-warnings --tb=short`. The 26 tour, PC check, function list and compatibility checks also passed on the same combined copy.

## What I could not check

- Used Blender’s Python module on Linux. I did not check the Windows editor, click through the panels, time GPU drawing or judge the owner’s pictures.
- The high and level crossings use the geometry available in 0904c. I could not test a completed railway bridge, crossing panels or a train passing through all three crossings. The slip checks do not prove a complete routed drive through the roundabouts.
- Local targeted tests only. No full release run or GitHub test run.

**Reviewer.** Codex (GPT-6). The brief requests GPT-6.3 Astra · High. I could not verify the exact picker variant or effort in this session. High was appropriate for comparing the drawn meshes.

## Fix rows

| Finding | Chat | Change | Files | Size |
| --- | --- | --- | --- | --- |
| 7 | 0904c with 0629f | Exclude bridge spans and supports from level cuts. Warn before an overlapping track breaks a crossing. | `rail_ways.py`, `road_decks.py`, `maker_roads.py` | L |
| 1 | 0629f with 0904c | Reserve space for tracks when placing piers. Check again after rail edits and flag an impossible span. | `interchange_layout.py`, `road_interchange.py`, `maker_rails.py` | L |
| 2 | 0629f | Check the lowest concrete above each rail against its actual top. Name the shortfall at that span. | `road_interchange.py`, `road_decks.py`, `rail_ways.py` | M |
| 3 | 1016a (1006b) | Carry road identity and station to placement and start on that lane's surface. Test both levels at one XY. | `vehicle_sets.py`, `vehicles/many.py` | M |
| 4 | 0989 with 0904c | Compare pins with the final surface, keeping bridge exceptions. Say when a railway bank moved it. | `roads.py`, `ops_maker_roads.py` | M |
| 5 | 0904c | Match exposed ground to the actual cut edge. Test tile and asphalt heights on both sides. | `rail_ways.py`, `maker_roads.py` | M |
| 6 | 1006b with 0629f | Include through and slip lanes in All roads. Keep the correct level, direction and shoulder through each join. | `vehicle_sets.py`, `road_interchange.py`, `road_decks.py` | L |
| 8 | 0904c | Collect the new edges and append the vertices once. Time the final clipped mesh. | `rail_ways.py` | M |
