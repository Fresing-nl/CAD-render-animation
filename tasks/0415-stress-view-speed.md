# 0415 – Study: the Stress model's view speed (findings + measurements, prototypes on the branch only)

> **Lead 30 Nov:** V1 → 0435 · V2 → 0381a (paste line 29 Nov 00:5x) · V3 → 0423 · the 0341 / 0381b notes in their
> briefs (0341, 0342). Prototypes stay on branch `task/0415-study-view-speed`.

**Who:** worker · **Status:** done – findings (29–30 Nov) · **Branch:** `task/0415-study-view-speed` (never merged; every push
`[skip ci]`)
**Started by:** lead, 29 Nov 2026 · **Model:** Opus · effort High
**Area:** none on `main` – prototypes only on your branch. Measure on the **newest `v0.2.*` tag** and on **0381a's
branch** (`task/0381a-hide-viewport` – or on `main` once it has merged; say which).

## Goal

The owner's Stress run (25 Nov, 0.2.257, his PC: Ryzen 9 9900X, RTX 3090) showed **Solid view 1.13 pictures/s** on the
Stress model (0315, `tools/make_test_stress.py`: 11,228 parts, 1,995 unique; 13.9 M → 4.1 M triangles at Normal
after 0325). Orbiting a big machine at about one picture a second is the first thing a CAD engineer notices. Find out
**where each frame's time goes** and what would make it several times faster, with numbers.

## What to find out

1. **Where the time goes** in a Solid-view redraw of the Stress model: Blender's draw (objects, batches, triangles,
   overlays such as outlines / wire / selection), the app's own draw handlers (`draw_handler_add` anywhere in
   `fresing_render/blender/`), `depsgraph_update_post` / `frame_change_*` handlers, the side panel and left panel
   redraws, the top bar. Use `wm.redraw_timer`, the app's own timing helpers and Python profiling; say which part is
   CPU (counts per object) and which is GPU (triangles).
2. **The web machine has no graphics card** (software drawing): its absolute numbers are not the owner's. Measure what
   scales the same way on any PC (object count, batch count, handler ms, draw calls per frame) and estimate the RTX 3090
   number with the reasoning shown. Write a **PC-check line** (spec only – no code on `main`) the owner can run on his PC
   to confirm: what it measures and how long it takes.
3. **What helps, measured on the branch:** hidden / left-out parts with `hide_viewport` (0381a), one object per rigid
   body / sub-assembly (0381's prototypes on `claude/cad-render-animation-0381-7028s9`, `tasks/0381/` – reuse them),
   bolts as instances (0381b), Blender's simplify / overlay settings in Solid view, a lighter Solid look while orbiting
   (bounds or decimated LOD while the view moves, full detail when it stops), the app's handlers skipped while the view
   moves. One row each: pictures/s before / after, what it costs (memory, set-up time, look), what it could break.
4. Check **0326's drag-step** and **0381's numbers** stay true where your proposals touch the same objects.

## Report

An **"In short (for the owner)"** list (what makes Solid view faster, how much, and what he would see). A table of where
the time goes; a ranked table of fixes with numbers; proposed **build tasks** by lane with model · effort, and which of
them fold into **0381a / 0341 / 0381b** instead of a new task (say so – 0341 waits for 0342, 0340 starts Monday and holds
`build.py`). Pictures only of invented models.

## Done when

- [ ] Time split per redraw measured on the tag and on 0381a; fixes measured on the branch
- [ ] PC-check line spec for the owner; ranked proposals with the tasks they fold into
- [ ] Report filled in, pushed with `[skip ci]`; TASKS.md row "done – findings"

**Running beside it (29 Nov 23:2x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) – holds the version claim (0.2.295) ·
**0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`,
`surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`)
– done, waits for the claim · **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – done, waits for the claim · **0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done,
waits for the claim · **0399** small follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`, `tools/make_test_mill.py`
+ the test-mill STEPs, `tools/machine_parts.py`) · **0359** assets P6 (`assets.py`, `ops_assets.py`, `ui_assets.py`,
`assets_looks.py`) · **0408** cable-lay sea side (`core/catenary.py`, `paths_sea.py`, `paths.py`, `core/paths.py`,
`core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`, `paths.py` drum entry) · **0410** picker names
(`ui_material_picker.py`) · **0411** hunt 10 (no code; branch `claude/charming-darwin-uzpcg4`) · **0412** Lifting L7 (new
`lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a** old-project
cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`;
`handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house re-pin (`tests/data/house/`, the example house,
the tour's house stop) · waiting: **0397 → 0401** Sea S0 / S1 (`surroundings.py`, `core/sea.py`) after 0381a, **0358**
assets P4 (`installer/`, `tools/build_release.py`, `tools/release_tools.py`) after 0400. **Monday 30 Nov: 0340** (import +
looks: `importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup), then 0342 → 0341 → 0345.
Research beside each other (no code on `main`): **0414** open-points re-check · **0415** Stress view speed · **0416**
baseline readiness · **0417** next Blender version.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Opus, effort High), 29–30 Nov 2026. Findings only: no app code, no test run.
Branch `task/0415-study-view-speed` (never merged; prototypes and raw numbers in `tasks/0415/`, see its README).

### In short (for the owner)

1. **The PC check's "Solid view 1.13 pictures/s" is not the speed of turning the view.** The line makes a full F12
   render with the Solid look (Workbench) for every picture: Blender builds a fresh render copy of all 11,500 objects,
   makes every shape's drawing data again and draws it 8 times for smoothing. On your graphics card that set-up is
   ~0.8 s of each 0.88 s. Turning the view with the mouse does none of it: the drawing data stays, only the view
   changes. Measured here: a render as the line makes it 7.9 s, a turned view 0.77–0.79 s (on this machine the graphics
   card is simulated by the processor, so both are slow – the *ratio* is the point).
2. **Expected on your PC (not measured): turning the Stress view at about 25–50 pictures a second**, not 1. Your run
   was also before 0325 (13.9 M triangles; now 4.1 M). A new PC-check line (below) will measure the real thing on your
   PC – that is the first build task. Quick check by hand: open the Stress project, hold the middle mouse button and
   turn the model – it should feel smooth, not jump once a second.
3. **What a turned picture costs on a PC with a good graphics card is the number of objects** (Blender's own work per
   object, on the processor), not the triangles: per picture ~1.2 µs for a part that shares its shape with others,
   ~4 µs for a part with its own shape, 0.3 µs for an *instance* (measured here, Blender alone). So the fixes already
   planned make the view faster too: **0341** (one object per sub-assembly: 11,229 → 339 objects, expected 3–4 x more
   pictures a second on your PC) and **0381b** (bolts as instances, expected ~1.3–1.5 x; every repeated part as instances
   ~1.7–2.5 x, and 23 % less memory).
4. **Not worth building:** a "lighter look while turning" (bounding boxes or decimated parts while the view moves) –
   it helps a weak graphics card or a PC without one (−50 % to −74 % here), but on your RTX 3090 the triangles are only
   a few ms, the per-object work stays, and switching 4,600 small parts takes 0.1–2.8 s each way. Outlines and overlays
   off: ≤ 5 %. The app's own code while you turn the view: **nothing runs** (0 scene updates, side and left panel not
   redrawn, 0.4 ms of Python per picture).
5. **Two small faults found on the way:** (a) **0381a's Hide** of the 4,876 bolts takes 16 s instead of 5 s – 8.6 s of it
   is one line asking every hidden part for its children (Blender then searches all 11,558 objects each time). Fix
   before 0381a merges. (b) **The left panel's top card costs 15–19 ms per redraw** on the Stress model: it searches all
   objects for a house on every draw (not while turning or dragging; when the mouse moves over the panel).

### Where an orbit picture's time goes (tag v0.2.294, Stress model at Normal, Solid view, 3D view 1374 x 925)

| Part | Measured here (4-core Xeon 2.1 GHz, software drawing) | How measured | Expected on the owner's PC (RTX 3090, Ryzen 9 9900X) |
| --- | --- | --- | --- |
| **One orbit picture, total** | **770–790 ms** (Python-turned view, 3 runs); **1.17 pictures/s, 853 ms** median with a simulated middle-mouse orbit | `orbitpy`, `orbit` | **20–40 ms (25–50 pictures/s)** – expectation |
| Triangles (4.14 M) in the graphics driver | ~730 ms: the same triangles in 10 objects (0341's joined form) 732 ms; decimated to 25 % (1.03 M) 395 ms | forms `rigid_joined`, `lod25` | 2–8 ms on the card (each triangle drawn 1–2 x; 1–3 billion small triangles/s) |
| Objects (11,229 parts, 1,996 shapes) – Blender's own work per object + driver calls | 40–55 ms (full model − joined form); the series: **1.2 µs** per object sharing a mesh, **4.1 µs** per object with its own mesh, **0.3 µs** per instance (after the triangles' share) | `s10_scale.py` 1 … 23,000 boxes; profile: Blender ~55 % of the main thread at 11,500 boxes | 15–35 ms (a faster core, a lighter driver per call) – **the main cost on a good card** |
| Overlays (grid, outline, axes, gizmos) | ~40 ms (overlays off 731 ms); outline off: no change; per object only ~0.4 µs | `overlays`, `s10` `nooverlay` / `nooutline` | < 1 ms (full-screen passes, cheap on a card) |
| The app's draw handlers (Python inside a 3D-view redraw) | **0.36–0.46 ms** | cProfile around the orbit pictures | < 0.5 ms |
| Scene updates (`depsgraph_update_post`) and frame handlers while orbiting | **0** in 40 mouse moves | handler counter during `orbit` | 0 |
| Side panel, left panel, top bar while orbiting | **not redrawn** (1 header draw in 40 moves) | draw-handler counters on UI / TOOLS / HEADER | 0 |
| Left panel when it does redraw | **15–19 ms** of Python per redraw (`house_import.root()` walks all objects via `ui_top.draw` → `workspaces.hidden_in_use` → `used_functions` → `has_house`) | `regions` + cProfile | ~7–12 ms |
| Side panel (UI) / headers / timeline redraw | 0.3 / 0.8–1.9 / 0.9 ms | `regions` | – |

Profile of the orbit picture (60 gdb stacks of the main thread, `results/r_tag_pmp2.json.libs.txt`): 95 % in the
software graphics driver (its own code 38 %, its JIT shader code 32 %, waiting for its raster threads 25 %), Blender's
own code < 5 %. With the 11,229 parts as small boxes (`r_boxes_pmp`): the driver's full-screen passes dominate; Blender
~10 % (~20 ms). Blender alone with 11,500 boxes each its own mesh, small window (`s10_loop`): Blender ~55 %. A still
view is cheap once its smoothing has settled (92 ms here – only the overlays are drawn again); every *changed* picture
draws everything (580–790 ms here).

**The PC check's line `stress.solid` as it is** (`results/r_tag_render.json`): 1920 x 1080 Workbench render,
**7.8–8.1 s per picture**; smoothing off 2.2–2.6 s; smoothing off at 10 % size 2.0–2.3 s. So each picture = **~2.2 s
set-up** (a new render scene of all objects + every GPU batch made again; profile `r_render_pmp`: half Blender, half the
driver uploading 4.1 M triangles) **+ 8 smoothing passes x ~0.7 s** (each a full draw of the triangles). On a graphics
card the 8 passes are a few ms each, so the owner's 0.88 s (0.2.257, 13.9 M triangles) was ~0.8 s of set-up – which
grows with the triangles: expected ~0.3–0.5 s now (4.1 M), i.e. ~2–3 "pictures/s" in that line. Expectation.

**Estimate for the RTX 3090, the reasoning:** what scales the same on any PC is (a) the object count and Blender's work
per object (processor: here 1.2–4.1 µs; his Zen 5 core at up to 5.6 GHz is ~1.5–2.5 x this Xeon's – 0326 expected
1.5 x for the drag step, not yet confirmed by his run), (b) the triangles, which on a graphics card cost ~1000 x less
than in software, (c) the app's handlers (0 while orbiting). 40–55 ms of object work here → 15–35 ms there; 4.1 M
triangles → 2–8 ms; overlays < 1 ms → **20–40 ms per picture**. Not measured: the PC-check line below confirms it.

### What helps – one row each (measured here; the drag step = 0326's, Blender as a module)

| Fix | Orbit picture here (base 770–790 ms) | Expected on his PC | Drag step (base 14–15 ms) | Costs | Could break / note |
| --- | --- | --- | --- | --- | --- |
| **One object per rigid body, joined** (0381's `rigid_joined` = 0341's form; 339 objects) | 732 ms (−7 %: here triangles rule) | objects 15–35 → ~1 ms: **~3–4 x** more pictures/s (card-bound, ~5–10 ms) | 0.6 ms (0381) | file 92.8 MB (5.5 x); RAM 1,576 MB vs 1,788 | per-part functions (0381's table) – 0341's scope |
| **Every repeated part as instances** (0381 `repeated_gn`; 2,642 objects + 8,600 instances) | 748 ms | objects about halved or better: **~1.7–2.5 x** | 5.4 ms (0381) | RAM **1,372 MB (−23 %)** | picking / looks per part through the instance (0381 s6: works) |
| **Bolts as instances** (0381b: `fasteners_gn`, 6,977 objects) | 767 ms | objects −30 %: **~1.3–1.5 x** | 12.8 ms (0381) | RAM 1,566 MB (−12 %) | as 0381b plans |
| **Hide what you don't need** (half the parts hidden) | 468 ms with the eye (today), 463 ms disabled (0381a) – the same | about the share hidden (~−45 % for half) | eye 13.5 · **0381a 8.3–8.8 ms** | nothing | 0381a's gain is the drag; drawing skips eye-hidden parts already |
| **Bolts hidden by the app's Hide** | tag 648 ms · 0381a 671 ms | ~−35 % (objects) | tag 13.5 · **0381a 8.3–8.8** | **0381a's Hide 15.9–16.3 s vs 5.0–5.6 s on the tag** | fix `ob.children` (below) |
| Decimated shapes, 25 % of the triangles (`lod25`, = a coarser Detail) | **395 ms (−50 %)** | a few ms (triangles are cheap there) | 13.8 ms (no change) | coarser round parts | helps a weak card / no card; the import's Draft detail is that option already |
| All parts drawn as bounds (`display_type`) | 202 ms (−74 %) | ~0 (per-object work stays) | 14.9–16.8 (no change) | looks like boxes; switch 0.1 s | not a look for a CAD engineer |
| Parts < 50 mm (4,632) as bounds / not drawn | 694 / 681 ms (−11 %) | ~0 / ~−35 % | – | switch 0.1 s / 2.8 s each way | "while moving" costs more than it saves |
| Overlays off / outline off / all selected | 731 / 773 / 1,031 ms (still view) | < 1 ms either way | – | – | no task |
| The app's handlers skipped while the view moves | nothing runs (0 updates, 0.4 ms Python) | – | – | – | no task |

0326 and 0381 checked where these touch the same objects: the drag step is 14.0–15.4 ms on the tag and on 0381a with
everything shown (0326: 16.4–21.3 ms at 0.2.262; 0381: 21.7–29.5 ms on a noisier run), **8.3–8.8 ms on 0381a with the
fasteners hidden** (0381a's own report: 9.3 ms) – bounds and decimated shapes change nothing there. Setting a joint from
a timer (as a slider does) redraws only the 3D view (20 of 20 steps; side and left panel 0): the panels add nothing to
the drag.

### PC-check line for the owner (spec only – no code on `main`)

`stress.orbit` – **"Stress model: turning the 3D view"** (Stress mode, `requires=("stress.import_normal",)`), next to
`stress.solid`:
- The PC check runs in the background (no window), so the line **saves the imported project** to its work folder and
  **starts a second Blender with a window** (the same program, `--app-template fresing_render`, `FRESING_NO_WELCOME=1`,
  `FRESING_NO_USAGE=1`, window 1920 x 1080 at 0,0) with that project and a small script `pccheck/orbit_child.py`, waits
  up to 3 min for its answer file (JSON) and closes it if it hangs.
- The child, once its window was drawn (a draw handler) and 2 s later: Solid view as the app sets it, the whole model
  in view (`view3d.view_all`); 3 warm-up pictures (the drawing data is made then – timed as "first picture"); then
  **60 pictures, each with the view turned 3°** (`region_3d.view_rotation`) and the 3D view drawn
  (`wm.redraw_timer(type="DRAW")`, plus one pixel read back in a POST_PIXEL draw handler so the card has finished – never
  `DRAW_SWAP`, which waits for the screen's refresh and would stop at 60 or 144 a second); median and slowest-10 % ms;
  then 20 pictures with overlays off; a still redraw; writes objects, triangles, `gpu.platform.renderer_get()`, the
  backend (OpenGL / Vulkan), the numbers.
- Metrics: **"turning" pictures/s** (median), "per picture" ms, "first picture" s. Limit: about 15 pictures/s
  (slow below); `gpu_optional`: on a PC without a card (GitHub) it runs 10 pictures, reports them and gives no mark.
- `what` = "The 3D view turned 60 times by 3° round the whole Stress model, each picture drawn as the mouse would",
  `shows` = "How smoothly the 3D view turns a model of 11,000 parts on this PC", `not_shown` = "The screen's own
  refresh; F12 renders (see the Solid view line)".
- **Time:** on his PC ~30 s (start + open ~10–20 s, first picture a few s, 80 pictures < 5 s – expectation); on this web
  machine ~90 s with 10 + 10 pictures.
- **Also:** `stress.solid`'s metric "turning" renamed to **"F12 pictures/s (Workbench render)"** and its `what` / `shows`
  saying it times renders, so nobody reads it as the view's speed again.

### Proposed build tasks

| # | What | Lane / files | Model · effort | Fold into |
| --- | --- | --- | --- | --- |
| **V1** | `stress.orbit` line (spec above) + `stress.solid` relabelled; `MIN_LINES_*` as the check counts lines | PC check lane: `pccheck/stress.py` (after 0398 and 0381a, which hold it), new `pccheck/orbit_child.py` | Opus · Medium (a windowed child on Windows) | new task – do it first: it says whether anything else is needed |
| **V2** | `logic.set_visible_flags`: ask for decal children only where a part has some (one parent → children map per Hide, or a mark the decals set) – 8.6 s of 0381a's 16 s Hide for 4,876 parts | `logic.py` (0381a's) | Sonnet · Medium | **0381a** before its merge (one change + a timing test); else the first task in `logic.py` after it |
| **V3** | The left panel's top card: `house_import.has_house` from a stored mark (set at the house import, cleared when it goes) instead of walking all objects per draw – 15–19 ms per redraw on 11,558 objects | `house_import.py`, `workspaces.py` (0350a holds it) | Sonnet · Medium | after 0350a; small new task |
| – | 0341's brief: add "`stress.orbit` before / after" to its Done-when (expected ~3–4 x on his PC) | – | – | **0341** |
| – | 0381b's brief: measure `stress.orbit` too; weigh "every repeated part (≥ 4 copies) as instances" (~1.7–2.5 x view, −23 % memory, drag 5.4 ms) against bolts only (~1.3–1.5 x, 12.8 ms) | – | – | **0381b** |
| – | No task: a light look while turning, overlays, skipping the app's handlers (measured: nothing to gain on a good card) | – | – | – |

**Tested and measured:** 4-core web machine (Intel Xeon 2.1 GHz, no graphics card, llvmpipe), real Blender 5.2.3 under
xvfb with the app template and extension of **`v0.2.294`** and of **0381a's branch** (761e02da, not yet merged), each
installed in its own settings folder; Blender as a Python module for the drag steps. Stress model at Normal (4.14 M
triangles, 11,558 objects). Every number is in `tasks/0415/results/`. Runs: about 40 real-app runs, 4 variant makes; no
GitHub run (every push `[skip ci]`).

**Open points / follow-up tasks:** V1–V3 above. The RTX 3090 numbers are expectations until V1 has run on his PC. The
Vulkan backend (if 5.2 uses it on his PC) was not tried here (llvmpipe OpenGL only) – V1 records which one drew.
Not measured: EEVEE / Material preview while orbiting, a 4K screen, the first picture after opening (batches made).

**Owner's check:** turn the Stress project's view with the middle mouse button – smooth or once a second? (V1 will put a
number on it.)
