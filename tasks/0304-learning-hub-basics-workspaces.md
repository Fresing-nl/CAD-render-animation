# 0304 – Learning hub round 2: a Basics chapter, one short lesson per workspace, the owner's example models

**Who:** worker · **Status:** open – can start; **`tour.py` only after 0467 has merged** (update your branch to `main`
first) · **Branch:** `task/0304-hub-basics`
**Started by:** lead, 23 Nov 2026 (owner's list, 23 Nov 19:39: "Tutorial / learnhub improvements and additions, like
moving and placing an object, not purely the functions. How to move the user's perspective. How to place camera views
and animate them. Let the user know how the app works." – "The different learnhub tutorials teach the user to use the
different workspaces." – "I have a few 3D models that can be added, to be used for the learnhub or just for examples.";
owner's click box 23 Nov: the models are his own and may be public). **Brief rewritten 3 Dec 23:4x** on today's hub
(owner 23:4x: "0304 fresh brief") – the 23 Nov brief was written before 0434, 0447 and 0450 rebuilt it ·
**Model:** Opus · effort Medium
**Area:** Learning lane – `blender/lessons/` (new modules, e.g. `basics.py`, `workspaces.py`), `blender/lesson.py`
(only if a step kind is missing, e.g. a check that the view moved), `blender/ui_tour.py` / `ops_learning.py` (the
Learn window's chapter list – additively), `blender/hub_progress.py` (if the counts need the new chapter),
`blender/tour.py` (new sets / stops, additively, after 0467), new learning-model files for the owner's models
(`tests/data/` + `fresing_render/data/` copies); guide, tour versions, function entries `lesson=`, CHANGELOG.
**Not:** the hub's progress line and View / Show me / Build it yourself flow (0447, merged – reuse it), the workspaces
themselves (`core/workspaces.py`), the side panel's look (0481's study), the exploded views (0480's study), lessons for
the sets in 0457's **P2** (tool change, toolpath, double-arm, cable, drum, sea cable – the owner has not picked yet), the
**Education workspace's behaviour** (0457's **P1** – not picked yet).

## Why

Today's hub teaches **functions** on the learning sets (lessons for the crane, the mill, the weather). The owner wants it
to teach **how the app works**: moving the view, selecting, moving and placing, cameras – and what each workspace is
for. 0447 (0.2.337) settled how a lesson opens, asks and shows progress; this task fills it.

## Read first

`tasks/0447-hub-view-asks.md` (what the hub is now), `tasks/0434-*.md` and `tasks/0450-*.md` (the learning sets'
framing), CLAUDE.md section 6 (the lesson step rule), `blender/lessons/crane.py` (how a lesson is written),
`core/workspaces.py` `BUILTIN` (15 workspaces today: Essentials, All functions, CNC & machining, Offshore & cable laying,
Product design & R&D, Client view, Education & training, Lifting plans, Sales, Quick render, Animator, Reviewer,
Welding, Machine builder, Video producer), the B-block reports' hub rows (0439–0441, 0455–0457: search "hub",
"lesson", "Learn").

## Do

1. **Basics** – the first chapter of the Learn window: how the app works (the two panels, sections 1–8, workspaces,
   Make, saving and backups); move the view (orbit, pan, zoom with mouse and touchpad, numpad views, frame the
   selection); select parts and sub-assemblies; move and turn a part or a model (Place, 0292); place a camera and save a
   view; animate a camera (camera path, ride along, turntable); render a picture (Render this view – after 0467 its
   settings window). Each a **Show me / Build it yourself** lesson with `done` checks – a view move checked by the
   view's change, not by a key press.
2. **One short lesson per workspace** (not All functions, not Client view): what it is for, what it shows, on the
   fitting learning set. The lesson switches the workspace and back at its end.
3. **The owner's example models:** he attaches them in this session (ask him in one "WAITING FOR YOU:" line once 1–2
   are done; go on with the rest while you wait). Before adding one, ask per file that it holds nothing of the Fresing
   400 and nothing of an employer or client (CLAUDE.md section 6); check size and real scale; add them as learning sets
   or examples (Test models lane rules: both copies; © Fresing). No answer within the session → an open point, the
   rest merges.
4. **Words:** plain, short, for a CAD engineer new to rendering and for a salesman; every step says what to look at.

## Done when

- [ ] Lessons pass View / Show me / Build it yourself (`tests/test_lessons.py`); tour versions recorded; every new
      stop's check; one real-app run of the Basics chapter
- [ ] Guide (Learning hub) + pictures; function entries `lesson=`; tests of your area locally; lane runs while building;
      **one `[full run]`** green; version claim; merged; released (CLAUDE.md section 2); report with an **"Owner's
      check"** line (Help > Learn…: Basics first, one lesson start to end)

**Running beside it now (lead 3 Dec 23:4x – one owner per file; replaces any older block in this file; check
`git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
- merging (claim 0.2.340): **0467** `blender/ops_render_view.py`, `render_view_settings.py`, `form_window.py`,
  `ops_main.py`, `tour.py`, `core/view_render.py`, `tools/ci_real_app.py`, `ui_test_render_stop.py`,
  `ui_test_render_view_window.py`
- green, claims next: **0345** `blender/build.py`, `reimport.py`, `decals.py`, `lifting.py`, `lifting_rig.py`,
  `place.py`, `weld_cad.py`, `tools/update_timing.py` · then **0385** `.github/workflows/assets-release.yml`
- waits for the owner's OK on pictures: **0287** `blender/ui_material_picker.py`, `core/cad_materials.py`, `chips.py`,
  `colour_words.py`, `machining.py`, `materials_lib.py`, `part_types.py`, `part_types_data.py`, `rules.py`,
  `data/look_costs.json`, `data/material_pictures/`, `tools/plate_pictures.py` · **0402** `core/sea.py`, `sea_types.py`,
  `core/locations.py`, `blender/surroundings.py`, `sea_settings.py`, `ops_sea.py`, `ui_sea.py`, `ui.py` (the sea rows),
  `ui_vessel_motion.py`, `blender/locations.py`, `tools/sea_types_pictures.py`, `ui_test_sea.py`
- running: **0479** new `core/lifting_gear.py`, `lifting_hang.py`, `lifting_hoist.py`, `lifting_library.py`,
  `lifting_set.py`, `lifting_shapes.py`, `lifting_snap.py` · studies **0480**, **0481** (findings only, no shared file)
- briefed, waiting: **0360** (after 0287 and 0350b) `blender/materials.py`, `finishes.py`, `material_pictures.py`,
  `ui_material_picker.py`, `data/look_costs.json`
- this wave: **0350b** `blender/build.py` (after 0345), `logic.py`, `materials.py` (the LOOK_VERSION < 4 branch only),
  `rule_sets.py`, `handlers.py` (`_upgrade_steps`), `gcode.py` (`upgrade_runup`) · **0482** `blender/ui.py` (the 1 Import
  and 2 Structure headers only), `ui_motion.py` (the "Explodes:" line only), `ui_top.py`, `workspaces.py`,
  `house_import.py`, new `blender/panel_cache.py` · **0362** `blender/props_scale.py`, `people.py`, `person_rig.py`,
  `surroundings.py` (after 0402 has merged; its props / materials parts only) · **0304** `blender/lessons/`,
  `lesson.py`, `ui_tour.py`, `hub_progress.py`, `tour.py` (after 0467 has merged; additively) · **0487** (after 0385)
  `tests/test_update_reuse.py`, `tools/ui_test_material_picker.py`, `tools/ui_test_render_stop.py` (after 0467) ·
  **0483–0486** findings only, no shared file
- Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`,
  `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`, `CLAUDE.md`, the version files at merge time.
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL`: if another task raised it first, add one more.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 3 Dec 2026, branch `claude/eager-babbage-jh2gkt`.

**What changed:**
- **Basics chapter** (`blender/lessons/basics.py`, set "basics" on the test crane): 7 lessons, 3–7 steps each – How the
  app works (left panel, sections, workspace, Make, save + backups), Move the view (turn, slide, zoom, front, frame
  selected), Select parts, Move and turn a model (unlock, 1 m, 90°, lock), A camera and a saved view, Animate a camera
  (three cameras, a camera path, Build & play; turntable), Render a picture (Render this view, Draft, smallest size).
- **Done checks:** a view step is done when the main 3D view itself turned / slid / zoomed / looked along an axis /
  framed the selection since the step was pointed at (`lesson.view_changed`), whatever input did it; a "look" step
  (`read=True`) waits for **Got it** (the Build mode's Do-it button); a workspace switch counts however it was made
  (`lesson.seen` marks, stored in the project, so undo takes them back).
- **Workspaces chapter** (`blender/lessons/workspaces.py`): 14 lessons (every built-in workspace but All functions, the
  Client view and Full access), 3 steps each: switch to it, look at the one thing it is for, back to All functions.
- **Learn window:** Basics first, then Sample projects, then the folded Workspaces chapter; window 780 px high.
- Tour: new set "basics" (stops `basics_place`, `basics_flight`), the `lessons` stop names both chapters; function
  entries linked (`lesson=`); `tests/test_lessons_basics.py`; real-app test `ui_test_lesson_basics.py` (group machines);
  guide: Learn chapter (Basics, Workspaces, Sample projects, Got it) + the Learn window picture.

**Tested and measured** (4-core web machine, test crane):
- `tests/test_lessons_basics.py` 40 passed (~71 s): View = Show me = Build it yourself for all 21 new lessons; every
  step false before its do and true after; a workspace lesson's look is shown in that workspace and ends in All
  functions. `test_lessons.py` 13 passed.
- Real app (`--only lessonb`): 31/31 in 0.7 min – the Basics order in the window, How the app works to the end with Got
  it and a workspace switched another way, **Move the view done by real input** (middle-mouse drag, Shift + middle drag,
  wheel, Numpad 1, Numpad .), Move and place with Show me to the end.
- The basics tour set builds in 0.7 s; `test_tour_clash.py` for it: 0 clashes.

**Runs:** 4 test runs. 1 lane run while building; `[full run]` 1 red (tour place / camera-path checks, stop title, compat fields, stop order), 2 red (tour-b: the flown camera looked past the crane – Look now At the model; plus a flaky suite-9 test outside this task), 3 green (47236877218). Claim 0.2.349 (took over 0495's expired claim after ~6 h of others' claims); the catch-up push ran full (main brought core files): green (47304807515); main fast-forwarded to 3002555f.

**Open points / follow-up tasks:**
- **The owner's example models (item 3): not added** – no models were attached in this session. A follow-up task can add
  them as learning sets once the owner attaches them and confirms per file that it holds nothing of the Fresing 400, an
  employer or a client.
- Found while testing: a simulated `WHEELINMOUSE` does nothing in the 3D view; `WHEELUPMOUSE` zooms (test uses it).

**Owner's check:** Help/Fresing > Learn…: Basics is the first chapter; start **Move the view** with Build it yourself and
turn, slide and zoom with your mouse – each step goes on by itself; then one Workspaces lesson start to end.
