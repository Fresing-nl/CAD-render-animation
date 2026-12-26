# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0807e · claude/optimistic-pasteur-sgz4aj · c5b7913e349bee72639551b1776cb41249813dea · run 51854342064 · queued 25 Dec 23:45
task 0835k · claude/friendly-turing-qnfkzt · 91655bf7318f0ba668e309baf0574a69a5a9227c · run 51856468950 · queued 26 Dec 00:19
task 0909 · claude/relaxed-lamport-9flfws · 38eedcc5c6af39b49b4958095c625deacbbd404c · run 51865637565 · no version · queued 26 Dec 01:08
task 0904a · claude/youthful-hawking-tzkctz · 7894f729f384b2cd4fc2a181929aae19b572c5d0 · run 51867525727 · no version · queued 26 Dec 01:31
task 0854c · claude/pensive-noether-firbaz · e3d3fa375d5a0375fa6bf2ce45baef2fe346d1c4 · run 51869722717 · queued 26 Dec 01:51
task 0883a · claude/gracious-mccarthy-qlbccp · f1296c5edaae5b9896567fcd2e91ed3a30745ffb · run 51809257946 · queued 26 Dec 02:04
task 0858b · claude/funny-mccarthy-1nwp28 · 78208ef20eb45913c945d12433cca468b4bb32e9 · run 51871654051 · queued 26 Dec 02:11

## On the train

train 0.2.682 · train/0.2.682 · b1de38f0c5b82701507cdcfd2a9e31b5eaca833e · tasks 0844a, 0847b, 0834b, 0870b, 0846e, 0847g · started 26 Dec 02:06 · re-runs 1
task 0844a · claude/upbeat-einstein-39vytd · 9fd57d6b6c9192b6b85013d4c3363f85194f7a67 · run 51799624753 · queued 25 Dec 21:59
task 0847b · claude/admiring-rubin-kjec77 · e6ce114900418cff54dcd3a8ed5de1841ea0b98e · run 51846259203 · queued 25 Dec 23:06
task 0834b · claude/zealous-carson-z8jofg · 26b27444f8375b84dc62d2d718adfef6b4a44fef · run 51846829774 · queued 25 Dec 23:12
task 0870b · claude/relaxed-planck-5qsglf · a6af988e903750be786a5ca78d56bf976d8e8ee6 · run 51852214543 · queued 25 Dec 23:38
task 0846e · claude/funny-babbage-tgwvwd · 24377138e1370e7e35d7c205e088ec22b13b0280 · run 51853165525 · queued 25 Dec 23:42
task 0847g · claude/zen-maxwell-q59zfg · 8395a5898c174aaa2266b0936785192216584fcf · run 51851729604 · queued 25 Dec 23:43

## Left the train

- 25 Dec 16:11 train 0.2.670 (tasks 0859d, 0852g, 0866c, 0856b, 0860b, 0857e) red in run 51801502803 (realapp:lessoni), no single task named: the next train takes at most 3
- 25 Dec 16:53 train 0.2.670 landed on main: tasks 0859d, 0852g, 0866c (a09b87f)
- 25 Dec 17:25 train 0.2.671 landed on main: tasks 0856b, 0860b, 0857e, 0852l, 0852d, 0852i (18c4fda)
- 25 Dec 17:26 task 0858b sent back: a conflict with main in fresing_render/blender/lifting_zones.py, fresing_render/blender/props.py, fresing_render/blender/ui_setup.py – merge main into your branch, push, queue again
- 25 Dec 17:46 train 0.2.672 landed on main: tasks 0842b, 0834h, 0852f, 0866g, 0877a (44a9519)
- 25 Dec 17:47 task 0880a sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 25 Dec 17:47 task 0856e sent back: a conflict with main in docs/guide/030-learn.md, fresing_render/blender/tour_sets/crane.py, fresing_render/blender/ui_motion.py – merge main into your branch, push, queue again
- 25 Dec 18:20 train 0.2.673 (tasks 0639c, 0859c, 0859g, 0873a) red in run 51817468240 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field): looks like main or the test, not the tasks (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field failed with task(s) 0852g, 0856b, 0857e, 0859b, 0859d, 0859e on board too) – tasks 0639c, 0859c, 0859g, 0873a wait again in front
- 25 Dec 18:51 train 0.2.673 (tasks 0639c, 0859c, 0859g, 0873a, 0862b, 0859h) red in run 51821683965 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 3
- 25 Dec 19:40 train 0.2.673 (tasks 0639c, 0859c, 0859g) red in run 51826230128 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 1
- 25 Dec 20:19 train 0.2.673 landed on main: tasks 0639c (1023cdc)
- 25 Dec 20:41 train 0.2.674 landed on main: tasks 0859c, 0859g, 0873a, 0862b, 0859h, 0843a (4bc5b4a)
- 25 Dec 20:42 task 0834b sent back: a conflict with main in fresing_render/blender/maker_cranes.py, fresing_render/blender/place.py – merge main into your branch, push, queue again
- 25 Dec 20:42 task 0846e sent back: a conflict with main in tests/test_workspaces_independent.py – merge main into your branch, push, queue again
- 25 Dec 20:42 task 0847b sent back: a conflict with main in fresing_render/core/drive_car.py, tools/guide_screens.py – merge main into your branch, push, queue again
- 25 Dec 21:14 train 0.2.675 landed on main: tasks 0868b, 0858g, 0835f (d19b68c)
- 25 Dec 21:19 task 0847g sent back: a conflict with main in tests/test_tour_clash.py – merge main into your branch, push, queue again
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
