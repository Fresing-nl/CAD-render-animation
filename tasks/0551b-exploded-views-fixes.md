# 0551b – Exploded views: the same places after save + reopen, undo never brings a view back, Explode fast on big models

**Who:** worker · **Status:** done – 0.2.432 (8 Dec 2026)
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


## Report

**Released in 0.2.432** (runs: 3 – full run 1 red: the PC check line motion.realistic still expected the CAD places right after a reopen, fixed; full run 2 green; the run after merging main and taking 0.2.432 ran full, because main brought shared core files).

**What changed**
- **#1 Same places after a joint move + reopen:** the plan is worked out from the CAD places down the branch
  (`xviews.cad_local`), never from where joints stand; a reopen after a joint move shows the same exploded places.
- **#2 Undo:** a view put away by a pose (or Go to pose) never comes back by Ctrl+Z; the undo handler rebuilds only when
  undo touched the view (`_S["touched"]` / the view's rows), else it does nothing.
- **#3/#4 Speed:** the branch below a target is read once per model and kept (`mdl.branches`, invalidated by
  `build.BASIS_GEN` when a CAD / rest place is written); bound boxes and parent inverses read with `foreach_get`; one
  name map instead of `bpy.data.objects.get` per piece; the drag overlay is built once per piece.
- **#5 From pose** keeps the other free moves of the parts (only the pose's own parts change).
- **#6 Shown < 100 %:** the drag works in the space as drawn; the mm shown are the drawn ones.
- **#7 Real-app test** (`tools/ui_test_xviews.py`, 27 checks): a mid-drag pixel check from below with the other parts
  hidden – the tint must stay off the parts behind (0.0000 of 15,891 px; the prototype's draw failed it) – and an old
  project made by 0.2.379 (`tests/data/xviews_old_pose_0.2.379.blend`, 360 KB, test crane only) opens, its pose
  "Exploded" gives the same places, then save + reopen in this version.
- **#8 (0550 row 2):** the view shown at save shows again at load (scene key `fr_xv_at_save`, a choice in fields.json).
- **#9 (0550 row 23):** hand moves grow with Spread (`FRExplodedPart.spread_at` = the Spread they were made at).
- **#10 (0550 row 24):** "From pose ▾" menu beside the list and in the empty window.
- **#11:** G on a piece of an exploded view says "Drag the piece in the view …"; the drag follows the view distance;
  Shift = slow.
- Guide 4 Motion > Exploded views updated; PC check `motion.exploded_views` now moves a hand move, Spread 2, a boom
  joint, then save + reopen (same places, Reset → the joint's places).

**Tests:** `tests/test_xviews_fixes.py` (10 tests; the first 9 fail on main, all pass here), updated
`test_xviews.py`, `test_xviews_core.py`, `test_xview_client.py`, `test_freeways_blender.py`; local related set 165 passed.

**Measured** (bpy module, 4-core web machine):

| Model | | main | 0551b |
| --- | --- | --- | --- |
| stress 11,542 objects, 171 pieces | Explode whole (3 presses) | 0.79 / 0.49 / 0.49 s | 0.26 / 0.22 / 0.11 s |
| | Undo (handler) | 0.48 s | 0.005 s |
| | Explode after undo | 0.44 s | 0.19 s |
| ship 101,782 objects, 710 pieces | Explode whole (3 presses) | 6.10 / 4.14 / 3.29 s | 2.40 / 2.09 / 0.91 s |
| | plan alone | 4.2–4.9 s | 0.26 s |
| | Undo (handler) | 2.9–3.1 s | 0.04–0.05 s |
| | Explode after undo | 3.82 s | 1.90 s |
| | drag step / slider | 6–9 ms / 21 ms | ~11 ms / ~33 ms |

F6's < 1 s at 100k is reached from the 3rd press on (0.91 s); the 1st press (2.4 s) and the 2nd (2.1 s – the first
press added a view, a scene update that drops the part tree) are now Blender's own part-tree build and undo push, not
the plan. The drag step and slider got ~5–12 ms slower at 100k (the drawn-space conversion and spread scaling) –
still far under a frame.

**Heavy** (full size, web machine): `heavy.explode` 0.5 s – explode whole 0.08 s (43 pieces), one module 0.05 s
(271 pieces), release 0.01 s, drag step 4.7 ms, slider 50 % 0.02 s, peak memory 873 MB.

**Subagents:** none.

**Open:** first press at 100k still ~2.4 s (part tree + undo push, Blender's floor); the old-project file holds the
scratch paths of the machine it was made on (no personal data).

**Owner's check:** open the test crane, 4 Motion > Exploded views, Explode, drag a piece, move the boom joint, save,
close and reopen – the view should show at once with the same places; press Ctrl+Z after Go to pose – the view stays
away; press G on a piece – the message says to drag it in the view.
