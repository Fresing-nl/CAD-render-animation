# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0834c · claude/magical-ritchie-rkn0od · 75152935357f74eac27bb0bf9e8f3a1ae68028d6 · run 51455383867 · queued 24 Dec 00:24
task 0868b · claude/beautiful-volta-u51gl6 · 6f697427e2e98126181aac106d909f265007ef63 · run 51451883369 · queued 24 Dec 00:29
task 0870c · claude/friendly-volta-gzj5hz · ddb723d696d008d3d5a5f0658d3a2822b00d9aae · run 51462716423 · no version · queued 24 Dec 00:39
task 0856e · claude/gracious-cerf-kczixn · 3a22a4b3e81baa54710f8fadf605a913e156ef17 · run 51467953379 · queued 24 Dec 00:40
task 0859f · claude/nice-feynman-s3ckyv · 5959389390f6b9a3df8efa606f902010701093d4 · run 51458088182 · no version · queued 24 Dec 00:43
task 0852j · claude/intelligent-mendel-alexgr · ddee387939ec23a9f83d0eb8d9b4af633f8f432b · run 51458885875 · queued 24 Dec 00:45
task 0863e · claude/quirky-meitner-ixrqe1 · 83c0abb18a1705ddf2eb13358993603cbdb96e33 · run 51459752028 · queued 24 Dec 00:50
task 0873a · claude/blissful-galileo-iauq7y · 3a06c3c26409e2b5a3318b2eda184b881a309f74 · run 51467752671 · queued 24 Dec 01:15
task 0868a · claude/funny-dijkstra-bo2y6a · 5990d43da42509d9c92212ca28683f9545303b55 · run 51469336380 · queued 24 Dec 01:19
task 0871 · claude/laughing-hamilton-440ab2 · 56a37509bb088898bb5bc8f1bfceca48e5ed925a · run 51473849934 · queued 24 Dec 01:47

## On the train

train 0.2.661 · train/0.2.661 · 7c1d7c5ef05993fbf18d87ab7c338c9192fbc1dd · tasks 0869a, 0837b, 0873b · started 24 Dec 01:54 · re-runs 1
task 0869a · claude/festive-keller-mchve7 · 1d7db24dbc6ba5884c80b8b03b1da4e954b4b3f9 · run 51449155803 · no version · queued 24 Dec 00:10
task 0837b · claude/happy-knuth-4pvngw · dfae493608636f55f46b4162b41de3f5826fa162 · run 51453495116 · queued 24 Dec 00:22
task 0873b · claude/kind-galileo-g1rgsh · ded6c73bccf83b1d67acc604e2722f4a3224ef45 · run 51453699642 · no version · queued 24 Dec 00:23

## Left the train

- 23 Dec 12:52 train 0.2.654 landed on main: tasks 0851c, 0857d, 0800, 0854a, 0856a (3fcb38d)
- 23 Dec 12:53 task 0863a sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/README-install.txt) – wait for that run, then queue again
- 23 Dec 12:53 task 0837b sent back: a conflict with main in fresing_render/blender/outdoor_looks.py – merge main into your branch, push, queue again
- 23 Dec 12:53 task 0840b waits for the next train: a conflict with task(s) 0820a, 0859a, 0861a, 0862a in fresing_render/blender/vessel_motion.py, which are not on main yet
- 23 Dec 13:21 train no version (tasks 0820a, 0859a, 0861a, 0862a) red in run 51326269976 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before), no single task named: the next train takes at most 2
- 23 Dec 13:48 train no version (tasks 0820a, 0859a) red in run 51331969898 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before), no single task named: the next train takes at most 1
- 23 Dec 14:21 task 0820a sent back: train no version (tasks 0820a) red in run 51336806651 (tests/test_tour_split.py::test_the_readers_agree_with_the_tour, tests/test_tour_split.py::test_the_split_tour_is_the_same_as_before) – fix, push, wait for green, queue again
- 23 Dec 14:22 task 0840b waits for the next train: a conflict with task(s) 0859a, 0861a, 0862a in fresing_render/blender/vessel_motion.py, which are not on main yet
- 23 Dec 14:43 train 0.2.655 landed on main: tasks 0859a, 0861a, 0862a, 0857a, 0863a (54b9bdf)
- 23 Dec 14:44 task 0840b sent back: a conflict with main in fresing_render/blender/vessel_motion.py – merge main into your branch, push, queue again
- 23 Dec 15:14 task 0643 sent back: train 0.2.656 (tasks 0643) red in run 51347456523 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question) – fix, push, wait for green, queue again
- 23 Dec 18:07 train 0.2.656 landed on main: tasks 0848 (6779535)
- 23 Dec 21:45 train no version landed on main: tasks 0820a (fc886c4)
- 23 Dec 21:46 task 0837b waits for the next train: a conflict with task(s) 0840b in fresing_render/blender/props.py, which are not on main yet
- 23 Dec 22:01 train 0.2.657 landed on main: tasks 0840b, 0643 (1476bb8)
- 23 Dec 22:02 task 0837b sent back: a conflict with main in fresing_render/blender/ops_main.py, fresing_render/blender/props.py, fresing_render/blender/queue.py – merge main into your branch, push, queue again
- 23 Dec 22:42 task 0860g sent back: train no version (tasks 0860g) red in run 51438700401 (realapp:liftdrawing) – fix, push, wait for green, queue again
- 23 Dec 23:41 train 0.2.658 landed on main: tasks 0835d, 0858a, 0860a (a47f8d8)
- 23 Dec 23:48 task 0846d waits for the next train: a conflict with task(s) 0857b, 0870a in fresing_render/blender/props.py, which are not on main yet
- 23 Dec 23:48 task 0866a waits for the next train: a conflict with task(s) 0857b, 0870a in fresing_render/core/web3d_env.py, tests/test_web3d_workshop.py, which are not on main yet
- 23 Dec 23:48 task 0857f waits for the next train: a conflict with task(s) 0857b, 0870a, 0838b in fresing_render/blender/animation.py, fresing_render/blender/props.py, fresing_render/blender/review_motions.py, which are not on main yet
- 24 Dec 00:21 train 0.2.659 landed on main: tasks 0857b, 0870a, 0838b (a5e2427)
- 24 Dec 00:22 task 0846d sent back: a conflict with main in fresing_render/blender/props.py – merge main into your branch, push, queue again
- 24 Dec 00:22 task 0866a sent back: a conflict with main in fresing_render/core/web3d_env.py, tests/test_web3d_workshop.py – merge main into your branch, push, queue again
- 24 Dec 00:22 task 0857f sent back: a conflict with main in fresing_render/blender/animation.py, fresing_render/blender/props.py, fresing_render/blender/review_motions.py – merge main into your branch, push, queue again
- 24 Dec 00:43 train 0.2.660 landed on main: tasks 0863b, 0856c, 0867 (6acb220)
- 24 Dec 00:44 task 0854b sent back: the lists every task writes again: tests/data/steps_0585g/dump.json.gz: crane / Every function / step 2 (LEAD): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[9]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Every function / step 2 (LEAD): list row has a row nobody's change explains: "[\"L\", \"op.set\", \"path\", \"fresing.animations[10]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Finished video / step 1 (JOINT): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[11]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Finished video / step 1 (JOINT): list row has a row nobody's change explains: "[\"L\", \"op.set\", \"path\", \"fresing.animations[12]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Queue video / step 1 (JOINT): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[12]\"]" (and 23 more)
- 24 Dec 00:49 task 0873a sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/SEARCH-WORDS.md) – wait for that run, then queue again
- 24 Dec 01:16 train 0.2.661 (tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c) red in run 51467574699 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question): looks like main or the test, not the tasks (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question failed with task(s) 0643 on board too) – tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c wait again in front
- 24 Dec 01:51 train 0.2.661 (tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c) red in run 51472597851 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 3
