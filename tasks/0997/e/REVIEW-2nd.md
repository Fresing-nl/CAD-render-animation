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
| Start queue returns | 0.029 | 0.140 | 0.278 | pending |
| Start through first PNG | 7.301 | 11.580 | 20.764 | pending |
| First to second PNG | 1.078 | 2.694 | 6.072 | pending |
| Last PNG to done status, approx. | 0.171 | 1.121 | 2.770 | pending |
| Last PNG to process exit | 1.044 | 3.292 | 7.730 | pending |
| 3D page and GLB | 0.474 | 1.037 | 2.441 | pending |
| Model STL | 0.273 | 2.013 | 7.692 | pending |
| Lift plan PDF | 0.870 | 1.787 | 3.431 | pending |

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

100k runs and queue profile in progress.
