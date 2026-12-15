# 0705 – Units round 2: every output in the user's units

**Who:** worker · **Status:** can start (lead, 15 Dec: what it waited for has merged; who runs beside you: TASKS.md, "Wave 15 Dec") · **Branch:** `task/0705-units-round-2`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/units.py`, `core/units_text.py`, `blender/measure.py`, `blender/ui_lifting_make.py`, `lifting_model/params.py`, `blender/lifting_plan.py`, the hint texts with `ut.old`, `blender/units_choice.py` (after 0350d), `blender/queue.py` (the job-env lines: the job carries the units – `FRESING_UNITS_FILE` or the project's Units for outputs), `blender/ui_screens.py` (the screen size row), the page's Measure script (`web/fr_measure.js`), the twin tooltips in `props.py` (those properties only)
**Not:** the queue's other code (0703)
**Waits for:** 0350d merged (`units_choice.py`); start the rest before it if you like

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 5 – A 1–14
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Units in every output" row

## The owner's picks

- 0663 choice 4 ★: Imperial shows 5' 3 5/16" for distances and a plain "in" joins the list

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A queued / background render takes the user's units; measurement labels in films follow; the screen size in the chosen units; the 3D page's unit buttons named ft / ft+in / m.

## Done when

- each A row with a test; a queued still with a measurement label in ft+in (small) in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0705.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
