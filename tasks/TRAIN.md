# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0852j · claude/intelligent-mendel-alexgr · ddee387939ec23a9f83d0eb8d9b4af633f8f432b · run 51458885875 · queued 24 Dec 00:45
task 0868a · claude/funny-dijkstra-bo2y6a · b4c2dc40da69b21b4c729ffd202b640fcb345d41 · run 51508920378 · queued 24 Dec 01:19
task 0856e · claude/gracious-cerf-kczixn · 3a22a4b3e81baa54710f8fadf605a913e156ef17 · run 51467953379 · queued 24 Dec 00:40
task 0871 · claude/laughing-hamilton-440ab2 · 56a37509bb088898bb5bc8f1bfceca48e5ed925a · run 51473849934 · queued 24 Dec 01:47

## On the train

train no version · train/no-version-24-Dec-0548 · 9f73588117fcc399b6fbe292c849c497c263e803 · tasks 0870c, 0859f · started 24 Dec 05:48
task 0870c · claude/friendly-volta-gzj5hz · ddb723d696d008d3d5a5f0658d3a2822b00d9aae · run 51462716423 · no version · queued 24 Dec 00:39
task 0859f · claude/nice-feynman-s3ckyv · 5959389390f6b9a3df8efa606f902010701093d4 · run 51458088182 · no version · queued 24 Dec 00:43

## Left the train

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
- 24 Dec 02:24 train 0.2.661 landed on main: tasks 0869a, 0837b, 0873b (01bfe4b)
- 24 Dec 02:25 task 0856e waits for the next train: a conflict with task(s) 0834c, 0868b, 0870c in CLAUDE.md, which are not on main yet
- 24 Dec 02:50 train 0.2.662 (tasks 0834c, 0868b, 0870c, 0859f, 0852j) red in run 51482991762 (tests/test_app_search.py::test_every_question_finds_its_function_or_section_in_the_top_3, tests/test_chain_make.py::test_eight_tracks_and_a_chain_run_within_five_milliseconds_a_picture, tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 2
- 24 Dec 03:21 train 0.2.662 (tasks 0834c, 0868b) red in run 51486782149 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 1
- 24 Dec 03:56 task 0834c sent back: train 0.2.662 (tasks 0834c) red in run 51491316992 (realapp:startupdate) – fix, push, wait for green, queue again
- 24 Dec 03:57 task 0863e sent back: a conflict with main in fresing_render/blender/states.py – merge main into your branch, push, queue again
- 24 Dec 03:57 task 0856e waits for the next train: a conflict with task(s) 0868b, 0870c, 0859f, 0852j in CLAUDE.md, docs/img/panel_4_motion.png, fresing_render/blender/ui_motion.py, which are not on main yet
- 24 Dec 04:23 train 0.2.662 (tasks 0868b, 0870c, 0859f, 0852j) red in run 51496971967 (tests/test_app_search.py::test_every_question_finds_its_function_or_section_in_the_top_3, tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 2
- 24 Dec 04:47 train 0.2.662 (tasks 0868b, 0870c) red in run 51500630951 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 1
- 24 Dec 05:15 task 0868b sent back: train 0.2.662 (tasks 0868b) red in run 51504004998 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question) – fix, push, wait for green, queue again
- 24 Dec 05:17 task 0873a sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 24 Dec 05:17 task 0856e waits for the next train: a conflict with task(s) 0870c, 0859f, 0852j in CLAUDE.md, docs/img/panel_4_motion.png, fresing_render/blender/ui_motion.py, which are not on main yet
- 24 Dec 05:46 train 0.2.662 (tasks 0870c, 0859f, 0852j, 0868a) red in run 51508394332 (tests/test_app_search.py::test_every_question_finds_its_function_or_section_in_the_top_3, tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question): looks like main or the test, not the tasks (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question failed with task(s) 0834c, 0837b, 0868b, 0869a, 0873b on board too) – tasks 0870c, 0859f, 0852j, 0868a wait again in front, at most 2 on the next train
