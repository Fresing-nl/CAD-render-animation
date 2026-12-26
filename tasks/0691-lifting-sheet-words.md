# 0691 – Lifting words on the sheet: why a leg is red, leg forces and angles

**Who:** worker · **Status:** done 0.2.548 (15 Dec) · **Branch:** `task/0691-lifting-sheet-words`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `core/lifting_path.py` (`_rigging` words), `core/lifting_sheet.py`, `blender/ui_lifting.py` (the Load line), tests
**Not:** `core/lifting_wrap.py` / `lifting_set.py` (0689)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0664-ai-user-tests-b12-engineer-lifting.md` – rows 8, 9, 10, 21 (and "The plan-sheet numbers checked by hand")

## The owner's picks

- 0664 choice 4 ★: the plan sheet shows each sling leg's force and angle (today only its % of WLL)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A red sling leg says why (the angle); the gear table red over 100 % or empty until hung; one worst-moment frame; the "parts the load rests on" line on Use selected parts.
4. Leg force + angle columns on the sheet, in the user's units; a test with the report's two hand-checked cases.

## Done when

- 0664's red-leg sentence right; both hand-checked sheets still give the same numbers
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0691.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Every row fixed, each with a test that failed on main's code** (`tests/test_lifting_sheet_0691.py`, 10 tests: 9 fail
on main, the 10th is the pure hand check of case L).

- **Row 8 – why a leg is red.** The hang's legs (name, force, angle) now reach the checks (`Plan.rig_legs`, filled by
  `blender/lifting_path.numbers`); `core/lifting_path.leg_reason` gives the reason when a sling-leg row is red with a use
  below 100 % and its leg hangs over 60°. 0664's case L now reads "Sling leg B WLL: 29 % of its WLL – red: the leg is 66°
  from vertical, above 60° it is not rated." (was "… – red, your limit is 90 %"). `blender/lifting_rig.py` (0689's) not
  touched: the angle is taken from the result's `legs`, which it already stores.
- **Owner's choice 4 – leg forces and angles.** Page 1 has a table "Sling legs as hung": leg, force (t and kN, the
  sheet's units – imperial gives lb / kip), angle from vertical (a leg over 60° "– not rated", in red), length, the force
  its check is planned for. Hand cases in the test: L – 1.59 t (15.6 kN) at 32.0°, 0.92 t (9.0 kN) at 66.0° (vertical
  parts sum to 1.722 t, horizontal parts equal); E – 7.635 t on two legs at 30°: 4.41 t (43.2 kN) each = 7.635 / 2 /
  cos 30°. 0664's other hand-checked numbers (crane use, line pull, pads) are untouched by this change.
- **Row 10 – gear table.** A use over 100 % reads "302 % – over" (not only red), a red line under the table counts them
  ("3 items over their WLL (red)"), and while the load is not hung a grey line says the use % is the gear window's own
  figure and the checks come with Hang on the hook. `core/lifting_gear_list.py` (0690's) not touched – done in
  `lifting_sheet.gear_cells`.
- **Row 21 – one worst-moment frame.** `lifting_plan.chart_line` reads the chart AT the Crane use row's frame (from the
  built animation's keys, `chart_reader`), so both say e.g. "frame 187"; without a checked path it keeps the nearest step.
- **Row 9 – parts the load rests on.** `core/lifting_load.resting_on`: parts standing on the floor under the load's
  largest part, below its middle and at most half its length (a skid frame / pallet never counts). The Load panel says at
  its bottom "2 parts the load rests on are counted (SADDLE ×2): leave them out?" with **Leave them out**
  (`fresing.lifting_load_leave_out`; refused while hung). Tested in Blender (bpy module) with a pipe on two saddles.
- **Seen by the owner:** guide 130-lifting (Load, Plan sheet), function entries `lifting.load` / `lifting.sheet`
  `changed="next"`, PC-check line `lifting.plan` checks the legs table, `changes/0691.md`.
- **Page count:** the extra table makes page 1 of the PC check's / tour's pump-skid sheet go on to one follow-on page:
  the PC-check line now counts "(continued)" pages, the tour stop `lifting_plan` allows 1–2 pages beyond the steps.
- **Local:** the lifting sheet / path / gear list tests (125), lifting plan app / rigging / ground / units (107 of 108),
  the function list and guide tests, the tour stop `lifting_plan`, PC-check line `lifting.plan` OK (4-core web machine).
  `tests/test_form_window.py::test_opening_again_keeps_what_was_typed_unless_it_is_about_something_else` fails locally
  on main's own code too (`stop` missing on the tour-note form) – not this task.
- **Runs:** 3 in all, no lane run (tested locally while building); 2 `[full run]`s – the first (49325052701) red in 3 pieces from this change (an older independent drawing test counted 2 pages, the frozen PC-check and tour dumps), fixed in one push, the second green; after the land step run 49436101445 green (it ran full, 14.5 min); then a task-list-only merge of `main` and the fast-forward (0.2.548). The queue took ~6 h (13 tasks).

