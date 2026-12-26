# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0803c · claude/sweet-brown-1tu4xw · ce82c03ebc718f8ca8fcf8bf778cb0be5838f49f · run 51947073813 · queued 26 Dec 13:49
task 0895c · claude/funny-archimedes-z1bhcm · 938082e916d2ecc9b6df517f8181f0998e248230 · run 51948423586 · queued 26 Dec 14:01
task 0847e · claude/gracious-brahmagupta-y7rnz2 · 651a1bcaa2d0a55d87b1d779894cbb1334c6257a · run 51949856411 · queued 26 Dec 14:03
task 0914 · claude/clever-gauss-jxqgzv · f30915fd99d44c5fddb526ec0f87fde134a41f3a · run 51949043713 · no version · queued 26 Dec 14:15

## On the train

train 0.2.685 · train/0.2.685 · 911966be0a44766cd74ff1f0e577975207442e03 · tasks 0883a, 0904b, 0906a, 0851e, 0858b, 0807e · started 26 Dec 13:48 · re-runs 1
task 0883a · claude/gracious-mccarthy-qlbccp · f1296c5edaae5b9896567fcd2e91ed3a30745ffb · run 51809257946 · queued 26 Dec 13:02
task 0904b · claude/ecstatic-turing-oohwwa · 33f34fdaae41b1f83f6bfd448b631e3961418df3 · run 51878775894 · no version · queued 26 Dec 13:04
task 0906a · claude/happy-darwin-0kbajp · 5790a195183384065361d047b26d7c4f245e0e57 · run 51879065813 · no version · queued 26 Dec 13:05
task 0851e · claude/practical-mendel-cc45yt · d3bb12edd5f9219285f0532c4acb28c36704aca6 · run 51801038426 · queued 26 Dec 13:05
task 0858b · claude/funny-mccarthy-1nwp28 · d8ff9fc0c187b1ff2d6c531a22c4f542e0702c4c · run 51944369251 · queued 26 Dec 13:22
task 0807e · claude/optimistic-pasteur-sgz4aj · c4ced2a216dca5518d32b7396186c35023baeb59 · run 51944950998 · queued 26 Dec 13:33

## Left the train

- 25 Dec 21:19 task 0870b waits for the next train: a conflict with task(s) 0866d, 0861b, 0840c in tests/data/compat/fields.json, which are not on main yet
- 25 Dec 21:51 train 0.2.676 landed on main: tasks 0866d, 0861b, 0840c, 0852n (9a1c0f1)
- 25 Dec 21:57 task 0870b sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 25 Dec 21:57 task 0807e sent back: a conflict with main in tests/test_tour_clash.py – merge main into your branch, push, queue again
- 25 Dec 22:42 train 0.2.677 landed on main: tasks 0877b, 0881a, 0881b, 0881d (7d5b3a2)
- 26 Dec 00:11 train 0.2.678 landed on main: tasks 0881c (bee03e3)
- 26 Dec 00:21 task 0854c sent back: the lists every task writes again: tests/data/steps_0585g/dump.json.gz: crane / A film with six clicks / step 5 (CAMERA): step box lost the row "[\"L/box/row\", \"menu\", [\"FRESING_MT_ready_made\"], {\"icon\": \"CAMERA_DATA\", \"t…; tests/data/steps_0585g/dump.json.gz: crane / A film with six clicks / step 5 (CAMERA): step box has a row nobody's change explains: "[\"L/box/row\", \"popover\", [\"FRESING_PT_camera_tiles\"], {\"icon\": \"CAMERA_DATA\"…; tests/data/steps_0585g/dump.json.gz: crane / A film with six clicks / step 6 (CAMERA): step box lost the row "[\"L/box/row\", \"menu\", [\"FRESING_MT_ready_made\"], {\"icon\": \"CAMERA_DATA\", \"t…; tests/data/steps_0585g/dump.json.gz: crane / A film with six clicks / step 6 (CAMERA): step box has a row nobody's change explains: "[\"L/box/row\", \"popover\", [\"FRESING_PT_camera_tiles\"], {\"icon\": \"CAMERA_DATA\"…; tests/data/steps_0585g/dump.json.gz: crane / Boom up / step 2 (CAMERA): step box lost the row "[\"L/box/row\", \"menu\", [\"FRESING_MT_ready_made\"], {\"icon\": \"CAMERA_DATA\", \"t… (and 1 more)
- 26 Dec 00:52 train 0.2.679 landed on main: tasks 0875b (6561ad6)
- 26 Dec 00:53 task 0858b sent back: a conflict with main in fresing_render/core/lifting_library.py – merge main into your branch, push, queue again
- 26 Dec 01:27 train 0.2.680 landed on main: tasks 0836d1, 0859e, 0884b, 0878a, 0852h (4af3215)
- 26 Dec 01:29 task 0880a sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 26 Dec 01:29 task 0856e sent back: a conflict with main in fresing_render/blender/animation.py, fresing_render/blender/steps/cad.py, fresing_render/blender/steps/cylinder.py – merge main into your branch, push, queue again
- 26 Dec 02:03 train 0.2.681 landed on main: tasks 0856g, 0902, 0898a, 0895a (6e9cba5)
- 26 Dec 02:56 train 0.2.682 landed on main: tasks 0844a, 0847b, 0834b, 0870b, 0846e, 0847g (5e7651b)
- 26 Dec 03:12 task 0807e sent back: a conflict with main in tests/test_tour_clash.py – merge main into your branch, push, queue again
- 26 Dec 03:41 train 0.2.683 landed on main: tasks 0835k, 0909 (b9109f4)
- 26 Dec 04:41 train no version landed on main: tasks 0904a (efc58b8)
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
