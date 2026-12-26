# 0681 – Picks and modals end on undo (crash C1, C5 + the modal list)

**Who:** worker · **Status:** done (0.2.530) · **Branch:** `claude/fervent-heisenberg-j6gv64` (session branch; tools get `--task 0681`)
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

**What changed.** One rule for every pick in the view (`blender/hover.py`, "a pick ends on undo"): a pick asks
`hover.undo_asked(op, event)` first at every event. Ctrl+Z / Ctrl+Shift+Z (read from the user's own keymap) ends the
pick **before** Blender's undo runs: a pick that changed the project finishes (its one undo step is pushed, the key's
undo then takes it away), a pick that changed nothing cancels (the key undoes the step before it). An `undo_pre` /
`redo_pre` handler ends a running pick and counts undos, so a modal that sees an undo it did not get as a key (Edit >
Undo) ends with CANCELLED and touches nothing. No pick keeps `context` / `scene` from `invoke` across events any more
(the `refuse=lambda … c.…` of the CNC picks – C1's crash at `ops_gcode.py:108` – and the cylinder's first part: names,
looked up again). `cnc_rotary_check` has its UNDO back (C5); Check rotary axes and Check the arm end cleanly at Ctrl+Z.
Lifting Move… with no real move pushes no empty step. Guide: a bullet "Ctrl+Z while you click in the view" in
`020-start-here.md`; function entries `changed="next"`: cnc.machine, cnc.rotary4, cnc.air, cnc.coolant, lifting.place;
`changes/0681.md`. No PC-check line / tour stop: a fix, proved by the two real-app tests below.

**Proof on today's `main` first** (web machine, real app under xvfb, the branch's new tests run against `main`'s code,
3 runs per case): Set work zero + Ctrl+Z 3 / 3 segfault; Coolant nozzle 2 segfault + 1 hang; Air nozzle 3 / 3 segfault;
Check rotary axes no crash but 4 failed checks each run (Ctrl+Z took back the change before the check; the check kept
running). Modals: cylinder pick / pins, decal move, lift point, camera path edit, hose route: the pick kept running and
Ctrl+Z took back the wrong step (6 failed checks each); Person draw path + Ctrl+Z: segfault; Lifting Place… + Ctrl+Z:
segfault (0668 E 1).

**On the branch:** `tools/ui_test_pick_undo.py` 64 / 64 checks (~2 min; zero, coolant, air ×3, pocket, rotary check ×3
+ whole, hub, arm check on mill / rotary4 / doublearm), `tools/ui_test_modal_undo.py` 151 / 151 (~4.3 min; each case:
pick → Ctrl+Z → mouse move → Ctrl+Shift+Z, 3 times), no traceback. **0670's repro files** (`tasks/0670/hunt_run.py`:
set_work_zero_undo, nozzle_picks_undo, rotary4-check-0 / -1), each 3 × : **30 / 30 without a crash**, 0 tracebacks,
the rotary project's materials stay 21 (0670 saw 21 → 20). `tests/test_pick_undo.py` (7 tests: keys, `undo_asked`,
`passed`, the handler, UNDO on both checks, every modal of the Area asks first – an AST scan –, no kept `c` in a refuse).

**Every modal of 0668 row 2 (and the CNC picks) at Ctrl+Z now:**

| Modal | At Ctrl+Z |
| --- | --- |
| Set work zero, Tool part, Air nozzle (`ops_gcode`), Coolant nozzle (`ops_coolant`) | the pick ends (nothing changed → no step), then the undo runs |
| Tool pockets (`cnc_pocket_click`) | ends; pockets added → their one step, which the undo takes away |
| Check rotary axes (`cnc_rotary_check`), Check the arm (`cnc_arm_check`) | the check finishes as one undo step, the undo takes it back; Edit > Undo while it runs: stops, timer and rebuild dropped |
| Arm hub / hinge (`ops_doublearm._Click`) | ends, then the undo |
| Lifting Place… (`_Placer`) | import phase: the import job is cancelled, then the undo; place phase: put down (one step), the undo takes it |
| Lifting Move… | moved → put down as one step, undone; not moved → ends with no step |
| Hook here, Set-down point | ends, then the undo |
| Camera path edit (`path_edit`) | dragged → one step, undone; else ends |
| Cylinder: pick in view, Add, Pins (`ops_cylinders`) | ends (pins / cylinders made → their step, undone) |
| Decal add / move (`ops_decals`) | ends (moved → one step, undone) |
| Lifting point add (`ops_lifting_rig`) | ends (points added → their step, undone) |
| Person add / draw path / pick point (`ops_people._ClickTool`) | ends (clicks made → one step, undone) |
| Shape the route (`ops_route`) | ends (dots moved → one step, undone) |
| `lead_play` / `lead_test` (`ops_lead_motions`) | not here: task 0685 |

Ctrl+Shift+Z after any of them brings the step back.

**Runs:** 2 – the `[full run]` (e712c1a, green, 9.3 min, 151 jobs) and the land run (381ce29: full mode, as `main` brought shared files; green, 11.6 min, 152 jobs), no red run; then a docs run on `main` after the fast-forward (a merge of `main`'s task files), which published **0.2.530**. No lane runs
before it (the tests ran locally). **Subagents:** none.

**Open points.**
- `gear_nodes._after_undo` (gear lane): when the Lifting-gear canvas is "half done" it steps undo again up to 6 times;
  in the lifting tour project the canvas never matches its text, so ONE Ctrl+Z skips several steps. The modal test
  removes the canvas in its set-up (`_no_canvas`, says why). Worth a row for the gear / light-mode lane.
- Not covered by a real-app case (same code path, AST test only): Tool part pick, Arm hinge, Person add / pick point,
  Cylinder Add.
- The backstop (Edit > Undo while a modal that changed IDs without a step runs) is 0723's pattern for the other 0565
  modals; C3 (hoses' live update) was 0682's.
