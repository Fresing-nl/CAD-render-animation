# 0997f – Cost per picture · second AI · 29 Dec 2026

**Follow-up needed.** Beside 25,000 parts full rain more than doubled
the time per frame. Lowering the rain to a quarter saved 0.357 s but
changed the picture. The hall's time fell between two dry controls.

| 25,000 parts | Plain s | With s | Added s | Resident MiB with |
|---|---:|---:|---:|---:|
| Rain 1.0 | 0.554 | 1.220 | +0.666 | 2,067 |
| Detailed sea | 0.436 | 0.780 | +0.344 | 2,034 |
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

Separate frame 20 profiles, seconds. `blender/queue.py:3039`,
`_render_frame`, includes Blender calls at 3043 and 3051.
Full rain took 1.415, including 0.615 in Cycles render and 0.103 in
two `xview_trails.end:240` calls. SEA took 0.788 including 0.212 in
Cycles and 0.040 in four calls of `underwater._on_update:928`. SIMPLE
sea and hall took 0.769 and 0.560 in the five-frame trials.

Other scenes, scaling, memory and suggested fixes in progress.

Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for matching the controls.
