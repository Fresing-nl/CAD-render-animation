# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0851c · claude/modest-knuth-hap0o2 · 017224aa8d8d5d474a51265aa65cf84c820fc925 · run 51309732794 · queued 23 Dec 12:03
task 0857d · claude/amazing-keller-pcksj0 · 29ae5ae04d1cb1ecc8d3b49b71995896d9ef5a17 · run 51312369483 · no version · queued 23 Dec 12:05
task 0800 · claude/serene-wozniak-zvdq5s · aad94e8943061068bad10905bc65d24d9b6e23ab · run 51312224936 · queued 23 Dec 12:10
task 0854a · claude/ecstatic-franklin-6hc7un · 4966486a0c7923740d1a2aff685eadf8c7a2af06 · run 51312455185 · no version · queued 23 Dec 12:15
task 0856a · claude/quirky-pascal-qd7u54 · 2dc0f199d1c34575d15cc16e6e2b9aba3c1cf6a5 · run 51314773150 · no version · queued 23 Dec 12:15

## On the train

train 0.2.653 · train/0.2.653 · 1648178f2c8763360be37bd09270858a9987694f · tasks 0836a, 0851b, 0629d · started 23 Dec 11:52 · re-runs 1
task 0836a · claude/gifted-thompson-9ph15u · b593f1943e92a56fe8a6d80e365fd787ba9c55fd · run 51302187230 · queued 23 Dec 11:17
task 0851b · claude/adoring-galileo-au1rgy · 7c230eaf6d263d9e84d123f1e00d047c1a9f54c6 · run 51302031985 · queued 23 Dec 11:22
task 0629d · claude/cad-render-task-0629-x9uqew · eb1d7134fc30c53468447796ee236a55c4b97b5f · run 51307722697 · queued 23 Dec 11:34

## Left the train

- 22 Dec 22:25 train 0.2.638 landed on main: tasks 0732, 0824 (b3d5e7f)
- 22 Dec 22:37 train 0.2.639 landed on main: tasks 0798 (23da5e3)
- 22 Dec 23:03 train 0.2.640 landed on main: tasks 0736 (47be2e0)
- 22 Dec 23:32 train no version landed on main: tasks 0770 (996be54)
- 22 Dec 23:58 train 0.2.641 landed on main: tasks 0815 (75dd3f4)
- 23 Dec 00:50 train 0.2.642 landed on main: tasks 0835c, 0835b, 0835a, 0803a, 0834d (f1689bd)
- 23 Dec 01:22 train 0.2.643 landed on main: tasks 0820b, 0835j, 0835h, 0835g, 0838a, 0845a (fae7322)
- 23 Dec 01:23 task 0813 sent back: a conflict with main in fresing_render/blender/lifting_rig.py – merge main into your branch, push, queue again
- 23 Dec 01:41 train 0.2.644 landed on main: tasks 0833c, 0835e, 0839a, 0832, 0834g (6b81c4c)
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
