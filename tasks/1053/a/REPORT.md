# 1053a – The map tasks in one branch

[Progress and pictures](PROGRESS.md) · [Brief](../../1052-his-evening-of-2-january.md#1053--two-joined-branches-lead-2-jan-2027-2100)

## What rides along

Started on 1041f round 3 at `3272e3df3` with 0.2.759. Brought the brief and task rows from main at `6c6b88a5c` onto this branch. Joined in order.

| Task | Tip | What I checked |
| --- | --- | --- |
| [1050a](../../1050/a/REPORT.md) | `f93011d6b` | Twelve places, approaches, paths, trees and seams |
| [1021f](../../1021/f/REPORT.md) | `a301b5e8c` | Hand and linked plot edits, individual trees, Review and Take back |
| [1046e](../../1046/e/REPORT.md) | `08377484d` | Street fronts, the import test, Undo, save, reopen and remake |
| [1050b](../../1050/b/REPORT.md) | `68a8b054d` | Town tiles, visibility, edited houses, camera path and saved fields |

1050e was still measuring the 100,000-part farm at `e37f182a2` and had no READY. Left it out as instructed.

## Handoff for the lead

**Use `--also 1050a,1021f,1046e,1050b` after bringing main into this branch.**

1041f and its sixteen tasks landed separately in 0.2.760 at `8c17eaf4d` while the full run was in progress. This branch’s green commit still has their old changes files. The train refuses those extra files if queued directly. Bring landed main into this branch, run `python3 tools/merge_train.py --settle` for TASKS.md and let the catch-up run finish before queuing. Keep the four map tasks and 1053a under Done with version `train`.

A local merge preview against landed main produced only the task-list conflict and left exactly the five expected changes files. The train’s rider check accepted the four numbers with that preview and the branch’s Done rows. No queue, release or merge into main here.

## Where the parts met

- **Moving a house.** With the incoming plot rule, a June map refitted as September after changing controls for the next Make. Kept the last Make’s month and details from 1041f. The plot app test failed on 9 versus 6 and now checks both settings.
- **Planting on a hand-laid path.** The [first render](combined.jpg) showed grass through the path. Explicit plots skip automatic drives, so their paved areas were missing from 1050a’s planting mask. A test put two street trees into the plan and both appeared, including the one on the path. Hand paths, drives, terraces and parking now reserve their footprints before planting. The verge tree and surrounding grass remain. [Same camera after the fix](clear.jpg).
- **Fronts.** Kept the original finish for Take back and the two checks that stop generated openings on a wall with a chosen layout. Retained the existing version on the AI check and both new PC checks, tour stops, function entries and guide questions.
- **Lists.** Ran `merge_train.py --settle` at each stop. The older 1021f list reopened landed tasks and displaced the world’s Done rows. Kept the starting rows and moved each incoming task to Done.
- **Timeout.** Set both estimates for `tests/test_slots_shapes.py` to 5,200. Cleared only this file’s old timing history. Its median of 1,192.2 overrode even the previous estimate of 2,600. In a nine-minute test plan the file went from three pieces to thirteen.

## Checks on Linux

This Cloud machine has a four-core CPU quota and 16 GiB of memory. Blender Python 5.2.3. Only invented maps and the app’s public examples. Counts overlap.

- Five earlier failures passed on 1041f before joining. The same five passed again on the joined branch alongside the four plot and street app tests. This covers the removed room, brown brick, both wall reversions and the bridge remake.
- 465 map, forecourt, seam, street-item, extras and real-place checks passed on the first join. The plot group passed 79. The street group passed 83 before the planting change. The planting change passed 28, including all 24 of the first join’s new checks. The town passed 11, and all 18 saved-field tests passed.
- The combined example uses the plot in `test_world_plots_app`. Move the house back 2 m, add a concrete path, set a yellow brick front with a door and two ground-floor and three upper windows, add one parked car and Make again. The address stayed at (0, 19) m, the six openings and car remained, and no edits were waiting or set aside.
- The guide built. Four index, link and search checks passed. The pinned MiniSearch comparison passed after directing its cache to a writable folder. The five function, PC check and tour reader tests passed.
- The four test planning checks passed. The local precheck passed with 177 planned jobs. At its 10.8-minute target the van shape file splits into eleven pieces instead of three. All new tests supply timings. The train owns the changed tour stamp.
- Codex GPT-6. The brief specifies GPT-6.3 Astra · High. I cannot verify the picker label or effort here. High suited the interactions between the plot, street and ground passes. No subagents.

## GitHub

One [full run, 53353562659](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/53353562659), on [54c17173e](https://github.com/Fresing-nl/CAD-render-animation/commit/54c17173ea6e9e2bdc2c8cc61ab7f29af7932961). **Passed** in 35.9 minutes. GitHub reported 184 successful jobs and 8 skipped. Both remaining Linux test groups and all three remaining real-app groups passed. The verdict passed. Only the task list, progress and report changed afterwards.

READY FOR THE LEAD: 1053a
