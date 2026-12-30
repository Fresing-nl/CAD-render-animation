# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0863c · claude/exciting-shannon-ssw60e · f3de48ce5389e49a77b732ca79bb2f33a12620a7 · run 52775861239 · queued 30 Dec 14:27
task 0941 · claude/great-gauss-nb802k · 9a63c2ced3ae7bea5c911aa35f715a65a5a2181d · run 52754150873 · queued 30 Dec 15:52
task 0988 · task/0988-lessons-cost-nothing · a8b10a276c0dfbb34336e04c51ac96d584bc6a10 · run 52759434813 · queued 30 Dec 15:53
task 1006i · task/1006i-nothing-stays-behind · 297f4ee37fdbb492e3926c3563ee8fd48add26a1 · run 52759629250 · queued 30 Dec 15:53
task 1006e · task/1006e-saves-by-content · 2f761b45e11d93fcfcae3890884f999f5f3e18b5 · run 52758676741 · queued 30 Dec 15:54
task 1016a · task/1016a-lorries-on-bridges · d9c835f95834b1e33ec96d175cc5c1dbbab1c2b2 · run 52764737639 · queued 30 Dec 15:54
task 1018a · claude/sleepy-lovelace-fmrxl8 · b37fe68c063fa096eba81baacb1ce6fd794b20dc · run 52784556159 · no version · queued 30 Dec 17:11
task 0999a · task/0999a-checks-count-the-cable · 3f1f0048dec27f65f37a2f1f5178e45a92a438af · run 52764961049 · queued 30 Dec 17:15
task 0904f · claude/hopeful-brown-t9vzhl · 1e79689532e56f878a09bae2ef2e5b8dbe6fa43a · run 52787453420 · no version · queued 30 Dec 17:43
task 0818c · claude/adoring-meitner-r1nkj3 · 5465e9edda37cf633826d07e18c4fbcf995b6500 · run 52787781176 · no version · queued 30 Dec 17:52
task 0629f · claude/fervent-dirac-y9p7j6 · da0f7bf58dcace3d268edf8752bfc591c4ba722b · run 52793652686 · queued 30 Dec 18:18
task 0886 · claude/affectionate-thompson-5ws5od · 540aa03b1b5491355f362332f246511157fe9054 · run 52801217846 · queued 30 Dec 18:43
task 0904g · claude/determined-brown-3yiers · a104dc58d71e85a5928014311efe5166b37aaf33 · run 52787572362 · queued 30 Dec 19:14
task 0863d · claude/nice-bardeen-0jhuyl · 9d21d357bdd59e0db29ec4e294915c4f0fa366f8 · run 52790852054 · queued 30 Dec 19:15
task 0850b · claude/dazzling-tesla-0xmrza · dc0f0feaadbbe68d0f3535ff9c8bfa94d1f5035e · run 52764534788 · queued 30 Dec 19:15
task 0879b · claude/modest-edison-yx9632 · bd9b7819dca56f1bbd3ff7f36e39e79774ae4513 · run 52804668245 · queued 30 Dec 19:34
task 1016b · task/1016b-each-hook-its-own-gear · 9cf7fcb4da45c7d6c39d106fd7550ae4078549bb · run 52805288587 · queued 30 Dec 20:03
task 1020d · task/1020d-every-country-its-own · 24821e1b593ab31228134191c0f5eaee91439934 · run 52806501210 · no version · queued 30 Dec 20:03
task 1013a · task/1013a-no-wrong-green-at-sea · 54c3b3f5690779528fdcb0b1191fc456e22ccdc5 · run 52805626730 · queued 30 Dec 21:06
task 1000j · task/1000j-print-two-projects · 089d62cb3273313dc386731abe5ad4aca5c98894 · run 52815933877 · queued 30 Dec 21:07
task 0905g · claude/exciting-allen-imlyla · 8c8b6c663c9ba390a4141cf30927b921fe033444 · run 52817483643 · queued 30 Dec 21:38
task 0905d2 · claude/confident-fermat-21tvd9 · 629541ca197380b067ee5f887be0aaa15ad9066c · run 52820301393 · queued 30 Dec 21:43
task 1023a · task/1023a-a-built-thing-checks-itself · 1f2579e9bd2739075317a7ddf633ba12b6e123c3 · run 52819073235 · no version · queued 30 Dec 21:48
task 1020j · task/1020j-first-mends · b6db18e4fdea30e0f8170acc510cf9c1bd163f0f · run 52817687368 · queued 30 Dec 21:48
task 0834i · claude/fervent-volta-ee9pbl · d283342cf176041b1eb1b42a3fd4244938941281 · run 52817593525 · queued 30 Dec 21:52
task 1017a · claude/ecstatic-maxwell-bhkjic · efa1d9dbf297f2f054021f128ca17dab79551f28 · run 52816782458 · queued 30 Dec 21:53

## On the train

train 0.2.739 · train/0.2.739 · 6905a2a80ac63f532cc30486c996bd11cd179777 · tasks 0987b, 0894f, 0888d, 0990b, 1006c · started 30 Dec 20:43 · re-runs 1
task 0987b · task/0987b-queue-keeps-what-was-queued · 252c0848fd6d37da07529bf3d22c3beb939c8d7d · run 52669209052 · queued 30 Dec 12:53
task 0894f · claude/dreamy-mccarthy-cx5sft · 3f2513446a20403143f2194903b2e7273e8d54ea · run 52747724241 · queued 30 Dec 14:13
task 0888d · claude/affectionate-franklin-0agikk · b751772689147b4889e1bd15697451e3bdccf553 · run 52752632276 · queued 30 Dec 14:16
task 0990b · task/0990b-server-every-picture · 7f56cbe84d9a019d066bd8f7b18986f849d40dfa · run 52743655673 · queued 30 Dec 14:28
task 1006c · task/1006c-opening-round-the-corner · 1c7b92bbcb697cf07653dd084aff2b7bcd214c2f · run 52666860245 · queued 30 Dec 15:52

## Left the train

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
