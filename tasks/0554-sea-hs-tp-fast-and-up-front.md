# 0554 – The sea: typing Hs or Tp is instant on big models; Hs and Tp up front

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0404 .397 and 0350c .395 merged) · **Branch:**
`task/0554-sea-fast-hs-tp`
**Started by:** lead, 7 Dec 2026 (big models 0552 **F2**; AI user tests 0550 **row 11** + E's small row on two water
depths) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/surroundings.py` (`_waterline`, the sea's update path, `fix_clip` / `scene_reach`),
`blender/sea_settings.py`, `blender/ui_sea.py`, `core/sea_types.py` (`CONTROLS`, tooltips), tests.
**Not:** the sea's mesh layout and horizon (0405 comes after this task), `core/sea.py`'s wave maths, `sea_detail.py`
(0404's tiles), vessel motion (0403).

## Why

0552 measured on the 100k ship (owner's rule: an action touches only the parts it affects):
- **typing a sea's Hs or Tp takes 3.0 s at 11k, 4.2–4.7 s at 25k, 14.1 s at 100k**: `surroundings._waterline`
  (:2178) reads every part's box and the mesh points of those near the water (1.6 / 2.1 / 7.2 s) – though the waterline
  is measured on a still sea, so Hs / Tp don't change it; then the sea's objects are made again (Blender's relations
  rebuild 5.3 s at 100k). The first "Sea + North Sea" took 34 s (a second run 6.6 s: update 4.7 s, `fix_clip` /
  `scene_reach` 0.5 s over all objects).
- 0550 row 11 (offshore engineer): he wanted Hs 2.5 m / Tp 8 s – the main rows are "How rough (Bft)" and "Sea state";
  Hs / Tp only under "More" (it didn't open on the first 3–4 clicks); the ocean types' tooltips give no Hs / Tp; typed
  2.50 / 8 → the summary says "Hs 2.6 m, Tp 7.9 s" and Bft stays 5.0 (`tasks/0550/e8_hs_tp_under_more.png`).
- 0550 small row (E): two water depths – the sea 35 m and the cable's Into the sea 15 m; the tooltip says 0 = the sea's.

## The work

1. **Keep the waterline:** key = the models' roots and their kept bounds + the water level (not the sea's numbers);
   a change of Hs / Tp / type / swell reuses it; a model moved or imported makes it again. Test: a count of box reads
   when Hs changes = 0.
2. **Update the sea's own objects in place** (their modifier / node inputs and materials) instead of making them again,
   so a value change costs no relations rebuild; make them again only when their kind changes. `fix_clip` /
   `scene_reach` from kept bounds.
3. Measure with `tasks/0552/`'s driver at 11k / 25k / 100k: Hs typed, Tp typed, type changed, first Sea + North Sea.
   **Target: Hs / Tp ≤ ~1 s at 100k.**
4. **Hs and Tp on the main rows** (Simple): "Wave height Hs" and "Period Tp" typed up front beside the type; typing them
   sets the matching Bft / sea state in words (or says "custom"); the summary shows what was typed (2.5 m, 8 s – rounded
   to the typed digits); each ocean type's tooltip names its Hs / Tp; "More" keeps the rest.
5. The cable's water depth: say which depth it uses in its row ("Sea depth 35 m – from the sea" / "own 15 m") – one
   line in `ui_sea.py` / the tooltip; if the cable's row is in `ui_paths.py`, only its tooltip text (0532b just merged
   there; 0532c follows).
6. Guide (the sea), PC-check: the existing sea line gets a "Hs typed: under 1 s" check if it fits.

## Done when

- [ ] tests for 1, 2, 4 fail before / pass after; 3's numbers in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (a big project with the sea: type Hs – the sea changes at once)
- [ ] TASKS.md: this row done; 0405's row "can start"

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
