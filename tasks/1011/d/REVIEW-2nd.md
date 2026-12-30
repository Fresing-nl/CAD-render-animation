**1011d · Roads and rails · 30 Dec 2026 · faults, hold the combined sign-off.**  
1006b landed in 0.2.734. Keep it and follow up on lorries placed under bridges.  
0904c goes first in the queue. Require a joint rail and road check before relying on mixed scenes.  
0989 can follow 0904c with the guide resolution below.  
0629f goes last. Hold for pier and headroom checks, the owner's picture approval and the full run.

## Findings

**1. A pier passes through both rails with no warning.** On flat 1 m ground put a GB left-hand Stack at (0, 0), speed 80, 90°, “A railway below”. Add a straight side line from (−107.98, −38.905) to (72.02, −38.905), rail height 0.60 m. The single column of Left turn 1 at station 1045 is centred at (−17.980, −38.905). Its radius is 0.80 m. The rail centres are 0.7524 m either side. All 16 concrete sides survive `rail_ways.clip`, from −12.00 to +15.878 m. Both problem lists are empty. A train would run through concrete.

`core/interchange_layout.py:727–746,800–820` tests only roads in its own layout. `core/road_decks.py:575–582` makes each side one tall face. Neither end is close enough in height for `core/rail_ways.py:93–98` to cut it. Cutting a column away would also leave the span unsupported.

**2. “A railway below” promises 7.4 m but leaves 7.0 m.** On flat 1 m ground draw a GB motorway east from (−1270, 0) to (1270, 0). Place a Diamond at (0, 0), 80 km/h, default height, “A railway below”. Lay a side line parallel to the motorway from (−300, 18) to (300, 18) with rail tops at 0.60 m. At x = 0.1 and y = 18 ± 0.752425, rays on both drawn rails give 0.60107 m and the underside 7.600 m. Only 6.999 m for the overhead line. No interchange or rail warning.

`blender/ops_maker_roads.py:641–643` quotes 7.4 m. `core/road_interchange.py:157–160,1191–1193` compares the layout allowance with the rule without measuring from the rails. This is an existing road deck over a track, independent of making new railway bridges.

**3. Lorries on a bridge appear across the motorway underneath.** In the Diamond scene, before adding tracks, name the motorway A1. Draw ordinary road B north from (1050, −470) to (1050, 470) over it. Many at once → Along a road → B, trucks only, gap 30 m, draw 5. Take the planned truck nearest y = 0 through the same placement call as the set. Blender puts its front axle reference at (1051.75, −7.7103, 0.0050), heading south on the lower east–west carriageway. The selected lane is at 6.86125 m. A lorry appears across live traffic, 6.86 m too low.

`blender/vehicle_sets.py:286–290,404–417,81–88,57–64` passes only XY and starts at terrain height for Road. The 0.4 m wheel search cannot reach the deck. Choosing the highest surface everywhere would put traffic from underneath on top.

**4. A yellow 3.00 m pin draws at 2.743 m, also after reopening.** In the Diamond scene draw a normal road beside Exit 1 through (−270, 116), (−150, 116), (−30, 116). Pin the middle at 3 m. Lay a GB side track from (−240, 122.6) to (−65, 122.6) at 0.60 m. The road profile peaks at 4.21% grade. The panel reads 3.00 m, both problem lists are empty, yet the centre of the asphalt is 2.74326 m. Even moving the track out to y = 123 leaves just 2.92162 m. The road and bed do not overlap in plan. The bank does.

`core/roads.py:2120–2129` checks the road's own section. `blender/ops_maker_roads.py:171–173` reads that profile too. The drawn road uses the terrain after the track has cut it (`core/rail_bed.py:265–297`, `core/roads.py:1976–1987`). The 2 cm warning misses the difference.

**5. Ground shows through the outer lane beside the rail cut.** On the same motorway add a side track from (850, −340) to (850, 340), rail tops at 8 m. At (847.025, 8) the visible terrain is 7.29084 m and the road 6.99589 m. Lower the track to 1.20 m and it still happens, 0.49084 versus 0.25617 m. At 0.60 m the ground is below the road again. Measured on the evaluated tile after hiding faces, with 1 m detail. This is outside the cut, 2.975 m from the line against a 2.935 m half-bed.

`blender/maker_roads.py:656–659,761–765` clips the ribbon and unhides ground separately. `core/rail_ways.py:64–74` restores the whole cell if one corner is inside. The interpolated asphalt left over the rest of the cell can be buried. The separate absence of railway bridges and level-crossing panels is already in 0904c's report.

**6. “All roads” leaves 1.45 km of motorway empty.** Put the Diamond on A1 as in 2. Pick Along a road → All roads, trucks only, gap 30 m, draw 5. Inspect the offered lanes. A1 stops at x = −725.28, A1 (2) starts at +725.28. There is no through lane between them and no slip lane. In the mixed scene 116 placements were planned, zero on the central motorway or its slips. The two outside pieces correctly take eastbound lorries at y = +8 and westbound at −8.

`core/road_interchange.py:795–831` splits A1. `blender/ops_vehicles.py:752–754` offers every road, but `blender/vehicle_sets.py:281–290,331–333` only asks for ordinary road objects. The drive test in `tests/test_road_interchange_shapes.py:253–284` supplies its own paths directly from the strips. It bypasses this list.

## Fix rows

| Finding | Chat | Change | Files | Size |
| --- | --- | --- | --- | --- |
| 1 | 0629f with 0904c | Reserve space for tracks when placing piers. Check again after rail edits and flag an impossible span. | `interchange_layout.py`, `road_interchange.py`, `maker_rails.py` | L |
| 2 | 0629f | Check the lowest concrete above each rail against its actual top. Name the shortfall at that span. | `road_interchange.py`, `road_decks.py`, `rail_ways.py` | M |
| 3 | 1006b follow-up | Carry road identity and station to placement and start on that lane's surface. Test both levels at one XY. | `vehicle_sets.py`, `vehicles/many.py` | M |
| 4 | 0989 with 0904c | Compare pins with the final surface, keeping bridge exceptions. Say when a railway bank moved it. | `roads.py`, `ops_maker_roads.py` | M |
| 5 | 0904c | Match exposed ground to the actual cut edge. Test tile and asphalt heights on both sides. | `rail_ways.py`, `maker_roads.py` | M |
| 6 | 1006b with 0629f | Include through and slip lanes in All roads. Keep the correct level, direction and shoulder through each join. | `vehicle_sets.py`, `road_interchange.py`, `road_decks.py` | L |

## Merge notes

Fetched main `979f138ee`, 1006b `03add0062` (already an ancestor), 0904c `b2677915e` (only the report differs from queued `37370491d`), 0989 `b2603e8b1` and running 0629f `3dc9b401a`. Detached copy only.

- Plain Git merge of 0904c into that main stops in two files. In `TASKS.md` keep main's running rows for 0904g and 0905e2. Keep the existing Done entries and add 0904c there once. In `tests/data/tour_dump_0585d3.json` keep main's `lift_apart` and `lifting_steel` plus the new `rail_tracks` set and stop. Recount the stops together. Choosing either whole list loses work.
- The four diffs do not all edit `fresing_render/core/roads.py`. 1006b and 0989 do. The other two meet in `blender/maker_roads.py` and in what gets drawn.
- 0989 merges into that copy with two text conflicts. In `docs/guide/100-scene/090-outdoor-terrain.md` replace the two old **Height** lines with 0989's three lines including the 2 cm warning. Keep everything from `<a id="railway-tracks">` through the end of Yard from 0904c. In `tasks/0982-what-the-large-reviews-found.md` retain Report 0984a and append Report 0989. The source change in `roads.py` merges cleanly.
- 0629f conflicts only in two generated lists. In `tests/data/compat/fields.json` take the two insertions after the file lines of `FRMaker.interchange_height` and `interchange_turn` from 0629f, preserving the rail fields elsewhere. In the tour dump regenerate from the combined sets with `tests/test_tour_split.py --write`. Keep both the track hooks and the new lane and interchange functions in `maker_roads.py` as Git did.
- Plain Git conflicts in a scratch copy are not predictions of train failures. The list helper also flagged an unrelated crane animation during 0904c settlement. Neither task edits those curves. Kept main's original `tests/data/steps_0585g/dump.json.gz`.
