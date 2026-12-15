# 0716 – The lay lesson ends clean and passes its own bend check

**Who:** worker · **Status:** open – can start · **Branch:** `task/0716-lay-lesson-clean`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/lessons/lay.py`, `blender/tour_sets/lay.py` (camera before Build), `tools/make_test_lay.py` (the lesson model) + its STEP copies (§8: both copies)
**Not:** `ui_sea.py` / `sea_settings.py` (0702)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F2 – rows 6, 7, 15
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Lay vessel lesson ends clean" row (the lesson part)
- `tasks/0667-review-lifting-motion-390-523.md` – row M – cable 0535 #1

## The owner's picks

- 0665 choice 2 ★: the lesson's cable passes its own MBR check (rollers / chute large enough for Ø 120 mm, or the cable's MBR typed in the lesson) – a lesson never teaches a red warning

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Step 6 done only at 12 m/min for 10 s named Lay; step 4: the layback typed; the touch-down camera of Do it for me shows ship, cable and seabed; a "show the whole lay" view; the cable-lay words explained once.

## Done when

- Show me ends with no red line (test); `tests/test_lessons.py` and the tour's lay stops green
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0716.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed**
- Lesson model (`tools/make_test_lay.py`, `test_lay_lesson.step` both copies; the full `test_lay.step` unchanged): the
  carousel raised 588 mm, the guide sheave R 1.3 m above the coil's leave point, a new **INLET CHUTE** (R 1.3 m) where
  the cable goes down to the deck rollers, the rim fence 60 mm lower (it clipped the sheave by 10 mm). The cable bends
  20.3° over R 1.3 at the guide, 20.0° over R 1.3 at the inlet, ~56° over R 3.0 at the stern chute; the rollers carry
  it straight. Smallest bend 1.3 m > 10 x Ø (1.2 m): **no red line** (before: R 0.16 m at a cable roller).
- `lessons/lay.py`: its own click list (inlet chute added); step 4 done only with the typed layback (35 m, not the
  30 m default) and the sea set; step 6 only for a paying-out motor at 12 m/min for 10 s in an animation named Lay;
  the camera step is now step 7, **before Build** (Build keeps the Touch-down camera); the camera step also makes a
  **Whole lay** camera; carousel, tensioner, stern chute, MBR and touch-down / layback explained once in the steps'
  "more" texts. Touch-down view: from beside the cable at the seabed, ship's stern, cable and seabed in the picture.
- Tour set lay: new stop **lay_whole** (shot "Lay vessel: whole lay"); lay_line checks the click names and no bend
  warning; lay_touchdown checks the stern is in the picture. Function `paths.lay_line` names the new stop.
- Guide (030-learn), its picture `lesson_lay.jpg`, `changes/0716.md`.

**Tests (each new row failed on `main` first):** `tests/test_lesson_lay.py` 14 – Show me ends with no red line,
step 4 waits for 35 m, step 6 waits for 12 m/min · 10 s · Lay, the cameras show ship / cable / seabed, words once,
camera before Build. Locally green: test_lesson_lay, test_lessons, test_make_test_lay, test_paths_lay, test_functions,
test_user_guide, test_tour_versions, test_tour (all; one build piece over its time box only with 4 runs in parallel,
alone 83 s), test_tour_clash -k lay; real app `lessonlay` 33/33 (xvfb, 2560 x 1440).

**Runs:** 3 full-width runs. 1st `[full run]` red: four frozen dumps (tour, PC check, function list, step kinds)
still held the lay set as on `main` – written again – plus the known flaky `test_drag_is_no_slower_with_the_plan`.
2nd `[full run]` green after re-running that one flaky job. The land merge conflicted in two dumps (written again
from the merged code), so its run went full instead of catch-up: green, then main's run (docs) published **0.2.550**.
Dumps rewritten: `tests/data/tour_dump_0585d3.json`, `pccheck_dump_0585d1.json`, `functions_dump.json`,
`steps_0585g/dump.json.gz` (only the lay set changes).

**Open points**
- "View > Frame All shrinks the ship to a dot" and "the solid view shows no sea" (0665 row 15) are general view
  behaviour, not the lesson's: for the view lane. The touch-down view shows the ship small by design; Whole lay
  shows all of it.
- The full model `test_lay.step` still has small rollers (its own tests filter the default MBR); only the lesson model
  changed. `paths.lay_clicks` (0715) is untouched – the lesson keeps its own click list `lessons/lay.CLICKS`.
- No subagents used; no independent review (no Windows code).
