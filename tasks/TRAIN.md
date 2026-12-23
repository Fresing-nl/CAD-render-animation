# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0857b · claude/serene-lovelace-858flx · 99ec41b59f92267a17cb1484a54b2ff52b502f56 · run 51440095011 · queued 23 Dec 23:04
task 0870a · claude/gifted-lovelace-v8uvd6 · 08afd9477888034f833cc0e652afaf4250f8d6a0 · run 51441953330 · no version · queued 23 Dec 23:06
task 0846d · claude/hopeful-ritchie-1vqe8t · ed07568391d98452d6cb199cc0cb326bfde1a0b7 · run 51440057142 · queued 23 Dec 23:11
task 0866a · claude/happy-hawking-ge0ool · dab3066f4ac5563bf837f88737599046b6512616 · run 51444254069 · queued 23 Dec 23:23
task 0838b · claude/practical-wright-wan6gi · da28d35bb8fff85e2f294564a06139c2ae02be95 · run 51445699216 · queued 23 Dec 23:30
task 0857f · claude/practical-curie-azigr6 · 83ea4f82bb33d9de88f2adb703d4954c7afd5528 · run 51444806506 · queued 23 Dec 23:34

## On the train

train 0.2.658 · train/0.2.658 · ddb1987ce7a310b8f10ddda14093f7a30f286baa · tasks 0835d, 0858a, 0860a · started 23 Dec 22:44 · re-runs 1
task 0835d · claude/elegant-clarke-qki2yq · 992213a5d4edea5dbdbcfe5ba6865f3ced726870 · run 51433101583 · queued 23 Dec 22:08
task 0858a · claude/blissful-goodall-ox4oku · 27414b00c9a677f96b65f7f932c8e60aa48fd674 · run 51434262447 · no version · queued 23 Dec 22:14
task 0860a · claude/sharp-turing-kdx9g1 · 0bfe1e2691b748520838c7f1ffa323daebc16781 · run 51437635880 · no version · queued 23 Dec 22:20

## Left the train

- 23 Dec 02:48 task 0851b sent back: a conflict with main in tests/data/steps_0585g/dump.json.gz – merge main into your branch, push, queue again
- 23 Dec 08:57 train no version landed on main: tasks 0818a (c399eed)
- 23 Dec 09:33 train 0.2.648 landed on main: tasks 0835i (b6dafdc)
- 23 Dec 10:02 train 0.2.649 landed on main: tasks 0852e, 0852k, 0847a, 0834f, 0839c, 0852c (883d9bd)
- 23 Dec 10:03 task 0851c sent back: a conflict with main in fresing_render/blender/props.py – merge main into your branch, push, queue again
- 23 Dec 10:03 task 0849 sent back: a conflict with main in fresing_render/blender/ops_video.py, fresing_render/blender/quick_look.py – merge main into your branch, push, queue again
- 23 Dec 10:23 train 0.2.650 landed on main: tasks 0813, 0846b, 0804, 0853 (6f00e76)
- 23 Dec 10:24 task 0846c sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, THIRD-PARTY-NOTICES.md) – wait for that run, then queue again
- 23 Dec 10:57 train 0.2.651 (tasks 0639a, 0845b) red in run 51297712679 (tests/test_tour.py::test_every_stop_is_complete), no single task named: the next train takes at most 1
- 23 Dec 11:16 train 0.2.651 landed on main: tasks 0639a (0d32ec3)
- 23 Dec 11:17 task 0626a sent back: a conflict with main in fresing_render/blender/workshop_crane.py – merge main into your branch, push, queue again
- 23 Dec 11:50 train 0.2.652 landed on main: tasks 0845b, 0839b, 0846c, 0849 (89a9288)
- 23 Dec 12:24 train 0.2.653 landed on main: tasks 0836a, 0851b, 0629d (fe47ac9)
- 23 Dec 12:52 train 0.2.654 landed on main: tasks 0851c, 0857d, 0800, 0854a, 0856a (3fcb38d)
- 23 Dec 12:53 task 0863a sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/README-install.txt) – wait for that run, then queue again
- 23 Dec 12:53 task 0837b sent back: a conflict with main in fresing_render/blender/outdoor_looks.py – merge main into your branch, push, queue again
- 23 Dec 12:53 task 0840b waits for the next train: a conflict with task(s) 0820a, 0859a, 0861a, 0862a in fresing_render/blender/vessel_motion.py, which are not on main yet
- 23 Dec 13:21 train no version (tasks 0820a, 0859a, 0861a, 0862a) red in run 51326269976 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before), no single task named: the next train takes at most 2
- 23 Dec 13:48 train no version (tasks 0820a, 0859a) red in run 51331969898 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before), no single task named: the next train takes at most 1
- 23 Dec 14:21 task 0820a sent back: train no version (tasks 0820a) red in run 51336806651 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before) – fix, push, wait for green, queue again
- 23 Dec 14:22 task 0840b waits for the next train: a conflict with task(s) 0859a, 0861a, 0862a in fresing_render/blender/vessel_motion.py, which are not on main yet
- 23 Dec 14:43 train 0.2.655 landed on main: tasks 0859a, 0861a, 0862a, 0857a, 0863a (54b9bdf)
- 23 Dec 14:44 task 0840b sent back: a conflict with main in fresing_render/blender/vessel_motion.py – merge main into your branch, push, queue again
- 23 Dec 15:14 task 0643 sent back: train 0.2.656 (tasks 0643) red in run 51347456523 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question) – fix, push, wait for green, queue again
- 23 Dec 18:07 train 0.2.656 landed on main: tasks 0848 (6779535)
- 23 Dec 21:45 train no version landed on main: tasks 0820a (fc886c4)
- 23 Dec 21:46 task 0837b waits for the next train: a conflict with task(s) 0840b in fresing_render/blender/props.py, which are not on main yet
- 23 Dec 22:01 train 0.2.657 landed on main: tasks 0840b, 0643 (1476bb8)
- 23 Dec 22:02 task 0837b sent back: a conflict with main in fresing_render/blender/ops_main.py, fresing_render/blender/props.py, fresing_render/blender/queue.py – merge main into your branch, push, queue again
- 23 Dec 22:42 task 0860g sent back: train no version (tasks 0860g) red in run 51438700401 (realapp:liftdrawing) – fix, push, wait for green, queue again
