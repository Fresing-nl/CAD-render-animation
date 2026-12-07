# 0556 – A click keeps the part tree: no whole-model pass when the selection changes

**Who:** worker · **Status:** running (7 Dec; branch `claude/keen-cori-oo0i8d` – the session's branch) · **Branch:** `task/0556-tree-kept-on-click`
**Started by:** lead, 7 Dec 2026 (big models 0552 **F5**) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/handlers.py` (`_keep_or_drop`), `logic.py` (`Tree`), `tree.py`, tests.
**Not:** what a click picks (study 0553 – its builds T1–T4 come after the owner's picks and will touch these files:
keep your change small and say what it keeps), the queue's undo handling (0551a fixes it inside `queue.py`).

## Why

0552: every click on a 2 Structure row or a part in the view **throws the part tree away** – a selection change updates
the scene, `handlers._keep_or_drop` (:76) drops the tree, and the next read builds it again over every object: 0.41 s a
click at 100k, 0.11 s at 25k (0.53 s before the T-tasks: better, still one pass over every object per click). The
tree depends on parents and names only.

## The work

1. `_keep_or_drop` keeps the tree when the depsgraph updates are selection / transform / shading only; it drops it (or
   updates the one branch) only when an object is added, removed, renamed or re-parented, or a model is imported /
   updated. Look at what 0469 / 0482 / 0488 already keep and use the same signals (`is_updated_geometry`, the id
   types in the updates, a cheap count of `bpy.data.objects`, the importer's own "changed" stamp – whichever is exact).
2. A test per case: select / move → kept; add / delete / rename / re-parent an object, import, model update, undo
   across an add → dropped or right again (the tree compared with a freshly built one).
3. Measure a row click and a view click at 11k / 25k / 100k with `tasks/0552/`. Target: **row click 0.41 → ~0.01 s at
   100k** (the app's part; Blender's selection floor stays).
4. Big-model Heavy line: add the row-click number to an existing line if one fits (`heavy.*`), else report only.

## Done when

- [ ] the tests fail before (kept cases) / pass after; numbers in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (the 100k ship: click five Structure rows one after another – each instant)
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
