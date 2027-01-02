# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 1044b · task/1044b-joints-and-built-in-crane · b8ee50f183952029e47f2480afc1eb271b6ae690 · run 53221528016 · queued 2 Jan 01:58
task 1044a · task/1044a-model-update-holds · 59942f449c975ee97ff0007008ff8832ddf8c027 · run 53220339537 · queued 2 Jan 02:10
task 1041e · task/1041e-speed-and-review · cda38c8a1a3364979b7ea85539650b08802939f2 · run 53223524500 · queued 2 Jan 02:15

## On the train

train no version · train/no-version-2-Jan-0148 · c239d07143eee42abbb35988eb895ca081aed6a6 · tasks 1036g · started 2 Jan 01:48
task 1036g · task/1036g-houses-in-one · d9405746b2674e5de441598f7659131086139f6e · run 53217472882 · no version · queued 2 Jan 01:46

## Left the train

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
- 1 Jan 14:16 train 0.2.754 landed on main: tasks 1038a (0dfac94)
- 1 Jan 14:58 train 0.2.755 landed on main: tasks 1036e (2a9496d)
- 1 Jan 16:22 train 0.2.756 landed on main: tasks 1038b (7c21b41)
- 1 Jan 23:17 train 0.2.757 landed on main: tasks 1038c (414728e)
- 2 Jan 00:33 train no version landed on main: tasks 1040e (b879c14)
