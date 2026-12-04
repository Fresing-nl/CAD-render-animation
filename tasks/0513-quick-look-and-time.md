# 0513 – Quick look, a piece of the film, and the time before it starts

**Who:** worker · **Status:** running (claude/magical-bardeen-pawdqg); `ui_motion.py` (the Video box) only after **0480b** has merged – do the rest first · **Branch:** `task/0513-quick-look-and-time`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** `blender/video.py`, `blender/ops_video.py`, `blender/ui_video.py`, `blender/render.py`, `blender/ops_make.py`, `blender/queue.py` (the Time test's piece only), `core/presets.py` (V8), `blender/ui_motion.py` (the Video box ~1300–1400 only, after 0480b), a new `blender/quick_look.py` + `core/estimate.py` (no Blender) if it keeps `video.py` small; `props.py` additions; appends as usual; tests.
**Not:** `callouts.py` / labels on pictures (0514); the queue's start time and other projects (0515); output folders (0516); `product_video.py` (0480a).

## Owner's picks (4 Dec 2026 21:52)

V1 quick-look ★ · V2 from-to ★ · V3 estimate ★ · V8 add ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

A Draft is the cheapest video: a 5 s film took 4.5 h on the 4-core test machine, the 27 s mill program 11.2 h; one tester used Blender's viewport recording instead (126 frames in 5.5 min). Render animation always renders the whole film and ignores the timeline's Start / End (Build & play puts End back). A picture says nothing before it starts (Esc / ✕ stop it since 0444); a 50-frame turntable took ≈ 70 min with no warning. 9:16 exists, 4:5 not. Asked in B1 pick 1–2, B2 P4–P5, B3 pick 5, B4 P2, B5 P1, B6 P5, B9 P2 (reports `tasks/0439…0485`).

## Do

1. **Quick look** (V1): a button beside Render animation – the 3D view's own drawing of the camera saved as an MP4 in the Renders folder (Blender's viewport render / Playblast), the film's frames or the From – to piece, the 3D view's look (say so in one line under the button). Works in the background test machine too (no window → skip with a plain line). Measure it on the crane demo and the stress model.
2. **From – to (s)** (V2): a line under Video, filled from the timeline's Start / End when the user opens it; Draft and Final both use it; the line says "Renders 12.0 – 14.5 s (60 frames)"; the Time test counts only the piece. Build & play no longer fights it (Build may set End – the From – to line keeps its own two numbers).
3. **About N min on this PC** (V3): before every Make (picture, video, queue job, turntable) a short measurement (1–2 frames at the chosen quality, or the last Time test if nothing changed since) → "about 14 min on this PC"; over ~10 min (picture) or ~1 h (video) a question **Start / Make it smaller / Cancel** – "smaller" offers the From – to piece, Draft, or half size, with each one's new estimate. A Make that is quick says nothing extra. The estimate is stored nowhere in the project.
4. **4:5 upright** (V8): 1080 × 1350 next to 9:16 in every size list (`core/presets.py`), named "Upright 4:5 (LinkedIn, Instagram)".
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] Quick look of the crane demo in seconds on the web machine; From – to renders only the piece; every Make says its time first; 4:5 in the lists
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
