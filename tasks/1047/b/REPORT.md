# 1047b · Life and birds

**CORE STANDS** · [Contract for c and d](CORE.md) · [Four films](../../1047_page/b/README.md) · [Progress and pictures](PROGRESS.md) · [Photo, drawing and film references](REFERENCES.md)

**Meant to reach** &nbsp; Put birds in an outdoor shot while keeping the machine clear.

**Reached** &nbsp; All four requested ten-second films. The five kinds share one control, a repeatable motion table and two levels of detail. Life starts off.

**Not part of it** &nbsp; Plants, sea life and farms are 1047a, c and d. No animals in Client view, lifting plans or the 3D web page.

**Next** &nbsp; Owner's look, then lead review. Check the four-metre view, the alarm and how much movement feels right. No queue, merge, CI run or main change by this worker.

## What works

* Branch `task/1047b-birds` from main `c80ccb751`. Shared interface pushed first, then flying gulls and CORE STANDS in `9b167781b`. Kinds are discovered from their files. Blender builds the table and picks poses by Scene Time. No Life playback handler.
* **5 Scene & Render > Life** has How much, Start number, the list, Add life and Remove life. Build reads the camera, vehicle, model, load, rigging and cable motion again. It rejects whole paths using projected and swept bounds. Birds never receive part IDs. Clash excludes them. A saved render with birds stays off lifting plans even if saved again after Remove life.
* Gulls use the app's wind, station over an edge, travel with ship translation and settle onto the drawn sea's height and slope. Gulls, cormorants, crows and pigeons can sit, look round, startle and return. Walks need room. Cormorants spread their wings. Geese hold an uneven V. Flight feathers, bent legs, toes, eyes and bills build on our 0806 work. The rates outside the 0806 study are estimates.
* On the public detailed deck and quay the reader found 99 and 108 possible perches before path checks. The final choice depends on camera, amount, number and exclusions. The reader samples flat areas and checks foot support. It may miss small or sloping ledges. Fixed STEP parts are candidates. Moving parts are obstacles. Grouping fixed obstacles can reject usable space.

## Looking at movement

The independent read-only reviewer (`review`) compared both rounds against real film and photos. I made the changes. No merge or rework after a merge. [References](REFERENCES.md) include over 25 views per kind, including drawings. The Sylt film was an extra formation check after drawing. It does not identify the birds as Canada geese.

| Study | First finding and change | Second look |
|---|---|---|
| Ship | Gulls showed through bridge railings. Moved the crossings into clear sky. | Passed. No mast overlap. |
| Quay | Abrupt landing. Raised the wrists, eased into the crouch and folded the wings. | Passed. Four landings at 6.2–9 s. One bird briefly lines up with a bollard. |
| Yard | A crow overlapped the track. Walks matched and shadows were missing. Used three birds, staggered strides and rendered the contact area. | Passed. The shaded bird reads mostly in silhouette. |
| Geese | The V looked rigid. Staggered spacing and small corrections along each arm. | Passed. The high crossing stays on course. |

All are H.264, 768 × 432, 240 frames at 24 fps. These are staged motion studies using the app's public models and Life playback. Camera, bounds and perch positions were set for the shots. The ship has three directed foreground flights checked against the silhouette. Its water and hull are still. The sky shots use a static background, the yard a rendered crop and the quay whole frames. The quay is grainy. The clips do not prove wave riding or all camera and cable arrangements. Those checks use the app reader and numerical tests. Inspect the shot again after changing the scene.

Reproduce with the project's Blender Python, `tasks/1047/b/film.py WORK SHOT all`, then `bash tasks/1047/b/encode.sh WORK SHOT` for ship, quay, yard or geese. Use a fresh work folder when changing scenery.

## Cost beside the public 11,228-part topside

Linux, AMD EPYC 9V74, Blender 5.2.3 LTS. One part keyed over 240 frames. Simple sea, How much 45, 16 birds (gulls and geese). Add life took 11.56 s.

| Measure | Off | On |
|---|---:|---:|
| Frame change, best of five runs of 48 frames | 38.62 ms (25.9 fps) | 39.70 ms (25.2 fps) |
| Cycles CPU still, median of three after warm-up | 3.54 s | 3.48 s |
| Compressed project | 7.950 MB | 8.657 MB |

[Cost script](cost.py). Frame changes include scene evaluation, excluding viewport drawing. Still at 640 × 360, two samples, four threads. Two comparisons. Discarded the first because other films were rendering. The small difference in still time is within run-to-run variation. No Windows or GPU timing.

## Checks and handoff

* Life, Blender and the new tour stop passed 12 tests. Lifting picture cache, places, compatibility and tour completeness passed 24. Verified undo and redo in Blender, save and reopen, repeated Build, unchanged part list, web selection, removal, lock and plan guard. The independent reviewer also checked launch and landing heights at 24, 30 and 60 fps over 50 seeds per species.
* Local PC check passed scene.life and the reduced Heavy import and Life checks. The separate cost comparison above uses the full public model. Panel picture from the actual Life draw code in isolation on desktop Blender 4.3.2. The full add-on and playback ran under the 5.2.3 Python module.
* The function, undo-rule and guide selection passed 52 tests. The three extra search comparisons passed. The guide browser check stalled in desktop Chromium and passed separately with the matching Debian chromium-headless-shell. The guide size warning remains (37.5 MB). Verified all four video durations and every local review link.
* Local reruns fixed registration cleanup between tests, a Heavy reference in the Full function list, open-sky placement and protection of a resaved picture. Guide, tooltips, project fields, PC checks, function list and tour stop are included.
* Every task commit carries `[skip ci]`. Zero GitHub runs requested. Main and its task list left to the lead. Automatic approval review rejected the push to the separate Fresing-nl/fresing-render-clips repository. All four files are on this CAD branch. Matching copies are committed locally on branch and folder `1047b` in the clips checkout, awaiting permission to publish.
* Brief requested **GPT-6.3 Astra · High**. This session identifies itself as Codex on GPT-6. The exact picker label and effort are unavailable. High was appropriate for the geometry, motion and lifting-plan checks.
