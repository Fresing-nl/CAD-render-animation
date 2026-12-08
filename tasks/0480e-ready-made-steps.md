# 0480e – Ready-made steps in the +: take apart · hold · back, explode · hold · back, turn around, fly through the cameras

**Who:** worker · **Status:** waits – after **0551b** has merged (owner 7 Dec: the Exploded views lane one task after
another: 0480g → 0551b → 0480e → 0480h → 0480j) · **Branch:** `task/0480e-ready-made-steps`
**Started by:** lead, 7 Dec 2026 (owner's 0480 pick **B**, 4 Dec 20:35) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/ui_motion.py` (the 6 Animation + menu only), new `blender/ops_anim_presets.py`
(+ `core/anim_presets.py` if the plan is pure), the steps it makes through the existing step code (`animation.py` is
read, not changed – if one call is missing, add it and say so), tests.
**Not:** `xviews.py` / `core/xviews.py` (0480h / 0480j next), `camera_path.py` (0551d), `anim_bars.py` (0480d's).

## Why

The owner picked B: a beginner gets a good film in one click from the + of 6 Animation. 0480's study (section "A–L",
**B – changed**): lead-motion steps (0309 / 0460) already cover "move a machine function"; still needed are four
ready-made groups:
1. **Take apart · hold · back** – the model taken apart (the step kind that takes apart today), a hold, back together.
2. **Explode · hold · back** – from an exploded view (0480f's step "Explode to <view>" 0 → 100 %, a hold, 100 → 0); the
   view picked from a list, or "make one now" (the window's Explode, Kind by levels).
3. **Turn around** – the camera once round the model (the existing orbit / turntable camera step).
4. **Fly through the cameras** – a flown path through the project's saved cameras in their order (0528's camera path).

## The work

- One + menu section "Ready-made" with the four, each with a tooltip saying what it adds ("adds 3 steps: …, 8 s").
- Each adds normal steps (the user can change every one afterwards – no new step kind); lengths from the film's length
  or sensible defaults (say which); added after the last step, starting together with nothing (0480b's rule).
- One undo step per click; refused in the Client view (as + is).
- A ready-made group on a big model (stress, 100k) adds only steps – no whole-model pass (measure the click).
- PC-check line `anim.presets` (Full), a stop in the product-video tour set, guide 6 Animation, function entry.

## Done when

- [ ] a test per ready-made group (the steps made, their kinds / order / times; Build plays without a clash on the crane)
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done; 0480h's row "can start"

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
