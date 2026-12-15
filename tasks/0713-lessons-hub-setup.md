# 0713 – Lessons and the hub: Back / Next in sight, no number pad, hub progress; the set-up's Light question

**Who:** worker · **Status:** open – can start · **Branch:** `task/0713-lessons-hub-setup`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/ui_lesson.py`, `blender/lesson.py`, `blender/lessons/basics.py`, `blender/ops_tour.py`, `blender/first_setup.py` (hub card + the set-up page's Light / Dark question)
**Not:** `lessons/lay.py` (0716)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Lessons and the hub" row (+ 0436 row 10) and the set-up Light question of "Sales first looks"

## The owner's picks

- 0663 choice 3 ★: one Light / Dark question on the set-up's first page

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Back / Next stay in sight; Move the view without a number pad; Search > Show me starts at its function's step; the hub button while it is made says "still being made – 28 of 71" and its time counts down.

## Done when

- lessons' tests (`tests/test_lessons.py`) green; the set-up page in Light (small picture) in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0713.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Version 0.2.555.**

- (a) Lesson panel now sits above the Workspace panel in the left panel (`left_order`), so a step that opens a panel never pushes Back / Next out of sight. Frozen order file and `ui_test_left` updated.
- (b) Basics lessons "Look from the front" and "Frame what is selected" now say the View menu / the small axis ball first; number-pad keys only under "more".
- (c) **Not reproducible:** every function's lesson link lands at its own step (checked over all lessons except lay; `scene.turntable` is step 7 of 7 by design). A test now guards every `basics_animate:` function. "Select parts counts any part of TROLLEY.ASM" is by design and not in this brief; unchanged.
- (d) The hub button while the hub is made reads "Learning hub still being made – N of M" (`hub_progress.button_text`); the card and countdown already existed (0275).
- (e) One "Light or dark?" row (Dark / Fresing Light / Follow Windows) on the set-up's first page.
- Tests: `tests/test_lessons_0713.py` (5 tests); `ui_test_left` and the real-app `firstsetup` test pass (59/59). Each fix has a check that fails without it except (c).
- **Light picture not made:** only the Dark screenshot of the set-up page was looked at (the row is there, page fits).
- Runs: 2 full runs on the branch (first red from `ui_test_left`'s order check, fixed; second red from flakes `test_learning_blender` / drag timing, re-ran only failed jobs, green), then the catch-up, green. Flakes seen: PC-check `web3d.surroundings` chromium timeout, `test_drag_is_no_slower_with_the_plan`, LEBUS wind-speed timing.
- Open: Light picture of the set-up page for the owner to check on his PC.
