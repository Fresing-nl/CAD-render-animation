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
- [x] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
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

## Report (worker, 9 Dec 2026)

**What changed**
- The **+** next to 6 Animation's steps is a menu (`ui_motion.FRESING_MT_block_add`): every kind of step as before, then
  **Ready-made** with four groups (`fresing.anim_ready`, new `blender/ops_anim_presets.py`; the plan in plain Python,
  new `core/anim_presets.py`). Each adds ordinary steps after the last one (Starts "After above"), one undo step per
  click, refused in the Client view by the lock's poll like the + (nothing added to `lock.ALLOWED`). Each entry's
  tooltip says what it adds and how long.
  - **Take apart · hold · back** – two Assembly sequence steps (Take apart, Put together) of the selected sub-assembly
    (else the whole model, as the + picks it); time per part chosen so each way is ~4 s (at most 1 s a part, as the
    product video does); the hold is the 2 s gap: the Put together **starts "At a time"** 2 s after the take-apart
    ends (no step kind is a "pause" – a typed Start is the one honest hold; the user can change it).
  - **Explode · hold · back** – three Explode to view steps 0 → 100 %, 100 → 100 % (the hold, 2 s), 100 → 0 %, 3 s each
    way; the view picked from a submenu, or **Make one now** = a new view of the whole model, Kind by levels (only its row
    – nothing moves on the click, Build works its places out; the kind is set, never guessed, a guess reads the model).
  - **Turn around** – Camera Orbit 360°, 8 s, constant speed.
  - **Fly through the cameras** – Camera Fly a path through the saved cameras in their order, Look "At the model",
    starting at the first camera, 3 s a leg (at least 6 s); refused in words with fewer than two saved cameras.
  - Lengths are fixed defaults (not the film's length): the film grows by the group's length. Steps get no names of
    their own – the list's labels are made from them and follow a renamed view.
- `animation.py` not changed (nothing was missing).
- PC-check line **`anim.presets`** (Full; `MIN_LINES_FULL` 238 → 239), tour stop **`ready_made`** in the product-video
  set (`MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` 173 → 174, set `changed=`, `tour_versions.json` recorded), guide section
  "Ready-made steps" (6 Animation) + a line in `SEARCH-WORDS.md` + 2 guide questions, function entry
  `animation.ready_made`.

**Tested (web machine, 4 cores)**
- `tests/test_anim_presets.py` (8 tests): the plan; each group by its button – kinds, order, starts / lengths, the hold;
  Build without warnings; the spindle unit apart in the hold and home at the end; explode made now moves nothing on the
  click, plays out and back; Turn half way round; Fly ends at the last camera; on the **test crane** all four groups in
  one film (take-apart and explode on the trolley) build with no warning and **0 clashes**; each entry's tooltip.
- Tour: the product set builds, Go + check of `ready_made` / `play_view` / `productvideo` pass; `test_tour_clash`
  productvideo 0 clashes. PC check `anim.presets` OK (slowest click 5 ms on the crane).
- **Click on a big model** (stress model, 11,542 objects, bpy module): the operator's own work 2–60 ms (Turn 2, Explode
  made now 10, picked 3, take-apart of a cabinet door 39, of the whole model 60). The whole call incl. Blender's undo
  push: 0.2–0.4 s – the plain + of a Camera / Assembly sequence step costs 0.09 / 0.14 s there. **Fly through the
  cameras: 1.0 s** – 0.8 s of it is the path's line object (a new object = Blender rebuilds its relations), the same as
  the existing "Make path from saved cameras". The 100k ship was not measured.

**Found, not fixed (other lanes' files)**
- On the whole test crane the window's Explode by levels sends the base's cover and its screws down through the base
  (250 mm) and the boom pins into the boom; an Assembly sequence of the whole crane runs the luff pin into the boom in
  every Direction / Order (Build says "runs into"). So on the crane the test picks the trolley for both. For the
  Exploded views lane (0480h / 0480j) or a follow-up: explode by levels on a whole machine.
- `tools/tooltip_report.py` reads one docstring per operator, so it calls the four entries "same text"; the real
  tooltips come from `description()` per entry (tested).

**Runs:** lane runs while building; `[full run]` twice – the first red (the tour's background build has no
`context.active_object` for the + target, now read from the view layer; the stamps were above the branch version),
the second green (48292856970); then the merge of `main` + version 0.2.443 as a full run (a hand-settled conflict in
`MIN_LINES_FULL`) – red: test group 7 hit GitHub's 40-min job limit on slow runners (no test failed; the re-run of that
job green), and meanwhile the claim ran out to task 0517 (0.2.443). Claimed again: merge of `main` + 0.2.444 (full,
conflicts in the tour counts: 178 on main + 1 = 179, `MIN_LINES_FULL` 242) green (48324868298); `main` had moved by a
site task: merged, its precheck refused the 0582 Done row of TASKS.md (6 cells) – fixed here; `main`'s docs run
published it. 5 code runs in all (2 `[full run]`, 2 merge runs, 1 re-run of a job). Released as **0.2.444**:
https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.444

**Owner's check:** 1. Help > Open test tour project, stop **"Ready-made steps"** (Product video set) → Go, then Build &
play: the spindle unit comes apart, holds two seconds, goes together; the exploded view slides out, holds, slides back;
the camera goes once round. 2. In any project with two saved cameras: 6 Animation → **+** → Ready-made → **Fly through
the cameras**, Build & play: the camera flies from camera to camera looking at the model. Ctrl+Z once takes the group
away again.
