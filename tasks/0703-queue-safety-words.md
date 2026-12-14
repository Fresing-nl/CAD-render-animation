# 0703 – The render queue: safe end (no Shut down with unsaved work) and plain words

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `claude/loving-brahmagupta-60rqhg`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `fresing_render/queue_runner.py`, `core/render_pace.py`, `blender/render_pace.py`, `blender/queue.py` (dirty flag, `only=` runs, the words – 0705 owns the job-env units lines, 0350d `on_load`'s old-row move), `blender/ui_motion.py` (`FRESING_PT_queue` only – 0694 owns the rest), `blender/ui_video.py`, `docs/guide/120-queue.md`, tests
**Not:** `video.py` (0698)
**Waits for:** nothing (Windows code: an independent review before the claim, CLAUDE.md §6)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 1 – H 1–5
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "The render queue's words" row (+ 0550 row 19, the owner's 0559 line)

## The owner's picks

- 0668 choice 1 ★: "Shut down when the queue is done" is hidden (Sleep stays) until it is safe – this task makes it safe and may show it again only with an unsaved-work check that is tested

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Fix 1 first (H 1–5 – the unsaved-work case, the pace rows).
4. Words: no stale "5% / 50% done" after a restart; a failed row in one plain sentence; "Graphics card" true on a PC without one; labels not cut; Size changes never relabel stopped jobs; Render animation says the time and that it started before it runs.

## Done when

- an independent review of the Windows lines (a helper agent that did not write them) named in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0703.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
