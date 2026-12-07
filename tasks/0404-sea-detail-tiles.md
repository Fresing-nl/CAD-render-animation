# 0404 – Sea S4: the finer sea – FFT detail tiles, Low / Medium / High, white caps from the squeezed water

**Who:** worker · **Status:** running (7 Dec; 0401 S1 merged .332, 0402 S2 merged .360) · **Branch:**
`ccr-4de9444c-pql88b` (the web session's branch)
**Started by:** lead, 7 Dec 2026 00:5x (study 0396 picked 29 Nov 22:07; S4 ★) · **Model:** Opus · effort High
**Area:** `fresing_render/core/sea.py` (the one description: the tiles are made from the same `Spec`), a new
`fresing_render/core/sea_detail.py` (NumPy, no Blender: the FFT tiles, the squeeze / Jacobian, the loop), the water and
foam parts of `fresing_render/blender/surroundings.py` (`_wake_shader`, the water material / GN that reads the tiles),
`sea_settings.py`, `ui_sea.py`, `ops_sea.py`, `core/sea_types.py` (the two `later=` controls), `props.py` (additions to
`FRSea` only, at the end), new tests; PC-check / tour / guide lines.
**Not:** the 3D page (no FFT on the page – 0396 pick "page SINES_DETAIL" = the page's own detail loop is S7's, later);
`refresh_view_cuts` and its call (0350c removes them now – merge `main` when it lands); vessel motion / cables (S3, 0403);
the camera-following sea + curved horizon (S5, 0405); one bigger wave (S6); `web3d*.py` (0516's).

## The owner's picks (29 Nov 2026 22:07 – `tasks/0396-study-sea-round-2.md`, "Owner's picks")

- **method MIX** (the sines of S1 + FFT detail tiles), **levels LOW, MEDIUM, HIGH**; controls `foam_fade` and `quality`
  in "More" (both exist on `scene.fresing.sea` today, drawn greyed "(later)" with `later="comes with the finer sea (task
  0404)"` in `core/sea_types.py` – you switch them on).
- His notes, word for word: **"High only with 30 s loop + DWAA (measure size first), baked in the cache folder not the
  project, per shot, size warning before baking"**; "S1 keeps today's wake / Kelvin / bow wave / jets working on the new
  sea".
- The row: **white caps from the squeezed water** (Jacobian foam); **the wake's foam fades like the new foam**.

## What 0396 measured (web machine, 4 cores; section D of its report – re-measure, don't trust)

- Mix (35 sines + 2 FFT tiles) 16.9 ms a frame on 78,337 camera-ring points vs 28 sines 17.2 ms; FFT only (3 tiles)
  4.7 ms. Cycles / EEVEE times about today's.
- Bake (one core, NumPy + Blender's EXR writer, RGBA half): **Low 128², 20 s loop: 5 s, 100 MB · Medium 256², 30 s:
  24 s, 580 MB (ZIP) / 52 s, 370 MB (DWAA) · High 512², 60 s: 174 s, 4.5 GB** – so the owner's High = 512² with a **30 s
  loop and DWAA**: measure its size and time first and put the numbers in the report before you build the UI around it.
- The mix's tiles hold ~5 % of the height (the sines keep Hs / Tp within 5 % – S1's check must stay green); repeat seen
  one tile away −0.03 correlation.
- Rules kept from 0396: `core/sea.py` stays the one place (rows carry ω; the tiles are made from the same Spec and read
  back by the same bilinear rule – 0312 / S3 will read heights through it); **scripts-off safe** (simple-expression time,
  image sequences, no Python at playback); **bakes are a cache, never saved in the project** (0352 / CLAUDE.md 6 "keep
  saved data small": rebuilt, never upgraded); **Calm / Rough / From the wind stay exactly today's until a type is
  picked**; prototype code on `task/0396-study-sea-round-2` (`tasks/0396/sea2.py`, `lod.py`, `measure_methods.py`) –
  read it, re-write it properly (it had a current bug the study fixed – keep the fix).

## Do

1. **Findings first (≤ 1 h, pushed):** High 512² · 30 s · DWAA – size and bake time on the web machine for North Sea and
   Severe storm; Medium the same. If High is over ~2 GB per shot, say so in the report and propose (a) 384² or (b) one
   tile instead of two – then go on with Low / Medium and High as measured (the size warning says the real number).
2. `core/sea_detail.py`: the FFT tiles from a `Spec` (the wind sea's short waves the sines leave out), periodic in time
   (the loop length per level), the squeeze (Jacobian) per texel for foam, written as half-float EXR image sequences
   (DWAA for High; Medium ZIP or DWAA – pick by size / look and say why). Low = **no bake**: today's sines + the shader's
   ripples.
3. **Where the bake lives:** the app's cache folder (as the import cache: `ops_import.cache_root()` – reuse it or a
   sibling `…/cache/sea/`), one folder **per project + shot** (saved scene / camera view); the project stores only the
   choice (level, loop) and a key (spec hash) – never the images. A missing / stale bake → the sea draws as Low and the
   Sea panel says "Fine sea not made for this shot – Make it (~N MB, ~N s)". **Size warning before baking** with the
   number; never bake by itself on open or on a value change.
4. **Foam:** white caps from the squeeze (tile foam) mixed with S1's foam field so the look of Calm / Rough / From the
   wind does not change at Low; `foam_fade` (s) drives how long the tile foam stays; the wake's foam (`_wake_shader`,
   ~line 1752) fades with the same rule.
5. **Old projects / defaults:** `quality` already defaults to MEDIUM on `FRSea` – a project made before 0404 must not
   change its look: until a bake exists for the shot it draws as today (Low). A new field goes at the end of `FRSea`
   with its default = today's look; `tests/data/compat/fields.json` updated.
6. **Big-model rule:** nothing here touches model parts. Measure on the stress model (11,228 parts) with a Detailed sea:
   ms a frame Low vs Medium (0396: Detailed Rough 26.9 ms, mostly not the waves) and Cycles / EEVEE still time; report
   before / after. Render time ≤ 1.3 × today's at Medium unless you say why.
7. Tests: the tiles' Hs within 5 % of the Spec's short-wave part, the loop seamless (first frame = frame after the last),
   scripts off → the sea still moves, the project file has no image data after a bake + save, a stale bake is not used,
   the old-project case draws as today. Pictures for the report (not for an OK): North Sea and Storm at Low / Medium /
   High, close (8 m) and mid (40 m) camera, 2560 px + 100 % crops in `tasks/img/0404_*`.
8. A PC-check line (`scene.sea_detail`: bake Medium for the demo shot, time + size), a tour stop at the sea stop if
   `tour.py` is free, the guide's Sea section (Quality, Foam fade, Make the fine sea, where the cache lives and how to
   clear it), function-list entries with `since=`.

## Done when

- [ ] findings (step 1) pushed first; then the build
- [ ] tests above; lane runs green; one `[full run]` green; version claim; merged; released
- [ ] report with numbers, the pictures listed, and an **"Owner's check"** line (Sea > More > Quality Medium → Make the
      fine sea for a shot; size shown first; Final render close to the hull; RTX 3090 time per frame)
- [ ] TASKS.md: this row done; next in the lane: 0405 (S5) or 0403 (S3) – the lead briefs

**Running beside it now (lead 7 Dec 00:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging / green: **0526** (holds the claim: `material_picker.py`, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`,
  `ui.py`) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – retaking pictures with bigger node pictures, then the claim
- in their full runs: **0476a** (new `part_show` files; `joint_show.py`, `lock.py`, `prefs.py`, `ui_settings.py`) ·
  **0516** (`queue.py`, `core/queue_store.py`, `queue_runner.py`, `render.py`, `props.py`, `ops_web3d.py`, `web3d.py`,
  `web3d_env.py`, `ui_web3d.py`, `core/customer.py`) · **0524** (`copy.py`, `ops_copy.py`, `clip_file.py`) · **0512** (new
  `travel_check` files, `form_window.py`, `quiet.py`, one call in `ops_web3d.py`) · **0480f** (`animation.py`,
  `ops_motion.py`, `states.py`, `sequence.py`, `turntable.py`, `ui.py`, `ui_motion.py`, `xviews.py`, `props.py`) ·
  **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks / welds /
  import / house / clash / measure files, `ui_xviews.py`, `ops_place.py`, `ops_camera_path.py`)
- no code pushed yet: **0508** (`material_picker.py`, `core/libraries.py`, `blender/libraries.py`, `world.py`) ·
  **0532b** (`blender/paths.py`, `core/paths.py`, `tools/make_test_lay.py`) · **0480d** (new `anim_bars.py`; reads
  `animation.py`) · **0480i** (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py`, `props.py`) · studies
  **0550, 0552, 0553** (`tasks/` only)
- this wave (briefed 7 Dec 00:5x): **0551e** (`finish_view.py`, `ops_video.py`, `email_clip.py`, one line in `lock.py`)
  · **0551f** (`gear_pictures.py`, `core/lifting_pictures.py`) · **0404** (`core/sea.py`, new `core/sea_detail.py`,
  `surroundings.py` water / foam, `sea_settings.py`, `ui_sea.py`, `ops_sea.py`, `core/sea_types.py`) · **0350c**
  (`surroundings.py` `refresh_view_cuts` only, `handlers.py` its call, `sea_view_cut.py` the old-group finder,
  `tests/test_sea_view_cut.py`)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Findings (step 1, 7 Dec – measured before the build)

Web machine (4 cores, Intel Xeon @ 2.1 GHz, no graphics card), bpy module, ONE core: NumPy FFT + Blender's own EXR
writer (half-float RGBA, the app's writer `blender/sea_detail.write_frame`); 72 frames baked and timed, the 30 s loop at
24 fps (720 frames) extrapolated; the foam's warm-up loop (FFT only) measured whole. `tasks/0404/measure_bake.py` →
`tasks/0404/results/bake.json`. Two tiles per frame (the mix: the 64 sines of S1 keep every wave down to 1/25 of the peak
wavelength; the tiles hold the shorter ones).

| Sea | Level | Codec | Tiles (m) | MB / frame | **Loop (30 s)** | **Bake, one core** | Read back: worst error / peak (height) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| North Sea (Hs 2.0 m) | Medium 256² | ZIP | 22.7 + 3.9 | 0.86 | **616 MB** | **23 s** | 0.04 % (lossless, half float) |
| North Sea | Medium 256² | DWAA | | 0.52 | 374 MB | 49 s | 6 % / 13 % (tile 1 / 2) |
| North Sea | **High 512²** | **DWAA** | 22.7 + 3.9 | 1.85 | **1.33 GB** | **134 s** | 6 % / 19 % |
| North Sea | High 512² | ZIP | | 3.34 | 2.41 GB | 95 s | 0.04 % |
| Severe storm (Hs 11.4 m) | Medium 256² | ZIP | 89.7 + 15.6 | 0.86 | **619 MB** | **20 s** | 0.04 % |
| Severe storm | Medium 256² | DWAA | | 0.58 | 418 MB | 49 s | 3 % / 5 % |
| Severe storm | **High 512²** | **DWAA** | 89.7 + 15.6 | 2.07 | **1.49 GB** | **136 s** | 3 % / 9 % |
| Severe storm | High 512² | ZIP | | 3.35 | 2.41 GB | 93 s | 0.04 % |

- **High (512² · 30 s · DWAA) is 1.3–1.5 GB per shot – under the ~2 GB line**: no need for (a) 384² or (b) one tile.
  It is built as the owner picked; the size warning shows the plan's own number before every bake.
- **Medium = ZIP** (picked): lossless, twice as fast as DWAA (DWAA's writer is the slow part: 45 ms a frame against
  9 ms), and its heights are the ones S3 / 0312 will read through `core.sea_detail.height`; DWAA would save ~40 % of the
  disk (~380 MB instead of ~620 MB) but moves the small tile's crests by up to 13 % of their height. DWAA's loss is in
  the heights and pushes (high frequencies), never in the foam channel (0.02 %).
- The foam's fade is exact over the loop because the bake runs the loop once before it keeps a frame (warm-up: 5 s at
  Medium, 25 s at High).
- **Found on the way – a sign error of task 0401:** "Sharp crests" pushed the water *away* from the crests: one wave at
  full chop drew a crest 27 m wide and a trough 4.5 m wide (sharp troughs). `core/sea.py` `push` / `_strain`, the
  Geometry Nodes and the shader's strain now push towards the crests (the no-fold limit's numbers are the same; every
  S1 test stays green). Every ocean type with Sharp crests > 0 now has sharp crests and wide troughs, as real waves.

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Owner's check:**

**Open points / follow-up tasks:**
