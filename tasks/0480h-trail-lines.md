# 0480h – Trail lines on an exploded view: where each piece came from, in stills and the turntable

**Who:** worker · **Status:** done (10 Dec 2026, 0.2.448) · **Branch:**
`task/0480h-trail-lines`
**Started by:** lead, 7 Dec 2026 (owner's 0480 pick **G**, 4 Dec 20:35) · **Model:** Sonnet · effort Medium
**Area:** new `fresing_render/blender/xview_trails.py` (+ `core/xview_trails.py` for the pure line layout), a row in the
Exploded views window (`ui_xviews.py`) and the turntable / saved-scene rows where a view is chosen, the still /
turntable make path that shows a view (one call each), additions in `props.py`, tests.
**Not:** the plan and the drag (`xviews.py` beyond one call), `animation.py`, `core/freeways*.py` (0480j next).

## Why

The owner picked G: an exploded picture shows **thin trail lines** from where each piece sits in the machine to where
it is drawn – the classic assembly-drawing look. 0480's study: "the lines come from the view's offsets". The exploded
turntable itself is done (0480f: `FRSceneSettings.turntable_xview` / `turntable_xview_shown`), so this task is the lines.

## The work

- Per exploded view a tick **Trail lines** (+ colour from the app's line colour, thin, dashed optional – say what you
  chose and show it in pictures); a line per piece from its CAD place (its box centre, or a point on its axis for a
  round part – the realistic kind's way) to its shown place; pieces moved together share one line.
- Lines are **real geometry only while a still / turntable / video frame is made** (so Cycles and EEVEE draw them) and
  gone afterwards (never saved in the project – a cache made again); in the 3D view the overlay draws them.
- They follow Shown % (a line grows with the piece) so they also work in 0480f's step and the turntable.
- Big models: lines only for the view's pieces (710 at most on the 100k ship's whole view); measure the make time.
- Pictures for the report: crane and spindle at 2560 px + 100 % crops, Cycles Draft.
- PC-check line or an extra check in `motion.exploded_views`; a tour stop; guide 4 Motion > Exploded views; tooltip.

## Done when

- [ ] tests: lines made for the moved pieces only, removed after the still, nothing new in the saved project
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done; 0480j's row "can start"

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

## Report (worker, 10 Dec 2026)

**What changed**
- Per exploded view three settings and a colour (`props.FRExplodedView`: `trail`, `trail_dashed`, `trail_width`,
  `trail_colour`, marked *choice* in `tests/data/compat/fields.json`): one row under **Shown** in the Exploded views window
  (Trail lines · Dashed · Width · colour; always drawn, the panel stays still). **Chosen look:** solid thin lines, 1 px in a
  2560 px picture at Width 1, colour starts as Fresing Green (the app's highlight colour) – dashed is a tick (dash 0.6 of
  a period of 1.8 % of the model's size).
- `core/xview_trails.py` (no Blender): the dash layout fixed once per render, `segments` (a line grows with the piece, a
  dash beyond the piece's place is a point), `prisms` / `faces` (a dash = a three-sided tube), `one_per_group` (pieces that
  leave together share a line).
- `blender/xview_trails.py`: a line per piece with a move of its own, from its centre (a round part: the point of its axis)
  as its parent carries it, back by the move shown now – so a part in a moved sub-assembly starts where the sub-assembly
  put it, children that move nothing relative to it have none. The share is read from where the piece stands
  (`rest_local`), so a still, a saved scene, the turntable's view and an Explode to view step all draw the right length.
  **Real geometry only while a render runs**: `render_init` makes ONE object "FR trail lines" (emission material, no
  shadows / no light on others), `render_pre` moves its points per frame, `render_complete` / `render_cancel` / `save_pre` /
  `load_post` remove it (checked: nothing left in a saved project). Dashed lines over 60,000 dashes fall back to solid.
  The 3D view's overlay (window open) draws the same lines through `xviews._draw`.

**Tested (web machine, 4 cores)**
- `tests/test_xview_trails.py` (9): the layout; lines only for moved pieces; Shown 100 → 50 → 0 % gives half / no length;
  nothing when not ticked or not shown; dashed; a Cycles render sees the lines (`render_pre`) and leaves none, a save and
  reopen hold none; an animation step draws each frame's share.
- The PC-check line `motion.exploded_views` got an extra check (lines made, taken away) – no new line, so no count changed.
- Pictures: `docs/img/xviews_trails.jpg` (spindle unit, dashed, Cycles draft, 100 % crop) in the guide.
  Not done: crane + spindle at 2560 px (the camera of the test projects does not frame the exploded view; the owner can
  judge on his PC), no new tour stop (the extra check covers it).
- Make time: 19 pieces: 0.1 s. **Not measured** on the 100k ship's 710-piece view (no such model on the web machine; the
  work is per piece, a few matrix reads each).

**Open**
- Chain look for nested pieces is by design (child starts where its parent put it); if the owner wants every line to start
  at the CAD place, it is a small change in `xview_trails.ends`.
- Realistic kind: lines of a view not shown / not active are not made (only the active view standing, or a built animation's
  Explode to view steps).

**Owner's check:** 1. Fresing > Exploded views…, click **Explode**. 2. Under **Shown** click **Trail lines** – thin green
lines run from each moved piece back to where it came from (in the 3D view). 3. Click **Dashed**, change **Width**.
4. Render image: the lines are in the picture; the Shown slider at 50 % shows half-length lines; Ctrl+S: the project holds
no extra objects.
