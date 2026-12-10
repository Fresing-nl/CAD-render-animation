# 0480j – Screws and nuts unscrew along the slider

**Who:** worker · **Status:** done – 0.2.449 (10 Dec) · **Branch:**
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

- [x] tests: turns from pitch and length, a nut on its bolt, the cap, the step's keys, the page's clip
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
- New `core/unscrew.py` (no Blender): a screw or nut that moves along its own round axis turns about it. Turns = the
  length it is threaded over / its pitch – a bolt its length from the name (M8x30: 30 mm), else 75 % of its length
  along its axis; a set screw / threaded rod / stud its whole length; a nut its own height. Pitch from the name
  (M25x1.5), else ISO 261's coarse pitch of the size (M8 1.25), else of the size nearest the measured thread diameter
  (`fr_axes`). **Capped at 8 turns.** Right-hand unless the name says LH / left-hand / Linksgewinde / linksdraad (a bare
  "links" / "left" is a place, not a thread). Washers, pins, rivets, keys, weld nuts and T-slot nuts never turn; a
  move more than 10° off its axis (a radial explode) slides as before.
- **Timing (a choice to look at):** the turns are spread evenly over the piece's own part of the slider. The brief's
  physical reading – turn only while travelling the thread's length, then slide – put all 8 turns of an M8x30 into
  ~3 frames of a 6 s step (more than half a turn a frame, which a video shows as turning backwards).
- `blender/xviews.py`: `spin_for` / `spins_of` / `placed` – the turn is added to the piece's place everywhere a view is
  shown (`show`, the hung second pass, a drag along the axis, undo's "does it still stand there"); the plan keeps
  `_S["spins"]`; `plan_of(…, spins=)` for the other players. Only the view's own pieces are looked at, one mesh read per
  unique fastener mesh (kept, dropped with the plan).
- Saved field `FRExplodedView.unscrew_mode` (As the kind says / On / Off; `fields.json` choice) + `unscrew` (get/set,
  derived): the window's row **Unscrew fasteners** under the trail lines, always drawn, with "5 screws and nuts turn
  out (at most 8 turns shown)" beside it. As the kind says = on for Realistic take-apart only.
- Plays everywhere: the window's slider, saved scenes and the turntable (`show_view`), the Client-view slider
  (`show(…, view)`), **0480f's step** (one place in `animation.py`'s `xview_step`: a turning piece gets LINEAR keys at
  every frame of its part, ≥ 8 per turn, at its eased place – `XVIEW_TURN_KEYS` 400 at most), **the web page**
  (`web3d_xview.place` + `core/web3d_xview.moments(turning=)`: 8 reads per turn so the clip's rotation track never
  spans half a turn). Not turned: an Assembly sequence that ends in a view (S1 – it takes only the places), the drawn
  stand-in on models above 20,000 objects while the slider moves (the real pieces turn when it is let go), trail lines
  (they draw the path of the origin).
- Tour stop **bolts_unscrew** (sequence set, the screws halfway through their part: angle checked to 0.5°), PC-check
  line `motion.realistic` checks a turned cap screw (53 % → 4.24 of 8 turns, to 0.5°) and that 5 turn, function
  `poses.unscrew`, guide section "Unscrew fasteners" + search words, `MIN_LINES_TOUR` / `MIN_CHECKS["tour"]` 181.
  No lesson step: nothing to press (it is on by itself on the mill lesson's realistic take-apart).

**Tested** (web machine, 4 cores, Blender as a Python module): `tests/test_unscrew.py` (13: pitches, fine pitch, the
measured diameter, turns, the cap, a nut on its bolt, washers etc., left-hand, the turn's line and direction, key
spacing, the page's moments), `tests/test_unscrew_blender.py` (6, the spindle unit: which turn, the slider's angle and
axis, Off, show_view, the step's keys against the slider, the web page's clip against the app), the test tour's new
stop and the xview / freeways / anim / web-page test files.

**Measured** (stress model, 11,542 objects, "TRANSFORMER 66/33 kV 120 MVA", Realistic, `tasks/0480j/measure.py`):
258 pieces, 42 turn (36 M16x90 bolts capped at 8 turns, the nuts 6.5 turns), working out which turn 4.4 ms, a slider
move 9.2 ms with unscrewing vs 7.5 ms without.

**Owner's check:** Fresing > Exploded views…, the spindle (or the test tour's stop "Bolts unscrew"), Kind Realistic
take-apart, Explode, drag Shown slowly from 0 to 20 %: the four cap screws come out head first and turn
anticlockwise seen from the head, the lock nut turns off; Unscrew fasteners off → they slide out. Then a Build of an
"Explode to …" step and the 3D web page: the same turning. Say whether turning over the whole way out (not only over
the thread's length) looks right.

**Runs:** 2 – the `[full run]` (green first time, 17 min) and the catch-up after the claim (main brought only task
files: a docs run). No lane runs (`animation.py` makes every push full). Subagents: none. Leftover branch:
`task/0480j-unscrew` (the owner may delete it).
