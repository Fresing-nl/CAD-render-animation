# 0555 – Build and Stop: the after-clear hooks find their few objects without walking the whole model

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx) · **Branch:** `task/0555-build-stop-hooks`
**Started by:** lead, 7 Dec 2026 (big models 0552 **F4**) · **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/people.py` (`items`, `after_clear`), `vessel_work.py` (`thrusters`, `stored_layout`,
`after_clear`), `tc_person.py` (`_hide_unused`, `after_clear`), `gcode.py` (`prepare`, `after_clear` only – 0558 adds a
Build-result line in the same file: different functions), `air.py`, `coolant.py`, and the other hooks
`animation.clear_keys` calls (~1774–1795: `fade`, `trails`, `flex`, `paths`, `weather`) **only if** measuring shows a
whole-model pass; tests.
**Not:** `animation.py` (0551d's now) – at most one call there, settled at merge; Blender's own relations rebuild (the
floor, 0498).

## Why

0552 on the 100k ship: Build of one joint step 6.7 s, Stop 6.2 s – mostly Blender's relations rebuild, but **five
"after clear" hooks each scan all objects for a handful of their own**: `people.items` 0.57 s, `vessel_work.thrusters`
/ `stored_layout` 0.37 s, `tc_person._hide_unused` 0.29 s, `gcode.prepare` 0.30 s (~1.5 s at 100k on every Build and
Stop), plus `air.py` / `coolant.py` (0552 F4). The owner's rule (1 Dec): an action touches only the parts it affects.

## The work

1. Profile Build and Stop at 100k (`tasks/0552/`'s driver; 25k if 100k does not fit) and list every hook's own time.
2. Each hook finds its objects without a scan of every object: by the stamp it already puts on its objects, kept in one
   map per scene (made once and kept up to date by the importer / maker that stamps them, or a `tree_maps`-style lookup
   that exists – reuse, don't add a second cache), or a collection they live in. A project with none of them pays ~0.
3. Old projects: a missing map is made once (one pass, then kept).
4. A test per hook: on a scene with 20,000 plain objects and 3 of the hook's own, the hook reads only its 3 (count
   object access, or time it against a scene of 200).

## Done when

- [ ] the per-hook numbers before / after at 100k (target: the ~1.5 s gone) in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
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
