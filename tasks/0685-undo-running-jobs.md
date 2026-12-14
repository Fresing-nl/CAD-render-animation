# 0685 – Undo in running jobs: lead-motion play and free ways (the 0565 rule)

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `claude/loving-hawking-8az8li`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/ops_lead_motions.py`, `blender/freeways.py`, `tools/ui_test_lead_dropdown.py`
**Not:** `lead_motions.py` / `ui_lead_motions.py` / `ops_lead_strip.py` (0695)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row C – findings lead 1, 2; anim 5
- `tasks/0668-review-app-wide-390-523.md` – row 2: `ops_lead_motions` (its modal)

## The owner's picks

- 0670 choice 2 ★: a running job or pick ends itself at Ctrl+Z

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Lead-motion play (`lead_play`) and the free-ways job follow CLAUDE.md §8's 0565 rule: either swallow Ctrl+Z while they run (as `longjob.py`), or push a step after each change; say which in the report.
4. A real-app case each: start play / the job, Ctrl+Z, Ctrl+Shift+Z – no crash, the project as before the job.

## Done when

- both cases green in the real app 3 / 3
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0685.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
