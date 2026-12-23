# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0840b · claude/upbeat-pasteur-v49yjb · 32d4e4aa8e6898696c1fd7b328873c0087795060 · run 51322460030 · queued 23 Dec 12:52
task 0643 · claude/sharp-franklin-tdvl1f · a12a646b8866e4dff6e14882d70866202f3fe7f6 · run 51321516261 · queued 23 Dec 13:34

## On the train

train 0.2.655 · train/0.2.655 · e9ae4be9c9d68884f8d2da4e2cb2ce3faa354e7d · tasks 0859a, 0861a, 0862a, 0857a, 0863a · started 23 Dec 14:22
task 0859a · claude/nice-babbage-pc4qre · 67cf9b37163370990d30620df33b79e3d243a4c6 · run 51315796593 · no version · queued 23 Dec 12:42
task 0861a · claude/zealous-newton-a6dn3l · 98952932efc3cac406be01010073fb9ce52d99a6 · run 51320664444 · no version · queued 23 Dec 12:44
task 0862a · claude/great-pascal-b1f2cj · 2b9a08f59e18767ba263dfd0ddcb827c64ed307b · run 51316094842 · no version · queued 23 Dec 12:47
task 0857a · claude/affectionate-hawking-d3uy8r · 2f71530bd51a31cde9044fe42379da3bb60f1b7c · run 51314589160 · queued 23 Dec 12:58
task 0863a · claude/eloquent-feynman-ppkhlj · 14262a1c65782d8053abd8e51bd4e5227a561c4c · run 51327561726 · no version · queued 23 Dec 13:03

## Left the train

- 23 Dec 01:42 task 0835i sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 23 Dec 02:00 train 0.2.645 landed on main: tasks 0851d, 0805, 0833a, 0852a, 0840a (ad70e35)
- 23 Dec 02:01 task 0851c sent back: a conflict with main in fresing_render/blender/props.py – merge main into your branch, push, queue again
- 23 Dec 02:29 train 0.2.646 landed on main: tasks 0842a, 0834a, 0532g, 0407, 0846a (53170eb)
- 23 Dec 02:30 task 0852c sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 23 Dec 02:30 task 0847a sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 23 Dec 02:30 task 0852e waits for the next train: a conflict with task(s) 0737, 0852b, 0851a in tests/data/steps_0585g/dump.json.gz, which are not on main yet
- 23 Dec 02:47 train 0.2.647 landed on main: tasks 0737, 0852b, 0851a (c987191)
- 23 Dec 02:48 task 0852e sent back: a conflict with main in tests/data/steps_0585g/dump.json.gz – merge main into your branch, push, queue again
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
