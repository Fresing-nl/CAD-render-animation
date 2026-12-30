# 0997e – Queue and exports · second AI · 29 Dec 2026

**Follow-up needed.** At 25,000 parts the first tiny frame took 20.76 s.
The next took 6.07 s. After the last, the runner reported done in about
2.77 s but stayed alive for 7.73 s in total. Every timed action exceeded
0.2 s here, even returning from Start queue.

Linux AMD EPYC 9V74, four CPU quota, 16 GiB, bpy 5.2.3 LTS, 84f01585c.
Median wall seconds of five. Some runs shared the machine. Separate medians
do not add. No Windows, GPU or full-resolution claim.

| Action | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Start queue returns | 0.029 | 0.140 | 0.278 | 1.353 |
| Start through first PNG | 7.301 | 11.580 | 20.764 | 40.919 |
| First to second PNG | 1.078 | 2.694 | 6.072 | 17.092 |
| Last PNG to done status, approx. | 0.171 | 1.121 | 2.770 | 8.985 |
| Last PNG to process exit | 1.044 | 3.292 | 7.730 | 23.286 |
| 3D page and GLB | 0.474 | 1.037 | 2.441 | 7.012 |
| Model STL | 0.273 | 2.013 | 7.692 | 65.551 |
| Lift plan PDF | 0.870 | 1.787 | 3.431 | 11.266 |

25k → 100k (4×) cost 8.5× for STL and 4.9× for starting the queue.
The other rows here grew less than 4× over that interval. From 2k to
25k, the last frame to done status also grew faster (16.2× vs 12.5×).
These ratios include varying CPU load.

## Repeat

Use the hierarchy of `tests/test_panel_cache.py::_model`, 100 parts
per assembly. One shared 70 mm cube, 100 mm pitch square grid, three
alternating heights, one ISO camera. Unique zero-padded names.

- PC store in a fresh folder. Queue a 24 fps Draft preview camera orbit.
  Time `queue.start` on that job through runner exit. As in `tests/queue_small.py`,
  set scale 0.1 and piece 1–2 before spawning. Cycles CPU, 96 × 54.
  Observe final PNGs every 15 ms. Compare second PNG mtime to status.json
  finished for the earlier endpoint. Check two readable images, DONE and MP4.
- `web3d.export`, LIVE light, 1024, compressed with page. Check HTML and
  `core.web3d.problems` on GLB. `fresing.export_mesh`, MODEL, STL, MM,
  check 12 triangles per part. For PDF add the grid 100 m away to
  `test_lifting_plan_app.lift`. `lifting_plan.write_pdf` A3, current pose,
  no last picture. PDFium opened two pages each time.

## Profiles and trials at 25,000

Separate cProfile runs. Trial times are medians of five on throwaway scenes.

- **STL.** 12.5× as many parts from 2k to 25k took 28× as long.
  `ops_export_mesh.py:437` cleanup spent 3.01 of 8.75 profiled seconds
  in `batch_remove`, writing only 0.12 s. One temporary mesh for the whole
  STL instead of 250 at `_groups:307` took 4.094 s vs 7.692, byte-identical.
- **PDF.** `lifting_zones.py:349` walked the unchanged scene ten times
  through `fingerprint:514`. One fresh scan per write using `live_look` in
  background mode cut 3.690 to 0.972 s. All five decompressed page stream
  comparisons matched. Never defer a clearance check or reuse a stale one.
  Invalidate on a changed pose, geometry, visibility, load or frame.
- **3D page.** Two calls of `build.world_bounds:820` cost 0.395 s.
  Giving `cameras._model_middle:678` the known centre during
  `web3d.view_of:2836` cut 2.216 to 1.979 s. GLB and HTML matched byte
  for byte. Only reuse if camera and page include exactly the same parts.

- **First frame and gap.** The child profile put 11.15 s in two
  `queue.py:3039` frame calls, 2.61 s in `film_stamp.py:455` and 1.96 s
  in `animation.py:2654`. The two actual Cycles render calls together used
  3.16 s of those 11.15 s. For a fixed-set trial, join each 100 boxes in a
  single mesh at their existing positions. Same 300,000 triangles, 250 parts.
  Start to first PNG fell to 8.246 s, the gap to 1.091 s and exit after
  the last to 0.730 s. Only for groups that never move or hide separately.
- **After the last picture.** `queue.py:3546` spent 2.43 s encoding.
  Passing the same two PNGs to `encode_mp4` took 1.803 s with the large
  scene loaded, 0.004 s in an empty Blender. A new process has a start
  cost. Test a warm encoder separately and preserve output verification.

## Memory

Median resident MiB after export and collection, by increasing size. STL
493 / 754 / 1,253 / 3,703. Web 594 / 832 / 1,351 / 3,752. PDF 707 / 950 /
1,415 / 3,867 including its crane fixture. The 100k series ended at 3,790
MiB with no objects after reset (one reading). Within five 100k exports
RSS rose 9 / 5 / 11 MiB respectively. Scene object and mesh counts stayed
fixed within each series. Retention observed, continuing leak unproved.

Queue parent RSS at launch and after exit was 497 / 758 / 1,235 / 3,561
MiB. Child peak samples were 993 / 1,417 / 2,209 / 6,438 MiB. The child
exited in all 20 runs. Do not sum RSS to estimate unique memory.

## Limits

Static boxes, CPU, background mode. Start means the queue call with the
job ready. No UI, browser performance, customer-size frames, animated
mechanisms, per-part STL files, OBJ, or changing clearance during PDF
writing tested. Trials isolate costs. Merging may alter object-specific
shading or selection. No code change.

Codex (GPT-6). Brief requests GPT-6.3 Astra · High. Exact picker and effort
unavailable here. High is appropriate for the subprocess measurements.

## Fix rows

| Title | Files | Size |
|---|---|---|
| Batch only fixed parts in render copies | blender/queue.py, film_stamp.py | L |
| Bound temporary mesh count for single-file STL | blender/ops_export_mesh.py | M |
| Share one up-to-date scene scan per static sheet | blender/lifting_plan.py, lifting_zones.py | M |
| Test encoding independently of the model | blender/queue.py, queue_runner.py | M |
| Reuse the page bounds for matching camera targets | blender/web3d.py, cameras.py | S |
