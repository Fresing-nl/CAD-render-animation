# 0405 – Sea S5: the fine sea follows the camera; a curved horizon instead of the rising rim

**Who:** worker · **Status:** waits – after **0554** has merged (Sea lane: both change the sea's objects in
`surroundings.py`) · **Branch:** `task/0405-sea-follows-camera`
**Started by:** lead, 7 Dec 2026 (owner's 0396 pick **S5** ★, 29 Nov; 0404's report) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/surroundings.py` (the sea's mesh: `_build_sea` and the ring layout ~1460–1471,
`SEA_RIM`), `core/sea.py` (constants only – it stays the one place for the waves), the sea's Geometry Nodes group,
`blender/sea_detail.py` (the near tile's fade follows the new mesh), tests.
**Not:** the 3D page's sea (S7, later), vessel motion / cables (S3 = 0403), `sea_settings.py` / `ui_sea.py` beyond one
row if needed (0554 changed them).

## Why

0396's study found a **grey band at the horizon** for camera heights of 14–28 m: the far rim of today's sea rises 400 m
(`surroundings.py:1470–1471`, `z = S.SEA_RIM * rim * rim`) and reflects the world's grey ground. It also showed how to
keep the fine sea where the camera is: **rings round the camera snapped to 0.5 m** swim at most 8 mm at 50 m and
48–52 mm at 150–300 m (under a pixel); a square clipmap would need morphing (cracks up to 164 mm). **The far sea bent
down by the earth's curvature replaces the rising rim.** 0404 (merged 0.2.397) added the FFT detail tiles near the
camera; its report: "The camera-following sea is S5 (0405)".

## The work

1. **Follow the camera:** the sea's fine rings are centred on the scene camera's position projected on the water,
   snapped to 0.5 m (so the vertices don't swim), every frame **without Python at playback** (scripts-off safe:
   Geometry Nodes reading the camera's object info, or a simple-expression driver – the 0401 / 0404 rule). A camera
   moving 1 km in a flight keeps fine water under it; the 3D view's own view (no camera) keeps today's centre.
2. **Curved horizon:** the far sea bends down by the earth's curvature (z = −d² / 2R, R = 6,371 km, from the camera's
   centre) out to today's 20 km; no rising rim; check the camera heights 2 / 14 / 28 / 60 m: no grey band, no gap under
   the horizon, the horizon line where it belongs (pictures at 2560 px + crops).
3. 0404's near tile and its fade go with the new centre (tile UVs stay in world space – they don't swim either).
4. Stills / video / turntable / Client view: same sea; a saved project keeps no new data (only a choice if you add one).
5. Measure: frame time on the stress model (Low / Medium, today 78.4 / 87.3 ms) and a Cycles still; ≤ today's + 10 %.
6. Tour stop or PC-check line (`scene.sea_horizon`: a picture at 20 m height has no grey band – a pixel test), guide
   line under the sea.

## Done when

- [ ] tests: rings centred on the camera (snapped), no Python driver, the far sea below the horizon line, the near tile
      follows; pictures 2 / 14 / 28 / 60 m before / after in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (a sea shot from 20 m height: no grey band at the horizon; a long camera flight keeps sharp water near the camera)
- [ ] TASKS.md: this row done; 0403's row "brief next (lead)"

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.
