# 0688 – Multi-crane: hook loads right and Propose / Delete fast

**Who:** worker · **Status:** open – can start · **Branch:** `task/0688-multi-crane-loads-speed`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/lifting_multi.py`, `blender/lifting_multi_table.py`, `tasks/0609/MULTI-LIFT-API.md`, `tests/test_lifting_multi*.py` (with a real model update)
**Not:** `lifting.py` (0687)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row B – cranes 1, 2, 3, 5, 6
- `tasks/0669-big-model-numbers-round-2.md` – G1's Propose / Delete part (22 → ~5 s, 14 → ~5 s at 100k)

## The owner's picks

- 0667 choice 4 ★: the lifting numbers first

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Each finding of row B proven with a failing test first (the hook load numbers by hand in the test, as 0664 did for the sheets).
4. Propose / Delete: one update per action and only the lift's own objects (0686's scoped forms once on `main`).
5. 0611 (the multi-crane window, held) reads `MULTI-LIFT-API.md`: keep it true.

## Done when

- every number of row B checked by hand in a test
- Propose / Delete times at 100k before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0688.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
