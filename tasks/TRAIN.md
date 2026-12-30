# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0988 · task/0988-lessons-cost-nothing · d4193e0dfa40d92790ca4b3a64bc489bfec973d5 · run 52607017021 · queued 30 Dec 01:51
task 1006j · task/1006j-quick-hand-out · eb1a2661c7a049ba4b7e8361a9b07bc72be53bd1 · run 52635999870 · queued 30 Dec 01:51
task 0994a · task/0994ab-notice · d410ce883f7eafb4cbc35edb994c722ffa8d1362 · run 52613455909 · no version · queued 30 Dec 01:52
task 1000i · task/1000i-five-small · 598b13bc61c2bbe1a19a3a957210f05fdd911d64 · run 52633727600 · queued 30 Dec 02:01
task 1000a · claude/elegant-hawking-k7quiz · 6fa26185c4e180ffd56e3c54f3981f0c4d3359a6 · run 52653475177 · queued 30 Dec 02:44
task 0890e2 · claude/relaxed-lovelace-22gc93 · 188856f1c3578337c4cdec7d4d08067a8f4d3210 · run 52655530009 · queued 30 Dec 03:02
task 0892b · claude/focused-volta-1xodbn · 1d4f41cbab7e96ff170fd51ef2487feb64b08871 · run 52655162689 · queued 30 Dec 03:02
task 0657e · claude/zealous-maxwell-enivmg · 3da862a88c93ebd0d957c5f32d143cb7ebd69e0e · run 52656913430 · queued 30 Dec 03:06
task 0850a · claude/elegant-hypatia-8rd6o6 · c8e1f4885b2433283828ae23f4579d842346c1b8 · run 52653782406 · no version · queued 30 Dec 03:10
task 0894e · claude/funny-gates-heschy · 4b335244423619a3287ed8b5a279b36a21b36514 · run 52662985338 · queued 30 Dec 04:05
task 0843b · claude/stoic-knuth-5iv1sc · ab5fc1b2a951ef96e679b928a07ee3424953a4bb · run 52666860309 · queued 30 Dec 05:14
task 0925 · claude/eager-edison-kjqjri · 274e1ac83c290afdf1f071272f0bddbd441517cd · run 52668794552 · queued 30 Dec 05:22
task 0855c · claude/optimistic-gates-46l12j · a1261fe88a4ad6340c7ccc986c7bea4202c50c06 · run 52670506603 · no version · queued 30 Dec 05:26
task 0904c · claude/practical-ride-yhx22i · 37370491d98d395d7dd2cb5068135cd80d9d84cc · run 52682659487 · queued 30 Dec 06:18
task 1000g · claude/wonderful-rubin-p3mzqh · a389f7960017a408ed54ccf592d2144685c3a365 · run 52695570303 · queued 30 Dec 08:17

## On the train

train 0.2.734 · train/0.2.734 · e0472d3cb201d6782c262d47f1e099a92da6b786 · tasks 0990a, 1003, 1000d, 1006d, 1006b, 1008 · started 30 Dec 11:22
task 0990a · claude/nice-ritchie-6jqam1 · 9cee954959b5c24d96054fecee607c62ec2d9f18 · run 52627876007 · queued 29 Dec 23:55
task 1003 · task/1003-steady-stress-test · 98bc810e4c598e1f85e80b6c479d12d1fbed91ae · run 52634248249 · no version · queued 30 Dec 01:17
task 1000d · task/1000d-size-with-load · 875c992d9b11478800bec814bdec87f8c0929545 · run 52618717656 · queued 30 Dec 01:49
task 1006d · task/1006d-print-no-flat-triangles · e83f3a31dc60da8ac0889984ea1654fb507881d8 · run 52634797493 · queued 30 Dec 01:50
task 1006b · task/1006b-lanes-cabs-bogies · 03add00621484979532430a62218f3a271050827 · run 52636593989 · queued 30 Dec 01:50
task 1008 · task/1008-red-at-random · d5c83b25ddb080cd49dee712ba43e869ff009a9c · run 52635947848 · queued 30 Dec 01:50

## Left the train

- 29 Dec 13:14 train 0.2.719 landed on main: tasks 0962 (600ed4a)
- 29 Dec 17:35 train 0.2.720 landed on main: tasks 0967 (37cacb2)
- 29 Dec 17:59 train 0.2.721 landed on main: tasks 0961, 0948, 0947 (fe19af2)
- 29 Dec 18:54 train 0.2.722 landed on main: tasks 0952 (27ae44f)
- 29 Dec 19:34 train 0.2.723 landed on main: tasks 0949a (329765a)
- 29 Dec 20:03 train 0.2.724 landed on main: tasks 0972, 0974, 0980, 0978a, 0978b, 0928 (0a8cfa2)
- 29 Dec 20:06 task 0966 sent back: a conflict with main in fresing_render/server/sender.py – merge main into your branch, push, queue again
- 29 Dec 20:48 train 0.2.725 landed on main: tasks 0978d, 0920, 0978c (91f13c2)
- 29 Dec 21:55 train 0.2.726 landed on main: tasks 0981, 0984a, 0973 (8ecd996)
- 29 Dec 23:30 train 0.2.727 (tasks 0987a, 0984b, 0862c, 0899a, 0858e, 0890d) red in run 52613608700 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target), no single task named: the next train takes at most 3
- 30 Dec 00:08 train 0.2.727 landed on main: tasks 0987a, 0984b, 0862c (e015dce)
- 30 Dec 01:28 train 0.2.728 landed on main: tasks 0899a, 0858e, 0890d, 0884m, 0825b, 0966 (7cd19c7)
- 30 Dec 02:09 task 0925 sent back: tests/test_ground_cut_slot.py::test_no_splash_hangs_in_the_opening fails on main with this task alone, and passes on main without it «AssertionError: ([array([0., 0., 0.], dtype=float32)], array([[-10.15148 , 86.87312 , 0.5 ],» (train 0.2.729, run 52646865151, search 52651469016) – merge main into your branch, fix, push, wait for green, queue again
- 30 Dec 02:09 train 0.2.729: tasks 0971, 0985, 0629e, 0893d, 0905d1 wait again in front, together
- 30 Dec 02:36 train 0.2.729 landed on main: tasks 0971, 0985, 0629e, 0893d, 0905d1, 0891b (d1b5db2)
- 30 Dec 03:17 task 0979 sent back: tests/test_vehicle_faults.py::test_forklift_doors_clear_the_sides fails on main with this task alone, and passes on main without it «assert np.float64(0.42888582660859353) >= (np.float64(0.5331330771943971) - 0.005)» (train 0.2.730, run 52656725927, search 52660941003) – merge main into your branch, fix, push, wait for green, queue again
- 30 Dec 03:17 train 0.2.730: tasks 0983, 0949b, 0838c, 0855a, 0994c wait again in front, together
- 30 Dec 03:59 train 0.2.730 landed on main: tasks 0983, 0949b, 0838c, 0855a, 0994c, 0994e (ed82d0f)
- 30 Dec 04:02 task 0989 sent back: a conflict with main in fresing_render/core/roads.py – merge main into your branch, push, queue again
- 30 Dec 05:11 train 0.2.731 (tasks 0994g, 1000b, 1000c, 0999b, 0888d) red in run 52668103535 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place): looks like main or the test, not the tasks (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target failed with task(s) 0858e, 0862c, 0890d, 0899a, 0984b, 0987a on board too) – tasks 0994g, 1000b, 1000c, 0999b, 0888d wait again in front, at most 2 on the next train
- 30 Dec 05:56 train 0.2.731 landed on main: tasks 0994g, 1000b (89e1af0)
- 30 Dec 06:34 train 0.2.732 (tasks 1000c, 0999b, 0888d, 0990a, 1003, 1000d) red in run 52683550505 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 3
- 30 Dec 07:09 train 0.2.732 (tasks 1000c, 0999b, 0888d) red in run 52688199326 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 1
- 30 Dec 07:43 train 0.2.732 landed on main: tasks 1000c (f936b3b)
- 30 Dec 08:22 train 0.2.733 (tasks 0999b, 0888d, 0990a, 1003, 1000d, 1006d) red in run 52697676325 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 3
- 30 Dec 08:57 train 0.2.733 (tasks 0999b, 0888d, 0990a) red in run 52702930995 (tests/test_auto_joints.py::test_stress_model_steady, tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 1
- 30 Dec 09:20 train 0.2.733 landed on main: tasks 0999b (09dfb29)
- 30 Dec 10:01 train 0.2.734 (tasks 0888d, 0990a, 1003, 1000d, 1006d, 1006b) red in run 52711692601 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 3
- 30 Dec 10:40 train 0.2.734 (tasks 0888d, 0990a, 1003) red in run 52717792771 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 1
- 30 Dec 11:20 task 0888d sent back: train 0.2.734 (tasks 0888d) red in run 52723862669 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place) – fix, push, wait for green, queue again
