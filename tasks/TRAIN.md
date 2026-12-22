# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0657d · claude/funny-fermat-mn0hgy · eb069fbb4c85174390fc0c8a898e72c7d530c80e · run 50930542937 · queued 22 Dec 01:12
task 0802 · claude/sleepy-keller-o6lrr9 · 49efeac779353a066a80e11ba6c94766abc24839 · run 50936596240 · no version · queued 22 Dec 01:50
task 0801 · claude/fervent-gates-jvkz34 · 1f977bd25bf371785f78db6e100278efbf0fddd5 · run 50937795421 · no version · queued 22 Dec 02:02
task 0798 · claude/optimistic-cerf-ptulso · 485ad1e77dc8bbde09b86548d72d1c94e76eae1a · run 50941759424 · queued 22 Dec 02:24
task 0731 · claude/trusting-wright-2o7xz2 · 675f1ec1cab12bcd1420e6b83d5751f241253f80 · run 50940757435 · no version · queued 22 Dec 02:30
task 0797 · claude/inspiring-fermat-2r88bf · 2a85482e6f582e5c5502a8f07420e0bd5100b5d3 · run 50945566089 · queued 22 Dec 02:48
task 0791 · claude/eloquent-gates-210qid · 41956c286154a7c1a54e3f2c4d46c8fee521cb1a · run 50937194395 · queued 22 Dec 03:14
task 0735 · claude/funny-goodall-jf3aua · 43b0b76296873dbd1af3c04938b9fd8332e943c2 · run 50960678332 · queued 22 Dec 03:27
task 0779 · claude/lucid-allen-fw2h70 · 867aad957052705132328d7e30ca61c1c6fe4b32 · run 50961446849 · queued 22 Dec 04:29
task 0792 · claude/relaxed-davinci-3asqzo · 8177c383664c9bf5264a972fb50da33d2f4b7f83 · run 50964520823 · no version · queued 22 Dec 04:49

## On the train

train 0.2.624 · train/0.2.624 · 1a3ee6542f679ede3d8684c56e6af91e14315636 · tasks 0790, 0532e · started 22 Dec 05:55
task 0790 · claude/compassionate-planck-mj8214 · d4f1d9c35804533c377b571a223d4acc293651d5 · run 50928273788 · queued 22 Dec 01:03
task 0532e · claude/lucid-euler-thr021 · 9f8391920836ec196f6d86580c6722e5ffa09968 · run 50961840512 · queued 22 Dec 01:07
