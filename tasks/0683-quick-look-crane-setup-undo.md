# 0683 – Quick look and the crane set-up push their undo steps; Check as a job (C2, C4, C6, E3)

**Who:** worker · **Status:** done (0.2.528) · **Branch:** `task/0683-quick-look-crane-setup-undo`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/ops_video.py` (`make_quick_look`), `blender/quick_look.py`, `blender/ops_setup_crane.py` (`crane_save`, `crane_check`), `blender/setup_crane.py`, tests
**Not:** `video.py` / `cameras.py` (0698), `paths.py` (0682)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – C2, C4 (the `crane_save` half), C6, E3

## The owner's picks

- 0670 choice 1 ★ (undo step per button)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. `make_quick_look`, `crane_save`, `crane_check`: UNDO on the class, or the bake through the Build operator (which has it) – the report says which and why.
4. Crane set-up › Check runs as a job with progress and Cancel (today 67–71 s with the window frozen) – the long-job pattern of `longjob.py` (swallows Ctrl+Z while it runs).
5. Real-app tests from `quick_look_undo_redo.json` and `rotary_crane_setup_undo.json` (crane-save / crane-check cases).

## Done when

- C2, C4 (save), C6 repros without a crash 3 / 3; Check shows progress and Cancel stops it
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0683.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed**
- **C2 – Quick look:** `FRESING_OT_make_quick_look` has `UNDO` (`ops_video.py`). It builds the film when it is not
  built; the operator's own undo step after it now holds that Build, so Ctrl+Z / Ctrl+Shift+Z land on whole states.
  UNDO on the class, not the bake through the Build operator: a `bpy.ops` call nested in another operator pushes no
  step of its own (CLAUDE.md §8), so it would not have helped.
- **C4 – crane Save:** `FRESING_OT_crane_save` has `UNDO` (it takes a built animation's keys off). The cable live
  update half of C4 (`paths._write_shapes`) is 0682's.
- **C6 / E3 – crane Check:** `UNDO`, and the button runs it as a job (`invoke` → modal, the clash check's pattern;
  `longjob.swallow_undo`). `setup_crane.check_steps` / `clash_steps` are generators (the clash check through
  `clash.Check.steps()` + `clash.save`); `run_check` / `clash_problems` drain them, so `execute` (scripts, tests, the
  PC check, the tour's rig) runs it all at once as before. The Check step shows "Checking … N %" + **Cancel**
  (`fresing.crane_check_cancel`) instead of the button; Esc works too; the set-up's other buttons wait (`_has_model`
  is false while it runs). Cancel closes the generator: its `finally` takes the check animation, its keys and its start
  pose away; the problem list stays as before; the job ends FINISHED, so an undo step follows what it put back.
  `cancel()` closes it when Blender ends the job (another project opened).
- **Found on the way:** the set-up's name cache (`setup_crane._LOOKUP`) outlived an undo / redo: after Save + Ctrl+Z +
  Ctrl+Shift+Z the next Check stopped with "StructRNA of type Object has been removed". `SC.forget` now also runs on
  `undo_post` / `redo_post`.
- Guide (130-lifting Check, 110-animation Quick look), function `lifting.crane_setup` `changed="next"`,
  `changes/0683.md`. No new PC-check line or tour stop (the existing `lifting.setup` line and the crane_setup set call
  `execute`, which is unchanged in what it gives); the job and Cancel are proved in the real-app test.

**Proof on main first (real app, 4-core web machine, `tools/ui_test_undo_0683.py`)**
- C2: **reproduced** – Quick look (building first) → Ctrl+Z → Ctrl+Shift+Z: segfault (exit 139) at the first redo.
  With the fix: 3 / 3, no crash, nothing dangling.
- C4 (Save) on the KB-20 with a built animation, Ctrl+Z / Ctrl+Shift+Z ×6, 3 rounds: **did not crash on main** (0 / 3)
  – the hunt's crash came from the cable live update (`paths._live`, 0682). With the fix: 3 / 3, no crash.
- C6: Check (with the clash check) → Ctrl+Z / Ctrl+Shift+Z ×6, 3 rounds: **no crash on main** (0 / 3) here; but after
  the last redo the Check's result was gone (0 problems instead of 20) – the missing undo step. With the fix: 3 / 3
  no crash, nothing dangling, the result back after redo.
- E3: on main the click froze the app 78.8 s, no progress, no Cancel. Now the button returns at once (0.0 s), progress
  shows, Ctrl+Z while it runs is kept ("press Cancel first"), Cancel stops it in 0.8 s and leaves no check animation,
  pose or keys. A whole Check took 98–111 s on the fixed app while three ran in a row (77–81 s on main, the window
  frozen: the job's redraws between ticks cost a little).
- The real-app test runs 1 Check round on GitHub (10-minute box; 3 rounds = 7.4 min, `UNDO0683_CHECK_ROUNDS=3`).
- pytest `tests/test_crane_check_job_0683.py` (6 tests: the UNDO flags, the cache dropped at undo / redo, progress
  0 → 1 and the same problems, Cancel leaves the crane as it was, the running row and its polls) – fail on main.
  `tests/test_setup_crane.py`'s cylinder test patched `clash.check`; it now patches `clash.Check` / `clash.save`.

**Runs:** 2 on GitHub. The `[full run]` 49300738353: red only in `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` (a known timing flake, 0.451 s vs 0.448 s; not this task's files) – "re-run failed jobs" green. The catch-up 49304602351 after `--land` (0.2.528): green first time. Locally: the real-app test 4× (twice on main's code, twice with the fix), the two pytest files.

**Open points**
- C4's crash path (cable live update swapping meshes) stays for 0682.
- The hunt's C6 abort did not reproduce on the KB-20 alone; the cause read from the code (a bake with no undo step) is
  fixed.

