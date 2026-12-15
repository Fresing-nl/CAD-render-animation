# 0700 – The workshop page keeps your work and the Client view's lock; small maker fixes

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0700-workshop-page-kept`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/maker_workshop.py` (incl. `doors_from_layer`), `blender/ops_maker_workshop.py`, `blender/ui_maker.py`, `blender/maker_window.py` (Close + Esc), `blender/maker_simple.py`, `blender/lock.py` (the maker's lines only), `blender/ops_setup.py` (the Set-up window's place after a reopen), `blender/props.py` (`_ws_*` setters only)
**Not:** `ui_maker_looks.py`, `maker_looks_walls.py` (0621f), the doors (0699), the plan / terrain (0701)
**Waits for:** 0623c merged (owner 14 Dec: the cranes first; 0623a – c change `maker_workshop.py` / `ops_maker_workshop.py` / `ui_maker_workshop.py` – merge main first)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – the "Workshop page keeps your work and the lock" row
- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 11–14, 23
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F6 – rows 12, 18

## The owner's picks

- 0666 choice 1 ★: the maker window closes when the Client view turns on, and its fields are locked
- 0666 choice 2 ★: a material put on a workshop wall by hand is kept through every later change

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Prove each in the real app first (the report says which were read only): the lock leak, a hand material lost, Rebuild all putting the transform back, a Shift+D copy, Esc after a drag.
4. 0664's maker rows: Depth shows what was made, a roller-door click on a wall, Place a part of the model, the Set-up window not over the workspace switcher after a reopen and the side panel's width beside it.
5. 0665's: the Surroundings maker gets Close + Esc; Doors from layer takes the picked Kind or says why not.

## Done when

- each row with a test (real app where the row is about a click)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0700.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
