# 0551c – Add model from project: its form draws, it lists and brings fast on big projects; Place "by edge" true

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0524 merged 0.2.391) · **Branch:** `task/0551c-from-project-place`
**Started by:** lead, 7 Dec 2026 (review 0551 "#### 0523 …" #1–5; AI user tests 0550 F1 = rows 1, 8; big models 0552 F1)
· **Model:** Opus · effort High
**Area:** `fresing_render/blender/copy.py` (`_Appended`, `read_project`, `bring`, `_paste`, `take_away`, `_keep_looks`,
`_tidy`, `_pose_objs`, `_make_objects`), `ops_copy.py`, `ops_from_project.py`, `project_name.py` (`first_model`),
`place.py` (`edge_direction`), `ops_place.py`, `ui_place.py` (the Move / turn window's text only), their tests.
**Not:** `handlers.py` / `logic.py` / `tree.py` (0556), `lock.py`, the Copy / Paste key handling of 0524 beyond the shared
core it calls.

## Why

**Add model from project** (0523 / 0524) is how the owner will bring a ship's modules together. Today it is broken and
breaks his big-model rule (owner 1 Dec: an action touches only the parts it affects):
- **0550 row 1 (3 of 3, cause found):** as soon as a project is picked the window shows the red "This window could not
  draw its form (cannot access local variable 'bpy' …)" – `ops_from_project.py` `picture()` (~64) has
  `import bpy.utils.previews` inside the function, so `bpy` is local there and its first line fails. No model list, no
  "Beside what is there"; Add brings the whole project at 0,0,0. No test draws the form with a picked project.
- **0551 #1 / 0552 F1:** listing appends the source's whole scene and every object (20k-object source: 65 s to list, 68 s
  to bring a 24-part crane, inside one click); bringing the same 1,643-part module takes **9 s into a small project, 29 s
  into the stress model, 92 s into the 25k ship, 341 s into the 100k ship** – the time grows with the *target*: append
  180 s (twice: list + bring), `bpy.data.objects.get` ×10,740 = 47 s, then loops over every object of the target
  (`_paste`, `apply_rules` over all 100,576 objects, `take_away`, `_keep_looks`, `_tidy` ×2, `_pose_objs`,
  `_make_objects`) and a sort of all objects again. Profile table: `tasks/0552-big-model-numbers.md` "Profiles of the
  slow rows".

## The work

1. **0550 row 1:** `import bpy.utils.previews` at the module top (or `bpy.utils.previews` used without a local import);
   a test that draws the form with a picked project and sees the model list + the tick.
2. **Listing without appending:** read the source's models from what the source file can tell without loading its
   objects (its stored model records / a sidecar written at save / `bpy.data.libraries.load(..., link=False)` asking only
   for names and the scene's custom properties – find the cheapest that is exact); never in a path `update` that blocks
   the window – if it takes longer than ~0.3 s, a progress line and Cancel.
3. **Bringing only what is chosen:** append the chosen models' objects (and what they need: materials, their joints'
   data, cables / drums of those models), not the source's scene; then every later step (`_paste`, rules, looks, pose,
   tidy, make objects, the sort) works **only over the brought objects** – one name map instead of `objects.get` per
   name. Target at 100k: **341 s → ~15–20 s** (0552's estimate: the 9 s into a small project + one relations rebuild);
   report what you get at 11k / 25k / 100k with 0552's driver (`tasks/0552/`).
4. **0550 row 8:** `project_name.first_model()` takes `min(PROP_IMPORTED)` – a brought model keeps its import time from
   the other project and becomes "first", so Save As proposes the module's name. A brought model does not count as first
   (or gets the time it was brought).
5. **0551 #2–5:** `place.py` `edge_direction` picks a CAD face's edge (the face's outline from the import's face map, not a
   triangle of the mesh – a 10 × 1 m deck is 5.7° off today); a stable sign; the test picks an edge at its middle and
   checks the angle; an older source project runs through `core/compat.STEPS` (empty today); `FRESING_OT_place_pick_edge`
   gets `UNDO`.
6. **0550 small rows (E):** the Copy tooltip names what comes along (cables, drums); the Move / turn window's text is not
   cut at the bottom ("…Update to new").

## Done when

- [ ] the form test, the edge test, the first-model test and a test that Add brings only the chosen models (objects in
      `bpy.data` before / after) fail before / pass after
- [ ] 0552's numbers again at 11k / 25k / 100k for list + bring, in the report (before / after)
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (in a big project: File > Add model from project… > a small project: the list appears at once, Bring takes seconds;
      Save As proposes the project's own model name)
- [ ] TASKS.md: this row done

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
