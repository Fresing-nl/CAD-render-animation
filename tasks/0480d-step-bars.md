# 0480d – Steps as bars on the time line, scrub one step (0480 picks D + E)

**Who:** worker · **Status:** done – 0.2.401 (7 Dec) · **Branch:** `ccr-5938136d-akohw9` (the web session's branch)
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

**Chat / date:** Claude Code on the web, 6–7 Dec 2026

**1. Drawing test (done first, real app: Blender 5.2.3 under xvfb, 1800 x 1400, test crane, 3 steps – Boom 0–2 s, a
camera "with the one above", Boom back 2–4 s):**
- **Works:** a `POST_PIXEL` handler on `SpaceDopeSheetEditor` / `WINDOW` draws in the app's Timeline (it is a Dope Sheet
  in Timeline mode; there is no `SpaceTimeline` in 5.2). `region.view2d.view_to_region(frame, 0)` gives the bar ends.
  First draw 3 ms (the shader made), later ones well under 1 ms for 3 bars.
- **Blender's frame cursor is drawn after our handler** (the time scrub is the region's overlay): it stays on top of the
  bars, nothing to do. **While playing Blender redraws only that overlay**, not the region: our handler was called 0
  times in 1 s of playback, so the bars cost nothing while playing (and must not draw anything that follows the frame).
- **A click on the frame numbers still moves the frame** (frame 1 → 40 with the bars on). A click lower down (empty time
  line) does not move the frame in 5.2.3 – with or without bars: there it selects keys (Blender's own behaviour).
- **The limit is room:** the app's time line is 98 px tall (region 71 px): the frame-number strip takes ~22 px at the top,
  the step markers ~20 px at the bottom, so ~30 px are left for bars – 2–3 rows of 10–12 px. **At 200 % UI scale nothing
  is left** (the header and the frame numbers fill the 98 px; Blender keeps an area's height in pixels). A script cannot
  make the time line taller: `screen.area_move`'s poll fails whenever the mouse is over any region.
- **So the design:** thin, see-through bars (key diamonds show through) packed into as few rows as their times allow
  (a step goes into the first row that is free at its time, in the list's order – steps one after another share a row,
  steps that play together get rows of their own), between the frame numbers and the markers; when the rows do not fit
  at 5 px each, the bars that fit are drawn and the time line says "Drag the time line's top edge up to see all N
  steps". A press on a bar is taken (drag / resize / scrub); a press anywhere else, or on a key diamond of a selected
  object inside a bar, goes to Blender as before.
- *Later in the task:* the 2560 px pictures showed the markers' **names** reach ~29 px over the region's bottom (they
  were drawn through the second row). The rows now sit between 22 px (the frame-number strip) and 29 px: 20 px, two rows
  of 9.5 px with the step's name, a third row without names.

**What changed:**
- `core/anim_bars.py` (new, no Blender): bars, rows (first free row in the list's order), the layout between the
  frame numbers and the markers, the hit test (body / right end 5 px / scrub handle 12 px on bars ≥ 36 px), whole frames,
  Shift snaps to other steps' starts and ends (8 px), the hover line, the refusal texts.
- `blender/anim_bars.py` (new): the draw handler on the Timeline (`SpaceDopeSheetEditor`, `POST_PIXEL`): one batch for
  every box, one for the outline, the names with one size / colour / clipping switch; bars outside the visible frames are
  skipped; the bars are cached on a fingerprint read with three `foreach_get` calls (starts, lengths, on/off) and at most
  0.5 s; colours (the app colour for the selected step, grey for the rest, lighter for "with the one above") cached 1 s.
  `Scrub`: on a built animation only the step under the mouse moves – the other joints and the camera are held at the
  step's start (their keys muted while the handle is held, put back at release); before a Build, or when the steps
  changed since, the plain frame inside the step.
- `blender/ops_anim_bars.py` (new): `fresing.anim_bar_drag` (press in the "Dopesheet" keymap, head; passes everything
  that is not a bar, and a key diamond of a selected object) – move (the step then **starts at a time**, the rule is said
  in the message), stretch the right end (the step then **lasts its own length**), scrub; on release a built animation
  is built again at once (0422's key carry), unless the user has own keys a gap would lose ("Build & play to carry your
  own keys along (it asks first)") or the model has more than 20,000 objects ("Build & play to see it"); one Ctrl+Z
  each; Esc puts the step, the frame and "changed since Build" back. `fresing.anim_bar_hover` ("Window" keymap, passes
  every move on): the hover line and the cursor (hand / arrows / scroll).
- `props.py`: `FRSceneSettings.anim_bars` "Steps on the time line" (on); `ui_motion.py`: its one line under the steps
  list. `__init__.py`: the module lines. `animation.py` unchanged (called only: `step_times_of`, `resolve_times` through
  the fields' own update callbacks, `bake`, `hand_moves`, `is_stale`).
- PC check line `anim.bars` (Full), tour stop `step_bars` in the crane set ("Drag the boom step"), function entry
  `animation.bars`, guide section "Steps on the time line" (6 Animation) with `docs/img/step_bars.png`, the saved field in
  `tests/data/compat/fields.json` (choice), `tests/data/tour_versions.json`.
- Tests: `tests/test_anim_bars.py` (25: layout, hit, snap, the drawing never reads objects, drag / stretch / Esc /
  refusals / scrub on the test crane, a user's own key carried along), real-app `tools/ui_test_anim_bars.py` (24 checks,
  group "motion").

**Tested and measured** (name the machine and the model):
- Web machine (4 cores, Blender 5.2.3 under xvfb = software drawing, no graphics card), test crane, the crane lesson's
  animation + a trolley step after the lift + a camera riding with it: `ui_test_anim_bars.py` 24/24 – three bars in two
  rows, the app colour / grey measured in the picture, the hover line, a press + drag of 12 frames (206 px at 1800 px
  wide) moves the trolley to 2.48 s and builds again at once (last key frame 101 → 113, 4.5 s), one Ctrl+Z puts step and
  keys back, the lift's end stretched 12 frames carries the camera and the trolley along, Esc puts it back, the scrub
  handle shows frame 26 with the boom half way and the riding camera standing still, a click on the frame numbers still
  moves the frame, a press on the empty time line is Blender's, the setting off draws nothing and takes no press.
- **Redraw time with 30 steps: 1.36–1.43 ms** (before the cache and the one batch: 2.54 ms – layout 0.47, boxes 6
  batches, colours 0.2 ms), of it layout 0.31, colours 0.06, boxes 0.12, the rest the names (software drawing). **Beside
  100,000 objects: 1.57 ms** (2560 x 1440 screen, `ANIM_BARS_BIG=1`) – the drawing reads no object.
- `pytest tests/test_anim_bars.py` 25 passed; `test_functions`, `test_compat_fields`, `test_user_guide`,
  `test_tour_versions`, `test_places` passed; `test_tour.py` (crane set with the new stop) 194 passed (13 min); the PC-check
  line `anim.bars` alone with the bpy module: OK, layout of 30 bars 0.047 ms.
- Pictures: `tasks/img/0480d_step_bars_2560.jpg` (the whole window, 2560 x 1440, the crane lesson's animation),
  `0480d_drag_crop.png` (100 %: the trolley being dragged, its hover line), `0480d_scrub_crop.png` (100 %: the scrub
  handle at frame 26, "Boom goes up · frame 26").
- GitHub: 4 runs. Full run 1 red: the PC-check line's `since` was newer than the app's version (a test refuses that while
  the version is not raised). Full run 2 green after one re-run of the real-app job "machines": its *control* check
  (Blender's own render stopping on a real Esc, no Fresing code) took 1.02 s after the sample's end against 1.0 s on a
  slow runner. After the claim (0.2.401), the merge of `main` had conflicts in the shared lists (real-app test counts,
  PC-check lines, tour versions), so it ran full: red – `test_video.py`'s watermark and title checks came out blank
  because `test_email_clip.py` (task 0514) drew a title card in the same pytest process (Blender as a module draws no
  text after that), and this task's new test file had moved the two into one group. That test now runs in a process of
  its own (as `test_video_labels.py`'s do); the next full run was green, `main` fast-forwarded to it, release
  0.2.401 published and offered (reuse run).
- Subagents: none (one area, the brief was precise).

**Owner's check:** open the crane lesson's project (Learning hub > View), 6 Animation > Build & play, then on the time
line at the bottom: drag the "Trolley" bar to the right – the trolley step starts later and the animation plays it there
at once; Ctrl+Z puts it back. Drag the right end of "Boom goes up" – the boom moves slower, the trolley waits for it.
Hold the small light block at the left end of "Boom goes up" and move the mouse – only the boom moves, the camera stands
still. On your RTX 3090 the bars should never make the time line feel slower (measured here 1.4 ms a redraw in software).

**Open points / follow-up tasks:**
- **At 200 % UI scale the time line has no room for bars** (98 px area; Blender keeps it in pixels): the time line says
  "Drag the time line's top edge up to see all N steps". A script cannot make it taller (`screen.area_move` is refused
  while the mouse is over a region) – a follow-up could make the app's start layout's time line taller.
- **Moving a step away from the one before it, with the user's own keys (set with I) on the same joint:** 0422's carry
  (`core/hand_keys.carry`) does not handle a gap opening between two windows of one joint and returns nothing; the drop
  then does not build and says "Build & play to carry your own keys along (it asks first)" – Build & play asks as
  before. Stretching works with own keys (carried, tested).
- The kind signs in the bars are text characters (↻ ● …): Blender's icons cannot be drawn from a draw handler.
- The scrub holds the joints Build recorded windows for (0527's `STEP_WINDOWS`) and the Animation camera; hoses, cables
  and mechanisms follow their joints as at any frame.
- **No lesson step** (CLAUDE.md "Lesson step"): the crane lesson's last steps make and build its one-step animation;
  a drag on a bar has no "done" check that the plain import fails and every way of doing it passes (a step's start can be
  typed too), and the other step-timing functions of 0480 (`animation.starts_with`, hand keys) have none either. The tour
  stop shows it. The lead may want one step "drag the step's bar" in a later lesson task.
