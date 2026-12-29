# 0997f – Cost per picture · second AI · 29 Dec 2026

**Follow-up needed.** At 25,000 parts live ground added
2.421 s, mostly in Cycles. Full rain more than doubled
the time per frame. Lowering the rain to a quarter saved 0.357 s but
changed the picture. The hall's time fell between two dry controls.

## Removing a yard left the next pictures slow

With 25k parts, draw an asphalt yard and then take it out. Rendering
the original terrain rose from 0.664 to 1.187 s. Removing the workshop
as well left it at 1.262 s. Same 25,273 objects and same decoded RGB
as at the start. Of that 1.262 s, 1.252 s was in the render operator
at `queue.py:3051`. The higher cost carried into later comparisons.

**Use these fresh-process comparisons for the individual extras.**
Each row starts in its own Blender. “After” is the same view with the
extra removed. The terrain returned to the original RGB
in the roads and plants tests too.

| Seconds at 25k | Before | With | After | With minus before |
|---|---:|---:|---:|---:|
| Yard on terrain | 0.664 | 1.128 | 1.187 | +0.464 |
| Three roads on terrain | 0.607 | 0.625 | 0.644 | +0.018 |
| Plants on terrain | 0.564 | 0.730 | 0.694 | +0.166 |
| Sea vs sky | 0.497 | 0.984 | 0.688 | +0.488 |

Terrain with plants was 0.730 vs 0.506 for sky (+0.225 s). The road
difference is smaller than the drift between controls. All four extras
matched their original 25k RGB checksums. Small deltas are uncertain.

Two further 25k runs reproduced it. In one, 0.613 s became 1.258 s
after removal. Cycling persistent data off for one render, then on,
brought that to 0.991 s. In the other, 0.515 s became 0.989 s.
`maker_workshop.remove_objects:661` removes objects and unused mesh
data. I still saw 30 new materials with zero users, the off-scene
`FR ws lamp light` collection and object, and two new node groups.
Removing only those 30 materials in the disposable scene gave 1.081 s.
No gain. Check what still gets evaluated before changing cleanup.

## How a session grew with the model

| Seconds per picture | 2k | 10k | 25k | 100k | Extra at 25k | RSS MiB at 25k |
|---|---:|---:|---:|---:|---:|---:|
| Digging off | 0.047 | 0.245 | 0.612 | 3.451 | — | 1,863 |
| Live ground | 2.867 | 3.039 | 3.033 | 6.180 | +2.421 | 2,068 |
| Wide sky | 0.033 | 0.211 | 0.464 | 2.317 | — | 1,844 |
| Terrain | 0.075 | 0.267 | 0.567 | 2.394 | +0.102 | 2,012 |
| Asphalt yard¹ | 0.111 | 0.456 | 0.987 | 4.396 | +0.421 | 2,214 |
| Three roads¹ | 0.114 | 0.461 | 1.061 | 4.885 | +0.494 | 2,238 |
| Terrain with plants | 0.146 | 0.545 | 1.367 | 5.302 | +0.903 | 2,569 |
| Wide sky again | 0.040 | 0.178 | 0.436 | 2.642 | — | 1,853 |
| Detailed sea | 0.103 | 0.331 | 0.780 | 4.517 | +0.344 | 2,034 |
| Close sky | 0.041 | 0.227 | 0.591 | 3.832 | — | 2,039 |
| Detailed factory hall | 0.046 | 0.222 | 0.564 | 4.016 | -0.026 | 2,136 |
| Dry, same close view | 0.042 | 0.236 | 0.554 | 4.019 | — | 2,067 |
| Full rain | 0.380 | 0.727 | 1.220 | 5.837 | +0.666 | 2,067 |
| No vehicles | 0.038 | 0.190 | 0.446 | 2.381 | — | 1,855 |
| One truck | 0.117 | 0.334 | 0.747 | 3.948 | +0.301 | 2,122 |
| 10 trucks | 0.118 | 0.362 | 0.739 | 4.729 | +0.293 | 2,188 |
| 50 trucks | 0.140 | 0.355 | 0.793 | 4.874 | +0.347 | 2,199 |
| 100 trucks | 0.143 | 0.372 | 0.911 | 5.092 | +0.465 | 2,220 |
| 200 trucks | 0.184 | 0.404 | 0.898 | 5.281 | +0.452 | 2,236 |

¹ Yard and roads use terrain as the baseline. In this series the roads
and plants came **after yard removal**. Their deltas include the slowdown
above. Keeping just Street took 1.316 s (+0.749 vs terrain, 2,240 MiB).

From 25k to 100k, four times the parts cost 6.1 times as much
in the wide sea control, 5.8 times with sea, 6.5 times in close sky,
7.1 times in the hall, 7.3 times dry and 4.8 times in full rain.
The no-vehicle view grew 5.3 times, trucks 5.3–6.4 times, terrain
4.2 times, yard 4.5 times and roads 4.6 times. Live ground grew
2.0 times and terrain with plants 3.9 times. Much of the faster
than linear growth is also present in plain views.

## Repeat the measurements

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, 34385a88d.
One shared 70 mm cube mesh, one object per part, square grid at 100 mm
spacing, three heights, 100 children per assembly. Cycles CPU, four
threads, 96 × 54, one sample, no denoising, persistent data.
Warm frame 14 then median wall seconds of 15–19 including frame change,
render, PNG write, check and rename. Differences use unrounded medians.
Scene construction and first picture excluded. All 25k totals exceed 0.2 s.

Use `world.apply` and a 25 mm camera looking at zero. Compare SEA with
SKY at (24, −67, 52) m. Move to (6, −11, 5) for SKY, FACTORY and rain.
Use `weather.write_channels` and `weather_fx.apply` as in
`tests/test_weather_fx.py:154`. Compare rain with turning it off again.
The two dry views had identical pixels but differed by 0.037 s.

Use the wide view for another SKY control, then
`maker_terrain.set_up_test` (120 m, 0.5 m steps). Draw an asphalt
yard from (−17, −31) to (21, −20) with `maker_site.draw_yard`, remove
it, run `maker_roads.set_up_test`, keep Street alone, remove that too,
then `maker_scatter.set_up_test`. 10 broadleaf, 3 conifers, 10 bushes,
6 boulders, 116 stones and the grass layer at 25k. For the independent
runs start again and use just one extra, then remove it. Only at 25k
also test one street, SIMPLE sea and hall, lighter rain and removing
grass. Separate processes for the four series at each size.

For live ground use the same animated `tests/data/test_soil.step`, 2 s
at 25 fps, with and without `soil_example.add_parts`. Bake again and run
`soil.prepare` before timing. Put the grid 20 m to the side and camera
at (6, −14, 8). At frame 20, 41 tiles, 0.82 m deep and 0.719 m³ dug.

For trucks, `vehicle_sets.put` with the same `truck_town` sample,
AUTO detail, no separate lamps. Ten columns from (−72, −18), 16 m
apart, rows 4 m apart towards −Y. Camera (10, −173, 135) aimed at
(0, −31, 0). Forcing FAR on 200 took 0.884 s, only 0.013 s faster.
Pixels matched at this distance. Counts alone predict the time poorly.

## Where time went and what helped

Separate cProfile sample at frame 20, in seconds. Queue self time is
`blender/queue.py:3039 _render_frame`, including native work reached
through `scene.frame_set` at 3043 and `bpy.ops.render.render` at 3051.
Cycles is the separate `_cycles.render` call. Remaining time includes
handlers. The last two columns compare five-frame medians.

| 25k case | Profile | Queue self | Cycles | Grouped s | Saved s |
|---|---:|---:|---:|---:|---:|
| Live ground | 3.042 | 0.489 | 2.479 | 2.295 | 0.738 |
| Terrain with plants | 1.493 | 1.043 | 0.388 | 0.113 | 1.254 |
| Street | 1.236 | 0.916 | 0.265 | 0.052 | 1.264 |
| Rain | 1.415 | 0.659 | 0.615 | 0.266 | 0.954 |
| Three roads | 1.080 | 0.842 | 0.188 | 0.048 | 1.013 |
| Yard | 0.991 | 0.725 | 0.218 | 0.053 | 0.934 |
| 100 trucks | 0.923 | 0.524 | 0.343 | 0.106 | 0.805 |
| 200 trucks | 0.861 | 0.485 | 0.328 | 0.131 | 0.767 |
| Sea | 0.788 | 0.503 | 0.212 | 0.097 | 0.683 |
| Hall | 0.552 | 0.353 | 0.159 | 0.018 | 0.547 |

- **Static parts.** In disposable scenes join the boxes in each group
  of 100 at their original coordinates. Same 300,000 triangles, 250
  mesh objects. Leave the extras alone. This saved time across every
  scene, including the plain wide view (0.436 to 0.013 s). Only consider
  a render copy for parts that never move or hide separately. RGB hashes
  differed for the cases above. Check materials, IDs, shadows and edges
  before using it. These savings include the base model.
- **Live ground.** Three calls to `soil._on_frame:1867` took 0.029 s
  together. Cycles took 0.147 s without soil. Try reusing unchanged
  tile geometry at `soil.Run.draw:1321` through render evaluation.
  COARSE took 2.828 s, saving 0.205 s but giving 7 tiles and 0.946 m³
  dug at frame 20. Keep the simulation resolution for final pictures.
- **Rain.** Two `xview_trails.end:240` cleanups took 0.103 s in this
  profile. Skip redundant scans only when there are no trail objects.
  For preview try fewer drops at `weather_fx._rain:822` and fewer
  splashes at 830. Rain 0.25 took 0.863 s.
- **Detail switches.** Removing grass at this distance took 1.463 s,
  0.096 s slower. Grass thins out by 45 m (`maker_scatter.py:81`).
  Four `underwater._on_update:928` calls cost 0.040 s at sea. SIMPLE
  sea and hall took 0.769 and 0.560 s, small differences.

## Memory

Resident MiB still held after factory reset and garbage collection.
Zero scene objects in each case. Single end checks, separate processes
for each row and size. These include Blender's caches and allocator.

| Series | 2k | 10k | 25k | 100k |
|---|---:|---:|---:|---:|
| Sky, sea, hall and rain | 671 | 1,170 | 1,990 | 6,231 |
| Trucks | 870 | 1,272 | 2,166 | 6,390 |
| Live ground | 731 | 1,177 | 2,006 | 6,204 |
| Terrain, yard, roads and plants | 1,101 | 1,579 | 2,503 | 7,039 |

A separate process began at 390 MiB. Build a 25k SKY view, render
frames 14 and 20, reset and collect, five times in that same process.
After reset, 1,781 / 1,860 / 1,871 / 1,874 / 1,883 MiB. Most of the
allocation was reused. No proof of a continuing leak.

## Limits

Tiny CPU pictures highlight scene evaluation costs. No GPU or production
resolution test. Parked trucks share one design. Plant density, camera
and motion matter. Native times do not identify a particular Blender
kernel. The precise cause of the slowdown after removing the yard is open.


Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for matching the controls.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Track render data surviving yard and workshop removal | blender/maker_site.py, maker_workshop.py, queue.py | M |
| Test static mesh batches in render copies with image checks | blender/queue.py, build.py | L |
| Reuse unchanged soil tiles without coarsening the simulation | blender/soil.py, soil_draw.py | L |
| Limit rain geometry for preview and skip idle trail cleanup | blender/weather_fx.py, xview_trails.py | M |
| Check water state once per unchanged camera and sea | blender/underwater.py | S |
