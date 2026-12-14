# 0684 – Small: the usage box's icon, Measure's empty kind, picture helpers stop with the app (E1, E2, E5)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0684-crash-hunt-small`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/ops_usage.py`, `blender/ops_measure.py`, `blender/material_picker.py` (helper processes only), tests
**Not:** `blender/measure.py` (0705)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – E1, E2, E5

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. E1: the icon Blender 5.2.3 has (`ERROR`) – "Clear my usage data?" draws its text again; a test draws the box.
4. E5: Measure started outside a 3D view says so in one line (no `TypeError`).
5. E2: the material-picture helpers end when the app ends (`atexit` + `unregister` kill their process group) and after a crash at the next start (a helper whose parent is gone ends itself – check the parent in its loop).

## Done when

- each of the three has a test that failed before
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0684.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done – 0.2.535 (14 Dec 2026).** Test file `tests/test_crash_hunt_small_0684.py` (3 tests, all failed on main before, pass now).
- **E1:** "Clear my usage data?" used icon `WARNING` (not a label icon in 5.2.3) -> `ERROR`; the test draws the box with a recording layout and checks every icon against Blender's own list.
- **E5:** reproduced (`TypeError: enum "" not found`) – `start()` passed `kind=""`; now it leaves `kind` out when empty, and with no 3D view says one line (console in a background run; a pop-up there segfaults Blender) and cancels.
- **E2:** helpers start in their own process group with `FRESING_PARENT_PID` set; `atexit` and `unregister` kill them (`kill_helpers`, SIGKILL on the group; Windows: `kill`); the runner has a watcher thread that exits (code 3) within ~2 s when the parent is gone (Linux: `getppid`; Windows: `OpenProcess` – **Windows part not run here**, only reviewed). Tested: group of its own, killed by `unregister`, runner ends with a dead parent pid.
- Local: test_material_picker (24), _independent (259), test_material_pictures, test_usage_blender, test_measure all pass.
- Runs: 1 lane run (green), 1 `[full run]` (red only on the known flaky `test_drag_is_no_slower_with_the_plan`, 0.50 / 0.48 vs 0.47 s; green on the 3rd "re-run failed jobs"), catch-up green, main run green incl. release and "Offer the release". GitHub gave the last jobs a runner only after ~1 h 45 min.
- Open: the Windows watcher is untested on Windows (the PC would show it only as memory not left behind after a crash). The flaky timing test deserves its own fix task.
