# 0698 – Clips, time tests and cameras: short clips on a slow PC, the product video, framing the machine

**Who:** worker · **Status:** open – can start · **Branch:** `task/0698-clips-time-tests-cameras`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/video.py` (e-mail clip size, From – to, the title card from the project name, the Brand kit's logo by default), `blender/cameras.py` (the clip / product-video camera, "Whole model" / hero shots, orbit / Fit warnings), `blender/ops_scene.py`, `blender/product_video.py`, `tests/test_output_time_test.py`
**Not:** `ui_video.py` (0703 – a From – to line there: merge main first, keep both)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Short clips on a slow PC" row and the title-card / logo part of "Sales first looks"
- `tasks/0667-review-lifting-motion-390-523.md` – row E – anim 9, 10, 11
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F4 – rows 9, 10

## The owner's picks

- 0663 choice 1 ★: the Product video's line says plainly "the motions come from Machine builder – ask who set up the model"; a model with joints just plays them (no joints guessed from names)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A 480 × 270 draft size for the e-mail clip; From – to keeps the test result and the estimate for its own frames ("Changed – test again" only when its frames change); the product-video camera keeps the whole machine in frame.
4. "Whole model" / hero shots frame the machine, not the workshop / terrain; an orbit or Fit camera that ends above a roof or inside a wall says so.

## Done when

- each row with a test; a still of the product video's first and middle frame on the test crane in the report (small)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0698.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
