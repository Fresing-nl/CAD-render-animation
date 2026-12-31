# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0904g · claude/determined-brown-3yiers · a104dc58d71e85a5928014311efe5166b37aaf33 · run 52787572362 · queued 30 Dec 19:14
task 0879b · claude/modest-edison-yx9632 · bd9b7819dca56f1bbd3ff7f36e39e79774ae4513 · run 52804668245 · queued 30 Dec 19:34
task 1016b · task/1016b-each-hook-its-own-gear · 9cf7fcb4da45c7d6c39d106fd7550ae4078549bb · run 52805288587 · queued 30 Dec 20:03
task 1020d · task/1020d-every-country-its-own · 24821e1b593ab31228134191c0f5eaee91439934 · run 52806501210 · no version · queued 30 Dec 20:03
task 1013a · task/1013a-no-wrong-green-at-sea · 54c3b3f5690779528fdcb0b1191fc456e22ccdc5 · run 52805626730 · queued 30 Dec 21:06
task 1000j · task/1000j-print-two-projects · 089d62cb3273313dc386731abe5ad4aca5c98894 · run 52815933877 · queued 30 Dec 21:07
task 0905g · claude/exciting-allen-imlyla · 8c8b6c663c9ba390a4141cf30927b921fe033444 · run 52817483643 · queued 30 Dec 21:38
task 0905d2 · claude/confident-fermat-21tvd9 · 629541ca197380b067ee5f887be0aaa15ad9066c · run 52820301393 · queued 30 Dec 21:43
task 1023a · task/1023a-a-built-thing-checks-itself · 1f2579e9bd2739075317a7ddf633ba12b6e123c3 · run 52819073235 · no version · queued 30 Dec 21:48
task 1020j · task/1020j-first-mends · b6db18e4fdea30e0f8170acc510cf9c1bd163f0f · run 52817687368 · queued 30 Dec 21:48
task 0834i · claude/fervent-volta-ee9pbl · 3e38840d8090676c8d2ff15de02105273b34f3c9 · run 52874171288 · queued 30 Dec 21:52
task 1017a · claude/ecstatic-maxwell-bhkjic · efa1d9dbf297f2f054021f128ca17dab79551f28 · run 52816782458 · queued 30 Dec 21:53
task 1018b · claude/modest-brahmagupta-es99dw · 365d2ca729ea67e29d6c81b19eea27450ee5e311 · run 52826047846 · no version · queued 30 Dec 22:38
task 1018c · claude/sweet-einstein-tow22t · 160f1957a1694f7e56ebc94e8ed0d16658297164 · run 52834831375 · no version · queued 31 Dec 00:43
task 0781 · claude/ecstatic-heisenberg-k2b3c2 · a8c4d15c11af0702e3d61c9905e32e28c26d2ed4 · run 52856476299 · queued 31 Dec 00:59
task 1023d · task/1023d-crane-ropes · 26e9964f9b854446df7005ec7a7ffa8a246586e0 · run 52852483161 · queued 31 Dec 01:09
task 1023e · task/1023e-ships-mended · e7bc73aa77c75c4c0206252ed8bc90042aede72e · run 52855892388 · queued 31 Dec 01:09
task 1018i · task/1018i-what-houses-grow · 832256fc94d6cb31ba812192551544af9f177fe3 · run 52818124869 · no version · queued 31 Dec 01:10
task 1018q · task/1018q-house-keeps-changes · 91241b4d54c7f4db806072dd141b78601c0c0778 · run 52856769944 · no version · queued 31 Dec 01:10
task 1012 · task/1012-two-limits-by-the-clock · a677a4edc11d33e7858e2c1c49b63b22ff4fb461 · run 52826247305 · no version · queued 31 Dec 01:13
task 1013e · task/1013e-queue-stays-on-the-pc · be7cdc62445f5f55a3f583bfe527f811fd42124e · run 52817937078 · queued 31 Dec 01:13
task 1013f · task/1013f-server-files · 4f48c9dd475eb348fe1e5652267ba502f3fbe28d · run 52826397968 · queued 31 Dec 01:29
task 1029 · task/1029-lesson-test-steady · f757a4ff0d1ea642cb504737f18473e32620a8b1 · run 52855527886 · no version · queued 31 Dec 01:49
task 1018j · task/1018j-windows-doors · 4834f9c14fea4a1423747a1a1965a8503fa5f549 · run 52849480951 · no version · queued 31 Dec 01:50
task 1018k · task/1018k-roofs · 70072f9561de9692078b9e34c1be8065d136cb19 · run 52849506759 · no version · queued 31 Dec 01:50
task 1018l · task/1018l-stone-and-railings · 13266e84ca4a80552b99e4f700ea598c36be3ccd · run 52837139274 · no version · queued 31 Dec 01:51
task 1018m · task/1018m-sunshades-and-terraces · 1850328f438a4dab29e24d9744276127587232e6 · run 52850010428 · no version · queued 31 Dec 01:52
task 1018n · task/1018n-looks-close-up · 84c5bb0cd33575cd263393f848b05fc66b7e0581 · run 52856828195 · no version · queued 31 Dec 01:52
task 0863f · claude/nice-bell-ukoud4 · 331dc00ba48f0fab2c0dd651e3b568749d49a4dd · run 52867248973 · queued 31 Dec 02:00
task 0886 · claude/affectionate-thompson-5ws5od · f54e6efd486d1aa2545f4cb6a546d62345eb3373 · run 52875544420 · queued 31 Dec 03:07
task 1022 · claude/serene-feynman-okbctn · c802eb179cb329595b38d7be5cb0758ceec5ce5b · run 52878605713 · queued 31 Dec 03:33

## On the train

train no version · train/no-version-31-Dec-0245 · d77080fbd822f22e977ecee85cbb8b505fe96498 · tasks 0904f, 0818c · started 31 Dec 02:45
task 0904f · claude/hopeful-brown-t9vzhl · 1e79689532e56f878a09bae2ef2e5b8dbe6fa43a · run 52787453420 · no version · queued 30 Dec 17:43
task 0818c · claude/adoring-meitner-r1nkj3 · 5465e9edda37cf633826d07e18c4fbcf995b6500 · run 52787781176 · no version · queued 30 Dec 17:52

## Left the train

- 30 Dec 09:20 train 0.2.733 landed on main: tasks 0999b (09dfb29)
- 30 Dec 10:01 train 0.2.734 (tasks 0888d, 0990a, 1003, 1000d, 1006d, 1006b) red in run 52711692601 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 3
- 30 Dec 10:40 train 0.2.734 (tasks 0888d, 0990a, 1003) red in run 52717792771 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place), no single task named: the next train takes at most 1
- 30 Dec 11:20 task 0888d sent back: train 0.2.734 (tasks 0888d) red in run 52723862669 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, tests/test_truck_frame.py::test_no_two_things_stand_in_one_place) – fix, push, wait for green, queue again
- 30 Dec 11:44 train 0.2.734 landed on main: tasks 0990a, 1003, 1000d, 1006d, 1006b, 1008 (4d110b9)
- 30 Dec 12:28 task 0988 sent back: tests/test_0988.py::test_each_card_waits_for_its_own_answer fails on main with this task alone, and passes on main without it «AssertionError: ('The 3D page with the Film', 'The step was done, but the project does not show it yet')» (train 0.2.735, run 52734317689, search 52739378457) – merge main into your branch, fix, push, wait for green, queue again
- 30 Dec 12:28 train 0.2.735: tasks 1006j, 0994a, 1000i, 1000a, 0890e2 wait again in front, together
- 30 Dec 12:56 train 0.2.735 landed on main: tasks 1006j, 0994a, 1000i, 1000a, 0890e2, 0892b (a212a06)
- 30 Dec 13:30 train 0.2.736 (tasks 0657e, 0850a, 0894e, 0843b, 0925, 0855c) red in run 52745737978 (realapp:loops), no single task named: the next train takes at most 3
- 30 Dec 14:11 train 0.2.736 landed on main: tasks 0657e, 0850a, 0894e (3c37534)
- 30 Dec 15:03 train 0.2.737 (tasks 0843b, 0925, 0855c, 0904c, 1000g, 1010) red in run 52758259970 (Linux - test suite 39 + packaged self-test stopped at its 19 minutes twice in tests/test_camera_move_step_b.py + tests/test_clash_windows.py + tests/test_decals_cache_0487.py): no test failed – tasks 0843b, 0925, 0855c, 0904c, 1000g, 1010 wait again in front
- 30 Dec 15:31 train 0.2.737 landed on main: tasks 0843b, 0925, 0855c, 0904c, 1000g, 1010 (8a59871)
- 30 Dec 16:24 train 0.2.738 (tasks 0979, 1000e, 1000f, 0986, 0958, 1013b) red in run 52771620729 (tests/test_train_frame.py::test_a_sort_is_drawn_inside_its_size_and_its_limits), no single task named: the next train takes at most 3
- 30 Dec 17:23 train 0.2.738 (tasks 0979, 1000e, 1000f) red in run 52780939813 (tests/test_train_frame.py::test_a_sort_is_drawn_inside_its_size_and_its_limits, Linux - test suite 45 + packaged self-test stopped at its 19 minutes), no single task named: the next train takes at most 1
- 30 Dec 18:27 task 0979 sent back: train 0.2.738 (tasks 0979) red in run 52791605380 (tests/test_train_frame.py::test_a_sort_is_drawn_inside_its_size_and_its_limits) – fix, push, wait for green, queue again
- 30 Dec 19:03 train 0.2.738 landed on main: tasks 1000e, 1000f, 0986, 0958, 1013b, 0989 (23b9e13)
- 30 Dec 19:10 task 0863c waits for the next train: a conflict with task(s) 0987b, 0894f, 0888d in fresing_render/core/brand.py, which are not on main yet
- 30 Dec 20:29 train 0.2.739 (tasks 0987b, 0894f, 0888d, 0990b, 1006c) red in run 52810498156 (Linux - test suite 71 stopped at its 19 minutes twice in tests/test_train_frame.py): no test failed – tasks 0987b, 0894f, 0888d, 0990b, 1006c wait again in front
- 30 Dec 20:43 task 0863c waits for the next train: a conflict with task(s) 0987b, 0894f, 0888d, 0990b, 1006c in docs/COMPANY-USE.md, fresing_render/core/brand.py, fresing_render/licenses/COMPANY-USE.md, which are not on main yet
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
