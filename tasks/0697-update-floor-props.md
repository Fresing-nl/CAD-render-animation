# 0697 – Big models: no `update=` on the properties a drag or slider sets (the floor)

**Who:** worker · **Status:** done (14 Dec, 0.2.534) · **Branch:** `task/0697-update-floor-props`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/props.py` (FRLeadRow, FRAnimBlock start / duration / xview_from / xview_to, trail width / colour, the `_renamer` fallback – those classes' properties only), `blender/ops_anim_bars.py`, `blender/animation.py` (the `xview_step` counter only)
**Not:** other `props.py` classes (0700 `_ws_*`, 0701 plan fields, 0705 tooltips, 0718 `env_mode`, 0719 `_looks_to_parts`)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0667-review-lifting-motion-390-523.md` – row F – lead 4; anim 2, 3, 4, 13, 17

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. `update=` → `get=` / `set=` (CLAUDE.md §8, task 0498's floor: ~150 ms at 25k, ~0.7 s at 100k per set) where the report proves the cost; saved values keep their names (`fields.json` unchanged or re-recorded with a reason).
4. A timing test at 25k (ship-25k) before / after per property.

## Done when

- `tests/test_compat_fields.py` green; numbers in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0697.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 14 Dec 2026, branch `task/0697-update-floor-props`. No subagents.

**What changed.** `blender/props.py`: 14 fields went from `update=` to `get=` / `set=` – `FRLeadRow` joint, start, end,
easing, kind, child, child_from, child_to; `FRAnimBlock` start, duration, xview_from, xview_to; `FRExplodedView`
trail_width, trail_colour. One helper `_raw_value` keeps each value under the field's own name (what Blender stored
before: saved projects read the same, `fields.json` unchanged – defaults and enum numbers the same, test green), clamps
to the old hard limits and runs the old callback (`row_changed`, `timing_changed`, the trail redraw) from the setter.
`ops_anim_bars.py` needed no change: its `Drag.to` writes the same fields, now without the floor.
`blender/steps/xview.py` (0585g moved `xview_step` there from `animation.py`): the turning screw's key count has its own
counter, so `XVIEW_STATS["pieces"]` counts pieces again. `changes/0697.md` (a version: the owner feels it on big models).

**Rows.**
| Row | Before (main) | After | Test |
| --- | --- | --- | --- |
| lead 4 – row fields | 174 ms a set at 25k objects; `set_rows` of 10 rows 184 ms | 0.2–0.3 ms; `set_rows` 0 ms | `test_a_set_tags_no_scene_update`, `test_one_drag_step…_25k` |
| anim 3 – step From / To % | 162–169 ms a step at 25k | 0.1 ms | same |
| anim 4 – bar drag (move / stretch) | 170–195 ms a step at 25k | 0.1 ms | same |
| anim 13 – trail Width / Colour | 166–185 ms a step at 25k | 0.0 ms | same |
| anim 17 – piece count | `XVIEW_STATS["pieces"]` 65, 11 objects keyed | 11 = 11 | `test_xview_pieces_counts_pieces_not_keys` |
| anim 2 – `_renamer` fallback | reproduced (a view without `_old_name` loses its users at its first rename) | **not changed, on purpose** | – |

Measured on the 4-core web machine, Blender 5.2.3 as a Python module, a synthetic file of 25,000 mesh objects sharing
one mesh (the 0667 proofs' file, `tasks/0667/*/proofs/*_cost.py`), median of 11–15 steps, each set followed by
`view_layer.update()`. Not ship-25k: the floor is per object, so the same; the ship model was not made here.
All three tests of `tests/test_update_floor_0697.py` that test the rows failed on `main` (stash run) and pass now.

**anim 2 not fixed:** every view made since 0.2.392 is stamped when it gets its name (all four paths that make one set
`name`; checked: a rename in a new project keeps the step's link). Only a view from 0.2.391 or older lacks the stamp.
CLAUDE.md §6 (baseline rule): no new upgrade code or old-path fallback for projects older than the baseline – the
finding itself says "allowed before the baseline". For the lead: if wanted anyway, it is a one-line load stamp.

**Tests.** Locally 215 tests of the touched areas (bars, edits, presets, xview, compat fields, lead motions ×3, step
times, xview client / trails / fixes, this task's file) green. **Runs: 2** – the `[full run]` 49316957242 green (110 min
from start to end: GitHub was short of runners), then the land step's run 49349777612 green (it ran full, 17 min);
no lane runs, no red run. Released as **0.2.534**; `main` was fast-forwarded to the land commit plus a merge of
`main`'s task files.

**Open points.** `FRShot.xview_shown` and the scene's `turntable_xview_shown` (named in anim 3) still have `update=` –
other classes than this brief's Area; `FRAnimBlock.enabled`, `easing`, `start_rule`, `length_rule`, `xview` and
`FRLeadRow`-like fields of other classes are set by a click, not a drag (one floor each, not per mouse move).
