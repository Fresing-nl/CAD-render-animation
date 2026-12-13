# 0535 – Lesson "Lay vessel": a cable from a small carousel over the stern into the sea (the lay only)

**Who:** worker · **Status:** done – 0.2.523 (13 Dec) · **Branch:** `ccr-29720fd3-al3cuh`
**Started by:** lead, 13 Dec 2026 (user tests C7; study 0532 pick 7 "workboat" + notes n6, n8) · **Model:** Opus · effort
Medium
**Area:** new `blender/lessons/lay.py` (the lesson), new `blender/tour_sets/lay.py` (its learning set, `order=` a free
number near "Cable into the sea"), one import in `blender/lessons/__init__.py`; the learning set's model (see step 1:
`tools/make_test_lay.py` + `tests/data/` + the copy in `fresing_render/data/`, only if a variant is needed); function
entries' `lesson="lay:<step>"` (`core/functions/<family>.py`); a PC-check line; the guide `docs/guide/030-learn.md`
(the Learn chapter) + a picture; a real-app test.

## Goal

A learning set **"Lay vessel"** in the Learning hub: on an invented workboat, the user draws ONE power cable from a small
carousel with a loading arm through the tensioners and over the stern chute into the sea, lets both tensioners grip it,
animates the lay and ends with a camera that looks at the touch-down. Short, plain steps, the way the other lessons
teach.

## The owner's picks and words

Study 0532 pick 7 ★ "workboat" (the invented line, public, small); **n8** "lesson model with a small carousel too" (+
loading arm, not a reel); **n6** "cut-away shows the touch-down" (the lesson's camera shows it); owner 5 Dec 23:5x: **the
lay only – no pull-in, no quadrant** (those are 0532g / 0532h). User tests C7 asked for "cable over sheaves and into the
sea". The cable-lay line is the owner's main goal: the lesson must work every time on his PC.

## Background (facts on `main`, 0.2.517)

- `tools/make_test_lay.py` (0532b) writes **TEST.LAY** (`tests/data/test_lay.step`, a copy in `fresing_render/data/`):
  0234's workboat hull, a carousel r 2000 with a loading arm and guide sheave, two tensioners, two deck rollers, the stern
  chute **and a quadrant beside the chute** (for 0532g). The cable is not in the file.
- `blender/paths.set_up_lay_line(scene, seconds, speed, depth, layback, sea, tracks)` does what a user does (the "Arm
  slew" joint, the plain clicks `lay_clicks`, wind on the carousel, into the sea, the animation "Lay"; `tracks=True` adds
  the four tensioner tracks so both tensioners GRIP – 0532c). `tools/ui_test_lay_line.py` drives it in the real app.
- Lessons: `blender/lesson.py` (`Lesson`, `Step`, `import_model`, `lesson(...)`, chapters – 0304), one module per
  learning set in `blender/lessons/` (`weather.py` is a short one to copy the shape of); CLAUDE.md section 6 "the lesson
  rule" (each step's `do` = the button's own call; the set's build runs `lesson.run(scene, "<set>")` first; every
  function a step teaches gets `lesson="<set>:<step>"` – now in `core/functions/<family>.py`, task 0585d2).
- Tour sets: one file per set in `blender/tour_sets/` (`sea_cable.py` is the nearest: sea, cut-away, a check per stop).
- A Learning hub project draws **Metric** (0536 pick 9) – the lesson's numbers are metric.
- Study 0532's lesson outline (`tasks/0532-study-one-continuous-cable.md`, "Learning set 'Lay vessel' – outline"),
  shortened to the lay only.

## Do

1. **The model:** the quadrant and its pedestal are not part of this lesson. Either the set's build leaves them out at
   the import (the app's own "leave out" – 0342) or `make_test_lay.py` gets a `--lesson` switch writing
   `test_lay_lesson.step` without them (no second copy of anything else). Pick the one that keeps the project small and
   the lesson's Import step honest (the user imports what he sees); say why.
2. **The steps** (each a button the user presses, its `do` = that button's own call; about 8):
   1. Import the lay line.
   2. Add joint: the loading arm slews (rotate, "Arm slew").
   3. Draw cable route: click the carousel's coil, the guide sheave, the tensioners' rollers, the deck rollers, the
      chute, Enter → ONE cable wound on the carousel.
   4. Into the sea: water depth 20 m, layback 30 m → the top tension shows in the cable's panel.
   5. The tensioners: Add track × 4 with the cable as speed → both tensioners **grip** (0532c's Grip; the pads close on
      the cable's Ø).
   6. Animation "Lay": 12 m/min for 10 s, Build & play – the cable pays out from the turning carousel.
   7. The camera at the touch-down: Sea cut-away on, a camera under water that keeps the touch-down in view (n6) – use
      the app's camera buttons; if the cut-away hides the touch-down at today's settings, set the cut so it does and
      write what 0532d (n6, held) should make automatic.
   8. A Draft still of the stern.
   "What next" line at the end: MBR along the whole cable and the tension at each station come with a later update
   (0532d) – one line, no promise of a date.
3. **The learning set** `lay` ("Lay vessel") in the Learn window's sample chapter, its build running the lesson first,
   stops with `_check`s (one cable, both grips, the carousel turns while paying out, the touch-down in the camera's view
   – a projection test, not a picture compare).
4. **Visible:** guide (Learn chapter: the set's paragraph + one picture at 2560 px, checked at 100 %), function entries'
   `lesson=`, PC-check line `app.lesson_lay` (runs the lesson's steps by their own calls and times the Build), search
   words "cable lay", "carousel", "tensioner", "lesson".
5. **Real-app test:** the whole lesson from an empty project, then Save → Open → Build again (the set must survive a
   reload); the time of Build in the report (2- / 4-core machine named).

## Done when

- [ ] the "Lay vessel" learning set and lesson, the lay only (no quadrant, no pull-in), ~8 steps, each a real button
- [ ] both tensioners grip; the carousel turns; the camera shows the touch-down
- [ ] the real-app test from empty + after Save → Open; PC-check line; guide + picture; function `lesson=` entries
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (Learn →
      Lay vessel, step by step on his PC)
- [ ] TASKS.md: this row done; 0532d's row: add "and 0535's lesson gets its MBR / tension step" if it is still open

## Not in this task

MBR along the cable and tension per station (0532d – held), the second end over the quadrant (0532g), the first-end
pull-in at a turbine (0532h), a whole-job lesson (later, if the owner asks). Nothing of the private demo vessel.

**Running beside it (lead 13 Dec 13:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first, a task
that has merged frees its files; whoever merges second merges `main` first):**
- **0537d** "How do I …" chapter (one new chapter file at the start of `docs/guide/`, the guide's search test data).
- **0621f** workshop looks in the tab (new `blender/ui_maker_looks.py`, one call per place in 0620's tab files, the
  workshop's tour set, `pccheck/lines/scene.py`, `core/functions/`, `docs/guide/100-scene/05*`, `docs/SEARCH-WORDS.md`,
  `tests/data/compat/fields.json`).
- **0510** ambientCG in the picker – restarted 13 Dec from its 10 Dec branch (`core/ambientcg.py`,
  `blender/lib_ambientcg.py`, `tests/test_ambientcg.py`, `tests/test_polyhaven.py`, `docs/COMPANY-USE.md`, the licence
  notices, `pccheck/lines/`, `core/functions/`, the guide's asset-library section).
- **0536j** units in lessons, guide and tooltips (`blender/lessons/*.py` texts, `docs/guide/020-start-here.md#units`,
  one-word tooltip edits in many files – single lines).
- **0535** learning set "Lay vessel" (new `blender/lessons/lay.py`, new `blender/tour_sets/lay.py`, `lessons/__init__.py`
  one import, `tools/make_test_lay.py` + `tests/data/test_lay*.step` + the copy in `fresing_render/data/`, guide
  `docs/guide/030-learn.md`).
- **0579c** screen corners (new `blender/ops_screen_shape.py`, one line in the screens' shared row) and **0579e**
  ready-made screens (new `core/screen_models.py`, `blender/screen_models.py`, `blender/ops_screen_models.py`, fields
  appended to `FRScreen` in `blender/screens.py`, one line in the shared row / the Add menu): **0579c and 0579e run side
  by side** – only 0579e edits `blender/screens.py`; each adds its own one line in `ui_screens.py`; both add a paragraph
  to `docs/guide/100-scene/140-props.md#screens` (0579c under "Shape", 0579e under "Ready-made screens").

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 13 Dec 2026 – branch `ccr-29720fd3-al3cuh`, version 0.2.523.

**What changed:**
- **Model (step 1):** `tools/make_test_lay.py --lesson` writes `test_lay_lesson.step` (250 parts, 0.8 MB, in `tests/data/`
  and `fresing_render/data/`, byte for byte the same): the test lay line WITHOUT its quadrant and pedestal (3 parts less,
  root still `TEST.LAY`). Why this option: the owner imports exactly what the lesson works on – no hidden parts, no
  import option to explain, the quadrant (0532g) cannot get in the way of the cable or the clash check; the maker and
  its tests stay one file.
- **Lesson `fresing_render/blender/lessons/lay.py`, 9 steps**, each a real button: Import · Add rotate joint (the
  loading arm, Z up at the arm's pivot) · Draw the lay line (carousel → guide sheave → 4 cable rollers → both tensioners →
  2 deck rollers → stern chute; power cable Ø 120 mm) · Sea end (sea on, 2 m water level, 20 m deep, 30 m layback) ·
  Grip (both tensioners) · Cable motor (2 m in 10 s, "Lay") · Build & play · Camera (under water, inside the cut-away,
  looking at the touch-down – "Touch-down", 14 mm) · Draft picture in the render queue. `done` checks hold however the
  user did it (a user's own arm joint with −Z counts, a lying axis does not and says why; the import camera does not
  count even with the cut-away on). The last step's NEXT line says MBR and tension come in a later update (0532d).
- **Learning set "Lay vessel"** (`tour_sets/lay.py`, order 225; its build runs the lesson's View recipe): stops
  `lay_line` (animation "Lay", the carousel turns, arm swings, tracks run) and `lay_touchdown` (shot from the camera).
- Function list: `paths.lay_line` → `lesson="lay:3"`, `paths.grip` → `lay:5`, `animation.motor` → `lay:6`, tour /
  PC-check links; `learn-lay` in `READING`.
- PC-check line **`app.lesson_lay`** (Build it yourself from the import, every step's button, Build timed, grips, queue,
  camera sees the touch-down).
- Guide: 030-learn.md "Sample projects" – the Lay vessel paragraph (anchor `learn-lay`) + one 2560 × 1440 picture
  (`docs/img/lesson_lay.jpg`, the touch-down camera, Cycles); the camera tip after Open. No row in `docs/SEARCH-WORDS.md` (its 80-row limit is reached; "tensioner" → `#grip` and "lesson" → `#learn`
  were there); the question "lesson to lay a cable from a carousel" in `guide_questions.json` finds `#learn-lay` in the
  top 3 by its own text. Dumps `functions_dump.json`, `pccheck_dump_0585d1.json`, `tour_dump_0585d3.json` written again
  (`--write`); the tour's stop cap in `tests/test_tour.py` 200 → 260.
- Tests: `tests/test_lesson_lay.py` (model, steps done another way, after Build, grips / carousel / camera, Save → Open →
  Build again), `tests/test_lessons.py` (View = Show me = Build it yourself for "lay"), real-app `tools/ui_test_lesson_lay.py`
  (META `lessonlay`, 33 checks: from an empty app, every step by its button, picture, queue, Save "Lay vessel é.blend",
  Open, Build again, the camera still sees the touch-down at both ends of the lay).

**Tested and measured** (4-core web machine, Intel Xeon 2.3 GHz, the lesson model):
- Whole lesson (Build it yourself, PC-check line): 5.8 s; Build 0.53 s; tour set build 6.8 s; both stops' checks pass
  ("2 grips, 2.00 m paid out, layback 30.00 m, top tension 6.12 kN, 0.23 mm off the stations"; "touch-down 26.1 m in front
  of the camera").
- Real app: 33 / 33 (47 s; Build 0.49 s, Build again after Open 0.50 s).
- **Step 7 – the cut-away and the touch-down:** at today's settings the cut-away does NOT hide the touch-down for the
  lesson's camera – the camera stands inside the cut box, under water, 16 m aft and 8 m beside the touch-down (checked by
  renders and by `sees()` at the first and last frame). A camera outside the box under water sees only fog (clarity
  10 m), and 0532d's prep found none of the test cameras sees it through today's box. **For 0532d (n6):** fit the cut
  box round the touch-down automatically (0532d_prep's `core/sea_cut_fit.py`), so any camera – not only one placed
  inside the box as this lesson does – shows it; then this lesson's camera step can be a plain "Where I look now".
- GitHub: 5 full runs + 1 re-run of one job. Run 1 red (a stop title over 32 characters; the placeholder `since`
  0.2.536 above the branch's version); run 2 red (the Learn window's sample order in `test_lessons_basics.py`, the three
  frozen dumps – function list, PC check, tour – written again, the search words' 80-row limit: my row taken out, the
  question still finds `#learn-lay` in the top 3; plus r48, the lifting drawing's drag count, a flake – green in run 1);
  run 3 green after re-running one flaky job (r39 "project names": the browser closed again); after the claim and the
  merge of `main` a full run (not a catch-up: the dumps were written again) red on the tour's 200-stop cap (202 with
  `main`'s new stops – raised to 260) and the known flaky `test_drag_is_no_slower_with_the_plan`; run 5 green, `main`
  fast-forwarded to it (reuse).

**Owner's check** (on your PC, after the update):
1. Fresing > **Learn…** → **Lay vessel** → **Build it yourself** (or **Show me**).
2. Follow the 9 steps; each card says which button. You should see: the cable from the carousel over the stern chute
   into the sea; both tensioners gripping; at **Build & play** the carousel turns, the arm swings and the tracks run.
3. Step 8 makes the camera **Touch-down**: press Numpad 0 – the cable hangs to the seabed and lies along it towards you.
4. Step 9 puts a Draft picture in the render queue: **Start queue**.
5. Save, open the project again, **Build & play**: the view goes back to the import's camera (Build puts back the first
   camera) – click **Touch-down** in 5 Scene & Render > Camera to look at the touch-down again.

**Open points / follow-up tasks:**
- 0532d (held): MBR / tension step for this lesson (added to its row), the fitted cut-away (above).
- After reopen + Build the first-remembered camera comes back (as for every project); the guide says how to pick
  Touch-down again.
- Subagents: none (the task was small enough for one session).
