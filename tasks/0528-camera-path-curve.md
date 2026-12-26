# 0528 – The camera path as an editable curve

**Who:** worker · **Status:** done (0.2.388, 6 Dec) · **Branch:** `claude/affectionate-gates-pmtqqi`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/camera_path.py`, `blender/ops_scene.py` / `ops_motion.py` (Fly a path – only after 0480b), `blender/ui_motion.py` (one box), `props.py` additions; tests.
**Not:** the operator camera (0313 study – later).

## Owner's picks (4 Dec 2026 21:52)

M2 curve ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

"Fly a path" writes a key on every frame (B4 P5).

## Do

1. Fly a path makes a **curve** in the 3D view that the camera follows (Blender's Follow Path or a constraint, the camera's aim at a target or along the path – one choice); its points can be dragged in the view and the camera follows at once; speed along the path from the step's time (even speed by default, ease in / out ticks).
2. Old projects with per-frame keys keep them; a button "Make it a curve" converts (a fitted curve, few points).
3. The 3D page's film (web3d_film) still plays the path – check it samples the camera, not the keys.
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] a camera path on the crane edited by dragging a point; the video and the 3D page follow it
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026 (branch `claude/affectionate-gates-pmtqqi` – the session's own branch name).

**What changed:**
- **Edit in the view** (`fresing.path_edit`, new `blender/ops_camera_path.py`; button under a Fly a path step): the
  path's points are white dots on its line. Drag a dot – the line and, when the animation is built, the camera follow
  at once (the camera's keys are worked out again from the steps, `camera_path.rekey` = the re-bake's
  `rebake.cameras`; no Build, the Build stays and is not "out of date"). Click on the line adds a point, X removes one
  (a path keeps two), Enter = one undo step, Esc = as it was. Same rules as the hose route editor (`ops_route.hot`).
- The path buttons (Make path from saved cameras, Add this view, −, bin) now keep the Build and move the camera too –
  before, they took the Build off.
- **Make it a curve** (`fresing.path_make_curve`, under a built Move to / Orbit / Ride along step): the step becomes a
  Fly a path step through a few points fitted to where its keys took the camera (`core/camera_path.fit`: even spacing
  or the farthest sample, one point a round, until within 0.5 % of the way, at most 16 points). Look: At the model
  (Move to, Orbit), Ahead (Ride along), At the part (Ride along looking at a part). Steps left alone keep their keys.
- **Speed:** a step switched to Fly a path with no points yet flies at an even speed; the Motion row of a path step is
  two ticks **Slow start / Slow stop** (+ Ramp, always drawn). The ticks read and set `easing` – nothing new stored
  (`fields.json`: marked choice, as `speed_mmin`).
- **Design choice (brief item 1):** not Blender's Follow Path constraint – the Animation camera is one object keyed by
  every camera step in turn (glides between steps, looks at the model or a part); a constraint would only cover one
  step. The curve is the step's own points (`path_points`, as before) drawn as before; the camera's keys are worked
  out again on every change. On the test crane a re-key takes 2.5 ms, so the camera follows while the mouse moves; a
  re-key slower than 80 ms (a path looking at a moving part reads it frame by frame) waits for the mouse's release.
- **3D page (item 3):** the film reads the evaluated camera at each frame (`web3d_film.Film.read`), not its keys –
  a test drags a point and finds the film's camera through it.
- Tour stop `camera_curve` (crane set, changed), PC-check line `camera.curve`, function `animation.camera_curve`
  (guide anchor `camera-curve`), real-app test `cameracurve` (motion group), guide text + `panel_6_camera_path.png`.
- **Names in the brief, checked on main:** the Fly a path operators live in `ops_scene.py`, not `ops_motion.py` –
  `ops_motion.py` was not touched. `ui_motion.py`: only the camera step box and the path step's Motion row.

**Tested and measured** (4-core web machine, Blender 5.2.3 as a module unless named):
- `tests/test_camera_path_curve.py` 13 passed (fit, drag + camera, buttons keep the Build, Esc, ticks re-key, Make it
  a curve from a built orbit, a still camera refused, the 3D page's film); `test_camera_ride.py`, the camera re-bake
  tests: 23 passed (old camera keys unchanged); `test_tour.py` (camera stops, every stop complete, builds) 6 passed;
  `test_tour_clash.py` crane 2 passed; compat fields, functions, places, guide, tour versions passed.
- Real app (Blender 5.2.3, xvfb): `ui_test_camera_curve.py` 16/16 in 23 s – the dot dragged 120 px, the camera through
  the moved point within 1.0 mm without a Build, undo / redo, add on the line, X, Esc.
- PC check line `camera.curve`: OK – the camera through the dragged point within 1.2 mm, a second drag followed within
  1.4 mm, re-key 2.5 ms; Make it a curve on a 2 s orbit: 7 points within 44 mm of it.
- GitHub runs: lane runs while building; `[full run]` 1 red (version stamps above the branch's version – fixed), `[full run]` 2 green (run 47579684399). Catch-up at 0.2.387 (run 47627367211, full because `main` brought core files) red twice in `pccheck`: the PC check's first part ran past its 25 min box on an Intel Xeon 8370C and then an AMD EPYC 7763 runner – every line passed, the camera line took 0.8 s; on a Xeon 6975P the same part took 18 min (0532a's run 47622506886). Main had grown to the box's edge: `video.email_clip` and `video.quick_look` (~2 min each there) moved to `pccheck-b` (`tools/ci_pccheck_lines.py LINUX2`), which had ~18 min to spare. The claim ran out during the re-run (0544 took 0.2.387); claimed again: 0.2.388, run 47637373902 full (the rebalance is code) green in 36.7 min. 5 full-length runs in all.

**Open points / follow-up tasks:**
- A camera keyed by hand on its own (not by a Build) cannot be made a curve yet – Make it a curve reads the Animation
  camera of the built animation. If the owner wants it for hand-keyed cameras (0527's I keys), a small follow-up.
- Dragging works in the view's plane (square to the view, at the point's depth), like the hose route; no handles.

**Owner's check** (on your PC, the test tour's crane project):
1. 6 Animation → pick "The camera flies a curve" → Build & play: the camera flies round the crane.
2. Pick the step "The camera flies a curve round the crane" → **Edit in the view**: white dots on the line.
3. Look through the camera (Numpad 0), drag the middle dot: the line and the picture follow at once.
4. Enter, then Ctrl+Z: the dot goes back. Play: the video uses the new path without a new Build.
5. Pick a Move to or Orbit step of any built animation → **Make it a curve**: it becomes a path with a few dots.
