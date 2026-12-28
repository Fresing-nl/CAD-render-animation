# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0889c · claude/keen-rubin-n6u8za · 7f0231ab3179c645d9e4ba63bf87dafdbc2bdc01 · run 52337876405 · queued 28 Dec 18:15
task 0831b · claude/friendly-cray-2vvtgz · 9ed96634ef9ff5fc364918016701bb58d6e8a041 · run 52339745334 · queued 28 Dec 18:16

## On the train

train 0.2.702 · train/0.2.702 · d342a91c9a15468555671b52c203291d005dd3cb · tasks 0803b · started 28 Dec 18:12
task 0803b · claude/zen-davinci-e07at5 · 0c6cbdea1762cea4dbc3af498ae246969516e5c3 · run 52336014221 · queued 28 Dec 18:11

## Left the train

- 26 Dec 19:42 train 0.2.692 landed on main: tasks 0831a, 0856f, 0833d (56bcae8)
- 26 Dec 20:10 train 0.2.693 landed on main: tasks 0916a (6202fb3)
- 26 Dec 20:21 main red in run 51995048644 after a re-run (fresing_render/__init__.py, fresing_render/blender/registry.py, fresing_render/blender/vehicle_crane.py, fresing_render/core/vehicles/__init__.py, fresing_render/core/vehicles/forklifts.py): no new train until main is green – the fix goes in by the claim path
- 27 Dec 22:08 main green again (green, run 52169850100): the train goes on
- 27 Dec 22:08 the train (tasks 0869b, 0854e, 0858d, 0922a) could not be written: 0854e alone is the cause; the other 3 ride
- 27 Dec 22:08 task 0854e sent back: with this task alone on main tests/data/steps_0585g/dump.json.gz could not be written «crane / Fly over, focus pull, follow / step 1 (CAMERA_MOVE): step box has a row nobody's change explains: "[\"L\", \"operator\", [\"fresing.more_rows\"], {\"icon\": \"TRIA_UP\", \"text\": \"Mor…; crane / Fly over, focus pull, follow / step 2 (CAMERA_MOVE): step box has a row nobody's change explains: "[\"L\", \"operator\", [\"fresing.more_rows\"], {\"icon\": \"TRIA_UP\", \"text\": \"Mor… (and 2 more)» – merge main into your branch, write the list again (~/venv/bin/python tools/steps_dump_0585g.py --write), push, wait for green, queue again
- 27 Dec 22:44 train 0.2.694 landed on main: tasks 0869b, 0858d, 0922a (7df57d3)
- 27 Dec 23:27 train 0.2.695 landed on main: tasks 0854e (cd277f4)
- 27 Dec 23:55 train 0.2.696 (tasks 0859i, 0626b, 0857g) red in run 52181563635 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target), no single task named: the next train takes at most 1
- 28 Dec 00:31 task 0859i sent back: train 0.2.696 (tasks 0859i) red in run 52184754498 (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views) – fix, push, wait for green, queue again
- 28 Dec 00:32 task 0884c waits for the next train: a conflict with task(s) 0626b, 0857g in tools/colour_inventory.py, which are not on main yet
- 28 Dec 00:32 task 0889c waits for the next train: a conflict with task(s) 0626b, 0857g in tools/colour_inventory.py, which are not on main yet
- 28 Dec 01:03 train 0.2.696 (tasks 0626b, 0857g, 0656a) red in run 52189068281 (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target): looks like main or the test, not the tasks (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views failed with task(s) 0859i on board too) – tasks 0626b, 0857g, 0656a wait again in front, at most 1 on the next train
- 28 Dec 01:23 train 0.2.696 landed on main: tasks 0626b (1c87ad5)
- 28 Dec 01:24 task 0884c waits for the next train: a conflict with task(s) 0857g, 0656a in tools/colour_inventory.py, which are not on main yet
- 28 Dec 01:24 task 0889c waits for the next train: a conflict with task(s) 0857g, 0656a in tools/colour_inventory.py, which are not on main yet
- 28 Dec 01:55 train 0.2.697 (tasks 0857g, 0656a) red in run 52194956487 (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target), no single task named: the next train takes at most 1
- 28 Dec 02:28 task 0857g sent back: train 0.2.697 (tasks 0857g) red in run 52198791143 (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target) – fix, push, wait for green, queue again
- 28 Dec 02:30 task 0889c waits for the next train: a conflict with task(s) 0656a, 0884c in fresing_render/blender/drive.py, tests/test_tour.py, tools/colour_inventory.py, which are not on main yet
- 28 Dec 03:02 train 0.2.697 (tasks 0656a, 0884c) red in run 52202954556 (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target): looks like main or the test, not the tasks (realapp:pccheck:Exploded, realapp:pccheck:motion.exploded_views, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target failed with task(s) 0626b, 0857g, 0859i on board too) – tasks 0656a, 0884c wait again in front – NO NEW TRAIN until main has new code (the fix goes in by the claim path) or a step is started by hand
- 28 Dec 13:01 a step was started by hand: the train goes on
- 28 Dec 13:01 task 0889c waits for the next train: a conflict with task(s) 0656a, 0884c in fresing_render/blender/drive.py, tests/test_tour.py, tools/colour_inventory.py, which are not on main yet
- 28 Dec 13:01 task 0861c waits for the next train: a conflict with task(s) 0656a, 0884c in tools/guide_screens.py, which are not on main yet
- 28 Dec 13:33 train 0.2.697 landed on main: tasks 0656a, 0884c (633d54e)
- 28 Dec 13:35 task 0889c sent back: a conflict with main in fresing_render/blender/drive.py, tests/test_tour.py, tools/colour_inventory.py – merge main into your branch, push, queue again
- 28 Dec 13:35 task 0861c sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 28 Dec 16:01 train 0.2.698 landed on main: tasks 0861c (1d06fa7)
- 28 Dec 16:37 train 0.2.699 landed on main: tasks 0857g (53c97e4)
- 28 Dec 17:53 train 0.2.700 landed on main: tasks 0656b (4357dc5)
- 28 Dec 18:08 train 0.2.701 landed on main: tasks 0859i (02f3b13)
