# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0852m · claude/determined-knuth-3u878d · 01ab766407551cfd474496dbb2da2e029d6add2a · run 52391896300 · queued 28 Dec 23:43
task 0842c · claude/bold-davinci-h6goqs · 0fa2336f61e9899b22d7f1810fd39302c7f7343a · run 52391502583 · queued 29 Dec 00:07
task 0905b · claude/great-noether-tznltb · 784613c34abfa439f9d9115752709cc93af1a571 · run 52398676474 · queued 29 Dec 00:33

## On the train

train 0.2.708 · train/0.2.708 · 45aa07ba23a3198e74738944f3374d05fa9ef4e0 · tasks 0893a · started 28 Dec 23:22 · re-runs 1
task 0893a · claude/jolly-turing-j5m6m5 · f32a8377333ebbb6b8d285232de535cd3bb57861 · run 52386201259 · queued 28 Dec 23:13

## Left the train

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
- 28 Dec 18:32 train 0.2.702 landed on main: tasks 0803b (cc9587f)
- 28 Dec 18:53 train 0.2.703 landed on main: tasks 0889c, 0831b (673547d)
- 28 Dec 19:42 task 0836g sent back: a conflict with main in fresing_render/blender/vehicles.py, tests/test_tour.py – merge main into your branch, push, queue again
- 28 Dec 20:12 train 0.2.704 landed on main: tasks 0858f (2a8b7cb)
- 28 Dec 21:07 train 0.2.705 landed on main: tasks 0836g (67f3691)
- 28 Dec 22:21 train 0.2.706 landed on main: tasks 0926 (f401886)
- 28 Dec 23:18 train 0.2.707 landed on main: tasks 0859j (9a047ac)
