# 0558 – Animator round: Back puts the time line back, a clamped joint says so, a new joint's parts that stay behind

**Who:** worker · **Status:** open – can start (brief 7 Dec 15:xx; 0480d .401 and 0536g .393 merged) · **Branch:**
`task/0558-animator-round`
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

- [ ] tests for 1–3 fail before / pass after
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
