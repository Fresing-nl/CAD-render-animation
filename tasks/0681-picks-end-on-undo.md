# 0681 – Picks and modals end on undo (crash C1, C5 + the modal list)

**Who:** worker · **Status:** running · **Branch:** `claude/fervent-heisenberg-j6gv64` (session branch; tools get `--task 0681`)
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/hover.py` (an `undo_pre` / `undo_post` handler only – 0707 owns its ray ties), `blender/ops_gcode.py` (the Set work zero / Coolant / Air picks, `cnc_rotary_check`'s UNDO), `blender/ops_coolant.py`; the modals of 0668 row 2: `ops_lifting.py` (`_Placer`), `ops_camera_path.py`, `ops_cylinders.py`, `ops_decals.py`, `ops_doublearm.py`, `ops_lifting_rig.py`, `ops_people.py`, `ops_route.py`; real-app tests from 0670's repros
**Not:** `ops_lead_motions.py` (0685), `ops_motion.py` (0694 / 0723), the 12 modals of 0565's list that are not named here (0723)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – C1, C5 (+ "Read in the code": the picks that keep `context` / `scene` across events)
- `tasks/0668-review-app-wide-390-523.md` – row 2 / findings E 1, 2

## The owner's picks

- 0670 choice 2 ★: a pick ends itself when Ctrl+Z is pressed (end the pick, then undo) – what Blender's own tools do
- 0670 choice 3 ★: the crashes come before new features

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. One rule for every hover pick: an `undo_pre` handler in `hover.py` ends the running pick (its modal sees a flag and returns CANCELLED / FINISHED at its next event) before Blender loads the undo step; no pick keeps an RNA pointer (`context`, `scene`, a property group item) from `invoke` across events – keep names and look them up again (§8).
4. Set work zero, Coolant nozzle, Air nozzle first (C1: 3 / 3 crashes in 0670's runs); `cnc_rotary_check` gets its UNDO back (C5: `bl_options = {"REGISTER"}` dropped its base's UNDO).
5. Then each modal of 0668 row 2: the same rule, one real-app case per kind of modal (0670's `hunt_run.py` cases are the start: `tasks/0670/repro/set_work_zero_undo.json`, `nozzle_picks_undo.json`).
6. A real-app test that does pick → Ctrl+Z → mouse move → Ctrl+Shift+Z for each fixed pick, 3 times each, no crash.

## Done when

- 0670's repro files for C1 and C5 run 3 / 3 without a crash on the branch (say the numbers in the report)
- a list in the report: every modal of 0668 row 2 with what it does now at Ctrl+Z
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0681.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Not started._
