# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0813 · claude/exciting-pasteur-l57zkh · 94ad5ca51f8c12ab8fb850510572d982b598f4f1 · run 51283307264 · queued 23 Dec 09:32
task 0846b · claude/pensive-gauss-tvi61r · 437a4ca548c0ee851e917a7531fb3a288f76c2cd · run 51284792011 · no version · queued 23 Dec 09:33
task 0851c · claude/modest-knuth-hap0o2 · 09d26e916ed9bcf3573afed2b8e012c4d78c3ca0 · run 51281450455 · queued 23 Dec 09:36
task 0804 · claude/compassionate-davinci-3ezn81 · 6c1faa07f6e53635b35417bba820a9a0b14a84bd · run 51285660314 · queued 23 Dec 09:39
task 0849 · claude/wizardly-ramanujan-4ikr32 · 9367b4a1d6629fb961d0e1816b7c9e1269e7fa69 · run 51282981390 · queued 23 Dec 09:40
task 0853 · claude/wonderful-euler-53reci · 64e2a3654802fe4e7984a989106771c04f386bba · run 51285481871 · no version · queued 23 Dec 09:44
task 0639a · claude/trusting-hamilton-s79rl7 · cad99bc5e921641cb4150724e2a2fc38b4952edf · run 51290157521 · queued 23 Dec 10:00

## On the train

train 0.2.649 · train/0.2.649 · 7bbc1f4731e866060152880bb23e98748e00d91e · tasks 0852e, 0852k, 0847a, 0834f, 0839c, 0852c · started 23 Dec 09:35 · re-runs 1
task 0852e · claude/amazing-knuth-fzzswo · 463ad846654622e6520cbfd50850e4c4d2cac0c7 · run 51278569842 · queued 23 Dec 09:04
task 0852k · claude/wizardly-hopper-np2sqg · 0b9cac1989b123068f43f0b468f8cd727fa7aa6c · run 51279365544 · queued 23 Dec 09:08
task 0847a · claude/eager-goodall-x4mxwz · e3becea48e1ccf2ae915d4698ac027837ed9c533 · run 51278030279 · queued 23 Dec 09:12
task 0834f · claude/beautiful-clarke-nb9ete · 28a090bd53f70a648f74b4ec79b69394c279340e · run 51281222340 · queued 23 Dec 09:18
task 0839c · claude/amazing-hamilton-j09xjs · dc88ce2e399722a19517a002e79d13544668654c · run 51281424727 · queued 23 Dec 09:21
task 0852c · claude/affectionate-pasteur-0g3kmk · c0e0d7ac0bd689a9ca14d264c4d2c0ffc55e5205 · run 51278592573 · queued 23 Dec 09:23

## Left the train

- 22 Dec 15:30 train 0.2.632 landed on main: tasks 0817 (042283c)
- 22 Dec 15:52 train 0.2.633 landed on main: tasks 0624d (17b7b37)
- 22 Dec 16:08 train 0.2.634 landed on main: tasks 0791 (8d38d26)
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
