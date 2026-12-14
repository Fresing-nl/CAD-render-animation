# 0671a – Baseline prep: the kept projects cover the hand work + the day's fixes

**Who:** worker · **Status:** open – can start · **Branch:** `task/0671a-baseline-prep-kept-projects`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `tools/make_compat_project.py`, `blender/compat.py`, `core/compat_fields.py`, `tests/test_compat*.py`, `tests/test_from_project.py` (`found = core.FORMAT`, one line – 0708 also edits this file: merge main), `tests/data/compat/` (README, `fields.json` markers only)
**Not:** `core/compat.py`'s FORMAT / BASELINE_FORMAT (the day's)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0671-baseline-readiness-round-2.md` – row 0671a, "Choices for the owner" 2, and `tasks/0671/BASELINE-DAY.md`

## The owner's picks

- 0671 choice 2 ★: a project made before the baseline opens with one plain line ("made with a test version – re-import the model or Build again if something looks wrong")
- Owner 14 Dec: the baseline DAY itself waits ("later – ask me again"); this task only prepares

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A compat set (or additions to `crane` / `cables` / `maker` / `outdoor`) that stores painted faces, keys changed by hand (`fr_anim_edits`), a hose route (`fr_route`), a workshop crane (`fr_wcrane`), a terrain store, a pack look (`fr_asset`, `fr_look_src` with the test pack), a copy.
4. A test that every JSON choice of `RESULTS.md` 5 is non-empty in some kept project (a marker in `fields.json`).
5. The house set's packed textures shrunk or the README's "~1 MB" corrected; the light picture not packed in compat projects.

## Done when

- `tools/make_compat_project.py` runs; the dry-run of `BASELINE-DAY.md` still passes (say how long it took)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0671a.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
