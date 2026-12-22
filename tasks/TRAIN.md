# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0791 · claude/eloquent-gates-210qid · 292693f179e4663170c1fa9a23ecac14f23ee441 · run 51060998318 · queued 22 Dec 14:00

## On the train

train 0.2.629 · train/0.2.629 · e57c87259e65a5566d14025320812047c8620d81 · tasks 0797, 0814 · started 22 Dec 13:57
task 0797 · claude/inspiring-fermat-2r88bf · 0e9f1990f913f767a862cba7c3f8bf385d0fe499 · run 51005709989 · queued 22 Dec 13:44
task 0814 · claude/vibrant-bell-8iuh1f · 85d49cbffda4d2f972fe2e2877dfce6e1099bbe4 · run 51019394764 · queued 22 Dec 13:56

## Left the train

- 22 Dec 06:12 train 0.2.624 landed on main: tasks 0790, 0532e (b0eeb3c)
- 22 Dec 08:29 task 0657d sent back: a conflict with main in docs/guide/130-lifting.md – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0798 sent back: a conflict with main in tests/test_client_view_frozen.py, tests/test_guide_search.py, tests/test_tour.py – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0797 sent back: a conflict with main in tests/test_guide_search.py – merge main into your branch, push, queue again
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
