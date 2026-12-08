# 0551d – Build record, hand keys and the camera curve: right results, no whole-model passes; a path that closes

**Who:** worker · **Status:** done – 0.2.413 (8 Dec)
· **Branch:** `claude/awesome-lovelace-q7tggl` (the web session's branch)
**Started by:** lead, 7 Dec 2026 (review 0551 "#### 0527 …" #1–3 and "#### 0528 …" #1–3; 0552 F3; 0550 row 25 and the
owner's pick **P3 (a)**, 7 Dec 14:3x) · **Model:** Opus · effort High
**Area:** `fresing_render/core/hand_keys.py`, `blender/animation.py` (`set_hand_key`, `_channelbag` / `_note` outside a
Build, `_model_centre`, `hand_moves`, the hand-keys part of `_bake`), `camera_path.py`, `ops_camera_path.py`,
`rebake.py`, `ops_scene.py` (`_after_path_change`), `ops_motion.py` (**only** `anim_build.invoke`'s question – 0558
changes Show its keys in the same file: different function, whoever merges second merges `main`), additions in
`props.py`, their tests.
**Not:** the after-clear hooks of other modules (0555 – it may add one call in `clear_keys`; settle it at merge),
`xviews.py` / `xview_play.py` (Exploded views lane), `gcode.py` (0555 / 0558).

## Why

Review 0551 proved two wrong results in animation and two whole-model passes; 0552 measured where a Build with a camera
step spends its time on the 100k ship; and the owner picked a camera path that closes (0550 P3 (a)).

## The work (findings in `tasks/0551-review-378-389.md`; proofs `tasks/0551/proofs/`)

1. **0527 #1 wrong result** `core/hand_keys.py:130–139` `carry`: the anchor (1, 1) is added only when both firsts are > 1;
   a step moved to start at 0 s flips the order – `carry([5, 9, 12, 15])` = `[5, 9, 3, 6]`. Fix + a pure test over
   moves to 0, to the end, shorter, longer.
2. **0527 #2 / 0528 #1 big models:** `animation.set_hand_key` (I on a joint no step moves) and `camera_path.rekey` (every
   drag step, Add / Remove point, Esc, Make it a curve) call `_channelbag` outside a Build, whose `_note` marks every
   scene's Build record unsure – the next Stop / Build walks every object (0498's pass). Fix: outside a Build, note only
   the id block that changed (the record stays sure for the rest); a test that Stop after these looks at the changed
   objects only.
3. **0527 #3 wrong question:** `ops_motion.py` `anim_build.invoke` / `animation.hand_moves` compare a CAD step's whole
   window with the recorded one (`b.start + d_rev`) – "Build moves your own keys" on every Build after Take apart though
   nothing moves. Ask only when a hand key really lands on another frame.
4. **0528 #2 wrong result** `camera_path.py:525–553` `make_curve`: a Fly-a-path step keeps the start lens and aims upright
   – a Move-to step that zooms or rolls loses it (120 mm → 50 mm) while the message says "within 0 mm". Keep lens and
   roll per point (keyed along the path), and let the message measure them too.
5. **0528 #3:** `ops_scene.py` `_after_path_change`: points removed down to 1 or 0 re-key silently. Take the Build off
   with the reason, as before 0528.
6. **Owner's pick P3 (a), 7 Dec:** a tick **"Closed loop"** on a flown path (Blender's cyclic spline + the keys running
   round without a jump), **on by itself for a curve made from an Orbit 360**; Orbit 360 > Make it a curve gives a path
   with no gap (0550 picture `tasks/0550/a10_orbit_curve_open.jpg`). New field appended in `props.py`, recorded in
   `fields.json`.
7. **0552 F3 (measure first):** `animation._model_centre` → `logic.update_bounds` reads every part's `visible_get` + world
   box for an orbit's centre (6.3 s of a 17.7 s Build at 100k): take the centre from the roots' kept bounds (0482 /
   0498 keep them – reuse, don't write a second cache); a Build that keeps the hand keys costs a second relations rebuild
   (11.1 s vs 6.7 s) – find out whether the hand keys can be laid in the same pass and do it if they can;
   `states.by_uid` once per Make curve, not per point. Targets (0552): Build with a camera step 17.7 → ~11 s, Build again
   with hand keys 11 → ~7 s at 100k; report before / after with `tasks/0552/`'s driver (or at 25k if 100k does not fit).
8. **0550 row 25 (suspected lost work):** after "Stop it to move joints by hand" and a new Build, a hand key was back at
   its old value (a Graph-Editor edit to −562 gone). Try to repeat it in a test; fix if it repeats, or write down what
   you tried.

## Done when

- [x] tests for 1–6 fail before / pass after; 7's numbers and 8's outcome in the report
- [x] guide 6 Animation: the Closed loop tick; the camera path's message; PC-check `camera.curve` covers the closed orbit
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (Orbit 360 > Make it a curve: no gap, a smooth loop; a Move-to step with a zoom keeps its zoom as a curve; a step
      moved to 0 s keeps its hand keys in order; on the 100k ship a Build with a camera orbit)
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

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 7 Dec 2026 · branch `claude/awesome-lovelace-q7tggl` · no subagents (the work was
one area, done by the worker itself).

**What changed:**
1. `core/hand_keys.carry`: the carried keys must keep their order (no two on one frame) – else the old keys stay, as for
   any key that cannot be carried. `carry([5, 9, 12, 15])` with the step moved to 0 s gave `[5, 9, 3, 6]`; now the keys
   keep their order. New `predict`: the windows a Build will give each joint, from the step windows it recorded (`#steps`).
2. `animation._note` outside a Build: only the scenes that use the changed object / camera get the name added to their
   Build record, which stays **sure** – I on a joint no step moves, every path drag step, Add / Remove point, Esc and
   Make it a curve no longer send the next Stop over every object.
3. The Build question (`hand_moves`) compares each joint's own window (`predict`), not the step's whole window: after
   Take apart it no longer asks "Build moves your own keys" when nothing moves.
4. Make it a curve keeps a Move-to step's zoom and roll: each path point now has a lens and a roll (new fields
   `FRCamPathPoint.lens` / `.roll`, 0 = none), keyed along the path; the message measures the zoom and the roll too
   ("… within 0.4 mm, its zoom within 0.1 mm, its roll within 0.2° of the old camera").
5. Removing points until a path has fewer than two ("From where it is" counts as one) takes the Build off, with the
   reason in the panel and as a warning.
6. **Closed loop** tick on a flown path (`FRAnimBlock.path_closed`): the line closes (Blender's cyclic spline), the keys
   run round without a corner or a jump; Make it a curve of an Orbit 360 ticks it by itself. Recorded in `fields.json`.
7. 0552 F3: the orbit centre comes from the scene's kept bounds (`logic.cached_bounds`, the ones 0482/0498 keep – there
   is no separate "roots' bounds" cache to reuse; no new cache); `rebake` finds the animation camera in its collection
   and makes `states.by_uid` once (lazily) per run; **Build again**: the time was not the hand keys (laying them takes
   ~1 ms) but a second relations rebuild – the update right after the old keys came off. A Build that reads nothing but
   joint values (light, no start scene, only joint steps, no mechanism / cable / hose / drum / trail / track:
   `animation._joints_only`) now does that update once, after its keys are written (leaving it out altogether – 2.4 s –
   kept the clash check from seeing the new keys: the first `[full run]` failed on it, see below).
8. 0550 row 25 **repeated**: a hand key changed in the Graph Editor went back to its old value after "Stop it to move
   joints by hand" + Build (12° → 5° in the test). Stop now folds a hand key's Graph-Editor value into the stored hand
   key (`_hand_from_curves`), so the next Build keeps it.

Also: one line in `ui_motion.py` (the Closed loop tick, owned by 0558 – whoever merges second merges `main`); the PC-check
line `camera.curve` now makes an Orbit 360 a curve and checks a closed loop with no gap and no corner where it closes.

**Tested and measured:**
- New tests (fail before / pass after): `test_hand_keys_core.py` `test_keys_keep_their_order_however_the_step_moves`
  (1); `test_hand_keys.py` `test_i_and_stop_keep_the_build_record_sure` (2),
  `test_build_asks_only_when_a_key_really_lands_elsewhere_after_take_apart` (3),
  `test_a_hand_key_changed_in_the_graph_editor_keeps_its_value_through_stop` (8),
  `test_build_again_of_joint_steps_only_lands_where_a_build_after_stop_does` (7, a guard: same places as before);
  `test_camera_path_curve.py` `test_make_it_a_curve_keeps_a_move_to_steps_zoom_and_roll` (4),
  `test_removing_points_down_to_one_takes_the_build_off_with_the_reason` (5),
  `test_a_closed_path_has_no_corner_where_it_closes`, `test_an_orbit_of_a_whole_turn_makes_a_closed_loop` (6),
  `test_path_edits_keep_the_build_record_sure` (2).
- 16 animation / camera / hand-key test files, 332 tests, green on the 4-core web machine before item 7's Build change;
  after it the animation set + the test tour again (below).
- **Speed (item 7)**, web machine (4 cores), Blender as a Python module, the 0465 ship test model at **25k** (23,840
  parts, 24,937 objects, draft; 100k did not fit the session's time), same project, same driver, `main` (d6f743c) vs this
  branch, median of 3:

  | | before | after |
  | --- | --- | --- |
  | Build: one joint + one camera orbit | 5.09 s | 2.75 s |
  | Make it a curve (orbit) | 0.11 s (first 2.77) | 0.04 s |
  | Build: 30 joint steps (after Stop) | 2.51 s | 2.68 s (same work; noise) |
  | Build again keeping hand keys (30 steps) | 4.81 s | 2.90 s |
  | I on a joint no step moves: record stays sure | no | yes |

  At 25k one relations rebuild costs ~2 s; 0552 measured ~4.4 s at 100k, so the expectation at 100k is 17.7 → ~11 s and
  11 → ~7 s (not measured here).

**Open points / follow-up tasks:**
- Build again with a camera step (or a start scene, a mechanism, cables …) still pays the second rebuild: those read
  places while they are built. Leaving it out there needs the steps to read places another way – a later speed task if
  it matters.
- I on a joint no step moves still costs ~1.9 s at 25k: Blender rebuilds its relations for the new action (its floor).

**Runs:** 3 – a lane run (cancelled by the `[full run]` push), the first `[full run]` red (real-app clash test: Build again
left an old clash result – the joint-steps-only Build skipped the update the clash check watches; fixed: the one update
comes after the keys, test added), the second `[full run]` green (47878908821), then the catch-up as a full run (main had
brought core files, 47969354895, green) and the reuse release on main (47974217241). The version claim took ~4.5 h of
waiting (five other tasks ahead).

**Released:** 0.2.413 – https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.413

**Owner's check** (on your PC, after Update now): 1. Open a project with a Build that has an **Orbit** step of 360°,
click **Make it a curve** – the message says "a closed loop", **Closed loop** is ticked, and playing it the camera goes
round with no gap or bump. 2. A **Move to** step that zooms: Make it a curve – the zoom is still there. 3. Put an own key
(I) on a joint, move its step to start at 0 s, Build – the keys stay in order. 4. On the 100k ship: Build with a camera
orbit and Build again with own keys – say the times (expected ~11 s and ~7 s, not measured at 100k).
