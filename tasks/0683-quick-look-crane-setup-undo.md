# 0683 – Quick look and the crane set-up push their undo steps; Check as a job (C2, C4, C6, E3)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0683-quick-look-crane-setup-undo`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/ops_video.py` (`make_quick_look`), `blender/quick_look.py`, `blender/ops_setup_crane.py` (`crane_save`, `crane_check`), `blender/setup_crane.py`, tests
**Not:** `video.py` / `cameras.py` (0698), `paths.py` (0682)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – C2, C4 (the `crane_save` half), C6, E3

## The owner's picks

- 0670 choice 1 ★ (undo step per button)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. `make_quick_look`, `crane_save`, `crane_check`: UNDO on the class, or the bake through the Build operator (which has it) – the report says which and why.
4. Crane set-up › Check runs as a job with progress and Cancel (today 67–71 s with the window frozen) – the long-job pattern of `longjob.py` (swallows Ctrl+Z while it runs).
5. Real-app tests from `quick_look_undo_redo.json` and `rotary_crane_setup_undo.json` (crane-save / crane-check cases).

## Done when

- C2, C4 (save), C6 repros without a crash 3 / 3; Check shows progress and Cancel stops it
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0683.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
