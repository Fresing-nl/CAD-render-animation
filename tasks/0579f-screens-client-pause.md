# 0579f – Screens S6: one Play / Pause of all screens in the Client view + the screens' review fixes

**Who:** worker · **Status:** running (14 Dec) · **Branch:** `task/0579f-screens-client-pause`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/screens.py`, `blender/ops_screens.py` (new `fresing.screen_pause_all` with `fr_client_view = "…"`), `blender/ops_screen_video.py`, `blender/ops_screen_shape.py`, `tests/test_client_view_frozen.py` (its one line), tests
**Not:** `ui_screens.py`'s size row (0705), lead-motion pages per stop (0579 pick 10, later), the 3D page's video (0579g)
**Waits for:** nothing (0579d merged 0.2.526)

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0579d_prep/DESIGN.md` – "What 0579f needs from 0579d" (the hold as a simple-expression driver, never saved)
- `tasks/0668-review-app-wide-390-523.md` – fix 4 – FG 2–6

## The owner's picks

- 0579 pick 13 (8 Dec): the screens play with the animation, and the Client view has one Play / Pause of all screens

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. Pause screens = for every screen a simple-expression driver on `nodes["Video"].image_user.frame_offset`, removed to go on; never saved (removed in `save_pre`, put back in `save_post`, gone at `load_post`); Build or Stop while held removes them first.
4. The button in the Client view (where its lead-motion ▶ sits – read `ui_topbar` / `lead_motions` first, add, don't move).
5. FG 2–6 of 0668 each with a failing test first.
6. Tour stop + PC-check line + function entry + guide section (CLAUDE.md §6), `since="next"`.

## Done when

- a saved project with screens paused opens playing (test)
- the Client view's frozen list changed on purpose by one line
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0579f.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
