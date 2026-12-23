# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0842a · claude/tender-mayer-go85w7 · 0efef0c237461ff8166fba39e304826dcabc33e3 · run 51202405222 · no version · queued 23 Dec 01:21
task 0834a · claude/busy-knuth-p2ejw5 · f3642c93d8e11ebe6274990025d83946657fd93b · run 51197269305 · queued 23 Dec 01:21
task 0532g · claude/zen-rubin-zit66o · 98bba8d4c3f10a290a841a06967a65201b9ba1b5 · run 51204477902 · queued 23 Dec 01:35
task 0407 · claude/optimistic-goodall-iwiqaz · 848a29527e1650b6d58d678eb22226aee3e61e17 · run 51203002490 · queued 23 Dec 01:37
task 0851c · claude/modest-knuth-hap0o2 · 2adfe2a13d5d228f77185bce55c69dd72cfad4ce · run 51204247421 · queued 23 Dec 01:42
task 0846a · claude/awesome-hamilton-0zsy9j · b15e1f9657648176ca98e09623ed2d62dff45eae · run 51208002438 · no version · queued 23 Dec 01:48
task 0737 · claude/lucid-keller-yu46rr · 989ea3e755f96ecd65adbc6f537a56b45b1ba6fc · run 51209560319 · queued 23 Dec 01:56
task 0852c · claude/affectionate-pasteur-0g3kmk · 3913ec20631b5448e09bdb4a1e67b44ad7c3785b · run 51210190408 · queued 23 Dec 01:57

## On the train

train 0.2.645 · train/0.2.645 · ed080fb0061b8ae96ec53e5d81b5318386e18256 · tasks 0851d, 0805, 0833a, 0852a, 0840a · started 23 Dec 01:42
task 0851d · claude/dazzling-edison-03211j · bdb07059caca9bcfaf8a9c42d8d9e00f3b3a124f · run 51200319396 · queued 23 Dec 00:59
task 0805 · claude/sweet-brown-s71x0m · 78910f62d57f9ca01df90e24421e739eee2475b1 · run 51198193134 · queued 23 Dec 00:59
task 0833a · claude/quirky-gauss-s7s2bc · 33ff41550d902c1bf88d80027f3eec50e9d41418 · run 51196513959 · queued 23 Dec 01:01
task 0852a · claude/gracious-mccarthy-8v7htt · 686a81ca080e9808ae019db9670c4a9515baa6ac · run 51202948598 · queued 23 Dec 01:13
task 0840a · claude/clever-turing-yxjhh0 · 1a8a709a3d13b2093d8cd9aeb4da3c0fb23266b1 · run 51202488008 · no version · queued 23 Dec 01:19

## Left the train

- 22 Dec 10:07 task 0798 sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 22 Dec 10:31 train 0.2.626 red in run 51018481613 (no test named in the logs), no single task named: the next train takes at most 2
- 22 Dec 10:47 train 0.2.626 landed on main: tasks 0630b, 0812 (22d514a)
- 22 Dec 11:12 train 0.2.627 red in run 51026699515 (no test named in the logs), no single task named: the next train takes at most 2
- 22 Dec 11:55 train 0.2.627 landed on main: tasks 0657d, 0809 (6c904b6)
- 22 Dec 12:14 train 0.2.628 landed on main: tasks 0811, 0810, 0807a (bdf22d9)
- 22 Dec 14:11 train 0.2.629 landed on main: tasks 0797, 0814 (0794792)
- 22 Dec 14:12 task 0791 sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 22 Dec 14:40 task 0624d sent back: train 0.2.630 red in run 51067886419 (its logs could not be read: gh api repos/Fresing-nl/CAD-render-animation/actions/jobs/157690606809/logs: the response contains terminal escape sequences; pass --allow-escape-sequences to o) – fix, push, wait for green, queue again
- 22 Dec 14:56 train 0.2.630 landed on main: tasks 0816 (b71060b)
- 22 Dec 15:15 train 0.2.631 landed on main: tasks 0629c, 0779 (69a8567)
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
