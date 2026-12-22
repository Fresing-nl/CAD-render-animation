# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0811 · claude/gifted-franklin-x544s4 · c738387b118b568e7a3e4c73c13fb7c0cbade4b8 · run 51016049218 · queued 22 Dec 10:04
task 0810 · claude/magical-maxwell-gj44kd · e921fa27d72cc3d864a89864434c0eb041a462e8 · run 51015354347 · queued 22 Dec 10:08
task 0807a · claude/festive-clarke-c9tpg6 · 802deacc986b070701a77963b63621e5a3401241 · run 51014305978 · queued 22 Dec 10:11

## On the train

train 0.2.627 · train/0.2.627 · 626e188d4413aa943614219df477b742e1324fc0 · tasks 0657d, 0809 · started 22 Dec 11:41
task 0657d · claude/funny-fermat-mn0hgy · c942d88d413beed47eede4b1f93db66a3b7cf9bb · run 51008771012 · queued 22 Dec 09:33
task 0809 · claude/dazzling-euler-4qo9aq · 3bdd237909b2fdf1f0cff8e58a26a9e15371e767 · run 51011053906 · queued 22 Dec 09:50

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
