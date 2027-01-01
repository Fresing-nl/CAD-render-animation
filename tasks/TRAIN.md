# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting


## On the train

train 0.2.754 · train/0.2.754 · cdb090b7beb4bd837a36e1a68ca68784cc0155a1 · tasks 1038a · started 1 Jan 14:02
task 1038a · task/1038a-causes-on-main · dcf055298f72a1a108b0c939e5eacffc00987fd1 · run 53137978952 · queued 1 Jan 14:00

## Left the train

- 31 Dec 04:50 task 1017a sent back: a conflict with main in fresing_render/blender/tour_sets/road_vehicles.py, fresing_render/core/vehicles/own.py, fresing_render/pccheck/lines/scene.py – merge main into your branch, push, queue again
- 31 Dec 04:50 task 1018c waits for the next train: a conflict with task(s) 1018b in tests/data/compat/fields.json, which are not on main yet
- 31 Dec 05:09 train 0.2.743 landed on main: tasks 1018b, 0781, 1023d, 1023e (19e4ea2)
- 31 Dec 05:11 task 1018c sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 31 Dec 05:11 task 1013f sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md – merge main into your branch, push, queue again
- 31 Dec 05:46 task 1012 sent back: train 0.2.744 (tasks 1018i, 1018q, 1012, 1013e) red in run 52899763131 (tests/test_rail_net.py::test_ten_kilometres_with_sixty_turnouts_within_two_seconds, tests/test_tour.py::test_the_pieces_take_every_set, tests/test_tour.py::test_the_recorded_seconds_name_real_sets, tests/test_tour_go_1.py, tests/test_tour_go_10.py, 8 more failing tests) – fix, push, wait for green, queue again
- 31 Dec 05:48 task 1018j sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 31 Dec 05:48 task 1018k sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 31 Dec 06:08 train 0.2.744 landed on main: tasks 1018i, 1018q, 1013e, 1029 (4c8ed59)
- 31 Dec 06:10 task 1018l sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 31 Dec 06:10 task 1018m sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 31 Dec 06:10 task 0863f sent back: a conflict with main in fresing_render/core/workshop_site.py – merge main into your branch, push, queue again
- 31 Dec 06:10 task 0886 sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 31 Dec 06:10 task 1022 sent back: a conflict with main in fresing_render/pccheck/lines/workspaces.py, tests/test_ci_tools.py – merge main into your branch, push, queue again
- 31 Dec 06:31 train no version landed on main: tasks 1018n (897e925)
- 31 Dec 06:55 train 0.2.745 landed on main: tasks 0629f, 0904d (4be45c6)
- 31 Dec 12:59 train no version landed on main: tasks 1018r (2beaac2)
- 31 Dec 13:21 train 0.2.746 landed on main: tasks 0979, 1023h, 1005, 1016c (2a17011)
- 31 Dec 14:37 train 0.2.747 landed on main: tasks 0863f (012a305)
- 31 Dec 14:58 train 0.2.748 landed on main: tasks 1022 (f6cbfae)
- 31 Dec 15:39 train 0.2.749 (tasks 1023f, 1018u, 0888g) red in run 52977875720 (tests/test_wheels_rail_fits.py::test_fits), no single task named: the next train takes at most 1 (with each task alone the test passes)
- 31 Dec 16:00 train 0.2.749 landed on main: tasks 1023f (28edfeb)
- 31 Dec 16:44 task 0888g sent back: tests/test_wheels_rail_fits.py::test_fits[bus-10231-GAS PIPE] fails on main with this task alone, and passes on main without it «assert False» (train 0.2.750, run 52986969183, search 52992279774) – merge main into your branch, fix, push, wait for green, queue again
- 31 Dec 16:44 train 0.2.750: tasks 1018u, 0818d, 1031b, 1023j wait again in front, together
- 31 Dec 16:49 task 1031a sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md, tests/test_workspaces_independent.py – merge main into your branch, push, queue again
- 31 Dec 17:29 train 0.2.750 landed on main: tasks 1018u, 0818d, 1031b, 1023j (483e2e4)
- 31 Dec 17:55 train 0.2.751 landed on main: tasks 1018x, 1035q (57652b9)
- 31 Dec 18:20 train 0.2.752 landed on main: tasks 1019c (f318903)
- 1 Jan 04:15 train 0.2.753 landed on main: tasks 1020k, 1036c (7a114ee)
- 1 Jan 04:48 train no version landed on main: tasks 1032 (83ac0ca)
