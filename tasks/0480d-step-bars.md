# 0480d – Steps as bars on the time line, scrub one step (0480 picks D + E)

**Who:** worker · **Status:** open – can start (0480b merged 0.2.375, 0480c 0.2.380) · **Branch:** `task/0480d-step-bars`
**Started by:** lead, 6 Dec 2026 23:5x (study 0480 picked 4 Dec 20:35 – all ★) · **Model:** Opus · effort High
**Area:** new `fresing_render/blender/anim_bars.py` (the drawing + hit test), new `blender/ops_anim_bars.py` (drag /
resize / scrub), new `tests/test_anim_bars.py`, new `tools/ui_test_anim_bars.py`; reads `blender/animation.py` (start,
duration, the retime with 0422's key remap); `__init__.py` module lines; a toggle in 6 Animation only if it fits one
line in `ui_motion.py` (see Not); appends to `pccheck/checks.py`, `core/functions.py`, `blender/tour.py` (crane set),
`tools/ci_real_app.py`, `tools/ci_check_pccheck.py`, `docs/USER-GUIDE.md` (6 Animation).
**Not:** `animation.py`'s logic (call its retime functions; if a change there is unavoidable, keep it to a few lines and
say so – 0480f appends a step kind there now); the ready-made steps (0480e); 0480f's new step kind (its bar comes for
free when it lands – draw any kind from `BLOCK_KINDS`); `ui_motion.py` beyond one toggle line (0480f and 0536g change it).

## Owner's picks (4 Dec 2026 20:35)

**D ★ – the animation's steps as bars on Blender's time line**, drag a bar to move a step, drag its end to change its
duration; **E ★ folded into D – scrub one step**: a handle on its bar plays only that step's motion under the mouse.
The study (`tasks/0480-study-exploded-views-window.md`, "A–L": D, E) says D is safer now: 0422 remaps the user's own
keys on a retime; lead / G-code / sequence / vessel steps record no windows, so a bar drag needs no new remap.

## Do

1. **Drawing test first (≤ 1 h, before any design):** no study tried bars on Blender's time line. In the real app
   (Blender 5.2.3 under xvfb) draw with `gpu` in the Timeline / Dope Sheet region (`SpaceDopeSheetEditor` and / or
   `SpaceTimeline` handlers, `POST_PIXEL`): one bar per step, rows by the steps' order, at 100 % and 200 % UI scale, while
   playing and while scrubbing; check that Blender's own key diamonds, markers and the frame cursor stay usable, and that
   a click on empty time line still moves the frame. Write the result in the report (what worked, what Blender refused)
   **before** building the rest. If bars on Blender's time line cannot work, stop with "WAITING FOR YOU:" and two
   alternatives (e.g. a strip in 6 Animation's own box) – the lead puts them to the owner.
2. The bars: each enabled step a bar from start to start + duration, its kind's icon + name, the colour calm (the app
   colour for the selected step, a neutral grey for the rest – no colour per kind, as the owner asked for the gear nodes),
   a step that runs "with the one above" (0480b) on the same row tinted lighter. Hover: name, start, duration.
3. Drag a bar = move the step (snap to whole frames, Shift = to other steps' ends), drag its right end = duration, both
   through `animation.py`'s own retime (0422's key remap keeps the user's keys) – one Ctrl+Z each; refuse in words what
   the step cannot do (a G-code step's duration comes from its program: "A G-code step lasts as its program").
4. **Scrub one step (E):** a small handle on the bar; dragging it moves the frame inside that step only and shows only
   that step's motion (the rest stays at the step's start) – or, if that cannot be shown without a Build, the plain
   frame inside the step; say which in the report.
5. Big models: drawing a bar never walks objects (only the steps list); the 100k ship's 6 Animation with 30 steps:
   drawing ≤ 2 ms a redraw (measure under xvfb).
6. Settings: bars on by default, a toggle "Steps on the time line" (one line). PC-check line `anim.bars` (Full), a tour
   stop in the crane set ("drag the boom step"), guide 6 Animation > "Steps on the time line" with a picture, function
   entry, tooltips.
7. Pictures for the report: the crane lesson's animation with its steps as bars, 2560 px + 100 % crops (a drag in
   progress; the scrub handle).

## Done when

- [ ] the drawing test's result in the report first (and pushed)
- [ ] bars drawn, dragged, resized, scrubbed; one Ctrl+Z each; the user's own keys kept (0422's test cases)
- [ ] real-app test `tools/ui_test_anim_bars.py`; redraw time on a big animation measured
- [ ] lane runs; **one `[full run]`** green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done

**Running beside it now (lead 6 Dec 23:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green / merging: **0526** (`material_picker.py` 6 lines, `materials.py`, `logic.py`, `ops_main.py`, `tour.py`, `ui.py`
  4 lines) · **0545** gear canvas (`gear_nodes.py`, `ops_gear_nodes.py`, `core/gear_layout.py`, `core/lifting_set.py`,
  `core/lifting_snap.py`) – waits for the owner's OK on its pictures
- started 6 Dec 23:4x: **0476a** (new `part_show` files; `joint_show.py`, `prefs.py`, `ui_settings.py` Colours tab) ·
  **0508** (`material_picker.py`, `ops_material_picker.py`, `ui_material_picker.py`, `core/libraries.py`,
  `blender/libraries.py`, `world.py`, `ui.py` strips) · **0516** (new `core/outputs.py`, `render.py`, `video.py`,
  `queue.py` output path, `ops_web3d.py`, `web3d.py`, `web3d_film.py`, `ui_web3d.py`, `core/web3d.py`, `web/fr_page.js`) ·
  **0524** (`ops_copy.py`, `copy.py`) · **0512** (new `travel_check` files, one call in `ops_web3d.py` and the
  save-for-sending places)
- this wave (briefed 6 Dec 23:5x): **0532b** (`blender/paths.py`, `core/paths.py`, new `tools/make_test_lay.py` + its
  test data) · **0480d** (new `anim_bars.py`, `ops_anim_bars.py`; reads `animation.py`) · **0480f** (`animation.py` a
  kind at the end, `states.py`, `turntable.py`, `sequence.py`, `ui_motion.py` step box, `props.py` additions) · **0480i**
  (new `core/freeways*.py`, `blender/freeways.py`, `ui_xviews.py` one row, `props.py` an item at the end of the view
  kinds) · **0536g** (one-line texts in CNC / motion / way-cover files) · **0536h** (one-line texts in people / looks /
  welds / import / house / clash / measure files) · studies **0550–0553** (`tasks/` only)
- shared append files (`core/functions.py`, `pccheck/checks.py`, `pccheck/heavy.py`, `tools/ci_check_pccheck.py`
  `MIN_LINES_FULL`, `tools/ci_real_app.py`, `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`): add only; whoever merges second merges `main` and adds one more
  to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Owner's check:**

**Open points / follow-up tasks:**
