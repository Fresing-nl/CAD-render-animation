# 0558 – Animator round: Back puts the time line back, a clamped joint says so, a new joint's parts that stay behind

**Who:** worker · **Status:** done (0.2.414, 8 Dec) · **Branch:**
`claude/beautiful-bardeen-60i6qb`
**Started by:** lead, 7 Dec 2026 (AI user tests 0550 **F4** = rows 7, 12, 14 + the A / E small rows; owner's pick **P6
(b)**, 7 Dec 14:3x) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/ops_motion.py` (Show its keys ~1550, `SHOWN_KEYS` – 0551d changes `anim_build.invoke`
in the same file: different function, whoever merges second merges `main`), `joints.py` (the hint after a new joint),
`ui_motion.py` (the joint list, the step's box), `gcode.py` (only the Build result line – 0555 changes `prepare` /
`after_clear`), the place where a joint's limit clamps a step's value (find it: `animation.py` is 0551d's – if the clamp
lives there, return the clamped values from it with one small change and say so), tests.
**Not:** the hand keys / camera curve (0551d), the step bars (`anim_bars.py`), units texts beyond your own new lines.

## Why

0550's animator (Sanne) and offshore engineer (Pieter) hit these in the real app:
- **row 7:** Joint list > **Show its keys** opens the Graph Editor in the timeline's place; top bar > Back to Previous →
  the bottom stays the Graph Editor (no frame field, no play).
- **row 12 + owner's pick P6 (b):** a joint with Limits on (Max 10 mm) and a program to X 20 → it stops at 10 with no
  word anywhere; Pieter's boom 40° became 38°. The owner picked: **one line "Clamped by the joint's limit at 10 mm" in
  the step and in the joint's row, and the CNC travel check (0530, in CNC machine > Machine) named there.**
- **row 14:** after a slide joint for the trolley / the boom turned up, **the trolley and the cylinder stay behind** in
  mid-air; the fix ("Sits on") is in a fold, no hint.
- small rows: the joint list's column cuts "20 mm" to "20 m"; the step "To the end" shows 0–4 s in a 5 s film (1 s
  hold); tool-change marks "T2 (M6)" hidden in the default short timeline; "Look at the tool" is a murky grey X-ray
  close-up.

## The work

1. **Show its keys** remembers the area's type and Back / Esc / Show its keys again puts the timeline back; a test.
2. **Clamped:** wherever a step's value (lead motion, G-code, a joint step, a pose) is cut by the joint's limit, Build
   keeps the first clamp per joint and step and shows one line in the step's box and the joint's row ("Clamped by the
   joint's limit at 10 mm – X goes to 20 in the program"); for a G-code step also "The machine's travel check: CNC
   machine > Machine". Units through `core/units.py`. Test: a joint with Max 10, a step to 20 → the line; within limits →
   none.
3. **Sits on hint:** after a new joint, parts that touch the moving part but are not its children get one line with a
   button: "TROLLEY rests on the boom – Sits on the boom" (a box overlap test over **only** the parts near the moving
   part – the owner's big-model rule; reuse the clash / contact helpers). Test with crane A from 0550 (boom joint +
   trolley).
4. The small rows above (column width, the hold shown in "To the end", tool-change marks visible in the short timeline or
   listed in the step, a lighter "Look at the tool" view) – each fixed or written down why not.
5. Guide 4 Motion / 6 Animation lines; PC-check: add the clamp case to an existing motion line if one fits.

## Done when

- [x] tests for 1–3 fail before / pass after
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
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

**What changed**
1. **Show its keys / Back (row 7):** the timeline strip turned into the Graph Editor is remembered (the area, its type
   before) and turned back by Esc, by Blender's own **Back to Previous** in the top bar (a small timer watches the
   window come back from full screen – Back to Previous runs none of the app's code) and by pressing **Show its keys**
   again; the record is dropped at every project load (`ops_motion.turn_back`, `_watch`, `forget`). Edit keys in the
   Graph Editor uses the same path.
2. **Clamped (row 12, owner's P6 (b)):** new `blender/clamps.py`. Build keeps the first value a joint's limit cuts, per
   step and joint, on the scene as `fr_clamps` (derived; marked in `fields.json`). Joint and pose steps are read from
   their settings after the Build – **the one change in `animation.py` (0551d's file): `bake()` calls
   `clamps.after_bake` after `_bake` and `clamps.drop_pending` in its `finally`** (no change in the bake loop); G-code
   (`gcode.bake_step`'s two limit warnings) and Lead motion steps (`lead_motions.bake_step`) `note` it while they key.
   Shown: at the bottom of the step's box ("Clamped by the joint's limit at 200 mm – the program takes 'X' to 250 mm
   (line 2). The machine's travel check: CNC machine > Machine"); a joint step keeps its existing Limits line (0460);
   a red **Clamped** on the joint's Angle / Distance row (tooltip: the step and the value asked) – the panel stays
   still; the Build's warnings once each (the old G-code "goes beyond its limits" lines replaced). Units via
   `core/units.py`. Only while that animation is built.
3. **Sits on hint (row 14):** `joints.rest_hints` after Add joint (both ways of adding): other joints whose parts' boxes
   touch the new joint's (oriented boxes, 2 mm), neither riding on the other; the smaller one is offered to sit on the
   bigger one's member it touches – a line "TROLLEY rests on BOOM but does not move with it" + button **'Trolley' sits
   on BOOM** (`fresing.joint_sits_on` = `set_base`) at the end of the joint's box. Reads only the parts those joints
   move (≤ 4,000 per joint), never the whole model. Kept in memory (not saved); gone when done or another way fixed it.
   Parts no joint moves (the luffing cylinder) get no line – cylinders have their own function; written down here.
4. **Small rows:** joint list value column 4.2 → 5.0 units ("20 mm" whole); a "To the end" step's list row shows the hold
   ("0–4 s · 1 s hold"); the G-code step lists its tool changes with times (always-drawn row) – the marks stay on the
   time line too; Look at the tool: X-ray 0.3 → 0.6 with the parts' own colours and studio light (put back on Back).
5. Guide (4 Motion joints, 6 Animation steps / program / Show its keys); PC-check line `animation.hand_keys` gained the
   clamp case (OK locally). No new function entries, tour stops or lesson steps (all inside existing functions).

**Tests:** `tests/test_clamps.py` (8: joint step beyond / within, pose, lead motion, another animation built, trolley
after boom, boom after trolley, a trolley already on the boom), `test_hand_keys.py` +1 (pressed again / watcher / Esc),
`test_gcode.py` limits test now checks the new words + travel check, `test_cnc_round.py` the lighter look. All fail
before (no `clamps`, `_TURNED_FROM`, `rest_hints`). Locally: those files + panels, functions, compat fields, guide,
stacked joints, cnc run, step times – green.

**Runs:** 3 on GitHub. Full run 1 red: the PC check's `gcode.round` builds a stand-in view without `color_type` /
`light` (Look at the tool now sets them only where they exist; the stand-in got them and the line checks the colours);
also `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` failed once on a runner twice as slow as usual
(passes locally, touches nothing of this task – a timing check). Full run 2 green. After the claim (waited ~5.5 h
behind 0551a, 0554, 0561, 0559, 0537a, 0551d) main merged with one hand-settled conflict (`ops_motion.CLASSES`: 0559's
`FRESING_OT_time_test_esc` + this task's `FRESING_OT_joint_sits_on`), so the merge run was full: green. Released as 0.2.414.

**Owner's check:** crane A: add a slide joint on the trolley → its box says "TROLLEY rests on BOOM…" → click the button,
turn the boom up: the trolley comes along. Limits on the boom (Max 20°), a step to 30°, Build & play: "Clamped" on the
boom's row. Show its keys, then Back to Previous at the top: the timeline (frame field, play) is back.
