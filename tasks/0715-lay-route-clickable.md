# 0715 – Cable-lay L1b: a lay route an engineer can click

**Who:** worker · **Status:** open – can start · **Branch:** `task/0715-lay-route-clickable`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/ops_drawn.py`, `blender/paths.py` (the route read-back only), `blender/drawn.py`, `blender/ui_paths.py` (the notice row), `tests/test_paths_lay.py`
**Not:** `lessons/lay.py` (0716), `grips.py` / `paths_sea.py` (0693)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F1 – rows 1, 2, 3, 4, 23 (start from `tasks/0665/repeat_route_clicks.py`)

## The owner's picks

- 0665 choice 1 ★ (a): fix the click route; the "Lay line" helper window (0532e, "later") comes forward after it – its row says so

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Coil → sheave → two rollers in line → chute is read, or refused naming the click and what to do; the prompt names the rollers between a tensioner's tracks and shows in the view; a flat face says "ends the cable here" before it ends the route; the refusal wrapped in full in the panel; the gizmo / left panel usable during a pick.
4. A test per refusal the helper met.

## Done when

- `repeat_route_clicks.py`'s four routes read (or each refused in a sentence that says the next click)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0715.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
