# 0535 – Lesson "Lay vessel": a cable from a small carousel over the stern into the sea (the lay only)

**Who:** worker · **Status:** open – can start (0532b 0.2.403, 0532c 0.2.477 merged) · **Branch:** `task/0535-lesson-lay`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
