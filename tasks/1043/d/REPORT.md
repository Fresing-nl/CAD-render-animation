# 1043d · Canals, locks and quays

[Review pictures](../../1043_page/d/README.md) · [Progress](PROGRESS.md) · [Photographs and drawings](REF.md) · [First twenty findings](FIRST.md) · [Inputs](API.md) · [Edge measurements](EDGES.md)

Built on `9f42aee40` from the requested whole-world branch. Code at `8d0cc1fff`, extra gate tests and picture set at `faa796896`. Main at `7731cb609` still listed 1041f as running at the last check. No merge, queue, changes on main, version or GitHub run. All commits skip CI. The owner's answer comes before a full run.

## What changed

* Eight bank finishes with a choice of three sets of fittings. Country and date fill gaps. Tags and then edits take precedence. A folded steel bank, rough stone, wire baskets, boards, masonry, reed, concrete and asphalt share the same strip builder. Normal keeps posts and rubbing boards. Near draws the rings, ladders, fenders, bolts and drain bars. Far drops small fittings.
* Single and parallel locks, staircases with shared thresholds, four gate motions, two drives, side ponds, vertical lifts and inclined trays. The gate setting drives water heights, signals and shutters on rebuild. CEMT numbers describe vessels. Margins, construction, clearances and regional choices are drawing estimates.
* Weirs change the next reach's level. Added bridge and aqueduct sections, openings through the bank into basins and wet slips, and alternatives for pumps, siphons and culverts. Three arrangements per type share parts. The joined place accepts additions and detail through the way edit. Pockets give the same shore profile to the ground and the water mesh.
* An independent read-only picture reviewer compared ten old views with photos before drawing and checked two rounds afterwards. The first pass found an open centre wall, hidden rails, blank incline and missing lift gear. The second found long retaining walls in the field and pointed ends. Added fenders, track bed, guides, hoists, revised land and lighting. Some dark seams remain around the ponds, the incline hides much of the carriage and fields and buildings still repeat. The reviewer wrote no code.

## Checks on Linux

* Blender Python 5.2.3. `OPENBLAS_NUM_THREADS=1 ~/venv/bin/python -m pytest -q tests/test_waterways.py tests/test_joined_place.py` gave **57 passed** in 76.97 s. 93 Blender deprecation warnings. Includes 0863a traces, 20 seeded maps with 1020a checks on dry posts, explicit overlap control, three detail levels, all gate motions, class envelopes, separate layouts and three settings per work. The world check does not certify every possible combination or moving solid.
* Reproduced the missing bank, lock sill, downstream weir drop, missing joined marina and end-of-sheet rounding fault before fixing them. The 101 slider values check the level interlock. Mesh positions are checked at selected settings. No hydraulic or navigation certification.
* 32 JPEGs under 110 kB each, invented sites. The branch and main use the app sky and Cycles. The page script calls the app's world, quality and canal material builders, using morning sun at 18°, noon at 55° and overcast. It substitutes fitted terrain for the default flat meadow. These standalone views use the canal fallback water material. A joined place inherits the site's water material. Earlier views are from 1035g. Run `~/venv/bin/python tasks/1043_page/d/render.py` to rebuild. The checked pictures use 4–6 samples at 720–800 pixels. The script defaults to 6 at 800.
* Near, both banks of the pictured reach. Longest longitudinal mesh edge 0.262 m, sharpest turn 24.80° at the splash mark. The longest collinear run is 41.252 m on the buried skirt. The outer edge at the top of a reed bank runs up to 0.249 m straight. Measured along each bank strip, excluding fittings and end cuts. Dimensions are local metres.

### Same invented square kilometre

The 1035z mixed square includes a 300 m brick canal, river, bridge, houses, mountain and tunnel. Fresh processes on this four-CPU Linux worker, same overhead camera, 640 × 360 Cycles, three samples. Ran `OPENBLAS_NUM_THREADS=1 ~/venv/bin/python tasks/1035/z/views.py whole OUT 1000` with separate output folders, once on the base and once with the changes. The benchmark keeps the original fixed light. Starting Python and registering the app are outside Make. Blender warned about the read-only extension cache and thumbnail. Both copies and rendered pictures were written.

| Measurement | 1035z | 1043d | Ratio |
|---|---:|---:|---:|
| Make, seconds | 52.12 | 50.81 | 0.97 |
| Peak through Make, KiB | 2,707,488 | 2,678,976 | 0.99 |
| Picture, seconds | 9.64 | 7.78 | 0.81 |
| Saved copy, bytes | 12,400,169 | 12,560,104 | 1.01 |

All below 1.2 on this square. One sample per build, no claim of a speedup or a budget for a square filled with near locks.

## For the world

* The existing canal option and paired gates use the new builder. The wider map fetch still supplies only some of these feature types. Connect additional source tags and the owner's controls through the documented way edits. Supply straight reaches and keep sites clear of roads, quays and existing buildings. The map pass uses normal detail unless overridden. No new saved fields or buttons.
* The setting rebuilds a pose. There is no timeline binding here. Link it to the world's playback controls. A double runs together. Ponds are illustrative storage, the weir has a fixed crest and the pump outlet responds to the setting. The moving trough carries its own water. Ground fitting for deep cuts, lift pits and aqueduct clearance needs the whole site's terrain and obstacles checked. A site with overlapping work areas can still need editing.
* Lead to check against 1041f when it lands, then the owner's picture decision. No Windows, GPU or full-suite result here.

The brief assigns GPT-6.3 Astra · High. This session identifies itself as GPT-6 Codex and does not expose a more specific picker label or effort setting. High is appropriate for the geometry and shared levels.
