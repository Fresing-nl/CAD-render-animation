# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0858b · claude/funny-mccarthy-1nwp28 · 78208ef20eb45913c945d12433cca468b4bb32e9 · run 51871654051 · queued 26 Dec 02:11
task 0895c · claude/funny-archimedes-z1bhcm · e3a96d48552b095d4cda094c278c339686a6f068 · run 51859147649 · queued 26 Dec 03:04
task 0851e · claude/practical-mendel-cc45yt · d3bb12edd5f9219285f0532c4acb28c36704aca6 · run 51801038426 · queued 26 Dec 04:24
task 0807e · claude/optimistic-pasteur-sgz4aj · e960b5d4d279a8610c07fc515c943772b7e41d7b · run 51884875317 · queued 26 Dec 04:28
task 0904b · claude/ecstatic-turing-oohwwa · 33f34fdaae41b1f83f6bfd448b631e3961418df3 · run 51878775894 · no version · queued 26 Dec 04:43
task 0906a · claude/happy-darwin-0kbajp · 5790a195183384065361d047b26d7c4f245e0e57 · run 51879065813 · no version · queued 26 Dec 04:44
task 0912 · claude/zealous-tesla-4qt80v · 0a3687c589c62697436e1ee1cb67eccafeb56bce · run 51886207258 · no version · queued 26 Dec 04:52
task 0880a · claude/festive-wright-2sq5mi · 4ac686b065d96e011323373b6dd26a3c4ebe0941 · run 51889739046 · no version · queued 26 Dec 05:21
task 0856e · claude/gracious-cerf-kczixn · 119013771bba8547eb533a546faeb3d60c19c4f1 · run 51891624280 · queued 26 Dec 05:24
task 0803c · claude/sweet-brown-1tu4xw · 92435406510bdc266f808111291da991da45ca9b · run 51893631144 · queued 26 Dec 05:44

## Left the train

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
- 26 Dec 02:56 train 0.2.682 landed on main: tasks 0844a, 0847b, 0834b, 0870b, 0846e, 0847g (5e7651b)
- 26 Dec 03:12 task 0807e sent back: a conflict with main in tests/test_tour_clash.py – merge main into your branch, push, queue again
- 26 Dec 03:41 train 0.2.683 landed on main: tasks 0835k, 0909 (b9109f4)
- 26 Dec 04:41 train no version landed on main: tasks 0904a (efc58b8)
- 26 Dec 04:56 task 0854c sent back: the lists every task writes again: tests/data/steps_0585g/dump.json.gz: crane / A film from saved scenes / step 2 (CAMERA): step box lost the row "[\"L/box/row\", \"menu\", [\"FRESING_MT_ready_made\"], {\"icon\": \"CAMERA_DATA\", \"t…; tests/data/steps_0585g/dump.json.gz: crane / A film from saved scenes / step 2 (CAMERA): step box has a row nobody's change explains: "[\"L/box/row\", \"popover\", [\"FRESING_PT_camera_tiles\"], {\"icon\": \"CAMERA_DATA\"…
- 26 Dec 05:44 task 0883a sent back: train 0.2.684 (tasks 0883a) red in run 51893853399 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target, Linux - test suite 72 stopped at its 15 minutes twice) – fix, push, wait for green, queue again
- 26 Dec 06:18 train 0.2.684 (tasks 0858b, 0895c, 0851e, 0807e, 0904b, 0906a) red in run 51899051516 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target): looks like main or the test, not the tasks (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target failed with task(s) 0883a on board too) – tasks 0858b, 0895c, 0851e, 0807e, 0904b, 0906a wait again in front
