# 0622 – Doors that open (briefs of 0622a–d)

**Lead review done 12 Dec 2026 01:2x** (from the prep's draft, `tasks/0622_prep/DESIGN.md`). One file, four pieces;
each piece is its own worker session (its row in TASKS.md). The owner's questions (DESIGN §11, Q1–Q8) are built with
the **★ answers** unless the owner says otherwise before a piece starts (then the lead updates this file).

**The owner's note during the prep** (11 Dec): roller doors roll into a roll at the top – in the prototype and
in 0622a below.

**Starts when** 0620a–d are on `main` (they are). 0622d also waits for **0620e** (running: it adds the set "maker"'s
tour stop, PC-check line and guide chapter the doors join).
**Order** (0585 rules): **0622a** first and alone → **0622b ∥ 0622c** → **0622d**.
**Lanes:** Surroundings maker lane. Overlap to watch: **0621a–d** (looks; 0621a running) touch `maker_workshop.LOOKS`
and `ui_maker_looks.py`, never the files below; **0623** (runway cranes) uses `AFTER` and may edit `core/workshop.py` –
not at the same time as 0622a.
**Prototype:** branch `prep/0622-doors-that-open` – take the files named in DESIGN §9 (`git checkout
origin/prep/0622-doors-that-open -- <file>`); never merge the branch.

```
0622a (API: core + hook + joints batch) ──► 0622b page + props ∥ 0622c lead motions + checks ──► 0622d visible bits
```

---

## 0622a – Doors that open P0: the doors in the scene

**Who:** worker · **Status:** open · **Branch:** `task/0622a-doors-scene`
**Model:** Opus · effort High · **Area:** new `core/workshop_doors.py`, new `blender/maker_doors.py`; small shared
edits: `core/workshop.py` (`_build_opening`'s sectional branch only), `blender/maker_workshop.py` (`NOT_MACHINE`,
`PROBLEMS`), `blender/joints.py` (`batch_made`, an addition), `fresing_render/__init__.py` (register call)
**Not:** `props.py`, `ui_maker_workshop.py` (0622b), lead-motion code beyond a plain `open_all` helper (0622c).

### Goal

Every door of the workshop that can open is a small app-made model with one joint that hangs in its opening and moves
and changes size with it; roller curtains and sectional panels run along their box / tracks.

### Background

DESIGN §1–5, §9 (what to take from the prototype), `numbers.json` (measured on the web machine). 0620a's hooks:
`LEAF_HOOKS` (claims / make / update / remove), `AFTER`, `write_mesh`. 0617's `workshop_crane.py` for marking an
app-made model and its joints.

### Do

1. Take `core/workshop_doors.py` and `blender/maker_doors.py` from the prototype. Add `joints.batch_made(scene, objs)`
   (tells the running `_batch` these objects were made in it) and use it in `maker_doors.finish` instead of writing
   `joints._BATCH`.
2. Take the prototype's `core/workshop.py` sectional branch (still tracks = `workshop_doors.track`, still panels =
   `panel_place`) and `maker_workshop.NOT_MACHINE`; add `maker_workshop.PROBLEMS` (functions `ws -> [Problem]`) that
   `checked` adds to `W.check`, with `workshop_doors.problems` in it (headroom for a sectional's bend, a sliding gate's
   room beside its opening, a wrong hand / style).
3. `maker_doors.register()` from `fresing_render/__init__.register()` (HOOK in `LEAF_HOOKS`, `finish` FIRST in
   `AFTER`); `unregister` takes both out.
4. **R2:** run Sort parts into groups and 3 Looks on a project with doors; if they take door parts, leave roots tagged
   `fr_ws_doors` / `fr_wcrane` out the way the house is left out.
5. Tests: the prototype's two test files as `tests/test_workshop_doors.py` / `tests/test_maker_doors.py`; the 25k test
   with time boxes from `numbers.json` × 2 (or as a Heavy number). `tools/compat_fields.py --record`, mark the four
   `fr_ws_door*` keys **derived**.

### Done when

- [ ] The example workshop has 7 doors, 8 joints; each stands in its opening (`opening_spec`) within 1 mm
- [ ] A corner / opening move or size change keeps every door's objects and joints (names, values), limits follow
- [ ] A kind / style change remakes the door; removing the opening (or making it a window) removes it
- [ ] Sectional panels on the track within 0.5 mm (core) and the nodes within 1e-5 m of the core
- [ ] A roller curtain winds onto its roll: no stretch, its top edge on the barrel, nodes within 1e-4 m of the core;
      the roll shows on end plates or sits in a hood (`hood`)
- [ ] Drivers are simple expressions; the root is out of the clash check and out of Place the machine
- [ ] Save / reopen keeps values; undo after a change gives the doors back
- [ ] At 25,000 objects: 7 doors made ≤ ~5 s, a corner move ≤ ~0.4 s (web machine numbers)
- [ ] Tests added; lane runs green, one `[full run]` green; report

### Report 0622a

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/cad-render-task-0622a-iv3an0`.

**What changed:**
- From the prototype (`prep/0622-doors-that-open`): `core/workshop_doors.py`, `blender/maker_doors.py`, the roller and
  sectional branches of `core/workshop._build_opening`, `maker_workshop.NOT_MACHINE`; the two test files kept whole
  (`tests/test_workshop_doors.py`, `tests/test_maker_doors.py`).
- `joints.batch_made(scene, objs)` (addition) instead of the prototype's write into `joints._BATCH`.
- **A fault the prototype's tests missed:** every moving leaf and roller bar hung at the world's origin – `joints.create`
  read a member made in the batch from Blender (`matrix_world`, still the identity). `create` now works a told member's
  place out from its parents (`world_of`); a new test checks every closed door part against the core model (< 1 mm).
  Also in CLAUDE.md section 8.
- `maker_workshop.PROBLEMS` (functions `ws -> [Problem]`, added in `checked`) with `workshop_doors.problems`; the doors'
  problems are remarks (`stops` False: the door is built, it does not fit), a swing angle outside 30–180° named too.
- `maker_doors.set_choices(scene, oid, hand=, style=, swing=, hood=)` – the API 0622b's page fields call (validated,
  one workshop change). A door's shape now includes its hand where the joint turns / runs the other way (single leaf,
  sliding gate): a hand change makes it again with the same joint name.
- `maker_doors.register()` / `unregister()` from the package's `register()` (LEAF_HOOKS, `finish` first in AFTER,
  PROBLEMS). `open_all` stays a plain helper (0622c makes it the button).
- **R2 checked:** Sort parts into groups took all 10 door parts of the example and repainted them. `logic.sortable_parts`
  now leaves out objects tagged `fr_ws_door_key` (doors) and `fr_wcrane_part` (0617's cranes, same fault) – so group
  looks (3 Looks) never reach them either. Test `test_sorting_and_looks_leave_the_doors_alone`.
- `tests/test_maker_workshop.py`: three tests assumed no leaf hook was registered (expected the claimed leaves, and one
  cleared `AFTER` for good) – now they expect the doors / keep and restore the hooks.
- `fields.json`: `fr_ws_doors`, `fr_ws_door`, `fr_ws_door_key`, `fr_ws_door_shape`, `fr_s0` = derived (only these
  five added; `--record` also rewrote ~70 stale `files` lists of other keys – left out to keep merges small).

**Tested and measured** (web machine, 4 cores, Blender 5.2.3 as a Python module): the example workshop 7 doors /
8 joints, each door part within 1 mm of the core model; sectional nodes vs core 5.4e-7 m, roller curtain 1.5e-6 m;
at 25,000 objects: 7 doors made 4.5 s, a corner move 0.35–0.42 s, a door added 1.7 s, a sectional slider step 0.08 s
(prep: 4.3 / 0.37 / 1.6 / 0.07) – time boxes in the test at twice the prep's numbers. Locally: the doors' 31 tests,
the workshop / maker / crane files (621 tests), joints-batch, lead motions, part rows, model update, couplings, compat
fields.

**Open points:** 0622b – the fields call `maker_doors.set_choices`; `opening_open` for a door sets the joint (DESIGN
§6). 0622c – R1 (rows of a remade door's old joint), R8. EEVEE look of the curtain / panels only on the owner's PC (R6).

**Runs** (0.2.485, released 12 Dec): one `[full run]` green (80 min wall time – GitHub's runners were
slow that night); the first catch-up as 0.2.478 went red once on the quiet-window test (`ui_test_quiet`, Full access:
the redo panel back – passes locally 148/148, green on re-running the one job). The fast-forward to `main` was then
refused (a queue-file commit seconds before) and my chained `--unclaim` gave the claim back anyway: queued again
(my fault: never chain `--unclaim` after the push). Claimed again as 0.2.485: its full run
(a hand-settled merge of `fields.json` makes it full) went red three times on 0647's Blender switch test (`ui_test_switch`,
"the pill is drawn with no mouse move", pill 0 – the top bar not repainted within 1 s; also red once on 0534's run,
passes locally 23/23) and green on the fourth attempt of that one job. **Lead:** 0647's switch check is flaky on
GitHub's runners – worth a small follow-up in its lane.

---

## 0622b – Doors that open P1: the page

**Model:** Opus · effort Medium · **Branch:** `task/0622b-doors-page` · **Needs:** 0622a on `main`
**Area:** `blender/props.py` (`FRMaker` get/set fields), `blender/ui_maker_workshop.py` (`draw_openings`)
**Not:** `maker_doors.py` (0622a's – ask for a change there through the lead), lead motions (0622c).

### Do

1. `FRMaker.door_hand` (Left / Right), `door_style` (Swing / Sliding), `door_swing` (30–180°), `door_hood` (Shows /
   In a box): get/set into the picked
   opening's `more` through `maker_workshop.set_opening` (as 0620's opening fields). Tooltips per CLAUDE.md 6.
2. `opening_open` for a door that opens: get = joint value / travel, set = `joints.set_value` only (no workshop
   rebuild). Decide with the lead how `Opening.open` follows (DESIGN §6, Q2 ★: the joint is the truth, `open` written
   when the door is remade).
3. `draw_openings`: the rows of DESIGN §6 for a door that opens (Hinges for a single door, Gate for a gate, Opens to
   for hinged), the panel stays still (rows always there for an opening kind, greyed when not used).
4. Tests: each field round-trips through the text; the slider moves the joint and not the workshop's parts
   (count rebuilds); a still window's Open behaves as before.

### Done when

- [ ] The picked door's hand / style / swing change the door at once; the slider opens it (≤ 0.1 s a step at 25k)
- [ ] Tooltip check clean; screenshots of step 4 checked (`tools/ui_screens.py`)
- [ ] Tests; lane runs green, `[full run]` green; report

### Report 0622b

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/task-0622b-doors-2h3m7v`.

**What changed:**
- `props.py` `FRMaker`: `door_hand` (Hinges: Left / Right), `door_style` (Gate: Swing / Sliding), `door_swing` (Opens to,
  30–180°, shown in degrees), `door_hood` (Roll: Shows / In a box) – get / set into the picked opening's `more`, one
  workshop change each (`MW._change`, the same edit as `maker_doors.set_choices`, plus `open` – below). A window or a
  still opening shows the defaults and writes nothing. `fields.json`: the four marked derived (only these four added).
- `opening_open` for a door that opens: get = the joint's share of its range (0 closed … 1 at its upper limit), set =
  `joints.set_value` only – no workshop change, no rebuild (counted in a test). A window keeps 0620's drawn open.
- **Q2 ★ as decided:** the joint is the truth. `Opening.open` is written only when the page changes what the door is
  (Kind, Hinges, Gate – the door may be made again): the joint's value as a share of the model's travel (90° for a
  hinged leaf, the upper limit for a slide), so the new door starts where the old one stood. A corner / size change
  never remakes, so nothing is written then. Not done: a remake from elsewhere (Doors from layer) starts from the
  stored `open` – fine, those make new openings. A leaf opened past 90° (swing > 90) comes back at 90° after a remake.
- `ui_maker_workshop.draw_openings`: the four rows always drawn under Other side, greyed when not used
  (`door_rows(item)`: Hinges = single door / sliding gate, Roll = roller, Gate = gate, Opens to = hinged). "Open the
  doors" is left to 0622d (0622c's operator).
- `tests/test_maker_workshop.py`'s fields test: the sectional's Open now moves its joint (expects the joint, not the
  text). `tests/test_ui_maker_workshop.py`: the four door rows drawn for every opening pick.

**Tested and measured** (web machine, 4 cores, Blender 5.2.3 as a Python module): `tests/test_maker_doors_page.py`
(7 tests: each field round-trips through the text, the slider moves the joint and rebuilds nothing, a window as
before, a remade door starts where it stood, rows greyed by kind, tooltips, 25k); the Open slider at 25,000 objects
**0.085–0.09 s a step** (box 0.2). Also test_maker_workshop, test_ui_maker_workshop, test_maker_doors,
test_compat_fields; tooltip report: nothing new. Real app (xvfb): the page with a door, a roller (In a box), a
sliding gate and a sectional picked – rows laid out, greyed rows readable (pictures looked at, not committed).

**Open points:** 0622d – the "Open the doors" button row and the guide's door rows. 0622c – unchanged.

**Runs** (0.2.492, released 12 Dec): one `[full run]` green after re-running one piece; the catch-up after merging `main` (0622c in) ran full, red once on the same piece, green on re-running it. That piece is `test_drum_side_0409_independent::test_wind_speed_ten_layers_twenty_turns[LEBUS]` – a 1.5 s time box, 1.55–1.61 s on two slow runners, nothing to do with doors. **Lead:** that box is flaky on GitHub; worth a small follow-up in its lane. Claim taken at once from the queue, fast-forward checked, then unclaimed.

---

## 0622c – Doors that open P2: lead motions and checks

**Model:** Opus · effort Medium · **Branch:** `task/0622c-doors-motion` · **Needs:** 0622a on `main`
**Area:** new `blender/maker_doors_motion.py`, new `blender/ops_maker_doors.py` (`CLASSES`; `fr_client_view` only if
the button must work there – it should not)
**Not:** `props.py`, `ui_maker_workshop.py` (0622b – it draws 0622c's button by `bpy.ops` id once both are in; until
then the button is on the page only from 0622d).

### Do

1. `fresing.maker_open_doors`: make or refresh the lead motion "Open the doors" (DESIGN §5); one undo step.
2. **R1:** a door remade on a kind change: rows in every lead motion naming its old joint are moved to the new joint as
   a share of travel (hook after `maker_doors.finish`, or a `maker_doors.REMADE` callback list – agree with 0622a's
   merged code).
3. **R8:** a row whose values reach past its door's new limits gives one line in the lead motion's status.
4. Build check: Build with "Open the doors", play frames, the curtains and panels follow (keys on the joints only).
5. Tests.

### Done when

- [ ] One click gives a lead motion that opens every door; Build plays it; scripts-off file plays it (`-Y`)
- [ ] A roller → sectional change keeps the lead motion working
- [ ] Tests; lane runs green, `[full run]` green; report

### Report 0622c

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/task-0622c-doors-zr9g17` (the session's branch,
not `task/0622c-doors-motion`).

**What changed:**
- New `blender/maker_doors_motion.py`: `open_doors(scene)` makes the lead motion **"Open the doors"** or refreshes it
  (found again by its tag `fr_ws_doors_lm`, also after a rename; its seconds, description and animation steps stay): a
  row per door, sorted by opening id (o2 before o10), 0 → fully open (a slide to its upper limit, a hinge to 90° or
  less when it opens less far), staggered windows i/(n+1) … (i+2)/(n+1), Smooth, stage 1, 8 s.
- New `blender/ops_maker_doors.py`: the button `fresing.maker_open_doors` (one undo step; greyed with "no doors that
  open yet"; not in the Client view). 0622b / 0622d draw it on the page by its id.
- **R1:** `maker_doors_motion.after` sits in `maker_workshop.AFTER` right behind `maker_doors.finish`. It keeps a record
  on the scene (`fr_ws_door_joints`, derived: joint → opening, door shape, upper limit) and, when a door's shape
  changed (kind, gate style, hand) or its joint went while the door stands, moves every row in every lead motion that
  named an old joint of that door to its new joint, values times new / old upper limit (fully open stays fully open).
  A door that went leaves its rows ("missing"). No change to `maker_doors.py` was needed.
- **R8:** `lead_motions.NOTES` (a small addition in `lead_motions.py`: hook functions asked first by `status`); the
  doors' note gives "past the limits of <joint>" when a door row reaches past its joint's limits (it would otherwise
  read "moved by hand", since the joint stops at its limit). Pressing Open the doors again makes it fit.
- `fields.json`: `fr_ws_door_joints`, `fr_ws_doors_lm` = derived.

**Tested** (web machine, Blender 5.2.3 as a module + the real Blender): `tests/test_maker_doors_motion.py`, 7 tests –
the lead motion opens all 7 example doors and closes them; refresh after a door added / removed / swing changed;
roller → sectional, double → single, a hand change: rows follow with their share; a lower roller door gives the note;
Build with "Open the doors": joint values = the slider's at three frames, curtain on its bar, panels clear the opening,
keys only on the joints' motions; the saved file in the real Blender with `-Y` gives the same curtain, panels and leaf
places at three frames (1e-4). With the doors', workshop and lead-motion files: 101 tests green locally.

**Runs** (0.2.491): one `[full run]` green (run 48981971370, 84 min – GitHub ran few jobs at once), one catch-up
green (7.5 min); no red run. Subagents: none.

**Open points:** none of this is on the page yet (0622b / 0622d). Opening a door's row in an older project (before
this version) moves nothing at the first change, since that project has no record yet (before the baseline).

---

## 0622d – Doors that open P3: tour stop, PC check, function entry, guide, real-app test

**Model:** Opus · effort Medium · **Branch:** `task/0622d-doors-visible` · **Needs:** 0622b, 0622c and 0620e merged
**Area:** appends to `tour_sets/maker.py`, `pccheck/lines/scene.py`, `core/functions/scene.py`, `docs/USER-GUIDE.md` +
`docs/img/`, `docs/SEARCH-WORDS.md`, `tests/data/guide_questions.json`; new `tools/ui_test_maker_doors.py` (META);
the button row in `ui_maker_workshop.py` if 0622b left it out

### Do

DESIGN §8: function entry `maker_workshop_doors`, tour stop `maker_doors` (+ `changed=` on the set, `tour_versions.py
--record`), PC-check line `maker.doors` with a picture (`proto_render.py` as a model), the doors in
`heavy.maker_workshop`, the guide section with one picture, search words, a guide question, the real-app test.

### Done when

- [ ] Precheck clean (entry, stop, line, anchor); `tests/test_tour.py` and the PC-check line pass locally
- [ ] Real-app test green on GitHub; pictures looked at
- [ ] `[full run]` green, version claimed, merged, release checked; report

### Report 0622d

**Chat / date:** Claude Code on the web, 12 Dec 2026, branch `claude/fervent-johnson-3axunv` (the session's branch, not
`task/0622d-doors-visible`).

**What changed:**
- `maker_doors.set_up_test(scene)` (study 0571's example workshop round the model, the model in the hall's middle,
  "Open the doors" made), `check_places(scene)` (every door part against the core model at its joints' values NOW: a
  leaf turned on its hinge, a slide moved, the roller curtain's points by `curtain_point`, the sectional's by
  `panel_place`; the sectional's top panel's low / high edge) and `test_camera(scene)` – shared by the tour stop, the
  PC-check line, the Heavy line and the real-app test.
- **Tour stop `maker_doors` in a set of its own** (`tour_sets/maker_doors.py`, set "maker_doors", test mill), not in
  set "maker" as the brief said: "maker" holds the made-up DXF hall with ONE roller door (its stops and the PC check's
  maker.workshop check exactly one opening) and a project holds one workshop. Group Motion (order 1046, after the
  overhead crane): animation "Open the doors" at its middle; check = 7 doors, 8 joints, every part within 1 mm (measured
  0.001 mm), the lead motion's 7 rows, the sectional's top panel level. Tour clash check: 0 clashes.
- **PC-check line `maker.doors`** (scene.py, order 2577): the example, shut and every door 60 % open by its joint, every
  part within 1 mm, Open the doors' rows, a small picture from outside the front wall (roller, personnel and sectional
  door in view).
- **Heavy `heavy.maker_workshop`** gains a sectional and a personnel door in the hall's door wall (3 doors that open),
  times a door added and five steps of the sectional's Open, checks the doors' places, takes the two doors out again
  (so maker.workshop's one-opening check still holds).
- Function entry `scene.maker_workshop_doors` (order 1509 – 1503/1504 have no free number between them; panel = the
  maker window's page, button `fresing.maker_open_doors`, anchor `maker-doors`); `tests/data/functions_dump.json`
  rewritten (`test_functions_split.py --write`).
- `ui_maker_workshop.draw_openings`: **Open the doors** under the list of openings, always drawn (greyed by its poll).
- Guide: "Doors that open" as a paragraph with its anchor inside "Workshop: doors and windows" (a heading of its own
  made the guide's contents for chapter 5 taller than one screen – `test_the_box_and_the_contents_in_a_browser`), one
  picture `docs/img/maker_doors.jpg` (Cycles, processor); the old line "The doors stand still for now" replaced.
  `SEARCH-WORDS.md` (garage door, shutter, overhead door …), a question in `guide_questions.json`.
- `tools/ui_test_maker_doors.py` (META `maker_doors`, 9 checks): Simple's workshop (2 rollers + 1 personnel door), the
  roller's Open 0.6 (bar up 2.55 m, curtain within 0.001 mm, no part rebuilt, text unchanged), Ctrl+Z shuts it, the
  second roller's Kind → Sectional (a new door with its own joint – a kind change renames the joint "Sectional door o2";
  the roller's joint is gone, 0622c's R1 moves its rows), Open the doors (3 rows), Build, the last frame: every door
  where the lead motion puts it, the top panel level. Fields set as a button does (value + undo push), as 0620e's test.
- `tests/test_maker_doors_visible.py` (4 tests: the set-up, the check follows every joint and catches a leaf 10 mm off
  and a curtain whose nodes are off, the camera sees the front doors, the button ready); a test in
  `test_ui_maker_workshop.py` that step 4 draws the button.

**Tested and measured** (web machine, 4 cores): the tour stop's Go + check and its clash test; the PC-check line (bpy
module, 4 s, render 1.1 s at 320 x 180); the Heavy line scaled down (300 parts, 3 doors: corner 0.03 s, Open step
0.002 s, a door added 0.24 s); the real-app test 9/9 in the real Blender under xvfb (28 s); the doors', workshop page,
guide, function list and PC-check test files. Pictures looked at: the PC check's, the guide's, the two real-app ones.

**Runs** (0.2.499): two `[full run]`s – the first red on three pieces of mine (the guide's word list holds at most 80
rows: the doors' search row dropped, the question still finds the section; the tour and PC-check split dumps needed
`--write` for a new set / stop / line), the second green after re-running one piece (`test_lead_bars::
test_add_and_its_refusals_word_for_word`, rows 0 instead of 1 on GitHub, 16/16 locally, nothing of this task – green on
re-run). The catch-up after the claim ran full (the rewritten dumps are test data), red once on the known drum time box
(`test_drum_side_0409_independent` LEBUS, 1.505 s against 1.5 s), green on re-running that job. Subagents: none.

**Lead:** the stop is in a tour set of its own (`maker_doors`), not in set "maker" (reason above). `test_lead_bars`
may be flaky on GitHub's runners – worth a look in its lane, like the drum box 0622b named.

**Open points:** the EEVEE / GPU look of the curtain and panels (R6) only on the owner's PC. The real-app test sets
Open and Kind as a button does (value + undo push), not by dragging the slider.
