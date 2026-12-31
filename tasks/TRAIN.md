# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 1018u · task/1018u-styles-in-one · f1dd1c527d1b0200a03d4d0de98fe0816b975893 · run 52969350729 · no version · queued 31 Dec 14:51
task 0888g · claude/keen-sagan-d7uyk8 · bf00780d6daa15a2ff5fe9647f7b6a68d547e508 · run 52972317746 · queued 31 Dec 14:51
task 0818d · claude/nice-sagan-f6d5ul · bffca0826d0c5ea3f13ae1950fa6fdde4c8035c2 · run 52974983126 · queued 31 Dec 15:02
task 1031b · task/1031b-real-places · 7fcb2ac4c075eb52dac4986c47b0707a19116f28 · run 52984675558 · queued 31 Dec 15:59
task 1023j · task/1023j-web-ropes · e233634d26a6b6ff69da9e4bab448fe45807c18d · run 52983554805 · queued 31 Dec 16:00

## On the train

train 0.2.749 · train/0.2.749 · 6c16ce1fea15c55aff3c84f0c752f0b819e7c71b · tasks 1023f · started 31 Dec 15:41
task 1023f · task/1023f-wheels-and-rail-mended · 78ba24e80277a10b452dfee39f1b16aa9b154d20 · run 52875936985 · queued 31 Dec 14:50

## Left the train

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
- 31 Dec 06:31 train no version landed on main: tasks 1018n (897e925)
- 31 Dec 06:55 train 0.2.745 landed on main: tasks 0629f, 0904d (4be45c6)
- 31 Dec 12:59 train no version landed on main: tasks 1018r (2beaac2)
- 31 Dec 13:21 train 0.2.746 landed on main: tasks 0979, 1023h, 1005, 1016c (2a17011)
- 31 Dec 14:37 train 0.2.747 landed on main: tasks 0863f (012a305)
- 31 Dec 14:58 train 0.2.748 landed on main: tasks 1022 (f6cbfae)
- 31 Dec 15:39 train 0.2.749 (tasks 1023f, 1018u, 0888g) red in run 52977875720 (tests/test_wheels_rail_fits.py::test_fits), no single task named: the next train takes at most 1 (with each task alone the test passes)
