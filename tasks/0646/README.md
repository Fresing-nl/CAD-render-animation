# 0646 – the water at the edge: scripts and measurements

Everything runs with the venv's Blender module (`~/venv/bin/python`), on the app's own code as it is on `main` – the
prototypes patch the app's sea at run time; no file of `fresing_render/` is changed.

| File | What |
| --- | --- |
| `scenes.py` | The scenes: the test crane on the app's Quay / Vessel deck / Sea backgrounds, an invented monopile with a transition piece and boat landings, an invented 1:12 sand beach of plain shapes; the cameras per view. |
| `proto.py` | The prototypes, put into the built scene: `wet` (wet band from the Spec's rows at the part's point), `foam` (edge foam by distance to parts that go down through the water, Geometry Nodes), `foamao` (the same by occlusion, for comparison), `nohullfoam` (today's hull-foam strip hidden), `reflect` (mirrored rows at the quay wall), `shore` (depth by rays, taper, see-through, surf, run-up, wet sand), `light_off / cycles / mnee / spec` (the light in shallow water). |
| `proto_rows.py` | The 40 short rows (0.3–2 m) from the Spec's own spectrum tail, for the light pattern (no Blender). |
| `light_mean.py` | The light pattern's mean and spread by depth, per ocean type (the table in `FINDINGS.md`'s finding 6). |
| `render.py` | One render (or a clip's frames) with or without prototypes; prints and appends one line to `results.jsonl`. |
| `playback.py` | A frame change without a render (the sea's Geometry Nodes worked out again); `playback.jsonl`. |
| `batch.sh`, `clips.sh`, `extras.sh`, `extras2.sh` | Every still, the clips (today + prototype side by side), the cost of each piece on its own (two renders each, nothing else running), the light (16-row) waterline cases. |
| `make_page.py`, `page_text.py`, `page_frame.py` | The pick page `tasks/0646_page/` (page frame copied from task 0597). |
| `check_page.js` | Checks the pick page at 1280 and 390 px in Chromium (no sideways scroll, no broken picture, no script error, the Copy line follows the radios): `node tasks/0646/check_page.js <shots folder>`. |
| `FINDINGS.md` | What real water does at an edge, with sources; Blender's manual on caustics. |
| `results.jsonl`, `playback.jsonl` | The measurements (one line per render; the last line per picture counts). |

The renders themselves (`out/`, 1920 × 1080) are not committed; the page keeps them at 80 % JPEG quality.
