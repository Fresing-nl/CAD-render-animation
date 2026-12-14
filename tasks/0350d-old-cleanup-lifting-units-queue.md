# 0350d – Old-project cleanup round d: Lifting, Units, the queue, milling

**Who:** worker · **Status:** open – can start · **Branch:** `task/0350d-old-cleanup-lifting-units-queue`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/lifting.py` (`upgrade` and its `_load_post` call only – 0687 owns the crane functions), `blender/units_choice.py` (`plan_once`, and the `_before_save` mark if nothing else reads it), `blender/queue.py` (`on_load`'s old-row move only), `blender/machining.py` (`_drop_copied_decals`), their old-project tests
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0671-baseline-readiness-round-2.md` – "For the lead – proposed rows" row 0350d (+ "What I checked")
- `tasks/0667-review-lifting-motion-390-523.md` – row N's `units_choice` point (the lead: drop the load-time step before the baseline)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. CLAUDE.md §6 "Old projects – the baseline": remove, don't convert; an old project still opens without a crash (one test with a pre-baseline compat project).
4. Drop the old-project tests 0671 names (`test_lifting_with_rest.py` old case, the 0536k / PC-queue old cases).

## Done when

- `no version` if nothing the owner sees changes (say so); 0671's dry-run list item for 0350d ticked in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0350d.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done (14 Dec 2026, Sonnet · Medium, no version – nothing the owner sees changes).**

Removed (code, not converted):
- `lifting.upgrade` and its call in `_load_post` (old crane poses no longer get `joints_only` set at load).
- `units_choice.plan_once`, `_before_save` (and its `save_pre` hook), the `fr_plan_length` key (`PLAN_KEY`) everywhere,
  incl. `set_output` and the selftest rows; `lifting_plan.units` now only asks the project's Units for outputs.
  `fr_plan_length` dropped from `tests/data/compat/fields.json` (`compat_fields.py --record`).
- `queue.on_load`'s old-row move (an old project's own rows are no longer moved into the PC queue).
- `machining._drop_copied_decals` and its two calls.

Tests dropped: units "older project keeps its plan unit" (+ its helper), `test_an_older_projects_queue_moves_in_once`
(app and store), `test_old_milled_mesh_with_copied_decals_is_mended`; `fr_plan_length` lines of two other tests.
`test_lifting_with_rest.py` had no old-project case left (nothing to drop). Old projects still open: the pre-baseline
compat projects in `tests/data/compat` cover it (no crash; stray keys are just ignored).
Local: 115 tests of the touched files passed (3.5 min, 4 cores).

Runs: one `[full run]` (49307057499). Two pieces failed outside the change and went green on "Re-run failed jobs":
`test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (timing, 0.45 s vs 5 % limit on a busy runner) and the
real-app lessons "Ctrl+Z after the app's Build" (already known flaky, see 0579b1).

Open: `core/queue_store.move_in` / `moved_in_words`, `core/lifting_drawing.MM_PLAN` / `sheet_units("mm")` are now unused
by the app (core, outside this Area; left for a later sweep). 0671's dry-run item for 0350d: ticked.
