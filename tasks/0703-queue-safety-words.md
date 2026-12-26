# 0703 – The render queue: safe end (no Shut down with unsaved work) and plain words

**Who:** worker · **Status:** done (15 Dec, 0.2.547) · **Branch:** `claude/loving-brahmagupta-60rqhg`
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

**What changed (owner's words)**
- **When done > Shut down is safe and stays shown** (pick 1 ★: shown again only with a tested unsaved-work check).
  Blender 5.2.3 does not answer Windows' "may I close?", so `shutdown /s` closed a window with unsaved work (0668 H1).
  Now every open Fresing Render window keeps a small note beside the PC queue (`<config>/fresing_queue/open_apps/
  app_<pid>.json`: unsaved work, a long job, the project), written every 10 s; the renderer reads them before it sleeps
  or shuts down, every second of the 2-minute warning and right before Windows is asked. Unsaved work keeps the PC on
  before a shut-down; a busy window (F12, a bake, a Web 3D export, a clash check …) before sleep too; a note older than
  45 s (a window blocked by a long Build), one that cannot be read, no notes folder, or the starting window still
  running without a note keep it on before a shut-down; a closed window's note is cleared. The panel says "The PC stayed
  on: …". Sleep / shut down only after Start queue's **whole** queue: never after a failed job (H4), a job started alone
  – Render animation, Time test, Current view (H3) –, a run of Time tests only, Stop, while other jobs still wait (H2), or
  when the queue's file cannot be read.
- **Words:** after a restart a job left "RUNNING 5 %" by a renderer that is gone becomes FAILED with 0 % and one plain
  sentence ("The renderer stopped before this job was done – the app or the PC was closed, or Blender stopped: start the
  queue again to render it", the log's real error line in brackets when there is one, never Blender's start-up lines); a
  job stopped before the restart stays STOPPED. The job box says **Processor** on a PC that renders without a graphics
  card (the renderer notes GPU / CPU in the PC queue). A job that ran keeps the size it rendered at; a stopped one says
  "(if started again: W × H)". Queue rows shorten their right-hand words before the job's name is cut; "When done" and
  "Graphics card: Full speed [Change]" no longer cut (checked on a side-panel picture, 430 px, UI scale 1.56). Render
  animation's line says "Rendering now: 23 % · 6 min left – said: …" / "Waiting in 7 Render queue (2nd)" / what the
  button does.
- Tooltip of Shut down, `queue_when_done`, the guide's "When done" + "Your unsaved work is safe" paragraphs, function
  `render.pace` `changed="next"` + PC-check line `queue.safe_end` (fake shut-down command – nothing is shut down),
  `changes/0703.md`. No new tour stop: no new function, and the guard cannot be shown without a renderer finishing.

**Proof on main first:** `tests/test_queue_end_0703.py` (17 tests) – 13 of its first 14 failed on main's code;
`tests/test_queue_words_0703.py` (8) – the restart tests failed on main (progress 50 kept, the OCIO line as the message,
STOPPED turned FAILED), the device / size / row / Render animation tests use functions main does not have. 0668's own
proofs `tasks/0668/H_outputs/test_h_0567_when_done.py` (they asserted "shutdown") now all 3 fail = the fault is gone.
Measured in the real app (Blender 5.2.3, xvfb): a saved project just opened reads `is_dirty` False after 3 – 18 s, so
the guard does not keep every PC on; the window's note is there while it runs and gone after it closes.

**Independent review** (a helper agent that did not write the code, read-only, Windows lines): no must-fix. Its three
should-fix points are fixed and tested – (1) a note up to 5 min old was trusted → 10 s writes, 45 s stale; (2) no note
at all counted as "no window" → the queue names the window that started it (`app_pid`), which must have answered;
(3) a busy queue file skipped the "other jobs wait" check → keeps the PC on. Its notes: a stale docstring of
`shutdown_command` reworded; a non-numeric note time now reads as "could not be asked"; Modern Standby's
`SetSuspendState` may fail or hibernate (no work lost). Found by me while testing it: Blender turns the add-ons off
before Python ends, which takes `handlers.py`'s exit step away – the note now has its own exit step.

**Open points (for the lead)**
- `handlers._at_exit` (and so `queue.at_exit`'s "a later start is kept when the window closes", task 0515) does not run
  when the app quits: Blender's add-on disable removes it first (measured here with a note written there). Not my area.
- Make > Video / scenes / instructions call `queue.start(only=None)` when nothing waits for a later start, so they count
  as a whole queue (they may sleep / shut down by the standard). Their files are not mine (`ops_video.py`, `ops_scene.py`).
- Windows of another Windows user, and a plain Blender outside Fresing Render, are not asked (said in no text yet).
- Not tested on Windows by me: the notes' `os.replace` while the renderer reads (the reviewer judged it safe: a refused
  write is retried, a refused read keeps the PC on), the real `shutdown /s`. The PC check line runs on the owner's PC.

**Runs:** 4 test runs on GitHub.
- Lane run 49319459184 was red. The function list's frozen copy (`tests/data/functions_dump.json`) did not name the new PC-check line, so I added it.
- `[full run]` 49323678510 was red in 4 pieces:
  - 2 were mine, both fixed:
    - the PC-check line's temporary folder `fr_apps_…` looked like a saved `fr_` key to `test_compat_fields` (now `fresing_open_apps_…`);
    - the PC check's frozen copy (`tests/data/pccheck_dump_0585d1.json`) did not name `queue.safe_end` (written again).
  - 2 were outside the change: web3d.surroundings (chromium gave no answer in 45 s) and the lifting drawing's drag count (ui_test r47).
- Second `[full run]` 49348970296 was green after a re-run of one job: `test_drag_is_no_slower_with_the_plan`, a known flaky time box.
- Catch-up 49433253258 (0.2.547) was green in 16 min.
- Main was fast-forwarded to it, plus a merge of main's task list.

The task waited about 5 h in the merge queue (14 Dec 20:30 → 15 Dec 01:52); one container restart stopped the queue command and it was started again.

