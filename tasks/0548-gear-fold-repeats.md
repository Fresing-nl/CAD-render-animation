# 0548 – Lifting G2f: fold repeated legs into one "× 4" node on the gear canvas

**Who:** worker · **Status:** can start (0546 done 0.2.419) · **Branch:** your own (`task/0548-gear-fold-repeats` or the
session's)
**Started by:** lead, 8 Dec 2026 (0503 pick 4 "fold", 5 Dec 17:17; 0503's open point "very wide sets: fold repeated
branches") · **Model:** Opus · effort Medium
**Area:** `fresing_render/core/gear_layout.py` (finding repeats; `slots(g, hide=…)` already takes the ids to leave out
– "the fold × n of task 0548"), `fresing_render/blender/gear_nodes.py` (drawing the "× n" badge, the fold / unfold
click), `blender/gear_window.py` only where the canvas is refreshed, tests; the guide's gear-window paragraph, the
function list's `changed=`, the tour stop if it shows a wide set.
**Not:** the set's text (`fr_gear_set` – the fold is a view, **nothing saved in the project**; at most a per-user
"fold repeats" tick in the window's own small JSON if one exists – CLAUDE.md 6), rating / placing (`lifting_set.py`),
the plan sheet (0547, may run beside – no shared file).

## Why

A set with many alike branches (4 legs each with a shackle + hook, or a spreader with 8 drops) gets wide: 0503
measured 190 nodes = 52 columns (pan needed) and 141 ms a redraw on software drawing. The owner picked "fold": an
alike branch is drawn once with "× 4"; a click opens it.

## The work

1. **Alike branches:** under one node, child branches that are the same shape and numbers (kinds, numbers, links –
   `gear_layout.same_shape` without `pos`, per branch) form a group; the first one is drawn, the others are hidden
   with `slots(g, hide=…)`; the drawn one gets a badge "× 4" on its top node. Branches that differ in one number are
   not alike (a different length leg stays its own).
2. **Default:** fold when a group has ≥ 3 alike branches (2 stays open); per set the window remembers fold / open while
   it is open; a click on the badge unfolds, a small "Fold alike" button folds again.
3. **Editing a folded branch** changes all of its repeats (one Ctrl+Z); the canvas says so in its words line
   ("Changes go to all 4 legs – unfold to change one"). Dragging one out of the group (or editing after unfold) breaks
   it from the group.
4. **The 3D points and markers stay per leg:** the fold is only the canvas; a hovered "× 4" node lights all four legs'
   parts / points in the load's view (0546's marker ↔ node rule).
5. **Speed:** the 190-node set from 0503's prototype (`tasks/0503/`) folded: columns and redraw ms before / after.

## Tests

pytest (`gear_layout`): groups found for 4 alike legs, none for 2, a differing leg left out, nested repeats (legs under
two spreaders), unfold / fold round trip, an edit applied to every repeat. Real app (the gear window's test): a 4-leg
set shows one leg with "× 4", a click unfolds to four, Ctrl+Z after an edit of a folded leg brings all four back.
Pictures at 2560 px of a folded and unfolded wide set **for the owner's OK before the claim** ("WAITING FOR YOU:
pictures").

## Done when

- [ ] alike branches fold with "× n", click unfolds, edits go to all repeats with words, nothing saved in the project
- [ ] the ms / columns in the report; tests green on GitHub; the owner's OK on the pictures; merged with a version
- [ ] report: "In short", pictures, "Open points"; TASKS.md: this row done

## Report (filled in by the chat that did the task)
