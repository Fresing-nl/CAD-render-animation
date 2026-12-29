# 0997f – Cost per picture · second AI · 29 Dec 2026

**Follow-up needed.** Beside 25,000 parts live ground added
2.421 s, mostly in Cycles. Full rain more than doubled
the time per frame. Lowering the rain to a quarter saved 0.357 s but
changed the picture. The hall's time fell between two dry controls.

| 25,000 parts | Plain s | With s | Added s | Resident MiB with |
|---|---:|---:|---:|---:|
| Live ground | 0.612 | 3.033 | +2.421 | 2,068 |
| Terrain with plants vs SKY | 0.464 | 1.367 | +0.903 | 2,569 |
| Plants vs terrain | 0.567 | 1.367 | +0.800 | 2,569 |
| One street vs terrain | 0.567 | 1.316 | +0.749 | 2,240 |
| Rain 1.0 | 0.554 | 1.220 | +0.666 | 2,067 |
| Three roads vs terrain | 0.567 | 1.061 | +0.494 | 2,238 |
| 100 trucks | 0.446 | 0.911 | +0.465 | 2,220 |
| 200 trucks | 0.446 | 0.898 | +0.452 | 2,236 |
| Asphalt yard vs terrain | 0.567 | 0.987 | +0.421 | 2,214 |
| 50 trucks | 0.446 | 0.793 | +0.347 | 2,199 |
| Detailed sea | 0.436 | 0.780 | +0.344 | 2,034 |
| One truck | 0.446 | 0.747 | +0.301 | 2,122 |
| 10 trucks | 0.446 | 0.739 | +0.293 | 2,188 |
| Terrain alone vs SKY | 0.464 | 0.567 | +0.102 | 2,012 |
| Detailed factory hall | 0.591 | 0.564 | −0.026 | 2,136 |

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, 34385a88d.
One shared 70 mm cube mesh, one object per part, square grid at 100 mm
spacing, three heights, 100 children per assembly. Cycles CPU, four
threads, 96 × 54, one sample, no denoising, persistent data.
Warm frame 14 then median wall seconds of 15–19 including frame change,
render, PNG write, check and rename. Differences use unrounded medians.
Scene construction and first picture excluded. All totals exceed 0.2 s.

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
6 boulders, 116 stones and the grass layer. One street timed slower
than all three. Order or load may affect the later comparisons, so
these are differences from the initial terrain run.

For live ground use the same animated `tests/data/test_soil.step`, 2 s
at 25 fps, with and without `soil_example.add_parts`. Bake again and run
`soil.prepare` before timing. Put the grid 20 m to the side and camera
at (6, −14, 8). At frame 20, 41 tiles, 0.82 m deep and 0.719 m³ dug.

For trucks, `vehicle_sets.put` with the same `truck_town` sample,
AUTO detail, no separate lamps. Ten columns from (−72, −18), 16 m
apart, rows 4 m apart towards −Y. Camera (10, −173, 135) aimed at
(0, −31, 0). Forcing FAR on 200 took 0.884 s, only 0.013 s faster.
Pixels matched at this distance. Counts alone predict the time poorly.

Separate frame 20 profiles, seconds. `blender/queue.py:3039`,
`_render_frame`, includes Blender calls at 3043 and 3051.
Live ground took 3.042 of which 2.479 in Cycles vs 0.147 without.
Three calls to `soil._on_frame:1867` took 0.029 together.
Full rain took 1.415, including 0.615 in Cycles render and 0.103 in
two `xview_trails.end:240` calls. SEA took 0.788 including 0.212 in
Cycles and 0.040 in four calls of `underwater._on_update:928`. SIMPLE
sea and hall took 0.769 and 0.560 in the five-frame trials.

Scaling, repeat checks, memory and suggested fixes in progress.

Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for matching the controls.
