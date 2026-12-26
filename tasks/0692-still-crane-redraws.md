# 0692 – A still crane does not redraw its zones

**Who:** worker · **Status:** done (15 Dec, 0.2.549) · **Branch:** `task/0692-still-crane-redraws`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/lifting_zones.py`, `pccheck/heavy.py` (`heavy.crane_drag` also times a still crane), guide 130-lifting (one line)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row G – cranes 7

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Prove the redraw cost with a still crane first (numbers at 25k), then draw the zones only when something they show moved.

## Done when

- before / after in the report; the Heavy line names both cases
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0692.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Row G – cranes #7 (a still crane walks every object at each redraw): fixed.**

Cause (as the review said): inside a live look `lifting_zones._scene_part` kept its pass only for `SAME_LOOK` (0.1 s), and
took the pass's time before the walk – on a big model one walk is longer than 0.1 s, so one redraw walked up to three
times. Fix: a change counter `_GEN`, raised by Blender's `depsgraph_update_post` (an eye-hide too), `frame_change_post`,
`undo_post` / `redo_post` and `load_post` (reads nothing of the update); a live look keeps the last pass while the pose
and the counter are unchanged, however long ago it was; the pass's time is taken after the walk. A kind marked (a custom
property, no update) already went through `changed` → `forget`. Outside a live look (checks, the sheet, tests) every
call still walks, as before.

Measured (bpy module, 4-core web machine, AT-500 + made-up model, `tasks/0667/cranes/proofs/still_crane_walks.py 25000`,
25,169 objects; 8 redraws of a still crane 0.25 s apart):

| | before (main 01f8b00) | after |
| --- | --- | --- |
| drawing off: passes / time a redraw | 8 / 340 ms | 0 / 0.5 ms |
| drawing on: passes / time a redraw | 24 / 955 ms (bar 329 + drawing 626) | 0 / 0.9 ms |
| one pass | 280 ms | 389 ms (same code; machine load) |

Real app (xvfb, 3,169 objects, the app's main loop running between redraws): 0 passes and 0 depsgraph updates in 8
redraws, off and on – nothing of the app changes the project while the crane stands; a part moved beside it is seen
at the next redraw (1 pass), then free again.

Heavy line `heavy.crane_drag` (title now "a crane dragged and standing still beside it") also times 6 redraws of the still
crane, off and on, and fails on any pass. Scaled down, bpy module: drag step 3.0 / 3.3 ms, still-crane redraw 2.9 / 3.7
ms (off / on), 0 passes.

Tests: `tests/test_still_crane_0692.py` (7: still crane off / on 0 passes – 4 passes each on main –, a moved part, a
hidden part, a kind marked are seen, a frame change raises the counter, the pass time after a slow walk – 4 of 7 failed
on main), real-app `tools/ui_test_still_crane.py` (key `stillcrane`, 4 checks); `test_lifting_ground_0660.py` still
passes. Guide 130-lifting: one sentence; function `lifting.ground_button` `changed="next"`; `changes/0692.md`;
`tests/data/pccheck_dump_0585d1.json` written again (the Heavy line's text).

Runs: 2 lane runs while building; 2 `[full run]`s – the first (49325904570) red only on `test_colour_inventory.py` (the new real-app script kept an unused colour helper), the second (49351767411) green; the catch-up after `--land` ran full (49438502416, green, 14.2 min); main's merge of queue lines a docs run (49440636086). Version: a version was raised (0.2.549, not `--no-version`): the guide line, the Heavy line's new title and `changes/0692.md` are visible to the owner.

Open: the branch is `task/0692-still-crane-redraws` (the session's own `claude/…-0692-…` branch was not pushed, to save a
run).
