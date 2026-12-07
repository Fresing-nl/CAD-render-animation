# 0551b – Exploded views: the same places after save + reopen, undo never brings a view back, Explode fast on big models

**Who:** worker · **Status:** waits – after **0480g** has merged (same files: `xviews.py`, `ui_xviews.py`, `props.py`)
· **Branch:** `task/0551b-exploded-views-fixes`
**Started by:** lead, 7 Dec 2026 (review 0551 "#### 0480c …" #1, 2, 4–8; AI user tests 0550 F2 = rows 2, 23, 24 + A's
small rows; big models 0552 F6) · **Model:** Opus · effort High
**Area:** `fresing_render/core/xviews.py`, `blender/xviews.py`, `ops_xviews.py`, `ui_xviews.py`, additions in `props.py`,
`tools/ui_test_xviews.py`, their tests.
**Not:** `core/freeways*.py` / `blender/freeways.py` (0480i's – only what a fix here needs), `animation.py` /
`xview_play.py` (0480f's step: 0550 row 3 is already fixed there – Build takes a shown view away first), the web page.

## Why

Exploded views (0480c) are quick and clear for the helpers, but review 0551 **proved** two different layouts for the
same state (save + reopen after a joint move: 23 of 24 pieces up to 2.06 m apart) and an undo that brings a view back
over an applied pose (2.69 m off CAD); 0550's animator found the view gone after a reopen and hand moves that don't
follow Spread; 0552 measured Explode whole at 100k **slower than before** (3.5 → 5.1 s, 12.2 s the first time) because
`xviews.plan` makes a node for every one of the 101,780 objects.

## The work (findings: `tasks/0551-review-378-389.md` "#### 0480c …"; `tasks/0550-ai-user-tests-b10.md` rows 2, 23, 24
and the A small rows; `tasks/0552-big-model-numbers.md` F6 + "Regressions")

1. **0551 #1** `xviews.py:337` `_key` leaves the joint values out while the plan is worked out at the current values:
   the plan's key includes them (or the plan is worked out at the CAD pose and placed relative to the parents – say
   which); save + reopen = the same places (the test from the proof).
2. **0551 #2** `xviews.py:856–872` `_on_undo` marks every touched piece's place as the view's own: an undo never shows a
   view the user had put away by applying a pose.
3. **0551 #5 + #4** while a view is shown every undo / redo of anything rebuilds `Model()` over all objects, the plan
   and `show()` (~4.6 s per undo at 100k): rebuild only when the undo touched the view's pieces or rows; `move_piece`
   (:590) resets the batch key at every drag step – keep the overlay in the piece's own frame and rebuild it once.
4. **0552 F6** `xviews.plan` → `node` for every object: Explode whole plans only the target's pieces (nodes for the
   pieces; a piece's contents read from the kept tree / roots, not walked object by object). Target at 100k:
   **5.1 s → < 1 s**, first press 12 s → a few s; measure with `tasks/0552/` (and 11k).
5. **0551 #6** "Make an exploded view from this pose" (`ops_xviews.py:527`) resets every free move of the model to CAD:
   only the pieces of the new view.
6. **0551 #7** with Shown < 100 % a drag / typed mm follows the mouse at half speed: the drag and the mm field work in
   what you see (the drawn offset), the stored 100 % offset follows.
7. **0551 #8** `tools/ui_test_xviews.py`: a mid-drag pixel check that fails with the prototype's draw; the "old project
   with an exploded pose" made by an older version (from `tests/data/compat/`).
8. **0550 row 2** a reopened project shows the crane assembled until the window opens: when a view was shown at save,
   show it at load (or one line in 4 Motion: "Exploded view 'View 1' – Show it"); check what 0480f's saved-scene work
   already changed first.
9. **0550 row 23** Spread 1 → 2: hand-moved pieces keep their absolute place and the boom runs into the trolley – hand
   moves scale with Spread (stay relative to the parent, as the kind's own offsets do).
10. **0550 row 24** a "From pose ▾" in the window (+ New / Explode from a saved pose).
11. **0550 small rows (A):** G on a piece of an exploded view says "'TEST.CRANE' is locked in place – Unlock" → say "Drag
    the piece in the view"; Drag in the view: 50 px moves more than 1 m – scale the drag by the view's distance (and
    Shift = slow, as Blender's).

## Done when

- [ ] each finding's test fails before / passes after; 4's numbers in the report
- [ ] guide 4 Motion > Exploded views (Spread with hand moves, From pose, reopen); PC-check `motion.exploded_views`
      covers save + reopen after a joint move; Heavy `heavy.explode` number in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done; 0480e's row "can start"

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
