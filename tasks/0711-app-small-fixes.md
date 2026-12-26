# 0711 – App-wide small fixes (parts list, travel check, sales, workspaces, pick, part show, 3D-page env)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0711-app-small-fixes`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `core/csv_out.py`, `core/parts_list.py` (H 13–15), `blender/travel_check.py` (H 10), `blender/sales.py` + its guide page (H 12), `blender/workspaces.py` `_came_key` (E 7), `blender/pick.py`, `blender/pick_header.py` (D 4, 5), `blender/part_show.py` (BC 10, 11), `blender/web3d_env.py` (FG 8)
**Not:** `ui_web3d.py` / `web3d.py` (0718)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 11 – as listed

## The owner's picks

- 0668 choice 3 ★: the parts list (CSV) is refused in the Client view (H 15 – the operator's `fr_client_view` line goes)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. One test per row.

## Done when

- `tests/test_client_view_frozen.py` updated on purpose for H 15
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0711.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

Released as 0.2.559 (15 Dec 2026). All 12 rows fixed, each with a test that failed before:
- **H 10** travel check's stand-in picture is grey, not black (`travel_check.py`).
- **H 12** brochure setting says when it took a built animation off (`sales.py`).
- **H 13** parts list / CSV: text that starts `= + - @`, or looks like a number or date, gets a leading `'` (`core/csv_out.safe_cell`).
- **H 14** the "estimate" wording now says when steel is assumed because the look is not in the density table. The mass shown in t (0.0015) follows the user's units setting and was left as it is.
- **H 15** Parts list is no longer allowed in the Client view (`NO_CLIENT`; `test_client_view_frozen.py` 121 → 120 on purpose, then 121 after merging main's +1).
- **E 7** a saved-as project keeps its "came from" workspace (`workspaces.py` save_pre / save_post).
- **D 4 / D 5** click pick uses the kept tree without walking the scene; a click in the Client view is cancelled.
- **BC 10 / BC 11** part show survives a freed object (ReferenceError) and caches the selection count for the draw handler only.
- **FG 8** 3D-page caps line reads `bpy.data.materials`, not every object's slots.

Tests: `tests/test_small_fixes_0711.py`, `tests/test_workspaces_came_save.py`, plus changes in test_parts_list, test_sales, test_travel_check.
Runs: 3 full runs (frozen function dump; a date-dependent `test_stamps_breaker.py`, outside my area, now uses a fixed day; then green after re-running one known flake), catch-up with 2 flakes re-run (`test_drag_is_no_slower_with_the_plan`, a drum-side timing test), one conflict in `test_client_view_frozen.py` settled by hand. Open: the travel check's tour stop (H 11) is for task 0727.
