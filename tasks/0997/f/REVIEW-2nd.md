# 0997f – Cost per picture · second AI · 29 Dec 2026

Detailed SEA took 0.780 s against SKY at 0.436 s with the same camera.
That adds 0.344 s. Frame 20 took 0.788 s of which 0.212 in Cycles render
and 0.040 in four calls to `underwater._on_update` (line 928).

**First measurement.** Even before adding scenery the wide SKY view takes
0.436 s per picture beside 25,000 parts. Resident memory stayed at 1,853 MiB
from frame 15 through 19. A separate profile on frame 20 took 0.462 s,
0.106 in Cycles render. Most time was inside the queue's call into Blender
(`blender/queue.py:3039`, `_render_frame`).

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, 34385a88d.
One shared 70 mm cube mesh, one object per part, square grid at 100 mm
spacing, three heights, 100 children per assembly. Camera at (24, −67, 52) m
looking at zero, 25 mm. Cycles CPU, four threads, 96 × 54, one sample,
no denoising, persistent data. Warm frame 14 then median wall seconds of
15–19 including frame change, render, PNG write, check and rename.
Scene construction and first picture excluded. Scene comparisons in progress.

Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for matching the controls.
