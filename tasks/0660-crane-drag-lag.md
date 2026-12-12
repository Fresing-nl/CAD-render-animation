# 0660 – Moving a crane is laggy; a header button for the ground drawing (off by default)

**Who:** worker · **Status:** done (0.2.508) · **Branch:** `task/0660-crane-drag-lag`
**Started by:** lead, 12 Dec 2026 17:3x (owner's report on 0.2.492, his PC) · **Model:** Opus · effort High
**Area:** `blender/lifting_zones.py` (the live drawing + clearance), `blender/lifting_path.py` (the live rows,
`LIVE_EVERY`, the hook bar – only its cost, not its look), `blender/lifting_plan.py` (`live_outlines` / `outlines` only –
0612 works in its write functions), `blender/props.py` (ONE new field + nothing else), `blender/ui_header.py` (one
button), `blender/ui_lifting.py` (the four ticks' row only), PC-check line, Heavy line if needed, guide, tests.

## Goal

1. Moving a crane (a joint drag, the slew, a lead-motion slider, the crane moved as a whole) feels as smooth with the
   Lifting plan's checks on as without – also with a big model beside it (the owner had an imported engine of 1,170
   parts next to the crane).
2. **One button in the 3D view's header** turns the **ground drawing** on and off – the red exclusion zone, the blue
   outlines from above, the reach rings and the ground footprint. **Off by default** (new and existing projects). The
   bar at the hook ("no chart · set-up: red") is **not** part of it – it stays as today.

## The owner's words (12 Dec 2026 17:24, with screenshots of an AT-500 with its red zone and blue outlines)

"Moving a crane around is laggy, probably something to do with the drawn lines? or something else is the cause." · "And
a button to toggle on and off the 2d preview in the viewbox, normally off." · Asked which drawing: **"Only the ground
drawing"** (zone, outlines, rings, footprint; the hook bar stays).

## Background

- `blender/lifting_zones.py` (task 0349, L6b; outlines 0412): clearance = the crane's moving parts against **every other
  shown part** (`obstacle_objects`, `clearance_for`, bodies of each part's triangles), reach rings, exclusion zone,
  footprint drawn POST_VIEW (`_draw` ~597), worked out "at most `lifting_path.LIVE_EVERY` apart (0.2 s), only on a
  change". `lifting_plan.live_outlines` (~630) = the crane's, the load's and **the obstacles'** outlines on the ground at
  the pose shown, same cadence. Ticks in `props.py` ~5437: `show_reach`, `show_zone`, `show_footprint`,
  `show_outlines` – **all default True** today; drawn in 8 Lifting plan > Clearance & zones (`ui_lifting.py` ~819).
- `lifting_path.py`: the live rows (`Checks.at`) + the hook bar (`_draw_bar`).
- Rules: CLAUDE.md 1 Dec (owner): **on big models an action touches only the parts it affects or that are close by,
  never all parts**; CLAUDE.md 8: `update=` on a scene property re-evaluates the whole scene (use get / set or a plain
  field read by the draw), `ob.children` / `users_collection` per part are whole-file searches (`tree_maps`),
  `depsgraph.updates`' `u.id` must not be read.

## Do

1. **Findings first (report, with numbers):** build the owner's case on the web machine – the PC check's AT-500 (or
   `set_up_crane` / the tour's crane) plus an invented 1,170-part / 159-unique model beside it (a maker in `tools/`,
   or 0465's generator at that size) – and time one drag step / one slider step / one slew step with: everything on;
   each of the four ticks alone; all four off; the live rows off. Split each step's time into: the clearance work, the
   outlines, the zone / rings / footprint, the draw itself, Blender's own update. Say which is the lag. Also: with the
   ground drawing off, does anything of it still get worked out (it must not).
2. **Fix the cause:** e.g. obstacles only near the crane's reach (a box / distance test once per change, cached per
   model state – not per step), outlines of obstacles made once and only re-made when the model changes, the work in
   `LIVE_EVERY` only when the pose really moved, heavy work after the drag stops (as `_later` does) – your choice, said
   why, measured before / after on both models. The drag on the crane alone must not get slower.
3. **The button:** in the 3D view's header beside 0519's / 0564's view buttons (`ui_header.py`), shown only when the
   project has a crane; icon + tooltip ("Show the lifting plan's drawing on the ground: exclusion zone, outlines, reach
   rings, footprint. Off: nothing of it is worked out."); a **new field** (e.g. `FRLifting.show_ground`, default False,
   **no `update=`** – the draw reads it; `fields.json` marked), the four ticks stay in Clearance & zones as **what** the
   drawing shows (greyed when the button is off, with one line saying where the switch is). Client view: the button
   allowed if viewing only (declare it on the class).
4. **The hook bar** stays, but measure its cost too (it is drawn every redraw).
5. Tests: the timing split as a test with a generous box; off = no zone / outline work at all (a counter); the button
   in the header; default off for a new and an older project; real-app test `tools/ui_test_lift_drawing.py` (button on
   → zone drawn (pixels), off → gone; a drag with it on and off).
6. PC check: a Heavy line `heavy.crane_drag` (crane + big model, ms per step with the drawing on and off); the guide
   (8 Lifting plan > Clearance & zones: the header button); the function entry `changed=`; the tour stop that shows the
   zone turns the button on first.

## Done when

- [x] the cause found and measured; a drag step with the drawing on near the crane-alone time (numbers before / after)
- [x] header button, off by default; nothing of the ground drawing worked out while off; the four ticks still choose
- [x] tests + real-app test; Heavy line; guide; tour still green
- [x] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (the
      AT-500 next to a big model: drag the slew with the button off and on)
- [x] TASKS.md: this row done

## Not in this task

The white screen after an import (0661 – if its cause is in these files, say so there); the hook bar's look; the plan
sheet (0612); lifting texts' units (0536e).

**Running beside it (lead 12 Dec 17:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
0621b–e (workshop looks), 0579b1–b3 (Screens; `web3d.py`, `ui_topbar.py` one line), 0604f (slings: `pccheck/lines/lifting.py`),
0622d (doors), 0659a–c (PC check `runner.py`, `core.py`, `stress.py`), and the 17:2x wave: 0549b (Look; `prefs.py`,
`ui_settings.py`, one `ui_topbar.py` line), 0612 (multi-crane sheets: `lifting_plan.py` write functions,
`core/lifting_sheet.py`, `core/lifting_drawing.py`), 0536e (lifting **texts** in `core/lifting*.py`, `lifting_zones.py`,
`lifting_path.py` …), 0608 (importer), and later 0536d (`props.py` + labels), 0536f, 0536c, 0572d, 0536i.
**Shared one-line entries** (guide, search words, function / tour / PC-check lists, `fields.json`, a menu or header
line): add yours; whoever merges second merges `main` and keeps both.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 12 Dec 2026. Released as 0.2.508 (https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.508).

**Findings (web machine, 4 cores, Blender 5.2.3 as a Python module; the AT-500 from the library, a made-up 1,170-part /
159-unique model 14 m beside it – `pccheck/lift_drag.make_beside`; 60 slew steps of 0.5°, 8 ms between steps):**

| Case | before: ms a step (slowest) | after |
| --- | --- | --- |
| AT-500 alone, everything on | 431 (775) | 5.9 (76) |
| AT-500 alone, all four ticks off | 1.4 | 1.5 |
| + 1,170 parts, everything on | 666 (995) | 7.2 (53) |
| + 1,170 parts, outlines tick only | 683 | 11.3 |
| + 1,170 parts, reach rings only | 6.9 (97) | 4.3 (13) |
| + 1,170 parts, zone only | 8.8 (113) | 4.2 (22) |
| + 1,170 parts, footprint only | 6.2 (88) | 4.3 (15) |
| + 1,170 parts, all four off | 5.0 (47) | 3.2 (7) |
| + 1,170 parts, all off, live rows off | 3.3 | 3.3 |

- **The lag was the outlines** (611 of the 666 ms): every 0.2 s look took each part's outline from all its points in
  1,440 directions (~0.28 s for one big crane part, e.g. the carrier's 21,922 points), and the obstacles' outlines were
  made again at every look.
- **The hitches** (the "slowest" column, also with only the zone or the rings on): the clearance check's key walked
  every object of the project (~13 µs an object, ~17 ms at 1,339 objects) – several times a look (rows, view,
  outlines each asked).
- **The hook bar** costs 0.1–0.2 ms a step now (25 ms before, when it shared the outlines' looks). Left as it is.
- **Off:** nothing of the drawing is worked out (counter test; the real app's view draw with the button off: 0 views,
  0 outlines).

**What changed:**
- `lifting_plan.outlines`: the points are thinned first (Akl–Toussaint: only points outside the polygon of the 32
  extremes go to the 1,440-direction hull – the exact hull; the old one was up to 4 cm inside points, the new one
  within 0.05 mm), each part's outline kept by its points, the obstacles' outlines kept while the crane moves, a crane
  moved whole carries its parts' points (no new outline).
- `lifting_zones`: one pass over the project per look at most (`live_look`), and none while the crane's pose keeps
  changing – the pass comes once the pose stood 0.3 s (a timer asks for it). The drawing's GPU batches are kept between
  redraws (were made at every redraw), all obstacle lines in one batch.
- **The button:** `FRLifting.show_ground` (default off, no `update=`, `fields.json` choice), `fresing.lifting_ground` in
  the 3D view's header (grid icon, only with a crane; Client view allowed, declared on the class), the same button above
  the four ticks in 8 Lifting plan > Clearance & zones; the ticks grey while it is off. An older project opens with it
  off.
- Tests `tests/test_lifting_ground_0660.py` (8), real-app test `tools/ui_test_lift_drawing.py` (13 checks), Heavy line
  `heavy.crane_drag`, the guide (Clearance & zones: the header button, anchor `lifting-ground-button`, a search
  question), function entry `lifting.ground_button` + `changed=` on zones / outlines, the tour stop `lifting_zones`
  turns the button on first.

**Tested and measured:**
- Real app (web machine, xvfb, software drawing): button off → 0 views / outlines worked out; on → the red zone drawn
  (4,305 red pixels against 1,926 off), off again → 1,948. Slew dragged 40 steps with the view drawn each step:
  190 ms off / 227 ms on – nearly all the software screen's own draw; the drawing's work 10.7 ms; 0 passes over the
  project in both.
- Heavy line (scaled down, real Blender): drag step 1.75 ms off, 2.72 ms on, the drawing's work 0.56 ms, 0 passes.
- `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`: 0.30 ms a step alone, the same as `main`
  (0.28–0.35); it fails under a loaded machine (CI pieces) as before.
- Runs: 2 lane / full runs while building (lane: 4 recorded lists and an allow-list count to write again; first
  `[full run]`: the colour inventory, the PC check's dump, and the real-app drag check on GitHub's slow software screen –
  a frame of ~0.45 s, longer than the 0.3 s wait); second `[full run]` green; the catch-up after the claim (full: the
  merge with 0661 settled by hand in `lifting_plan.py`) green after re-running one piece (`test_drum_side_0409_independent`
  time box, 1.53 s against 1.5 s, unrelated); `main`'s run: docs mode, release published and offered.
- Merge with 0661 (0.2.507): its flat obstacle outlines (`_obstacles(clr, flat=True)`, kept per obstacle) now run
  inside this task's "keep the obstacles while the crane moves"; both `forget` paths kept; 0661's tests pass with it.
- Subagents: none.

**Open points / follow-up tasks:**
- The guide picture `panel_8_lifting_zones.png` is not renewed: `tools/guide_screens.py` (mode lifting_panel) drew every
  Lifting sub-panel empty on the web machine (existing; the set-up there turns the button on now). A docs task may redo
  the eight Lifting pictures.
- The obstacle lines draw with the polyline shader; on a software screen with ~1,170 obstacles that is ~40 ms a frame
  (on a graphics card it should be nothing – not measured on one).
- 0661 left two costs to this task: `fingerprint` (~0.2 s a live look on 11,228 parts) – now at most one pass a look
  and none while the crane moves; `clearance_for`'s trees (~6 s once on 11,228 parts, after an import or when the
  model changes) – not changed here (it runs once per model state, not per drag step); a follow-up if the owner still
  sees a pause after an import into a crane project.
- `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` is red now and then on a loaded runner (0.49 against
  a box of 0.47 ms): the same 0.3 ms a step as `main` when run alone – its box may want 10 % instead of 5 %.

**Owner's check:**
1. Open a project with a big model (e.g. your engine) and put an AT-500 beside it (8 Lifting plan > Equipment).
2. In the 3D view's header, beside "Show the whole model", there is a grid button. It is **not pressed** (off).
   Nothing red or blue is drawn on the ground.
3. Drag the slew (the crane's turn) with the slider or the joint: it should move as smoothly as an empty project.
4. Click the grid button: the red exclusion zone, the blue outlines, the reach rings and the footprint appear.
5. Drag the slew again: still smooth. The outlines of the other model follow about 0.3 s after you stop.
6. In 8 Lifting plan > Clearance & zones the four ticks say what is drawn; with the button off they are grey.
