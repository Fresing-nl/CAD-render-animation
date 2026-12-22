# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0835c · claude/relaxed-mayer-ixdc8n · 595d1da2bd0681f2886e740d952b918132e81fac · run 51184066823 · queued 22 Dec 23:42
task 0835b · claude/vigilant-ride-6zbivu · 688a521f7596864392b08c5e382068353242acd4 · run 51181297922 · queued 22 Dec 23:47
task 0835a · claude/determined-cray-u4rr74 · 1abee784b1b0e9612750ce7c528b65f1912d4a9b · run 51187436689 · queued 22 Dec 23:48
task 0803a · claude/fervent-ramanujan-7cj1qv · f7955b8d60c15a4899fef977deafb30488e6812f · run 51181488206 · no version · queued 22 Dec 23:49

## On the train

train 0.2.641 · train/0.2.641 · e35f8840398b39d7d6305233d1dd718054c76b5a · tasks 0815 · started 22 Dec 23:34 · re-runs 1
task 0815 · claude/sleepy-lovelace-grotoy · 44f34eb20a1d1d7e08a9b08f10cfd41031c971f1 · run 51175860712 · queued 22 Dec 23:08

## Left the train

- 22 Dec 08:52 train no version landed on main: tasks 0802, 0801, 0731 (fc5e6f8)
- 22 Dec 09:15 task 0792 sent back: its branch moved on after it queued (.github/workflows/merge-train.yml, .github/workflows/tests.yml, CHANGELOG.md) – wait for that run, then queue again
- 22 Dec 09:15 task 0791 sent back: a conflict with main in .github/workflows/tests.yml – merge main into your branch, push, queue again
- 22 Dec 09:15 task 0779 sent back: a conflict with main in CLAUDE.md, tests/test_client_view_frozen.py – merge main into your branch, push, queue again
- 22 Dec 09:38 train 0.2.625 landed on main: tasks 0735, 0625d, 0748, 0638 (160ce35)
- 22 Dec 10:07 task 0797 sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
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
