# 0548 – Lifting G2f: fold repeated legs into one "× 4" node on the gear canvas

**Who:** worker · **Status:** done (0.2.450, 10 Dec 2026) · **Branch:** your own (`task/0548-gear-fold-repeats` or the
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

**In short.** Three or more alike branches under one piece (same kinds, numbers and links; a lift point's own letter A,
B … is no difference) are drawn once, with a blue **× n** badge on the drawn branch's top node. A click on the badge
unfolds them; **Fold alike** (canvas header, shown only while something alike is unfolded) folds again. An add (gear
strip, Shift+A drop), a paste or an X on the drawn branch goes to every repeat in **one write = one Ctrl+Z**; the words
say so ("Swivel snapped in under the shackle (put in between). On all 4 shackles."; a click on a folded node: "Changes
go to all 4 chain legs – unfold to change one."). After an unfold, an edit changes one leg only, and it no longer folds
with the others. Two alike branches stay open; a leg differing in one number is never folded. Nested folds work (legs
under 3 alike spreaders: one sling stands for 12). Selecting a folded-away piece (e.g. its marker on the load) unfolds
its group; hovering or selecting a folded node lights all its legs' points on the load. **A view only:** the set's
text never changes by folding, the unfolded parents live in memory (`gear_nodes.STATE["open"]`), cleared when the
window opens – nothing in the project.

**Measured** (web machine, 4 cores, software drawing, 2560 × 1440, `ui_test_gear_nodes.py`): the 190-node set from
0503 – **52 → 2 columns** (9 rows), 190 → 12 nodes drawn, Home at 100 % instead of 22 %; our layer's redraw
**98.8 → 4.9 ms** (draw_view + draw_pixel). Finding the fold: ~7 ms at 190 nodes, kept per text; folded layout 1 ms.
PC-check line `lifting.gear_fold`: canvas made again for the 190-node set incl. fold 25 ms.

**Changed:** `core/gear_layout.py` (`alike`, `branch`, `signature`, `Fold`, `fold`, `mirrors`, `pair`,
`repeats_words`; `slots(hide=)` faster), `blender/gear_nodes.py` (fold in `expected`/`build`, mirrored edits in
`reconcile`/`add`, badge drawing + `badge_at`, `node_at`, `lit_points`, `unfold`, `fold_all`, `can_fold`, `_show` in
`select_node`), `ops_gear_nodes.py` (`frgear.unfold` on the badge click, `frgear.fold`; no undo step – a view),
`gear_window.py` (markers lit for a folded node; fold reset when the window opens). Function `lifting.gear`
`changed=`, guide paragraph in "The Lifting gear window", PC-check line (+1 `MIN_LINES_FULL`). No tour stop (the
tour's gear set has no repeats).

**Tests:** `test_gear_layout.py` +8 (4 legs → × 4, 2 legs open, a differing leg left out, nested spreaders, unfold /
fold, an edit on every repeat, a frame hung by two is no branch, 190-node columns + speed); `test_gear_nodes.py` +5
(one leg drawn + nothing saved, an edit on all four in one write, X on all four, Shift+A on the folded leg, unfold →
edit one → breaks out, a hidden point selected unfolds, text wins after undo); the old 0545 checks run with the fold
off. Real app `ui_test_gear_nodes.py` +9 checks (45/45 locally): × 4 drawn, a click on the badge unfolds to four, Fold
alike, the words on a click, a swivel from the strip on all four, one Ctrl+Z brings all four back, 190 nodes folded /
unfolded. `ui_test_gear.py` (the window; its "Spreader + 4" card now folds) 44/44 locally.

**Pictures** (2560 px, `tasks/img/`): `0548_1_four_legs_folded`, `0548_2_four_legs_unfolded`,
`0548_3_four_legs_edited` (a swivel on all four, still folded), `0548_4_190_nodes_folded`, `0548_5_190_nodes_unfolded`.

**Runs:** `[full run]` 1 red (the new PC-check line's `since=` was older than the branch's version – fixed), `[full run]` 2
red only on an unrelated timing check (`test_drum_side_0409_independent` wind speed 1.59 s > 1.5 s on a runner 1.75 x slow) –
the failed job re-run. The owner OK'd the pictures (10 Dec). Then the merge of `main` + 0.2.450: a full run (`main` had brought
shared files), green; `main` moved by task-list pushes meanwhile, so one more merge (task list only) before the fast-forward.

**Open points:** a node is lit on the load for a hovered / selected folded node, not the parts of the legs themselves
(0546 lights points only). Moving a piece out of / into a folded branch changes that one branch (it breaks out of the
group) – as the brief says. No per-user "fold repeats" setting (no window JSON exists for it).
