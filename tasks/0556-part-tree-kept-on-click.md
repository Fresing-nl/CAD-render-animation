# 0556 – A click keeps the part tree: no whole-model pass when the selection changes

**Who:** worker · **Status:** done (0.2.406, 7 Dec; branch `claude/keen-cori-oo0i8d` – the session's branch) · **Branch:** `task/0556-tree-kept-on-click`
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

- [x] the tests fail before (kept cases) / pass after; numbers in the report
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (the 100k ship: click five Structure rows one after another – each instant)
- [x] TASKS.md: this row done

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

## Report

**What changed.** `handlers._keep_or_drop` keeps the part tree through a **selection-only** update (`_only_selection`):
measured in Blender 5.2.3, a select / deselect, a new active object or the eye (`hide_set`) updates the SCENE alone –
exactly one update, without a flag, no collection, no object entry. Everything else keeps the old rule: a re-parent, a
new / removed / linked object, `hide_viewport`, an import or model update update the collections too (dropped); a
rename lists its object without a flag (dropped); a selection that arrives in the same update as anything else (two
entries or more) is dropped too. No `u.id` read. `logic._TREE["gen"]` is **not** raised by a selection, so 0482's
kept panel answers (model roots, the part count) stay as well (they do not depend on the selection). Undo / load
drop as before (their own handlers). For 0553 (what a click picks): only this one test was added in front of the
drop; the click handlers (`_on_active_changed`, `tree.on_index_changed`, `follow_view`) are unchanged.

**Tests** (`tests/test_tree_kept_on_click.py`, 7, ~11 s): select / deselect / active / the eye, five rows clicked twice,
a click in the view with pick mode Subassembly (the message bus's handler), a move → kept (move raises the counter,
selection does not). Add (with the new object selected), rename, re-parent, delete, rename + select in one update, a
model update (crane B), an undo → dropped, and the tree read afterwards equals a fresh one name for name. Before the
change the three "kept" tests failed (3 failed / 4 passed), after it 7 passed. Neighbours: `test_callers_own_chain`,
`test_panel_cache`, `test_joint_drag`, `test_tree_cache`, `test_tree_maps` – 45 passed.

**Measured** (web machine, 4 cores, software drawing; real app under xvfb, `tasks/0552/everyday.py
only=structure_click,click_view reps=5`, the same projects with the old and the new `handlers.py`; median of 5; the
first new click builds the tree once – 0.08 / 0.16 / 0.58 s – and the others reuse it):

| Model | Row click before | Row click after | View click before | View click after |
| --- | --- | --- | --- | --- |
| Stress model, 11,228 parts | 0.066 s | **0.002 s** | 0.53 s | 0.53 s |
| 0465's ship, 23,843 parts | 0.134 s | **0.004 s** | 1.54 s | 1.67 s |
| 0465's ship, 98,940 parts | 0.494 s | **0.013 s** | 3.59 s | 3.50 s |

The view click is unchanged (within run-to-run noise): it never read the tree here – its time is Blender's own click
and selection plus the window coming back, study 0553's part. The draw after a row click is Blender's (0.56 / 0.58 /
1.34 s, software drawing). Raw results of the public stress model: `tasks/0556/everyday_stress_{old,new}.json` (the
ship's are left out: the 0465 ship holds the private cable-lay spread – numbers only).

**Big-model line:** the Stress check's `stress.lists` (Structure list) now also times five rows clicked twice and
reports "a click on a Structure row, slowest of the last 5" in ms (small form on the web machine: 11.4 ms at 1,643
parts in the bpy module). No new line, no count changed.

**Owner's check:** open the 100k ship (or any big project), click five rows in 2 Structure one after another – each
highlights at once (only the first click after opening or changing the model takes a moment).

**Runs:** 2, both green and both full: the code push (a `handlers.py` edit always runs full; run 47839926151, 91 min with
the queue) and the catch-up after merging `main` at 0.2.406 (main had brought core files: full, run 47861857419, 34 min).
No lane run (none possible for this file). Branch: the session's `claude/keen-cori-oo0i8d` (not `task/0556-…`); the
owner can delete it after the merge. For 0553a: the tree is now kept through clicks – its `chain_of` / `node_at` can
rely on `logic.cached_tree` staying warm.
