# 0660 – Moving a crane is laggy; a header button for the ground drawing (off by default)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0660-crane-drag-lag`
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

- [ ] the cause found and measured; a drag step with the drawing on near the crane-alone time (numbers before / after)
- [ ] header button, off by default; nothing of the ground drawing worked out while off; the four ticks still choose
- [ ] tests + real-app test; Heavy line; guide; tour still green
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (the
      AT-500 next to a big model: drag the slew with the button off and on)
- [ ] TASKS.md: this row done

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
