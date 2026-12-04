# 0514 – Labels and logo before the finished video, and "Short clip for e-mail"

**Who:** worker · **Status:** waits – after **0513** has merged · **Branch:** `task/0514-labels-before-and-email-clip`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/callouts.py`, `blender/ops_callouts.py`, `blender/ui_callouts.py`, `blender/video.py` (the title / end card and logo drawing), `blender/cameras.py` (a "fit the camera to the model" helper – 0517 reuses it), `blender/turntable.py` if the clip builds on it, `blender/ui_motion.py` (the Video box, one button); `props.py` additions; tests.
**Not:** `product_video.py` (0480a – read how it frames a model, reuse don't copy); the queue (0515); output folders (0516).

## Owner's picks (4 Dec 2026 21:52)

V4 both ★ · V5 clip ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Labels, the title / end card and the logo are drawn only into the finished MP4; the camera view, a Time test frame and a queued still show none (B4 P3, B7 P6). B9's sales tester queued a turntable: the boom left the top of the picture (camera not fitted) and there was no title / end card / logo (B1 pick 1, B9 P2 (a)).

## Do

1. **Labels, title card and logo before the video** (V4): drawn in the 3D view while it looks through the camera (a POST_PIXEL overlay in the same place and size as in the MP4 – one drawing function for both, so they cannot drift), on the Time test's picture and on 0513's quick look. Never in a picture where the user turned them off.
2. **Short clip for e-mail** (V5): one button (Make list + the Video box): 5 s, e-mail size (say the MB it will be; aim ≤ 10 MB), a turntable or the film's first 5 s if there is an animation – ask one question "Turn round the model / Start of my film"; the camera **fitted to the whole model** (the helper: bounding box incl. moving parts' reach over the clip, the boom stays inside); the brand kit's title / end card and logo; 0513's estimate first.
3. The fit helper goes in `cameras.py` as one function with tests (a tall boom, a long ship, a single part).
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the camera view shows the labels / title / logo as the MP4 will; the e-mail clip of the crane keeps the boom inside and ends with the end card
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
