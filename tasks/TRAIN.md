# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0852e · claude/amazing-knuth-fzzswo · eeb32e5879daad121683f03fc5b5feb33760f97f · run 51212734407 · queued 23 Dec 02:16
task 0851b · claude/adoring-galileo-au1rgy · c2305d19f0258761f06c3eb88d1befa5601956c4 · run 51217760838 · queued 23 Dec 02:40

## On the train

train 0.2.647 · train/0.2.647 · b9bd46a933d2a44de281cc64f70f0bb0f1240789 · tasks 0737, 0852b, 0851a · started 23 Dec 02:30
task 0737 · claude/lucid-keller-yu46rr · 989ea3e755f96ecd65adbc6f537a56b45b1ba6fc · run 51209560319 · queued 23 Dec 01:56
task 0852b · claude/youthful-planck-fev3oc · 15c2b42ed8c7bf0384c9cd92a246b9e03f1e2b30 · run 51210761729 · queued 23 Dec 02:05
task 0851a · claude/modest-cannon-ujfpba · 9c958d4c99958591f0491e01b781e04b62e2db68 · run 51212171161 · queued 23 Dec 02:06

## Left the train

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
- 23 Dec 02:00 train 0.2.645 landed on main: tasks 0851d, 0805, 0833a, 0852a, 0840a (ad70e35)
- 23 Dec 02:01 task 0851c sent back: a conflict with main in fresing_render/blender/props.py – merge main into your branch, push, queue again
- 23 Dec 02:29 train 0.2.646 landed on main: tasks 0842a, 0834a, 0532g, 0407, 0846a (53170eb)
- 23 Dec 02:30 task 0852c sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 23 Dec 02:30 task 0847a sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 23 Dec 02:30 task 0852e waits for the next train: a conflict with task(s) 0737, 0852b, 0851a in tests/data/steps_0585g/dump.json.gz, which are not on main yet
