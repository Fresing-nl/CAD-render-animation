# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0905b · claude/great-noether-tznltb · 29285b9ccc6ff2b56b2cabad9f67441cc764e093 · run 52414855906 · queued 29 Dec 03:50
task 0935 · claude/clever-ptolemy-vsnaic · 5ffa1ace7fb1f501efae2de77e3aa00aedb1295e · run 52416287760 · queued 29 Dec 03:53
task 0943 · claude/nice-planck-jz55q7 · 8644fbc2ae29c09f3929f413feea34c4cdf668ae · run 52430853440 · queued 29 Dec 04:01
task 0870d · claude/youthful-wright-2bzrhs · 08b82c3d37fcab14fe3e3bd53a5f2c8290af8dd0 · run 52435532682 · queued 29 Dec 04:09
task 0944 · claude/dreamy-keller-1xb3co · 2ac817041f394858599917d8dae58be7be109c45 · run 52431425770 · queued 29 Dec 04:20
task 0937 · claude/hopeful-carson-b3mycr · cab536239d3a1bc9b5cca92968dc89da1597cfe1 · run 52423900369 · queued 29 Dec 04:21

## On the train

train 0.2.711 · train/0.2.711 · 57909d6c1a38df7ea8854ec091c089e2c314bcbd · tasks 0936, 0931, 0890b, 0894b, 0934 · started 29 Dec 04:21 · re-runs 1
task 0936 · claude/optimistic-thompson-6sr73f · d9b4937980be5fb53dd8798389bead4f7c3eb352 · run 52412536531 · queued 29 Dec 03:24
task 0931 · claude/adoring-rubin-m9lv29 · 0181c50e0b1093064ba158f636765b2e76039b4e · run 52417232976 · queued 29 Dec 03:24
task 0890b · claude/zen-fermi-65v24t · 3c6a3081b9301cd91b382967dbff9156b71e49b8 · run 52413581473 · queued 29 Dec 03:25
task 0894b · claude/nice-galileo-5cy35a · e34f45fb684fd83114ce99d4900cd21a07469ef4 · run 52415878568 · queued 29 Dec 03:27
task 0934 · claude/happy-goodall-l4baz2 · 048b1f182b2e5c703e805e138c3a218b66e515c0 · run 52415635853 · queued 29 Dec 03:31

## Left the train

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
- 29 Dec 00:49 train 0.2.708 landed on main: tasks 0893a (ed13a9b)
- 29 Dec 00:55 task 0905b sent back: a conflict with main in fresing_render/blender/ui_vehicles.py – merge main into your branch, push, queue again
- 29 Dec 02:59 train 0.2.709 landed on main: tasks 0852m, 0842c (3bc4fe7)
- 29 Dec 04:19 train 0.2.710 landed on main: tasks 0929 (e8126dd)
- 29 Dec 04:21 task 0905b waits for the next train: a conflict with task(s) 0936, 0931, 0890b, 0894b, 0934 in fresing_render/blender/vehicles.py, fresing_render/core/vehicles/page.py, which are not on main yet
