# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0791 · claude/eloquent-gates-210qid · 41956c286154a7c1a54e3f2c4d46c8fee521cb1a · run 50937194395 · queued 22 Dec 03:14
task 0735 · claude/funny-goodall-jf3aua · 43b0b76296873dbd1af3c04938b9fd8332e943c2 · run 50960678332 · queued 22 Dec 03:27
task 0779 · claude/lucid-allen-fw2h70 · 867aad957052705132328d7e30ca61c1c6fe4b32 · run 50961446849 · queued 22 Dec 04:29
task 0792 · claude/relaxed-davinci-3asqzo · 8177c383664c9bf5264a972fb50da33d2f4b7f83 · run 50964520823 · no version · queued 22 Dec 04:49

## On the train

train no version · train/no-version-22-Dec-0829 · 834169560d8f7d94be5e0b6d33aef26d3baeb5e3 · tasks 0802, 0801, 0731 · started 22 Dec 08:29 · re-runs 1
task 0802 · claude/sleepy-keller-o6lrr9 · 49efeac779353a066a80e11ba6c94766abc24839 · run 50936596240 · no version · queued 22 Dec 01:50
task 0801 · claude/fervent-gates-jvkz34 · 1f977bd25bf371785f78db6e100278efbf0fddd5 · run 50937795421 · no version · queued 22 Dec 02:02
task 0731 · claude/trusting-wright-2o7xz2 · 675f1ec1cab12bcd1420e6b83d5751f241253f80 · run 50940757435 · no version · queued 22 Dec 02:30

## Left the train

- 22 Dec 06:12 train 0.2.624 landed on main: tasks 0790, 0532e (b0eeb3c)
- 22 Dec 08:29 task 0657d sent back: a conflict with main in docs/guide/130-lifting.md – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0798 sent back: a conflict with main in tests/test_client_view_frozen.py, tests/test_guide_search.py, tests/test_tour.py – merge main into your branch, push, queue again
- 22 Dec 08:29 task 0797 sent back: a conflict with main in tests/test_guide_search.py – merge main into your branch, push, queue again
