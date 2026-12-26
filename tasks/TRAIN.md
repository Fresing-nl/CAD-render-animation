# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0874 · claude/dazzling-maxwell-xbndru · dd38ff7eb1edebf3fd07beaf1894befd4115cf64 · run 51972389602 · queued 26 Dec 18:08
task 0831a · claude/amazing-noether-03iamw · 83916ce9941077a19b5c60d482b5cd8a57303cd2 · run 51974834509 · no version · queued 26 Dec 18:27
task 0626b · claude/gifted-keller-ezlbrc · 26e09a26b7c9e200baec1ab875d4e44888e1196d · run 51976991382 · queued 26 Dec 18:39
task 0857g · claude/inspiring-meitner-i1z19w · ba4dda752803b7e5b2d43f8f9999a52a56c2321d · run 51976076941 · queued 26 Dec 18:54
task 0856f · claude/eloquent-lamport-cf3lb9 · c1b2e7c4409315edc27b878eb7beeeeb28990397 · run 51979210018 · queued 26 Dec 19:08
task 0833d · claude/wonderful-galileo-50g954 · b3c132bf1db366a4c65c6da669ac595b8c42ce3b · run 51979744647 · queued 26 Dec 19:11
task 0916a · claude/quirky-einstein-wk8thx · 8660455a0f568c2dfafaaf66ca20ab50c9400e18 · run 51979550095 · queued 26 Dec 19:12

## On the train

train 0.2.691 · train/0.2.691 · 2e98c825e0a12d561fdbaa9c1b56fc092085cf98 · tasks 0914, 0917, 0916b, 0833b, 0915 · started 26 Dec 18:36 · re-runs 1
task 0914 · claude/clever-gauss-jxqgzv · 29cf45ab2b42b5bec5dc48cb26b41fa68831b7dd · run 51972266432 · no version · queued 26 Dec 17:30
task 0917 · claude/gallant-lovelace-1lqcy8 · 4704a7d1cbe0b338daf04f57f6d9812e68b5a8a5 · run 51971334044 · queued 26 Dec 17:33
task 0916b · claude/peaceful-wozniak-i4prhd · 32d8fb229e6dea560e8d6b1135e246943b10ae1c · run 51972332957 · queued 26 Dec 17:58
task 0833b · claude/dreamy-cerf-02uzi9 · 1c48d435e77b0299761bd8edfc931dd7a9308654 · run 51976748253 · queued 26 Dec 18:25
task 0915 · claude/blissful-sagan-1mh2iq · 5184ac41016c797ae97cdcc901063eb25d88a6fe · run 51974206733 · queued 26 Dec 18:26

## Left the train

- 26 Dec 04:56 task 0854c sent back: the lists every task writes again: tests/data/steps_0585g/dump.json.gz: crane / A film from saved scenes / step 2 (CAMERA): step box lost the row "[\"L/box/row\", \"menu\", [\"FRESING_MT_ready_made\"], {\"icon\": \"CAMERA_DATA\", \"t…; tests/data/steps_0585g/dump.json.gz: crane / A film from saved scenes / step 2 (CAMERA): step box has a row nobody's change explains: "[\"L/box/row\", \"popover\", [\"FRESING_PT_camera_tiles\"], {\"icon\": \"CAMERA_DATA\"…
- 26 Dec 05:44 task 0883a sent back: train 0.2.684 (tasks 0883a) red in run 51893853399 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, Linux - test suite 72 stopped at its 15 minutes twice) – fix, push, wait for green, queue again
- 26 Dec 06:18 train 0.2.684 (tasks 0858b, 0895c, 0851e, 0807e, 0904b, 0906a) red in run 51899051516 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target): looks like main or the test, not the tasks (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target failed with task(s) 0883a on board too) – tasks 0858b, 0895c, 0851e, 0807e, 0904b, 0906a wait again in front
- 26 Dec 06:19 task 0858b sent back: a conflict with main in docs/guide/160-lifting-equipment.md, fresing_render/blender/lifting_multi_gear.py, fresing_render/blender/lifting_path.py – merge main into your branch, push, queue again
- 26 Dec 06:19 task 0895c sent back: a conflict with main in docs/guide/100-scene/095-outdoor-buildings.md, fresing_render/blender/ui_maker_outdoor.py, fresing_render/pccheck/checks.py – merge main into your branch, push, queue again
- 26 Dec 06:19 task 0851e sent back: a conflict with main in fresing_render/blender/lay_window.py, fresing_render/blender/ops_drawn.py, fresing_render/blender/round_parts.py – merge main into your branch, push, queue again
- 26 Dec 06:19 task 0807e sent back: a conflict with main in docs/guide/150-demo.md, docs/img/app_after_import.png, docs/img/condition.jpg – merge main into your branch, push, queue again
- 26 Dec 06:19 task 0904b sent back: a conflict with main in fresing_render/blender/instructions.py, fresing_render/blender/render.py – merge main into your branch, push, queue again
- 26 Dec 06:19 task 0906a sent back: a conflict with main in fresing_render/core/mapdata.py, fresing_render/core/place_store.py, fresing_render/core/real_place.py – merge main into your branch, push, queue again
- 26 Dec 06:23 task 0803c waits for the next train: a conflict with task(s) 0912, 0880a, 0856e in CLAUDE.md, fresing_render/blender/joints.py, fresing_render/blender/ui_motion.py, which are not on main yet
- 26 Dec 06:45 train 0.2.684 landed on main: tasks 0912, 0880a, 0856e (bf1a819)
- 26 Dec 06:46 task 0803c sent back: a conflict with main in CLAUDE.md, fresing_render/blender/joints.py, fresing_render/blender/ui_motion.py – merge main into your branch (CLAUDE.md is short since task 0880a: take main's version of it – git checkout --theirs CLAUDE.md – and put your own lines into tasks/layout/<task>.md), push, queue again
- 26 Dec 13:43 train 0.2.685 (tasks 0883a) red in run 51945130803 (tests/test_merge_train.py::test_claude_md_says_the_merge_train_m3_m4): looks like main or the test, not the tasks (tests/test_merge_train.py::test_claude_md_says_the_merge_train_m3_m4 failed on main alone too) – tasks 0883a wait again in front
- 26 Dec 14:32 train 0.2.685 landed on main: tasks 0883a, 0904b, 0906a, 0851e, 0858b, 0807e (b199a76)
- 26 Dec 14:35 task 0847e waits for the next train: a conflict with task(s) 0803c, 0895c in fresing_render/blender/web3d_drawn.py, which are not on main yet
- 26 Dec 14:35 task 0914 waits for the next train: a conflict with task(s) 0803c, 0895c in tests/test_merge_train.py, which are not on main yet
- 26 Dec 15:05 train 0.2.686 landed on main: tasks 0803c, 0895c (093fb96)
- 26 Dec 15:06 task 0847e sent back: a conflict with main in fresing_render/blender/web3d_drawn.py – merge main into your branch, push, queue again
- 26 Dec 15:06 task 0914 sent back: a conflict with main in tests/test_merge_train.py – merge main into your branch, push, queue again
- 26 Dec 15:06 task 0859i sent back: a conflict with main in fresing_render/pccheck/lines/scene.py – merge main into your branch, push, queue again
- 26 Dec 15:24 train 0.2.687 landed on main: tasks 0854c, 0883e, 0890a (843060d)
- 26 Dec 15:25 task 0857g sent back: a conflict with main in fresing_render/blender/props.py, fresing_render/blender/reimport.py, fresing_render/blender/ui_setup.py – merge main into your branch, push, queue again
- 26 Dec 15:54 train 0.2.688 landed on main: tasks 0857c, 0883i, 0844b, 0856d (7f3ecc0)
- 26 Dec 16:32 train 0.2.689 (tasks 0852o, 0878b) red in run 51964569437 (Linux - test suite 36 stopped at its 15 minutes twice in tests/test_tour_clash_5.py): no test failed – tasks 0852o, 0878b wait again in front
- 26 Dec 16:51 train 0.2.689 landed on main: tasks 0852o, 0878b (1c220d6)
- 26 Dec 17:34 train 0.2.690 landed on main: tasks 0861f (907231a)
- 26 Dec 18:30 task 0859i sent back: tests/test_tour.py::test_every_stop_is_complete fails on main with this task alone, and passes on main without it «AssertionError: assert 321 <= 320» (train 0.2.691, run 51976921173, search 51982277671) – merge main into your branch, fix, push, wait for green, queue again
- 26 Dec 18:30 task 0847e sent back: tests/test_tour.py::test_every_stop_is_complete fails on main with this task alone, and passes on main without it «AssertionError: assert 321 <= 320» (train 0.2.691, run 51976921173, search 51982277671) – merge main into your branch, fix, push, wait for green, queue again
- 26 Dec 18:30 train 0.2.691: tasks 0914, 0917 wait again in front, together
- 26 Dec 18:36 task 0874 waits for the next train: a conflict with task(s) 0914, 0917, 0916b in fresing_render/pccheck/lines/motion.py, which are not on main yet
