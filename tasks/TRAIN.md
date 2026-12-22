# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0630b · claude/elegant-turing-57ysd3 · 803a42e275ac8ed0341b9306e11ab3e3a2ac49cb · run 51005509980 · queued 22 Dec 09:13
task 0812 · claude/intelligent-mayer-rw7cqw · f06cdc9d2e6999567b212bba60a8396405c9fa99 · run 51006531972 · queued 22 Dec 09:20
task 0797 · claude/inspiring-fermat-2r88bf · 0e9f1990f913f767a862cba7c3f8bf385d0fe499 · run 51005709989 · queued 22 Dec 09:20
task 0657d · claude/funny-fermat-mn0hgy · c942d88d413beed47eede4b1f93db66a3b7cf9bb · run 51008771012 · queued 22 Dec 09:33

## On the train

train 0.2.625 · train/0.2.625 · ad9c4f19ca63b04c220fb2a32386a55cf149e42d · tasks 0735, 0625d, 0748, 0638 · started 22 Dec 09:15 · re-runs 1
task 0735 · claude/funny-goodall-jf3aua · 43b0b76296873dbd1af3c04938b9fd8332e943c2 · run 50960678332 · queued 22 Dec 03:27
task 0625d · claude/vigilant-archimedes-c426nc · d3d77b87a8ed62087d2a76a339f3919c34ed80a1 · run 51002409891 · queued 22 Dec 09:00
task 0748 · claude/sweet-mendel-yzywun · fd570b53a1a5759d374b489c07fed74d8930d6fb · run 51005046098 · queued 22 Dec 09:09
task 0638 · claude/stoic-gauss-nhnfnx · 1f5dedf402f269b384cb68a902dde88784afa478 · run 51005015834 · queued 22 Dec 09:11

## Left the train

- 22 Dec 06:12 train 0.2.624 landed on main: tasks 0790, 0532e (b0eeb3c)
- 22 Dec 08:29 task 0657d sent back: a conflict with main in docs/guide/130-lifting.md – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0798 sent back: a conflict with main in tests/test_client_view_frozen.py, tests/test_guide_search.py, tests/test_tour.py – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0797 sent back: a conflict with main in tests/test_guide_search.py – merge main into your branch, push, queue again
- 22 Dec 08:52 train no version landed on main: tasks 0802, 0801, 0731 (fc5e6f8)
- 22 Dec 09:15 task 0792 sent back: its branch moved on after it queued (.github/workflows/merge-train.yml, .github/workflows/tests.yml, CHANGELOG.md) – wait for that run, then queue again
- 22 Dec 09:15 task 0791 sent back: a conflict with main in .github/workflows/tests.yml – merge main into your branch, push, queue again
- 22 Dec 09:15 task 0779 sent back: a conflict with main in CLAUDE.md, tests/test_client_view_frozen.py – merge main into your branch, push, queue again
