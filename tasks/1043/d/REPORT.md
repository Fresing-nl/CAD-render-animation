# 1043d • Round 2, 2 January 2027

[Pictures for your OK](../../1043_page/d/README.md) · [Progress](PROGRESS.md) · [Real examples, drawings and films](REF.md) · [Inputs](API.md)

**For the lead.** Continuing `task/1043d-canals` from `69fa23e02`. Started from the prescribed `origin/lead/join-c` at `a77a7f9c6` while main was on 0.2.758. Brought main into this branch again through `3c63a3075`. The two [lift sections](../../1043_page/d/mechanisms.svg), 16 new review views and [level check](../../1043_page/d/check_levels.py) are on the branch. All my pushes carry `[skip ci]`. No full run, queue or merge into main. Wait for the owner's answer on the pictures.

## What changed since the first pictures

* **Ship lifts.** Strépy-Thieu informed the suspended trough, guided weights, ropes over sheaves and glazed machinery floor. Ronquières informed the level trough on flanged wheels, sloping guide rails, braced underframe and opposing under-track weight. The canal bridges have their own stop gates. A second pair rides with the trough. Approach levels stay fixed. Only the space occupied by the trough has water on the incline.
* **Swing bridge.** The short arm and long arm turn on the same pier. The curved road joints follow the pivot with a 60 mm radial gap. The road lamps change and barriers close at settings 0–15, wedges retract at 15–25 and the deck turns 90° at 25–100. The ring, rollers, fenders and approach rails stay in place. Either bank can take the pivot.
* **The land.** The ground follows fixed landings, slopes and a dry cut. The paths link both ends, with rows of plane trees, a fenced keeper’s plot and lights. The earlier fittings on the quay remain. Rebuilding at a different water level leaves the land where it was. The scene uses the existing canal and vegetation choices, month and way edits. No new saved settings or windows.
* **Shared parts.** I checked the following branches and used their existing shared entry points on this branch. Their separate round-two changes were left on their branches.

| Branch checked | Use here |
|---|---|
| `task/1043b-paths-and-roads` at `6bd820bd3` | `ways_small.build` draws the gravel towpath. |
| `task/1043e-green` at `d22f37f91` | `green_plan.from_key` supplies tree shapes to the shared plant instancer. |
| `task/1043h-yards-and-fences` at `ce4800130` | `barrier_kinds.draw` puts pickets round the keeper’s garden. |

**Two independent comparisons.** A read-only reviewer compared the views with the references before and after corrections. The first look found concealed weights, cut-off wheels, a dark bearing, missing approach rails, an isolated garden and a lamp in front of the house. I moved the cameras, exposed the weights and flanges, separated the rings, continued the rails, joined the paths and moved the lamp. The second look found the frame still too light, the arrows missing from the drawing and the road ending at the ramps. I added a continuous beam and gussets, fixed the arrowheads and extended the example road. The upper machinery is still in deep shade. The grass shows some straight joins.

## Measurements

Linux worker, Intel Xeon Platinum 8573C, quota of four CPUs, Blender Python 5.2.3, Cycles CPU. These are individual runs with tests sharing the worker. Seconds to build include the sample land and tree placements. Picture time includes scene setup and writing the JPEG. Faces count the mesh pieces before instancing trees. Peak is the running process high-water mark, including earlier views in the same process.

| Near view | Pixels | Faces | Build s | Picture s | Peak KiB | JPEG bytes |
|---|---:|---:|---:|---:|---:|---:|
| Vertical at half travel | 800 × 480 | 48,494 | 0.672 | 21.943 | 1,190,132 | 147,522 |
| Incline at half travel | 760 × 456 | 48,305 | 2.481 | 28.176 | 1,073,592 | 127,337 |
| Swing at setting 60 | 760 × 456 | 36,458 | 0.984 | 32.661 | 1,136,328 | 109,169 |
| Lock and tree rows | 800 × 480 | 43,922 | 2.507 | 25.451 | 1,008,968 | 128,205 |
| Lock at half drop | 740 × 444 | 43,922 | 0.794 | 19.137 | 1,067,036 | 98,806 |

Run `~/venv/bin/python tasks/1043_page/d/round2.py` from the root with bpy. Set OUT, WIDTH and SAMPLES for a separate folder and size. The review uses 740–820 pixels across and 3–4 samples. All examples are invented. The distant woods, outer fields and continuation beyond the road ramps belong to the demonstration. The custom banks, tree rows, keeper’s house and mechanical parts come from the canal builder. The single-lane lifts use 28 × 5.3 m troughs. Their drops, slopes, clearances and supports are estimates for scenery. Each rebuild sets a pose. There is no timeline binding, fluid simulation or engineering validation. Check for nearby buildings and roads on a crowded map.

## Local checks and handoff

* `PYTHONPATH=. ~/venv/bin/python tasks/1043_page/d/check_levels.py` took 42.11 s. All 101 integer settings × three setups × five layouts gave 1,515 builds at far detail, 2,424 pool checks including the second lane and individual steps, and 420 checks for dry track. The probe checks the inlet and outlet meshes and the centre level of each pool. Separate tests check the interlock, travel and ground at selected settings. On the pictured 1.8 m lock the three surfaces are 0, −0.9 and −1.8 m relative to the upper canal.
* `~/venv/bin/python -m pytest -q tests/test_waterways.py` gave **59 passed in 47.05 s** with OPENBLAS_NUM_THREADS=1. Covers both pivot banks, concentric end joints, signals and blocking, counterweight direction, wet and dry intervals, staircase chambers, fixed ground and a mapped October lift. The combined run with `tests/test_joined_place.py` gave **64 passed, 1 failed in 159.48 s**.
* **For 1041f round 3.** `tests/test_joined_place.py::test_bridge_is_not_a_machine_and_remake_cleans_up` moves one path and deletes one river part. On the second Make the app asks for review of two changed parts and raises `PlaceRefused`. The identical test on an unmodified export of `lead/join-b` at `3c7e87b13` stops with the same message in 71.51 s. I left the protection and test intact. The remaining five joined-place checks passed here.
* **Integration.** Before that check the first Make stopped with `KeyError: 'leaf'`. The combined guide also lost the Dutch cycle crossing question. I took the lead’s existing `bridge_looks.py` and `docs/SEARCH-WORDS.md` exactly from `lead/join-b` (material fix `ec057063a`, search entry `bd2348384`). This keeps the same 35 bridge material slots, puts the crossing first and adds no search row. No other changes from that branch were taken for these fixes.
* **Guide.** All 46 checks passed across runs. Of those, 44 passed together and the deliberate bad-search control passed separately. The default headless Chromium check timed out, and Playwright reported that this browser blocks local file URLs. The same browser test passed in 26.88 s with a temporary Playwright launcher serving the unmodified generated page on loopback at 1920 × 1080. The guide is 38.6 MB. The size warning and lower rankings than MiniSearch on some questions remain. All questions put the right section in the first three.
* **Extra measurements.** In the public 240 m canal square, on the 257 × 257 height grid, the maximum difference between settings 0, 50 and 100 was 0 m for each of the incline, vertical lift and single lock. Nine October builds took 25.23 s in total. The swing was also measured directly at normal detail on a 14 m canal, at every integer setting, both pivot banks and all three setups. All 606 positions passed in 17.42 s. Deck vertices kept their radius and height, the fixed parts stayed still, the barriers and wedges followed the sequence and the open deck cleared the water. This checks positions and timing only.
* No Windows, GPU, full-suite or GitHub run. The lead can collect the owner's picture decision and check the joint with 1041f. The brief specifies GPT-6.3 Astra · High. The session reports GPT-6 Codex without a more specific picker label or effort setting. High fits the geometry and shared levels.

---

# First round · Canals, locks and quays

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
