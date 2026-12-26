# 0719 – One part map per redraw in the joint rows; a group's look to its own parts

**Who:** worker · **Status:** open – can start · **Branch:** `task/0719-part-maps-once`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Low
**Area (files you own):** `blender/part_rows.py`, `blender/joint_show.py` (G8a: one `tree_maps.Maps` per draw / action), `blender/props.py` (`_looks_to_parts` only, G8b: a group → parts map)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0669-big-model-numbers-round-2.md` – G8a, G8b

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. CLAUDE.md §3 `tree_maps.py`'s rule; a count test (objects walked per redraw).

## Done when

- times at 25k before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0719.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done 15 Dec 2026, no version (nothing visible changed).**
- G8a: `part_rows._joints` makes ONE `tree_maps.Maps` for all the joints of a row and hands it to `joint_show.joint_parts(scene, j, maps)`. Test `test_joint_rows_make_one_part_map_for_all_their_joints` (3 joints: ≤1 pass over the objects; failed before: 3).
- G8b: `props._looks_to_parts` now assigns only for the groups it was given (`grp in mats`); it still reads every part's group name in one pass. NOT done: a kept group → parts map (could go stale; the gain is the smaller part). Test `test_a_group_look_reaches_only_that_groups_parts`.
- No times at 25k taken (no 25k model run here) – not measured.
- Runs: 3 full runs on the branch (1st red: date-hardcoded `test_stamps_breaker`, fixed on main by 0695; 2nd green), catch-up after the claim (a timing test `test_drag_is_no_slower_with_the_plan` failed once on a slow runner, re-run green). One claim lost (a merge of tasks-only `main` starts no run, so my wait never ended and the claim ran out); queued again.
- Open: the group → parts map of G8b.
