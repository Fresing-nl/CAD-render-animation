# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0656a · claude/focused-cori-du3a6v · 54707aafc64fb99e1fabffc9044c9761b50f3e6a · run 52287659082 · queued 28 Dec 00:11
task 0884c · claude/peaceful-planck-8spftk · 9617dbd1df5d4f7c453fc6f41b35ab823990019d · run 52178387716 · queued 27 Dec 23:32
task 0889c · claude/keen-rubin-n6u8za · f6f895137290ccfe18e404ecb91174def281e6ce · run 52178127962 · queued 27 Dec 23:43
task 0861c · claude/task-0861c-cad-render-oxwfc4 · e93f05c57b5f754c6f510b6f27e2661a9fedb7ae · run 52256710028 · queued 28 Dec 09:55

## On the train

main red: run 52202954556 · since 28 Dec 03:02 (no new train until main's run is green)

## Left the train

- 26 Dec 16:51 train 0.2.689 landed on main: tasks 0852o, 0878b (1c220d6)
- 26 Dec 17:34 train 0.2.690 landed on main: tasks 0861f (907231a)
- 26 Dec 18:30 task 0859i sent back: tests/test_tour.py::test_every_stop_is_complete fails on main with this task alone, and passes on main without it «AssertionError: assert 321 <= 320» (train 0.2.691, run 51976921173, search 51982277671) – merge main into your branch, fix, push, wait for green, queue again
- 26 Dec 18:30 task 0847e sent back: tests/test_tour.py::test_every_stop_is_complete fails on main with this task alone, and passes on main without it «AssertionError: assert 321 <= 320» (train 0.2.691, run 51976921173, search 51982277671) – merge main into your branch, fix, push, wait for green, queue again
- 26 Dec 18:30 train 0.2.691: tasks 0914, 0917 wait again in front, together
- 26 Dec 18:36 task 0874 waits for the next train: a conflict with task(s) 0914, 0917, 0916b in fresing_render/pccheck/lines/motion.py, which are not on main yet
- 26 Dec 19:20 train 0.2.691 landed on main: tasks 0914, 0917, 0916b, 0833b, 0915 (b3c8bc1)
- 26 Dec 19:22 task 0874 sent back: a conflict with main in fresing_render/pccheck/lines/motion.py – merge main into your branch, push, queue again
- 26 Dec 19:22 task 0626b sent back: a conflict with main in tests/test_tour.py – merge main into your branch, push, queue again
- 26 Dec 19:22 task 0857g sent back: a conflict with main in tests/test_tour.py – merge main into your branch, push, queue again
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
