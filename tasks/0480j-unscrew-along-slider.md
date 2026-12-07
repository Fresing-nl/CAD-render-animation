# 0480j – Screws and nuts unscrew along the slider

**Who:** worker · **Status:** waits – after **0480h** has merged (Exploded views lane, one after another) · **Branch:**
`task/0480j-unscrew`
**Started by:** lead, 7 Dec 2026 (owner's 0480 pick **J**, 4 Dec 20:35) · **Model:** Opus · effort Medium
**Area:** `fresing_render/core/freeways.py` (a fastener's turn), `core/xviews.py` / `core/xview_play.py` (the turn at a
Shown %), `blender/xviews.py` / `blender/freeways.py` (showing it), the key writer of 0480f's step (one place in
`animation.py`'s `xview_step` – say so), the web page's clips (0480g's translation clips get the rotation), tests.
**Not:** the kinds' order / ways (0480i's rules stay), the window's layout beyond one row.

## Why

The owner picked J: in a realistic take-apart a screw or nut does not just slide out – it **turns** out along its
thread. 0480i's report: "a fastener's way is its axis (`Way.head` / `coaxial`), its window is its round's – turning
can be added on that." 0480's study: "a fastener turns length / pitch inside its window".

## The work

- A fastener piece (the part library's fastener kinds, 0030 / 0302) turns about its axis while it moves along it:
  turns = thread length / pitch (pitch from its size – the part library's standard coarse pitch; a nut the same on its
  bolt), right-hand unless the name says left; capped so a long bolt does not spin a hundred times (say the cap, e.g.
  ≤ 8 turns shown).
- Everywhere a view plays: the window's Shown slider, 0480f's step (keys rotate too), the Client-view slider and the web
  page (0480g's clips get the rotation), the turntable.
- A row in the window: "Unscrew fasteners" (on by itself for the realistic kind).
- Big models: only the fastener pieces of the view; measure on the stress model's transformer view.
- A tour stop "bolts unscrew" (spindle or mill set), the realistic PC-check line covers a turned fastener, guide line.

## Done when

- [ ] tests: turns from pitch and length, a nut on its bolt, the cap, the step's keys, the page's clip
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
