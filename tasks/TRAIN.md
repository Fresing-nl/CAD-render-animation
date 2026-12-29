# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0961 · task/0961-no-overload-unsaid · 59c88f3f3ef021a480b4d00ce9ad3cb3b6b2b13a · run 52495776898 · queued 29 Dec 17:22
task 0948 · task/0948-lifted-cable-between-its-points · db0c841e773cb8f7ceb5ff7876da148a2833b0d5 · run 52495835289 · queued 29 Dec 17:22
task 0947 · task/0947-guide-says-what-it-does · 34bb34da6761f6fd73d771dd4b49f342b724a52a · run 52496982735 · queued 29 Dec 17:25

## On the train

train 0.2.720 · train/0.2.720 · dd3cc3cc61769a35ad71f78194a62225a310ea09 · tasks 0967 · started 29 Dec 17:16
task 0967 · task/0967-shuffle-keeps-what-moves · 2024bb8f5daa51c5ee61eb76e4723f056d19fed2 · run 52482167183 · queued 29 Dec 17:14

## Left the train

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
