# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0629f · claude/fervent-dirac-y9p7j6 · 0fbe1f5fa5e4309dd7e7c123fc8db7c5b26b6784 · run 52879120933 · queued 31 Dec 04:04
task 0904d · claude/amazing-dirac-eot1w0 · 56c380e4ce80b148e6f26aebd0ac0b6c1506e20e · run 52866346042 · queued 31 Dec 04:21

## On the train

train no version · train/no-version-31-Dec-0610 · a5ae638ef8039918740eb51c7386db6d1c610d6d · tasks 1018n · started 31 Dec 06:10
task 1018n · task/1018n-looks-close-up · 84c5bb0cd33575cd263393f848b05fc66b7e0581 · run 52856828195 · no version · queued 31 Dec 01:52

## Left the train

- 30 Dec 22:30 train 0.2.739 landed on main: tasks 0987b, 0894f, 0888d, 0990b, 1006c (c87027a)
- 30 Dec 22:38 task 0863c sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/core/brand.py, fresing_render/licenses/COMPANY-USE.md – merge main into your branch, push, queue again
- 30 Dec 23:38 task 1016a sent back: tests/test_vehicle_bridges.py::test_diamond fails on main with this task alone, and passes on main without it «assert (1051.75, -7.7902950894534415) == approx((1051....7103 ± 0.001))» (train 0.2.740, run 52845704512, search 52853918285) – merge main into your branch, fix, push, wait for green, queue again
- 30 Dec 23:38 train 0.2.740: tasks 0941, 0988, 1006i, 1006e wait again in front, together
- 31 Dec 00:40 train 0.2.740 landed on main: tasks 0941, 0988, 1006i, 1006e, 1018a, 0999a (c8714d5)
- 31 Dec 00:46 task 0886 sent back: a conflict with main in fresing_render/core/vehicles/modular.py – merge main into your branch, push, queue again
- 31 Dec 00:46 task 0863d sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/blender/maker_workshop.py, fresing_render/core/brand.py – merge main into your branch, push, queue again
- 31 Dec 01:46 task 0629f sent back: tests/test_road_interchange_shapes_tester.py::test_one_change_of_the_largest_shapes_takes_a_second fails on main with this task alone, and passes on main without it «AssertionError: (1.2018401915850225, 1.27827252424805, 4.60748810742712)» (train 0.2.741, run 52865121363, search 52872629826) – merge main into your branch, fix, push, wait for green, queue again
- 31 Dec 01:46 train 0.2.741: tasks 0904f, 0818c, 0904g wait again in front, together
- 31 Dec 01:49 task 0850b sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/blender/maker_workshop.py, fresing_render/core/brand.py – merge main into your branch, push, queue again
- 31 Dec 02:35 train 0.2.741 (tasks 0904f, 0818c, 0904g, 0879b, 1016b) red in run 52874161559 (no test named in the logs), no single task named: the next train takes at most 2
- 31 Dec 03:51 train no version landed on main: tasks 0904f, 0818c (74c02f9)
- 31 Dec 04:19 train 0.2.741 landed on main: tasks 0904g, 0879b, 1016b, 1020d, 1013a, 1000j (0920613)
- 31 Dec 04:20 task 1020j sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/blender/maker_workshop.py, fresing_render/core/brand.py – merge main into your branch, push, queue again
- 31 Dec 04:20 task 1017a waits for the next train: a conflict with task(s) 0905g, 0905d2, 1023a, 0834i in fresing_render/blender/tour_sets/road_vehicles.py, fresing_render/core/vehicles/own.py, fresing_render/pccheck/lines/scene.py, which are not on main yet
- 31 Dec 04:48 train 0.2.742 landed on main: tasks 0905g, 0905d2, 1023a, 0834i (d7df9e6)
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
