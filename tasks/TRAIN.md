# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0639a · claude/trusting-hamilton-s79rl7 · cad99bc5e921641cb4150724e2a2fc38b4952edf · run 51290157521 · queued 23 Dec 10:00
task 0845b · claude/peaceful-galileo-ewc0f8 · 8ac405d1104a3b0c0ed44e9773938a4f1f5a73d6 · run 51290428751 · queued 23 Dec 10:02
task 0846c · claude/laughing-cori-4jg5i1 · 619b98838872ffb2aeaac547ecbef2dc2dbb98c1 · run 51291479438 · queued 23 Dec 10:08

## On the train

train 0.2.650 · train/0.2.650 · f2966217ce78cc5d243b8665aad8060f65d43613 · tasks 0813, 0846b, 0804, 0853 · started 23 Dec 10:03
task 0813 · claude/exciting-pasteur-l57zkh · 94ad5ca51f8c12ab8fb850510572d982b598f4f1 · run 51283307264 · queued 23 Dec 09:32
task 0846b · claude/pensive-gauss-tvi61r · 437a4ca548c0ee851e917a7531fb3a288f76c2cd · run 51284792011 · no version · queued 23 Dec 09:33
task 0804 · claude/compassionate-davinci-3ezn81 · 6c1faa07f6e53635b35417bba820a9a0b14a84bd · run 51285660314 · queued 23 Dec 09:39
task 0853 · claude/wonderful-euler-53reci · 64e2a3654802fe4e7984a989106771c04f386bba · run 51285481871 · no version · queued 23 Dec 09:44

## Left the train

- 22 Dec 16:48 train 0.2.635 landed on main: tasks 0822 (6a617e9)
- 22 Dec 17:06 train no version landed on main: tasks 0823 (0d934e2)
- 22 Dec 17:07 task 0780 sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/SEARCH-WORDS.md) – wait for that run, then queue again
- 22 Dec 17:32 train 0.2.636 landed on main: tasks 0780 (593c333)
- 22 Dec 19:28 train 0.2.637 landed on main: tasks 0821 (c099df4)
- 22 Dec 22:03 task 0813 sent back: train 0.2.638 red in run 51164446509 (realapp:crashstart) – fix, push, wait for green, queue again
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
