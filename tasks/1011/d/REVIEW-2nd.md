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

## Fix rows so far

| Finding | Chat | Change | Files | Size |
| --- | --- | --- | --- | --- |
| 1 | 0629f with 0904c | Reserve space for tracks when placing piers. Check again after rail edits and flag an impossible span. | `interchange_layout.py`, `road_interchange.py`, `maker_rails.py` | L |
| 2 | 0629f | Check the lowest concrete above each rail against its actual top. Name the shortfall at that span. | `road_interchange.py`, `road_decks.py`, `rail_ways.py` | M |
| 3 | 1006b follow-up | Carry road identity and station to placement and start on that lane's surface. Test both levels at one XY. | `vehicle_sets.py`, `vehicles/many.py` | M |

## Merge notes

Fetched main `979f138ee`, 1006b `03add0062` (already an ancestor), 0904c `b2677915e` (only the report differs from queued `37370491d`), 0989 `b2603e8b1` and running 0629f `3dc9b401a`. Detached copy only.

- Plain Git merge of 0904c into that main stops in two files. In `TASKS.md` keep main's running rows for 0904g and 0905e2. Keep the existing Done entries and add 0904c there once. In `tests/data/tour_dump_0585d3.json` keep main's `lift_apart` and `lifting_steel` plus the new `rail_tracks` set and stop. Recount the stops together. Choosing either whole list loses work.
- The four diffs do not all edit `fresing_render/core/roads.py`. 1006b and 0989 do. The other two meet in `blender/maker_roads.py` and in what gets drawn.
- 0989 merges into that copy with two text conflicts. In `docs/guide/100-scene/090-outdoor-terrain.md` replace the two old **Height** lines with 0989's three lines including the 2 cm warning. Keep everything from `<a id="railway-tracks">` through the end of Yard from 0904c. In `tasks/0982-what-the-large-reviews-found.md` retain Report 0984a and append Report 0989. The source change in `roads.py` merges cleanly.
- 0629f conflicts only in two generated lists. In `tests/data/compat/fields.json` take the two insertions after the file lines of `FRMaker.interchange_height` and `interchange_turn` from 0629f, preserving the rail fields elsewhere. In the tour dump regenerate from the combined sets with `tests/test_tour_split.py --write`. Keep both the track hooks and the new lane and interchange functions in `maker_roads.py` as Git did.
- Plain Git conflicts in a scratch copy are not predictions of train failures. The list helper also flagged an unrelated crane animation during 0904c settlement. Neither task edits those curves. Kept main's original `tests/data/steps_0585g/dump.json.gz`.
