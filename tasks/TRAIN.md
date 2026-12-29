# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0966 · task/0966-stop-per-server · 46ab54c30dbde9dfb386d503d1d44bb8f2687743 · run 52571964623 · queued 29 Dec 19:32
task 0978d · task/0978d-notice-files · 0235bd575d17fd9d8e70ba6f9c36a1a5c0fe47c1 · run 52574705856 · no version · queued 29 Dec 19:33
task 0920 · claude/sweet-wright-eyxpwf · 13038b3d0fb0d58df2641604e7c274c085c5ae46 · run 52494766806 · queued 29 Dec 19:35
task 0978c · task/0978c-notice-joints · c4fc2bf374aa8ec5e64c98c9ea2abb61511f98e8 · run 52583536116 · no version · queued 29 Dec 19:37

## On the train

train 0.2.724 · train/0.2.724 · 811fe9af2d2c08fcef681337640ee1b61fab1439 · tasks 0972, 0974, 0980, 0978a, 0978b, 0928 · started 29 Dec 19:36
task 0972 · task/0972-lift-over-keeps · acace76d77ac693eedcf4e8e946199cad62e517b · run 52573826180 · queued 29 Dec 19:10
task 0974 · task/0974-trains-keep-whole · 98ad80966f1052838b68781413fbac0b507d25ff · run 52574712485 · queued 29 Dec 19:10
task 0980 · task/0980-ships-light-whole · ca70aca7350b2319a56c2ad5b3d0b64d01ee4fc9 · run 52574747126 · queued 29 Dec 19:10
task 0978a · task/0978a-notice-lifting · bfebd3076bf12f6d8a991b371965872caa5bd898 · run 52573840297 · no version · queued 29 Dec 19:11
task 0978b · task/0978b-notice-cable · 6f3cd08db6645123848b5f7462decc2e39268a70 · run 52579289373 · no version · queued 29 Dec 19:17
task 0928 · claude/intelligent-newton-fmgph6 · 1b307ef8091ef3c5be5749fb2d15dd9739cea339 · run 52579984398 · queued 29 Dec 19:24

## Left the train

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
- 29 Dec 04:51 train 0.2.711 landed on main: tasks 0936, 0931, 0890b, 0894b, 0934 (472cfbc)
- 29 Dec 04:53 task 0905b sent back: a conflict with main in fresing_render/blender/vehicles.py, fresing_render/core/vehicles/page.py – merge main into your branch, push, queue again
- 29 Dec 04:53 task 0870d sent back: a conflict with main in tools/ci_layout.py – merge main into your branch, push, queue again
- 29 Dec 04:53 task 0944 waits for the next train: a conflict with task(s) 0935, 0943 in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md, which are not on main yet
- 29 Dec 05:27 train 0.2.712 landed on main: tasks 0935, 0943, 0937 (8f5c90b)
- 29 Dec 05:29 task 0944 sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md – merge main into your branch, push, queue again
- 29 Dec 05:47 train 0.2.713 landed on main: tasks 0883m (4a96629)
- 29 Dec 08:55 train 0.2.714 landed on main: tasks 0951 (93b79fe)
- 29 Dec 09:59 train 0.2.715 landed on main: tasks 0939, 0930a, 0946 (cd1876a)
- 29 Dec 10:38 train 0.2.716 landed on main: tasks 0944, 0870d, 0905b, 0953 (5afa91c)
- 29 Dec 11:52 task 0945 sent back: tests/test_render_server_0945.py::test_the_steps_that_make_a_film_longer_are_known fails on main with this task alone, and passes on main without it «AssertionError: assert {'cable_lift....le_combos.py'} == {'drive.py', ...le_combos.py'}» (train 0.2.717, run 52493645103, search 52504366394) – merge main into your branch, fix, push, wait for green, queue again
- 29 Dec 11:52 train 0.2.717: tasks 0930b wait again in front, together
- 29 Dec 12:33 train 0.2.717 landed on main: tasks 0930b, 0969, 0938, 0963, 0957, 0964 (68757d2)
- 29 Dec 12:53 train 0.2.718 landed on main: tasks 0965, 0888b, 0968, 0960, 0956, 0945 (71b28ab)
- 29 Dec 12:54 task 0952 sent back: a conflict with main in fresing_render/server/farm.py – merge main into your branch, push, queue again
- 29 Dec 13:14 train 0.2.719 landed on main: tasks 0962 (600ed4a)
- 29 Dec 17:35 train 0.2.720 landed on main: tasks 0967 (37cacb2)
- 29 Dec 17:59 train 0.2.721 landed on main: tasks 0961, 0948, 0947 (fe19af2)
- 29 Dec 18:54 train 0.2.722 landed on main: tasks 0952 (27ae44f)
- 29 Dec 19:34 train 0.2.723 landed on main: tasks 0949a (329765a)
