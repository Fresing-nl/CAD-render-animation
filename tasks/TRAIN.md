# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0875a · claude/sleepy-sagan-rgbssv · 8b7d7526e0ab6cc5b0d0f60cd9b51efe0af7f68b · run 51638763639 · queued 24 Dec 19:21
task 0876b · claude/trusting-babbage-jk9uee · 3a8f908cb7bf171fac2e43b6fa4e7743e7037338 · run 51642592602 · queued 24 Dec 20:01
task 0866f · claude/cad-render-task-0866f-dp7dxl · aaded0c94ea5307129bb77371062666dafdad5d5 · run 51651009882 · no version · queued 24 Dec 20:42
task 0854d · claude/epic-dirac-coyjl6 · 4bc03ec5a2ba8ccb4f031084e53c021eaf62f0ce · run 51650822385 · queued 24 Dec 20:42
task 0866e · claude/practical-meitner-3lvdwb · 6b553e6d19382ce38de7a3eb14dc3b5418940de5 · run 51651837636 · no version · queued 24 Dec 20:49
task 0834e · claude/busy-darwin-x7j9eo · 541d40d2332473b684484bcfb6381f9d2f1a6789 · run 51656386922 · queued 24 Dec 21:23
task 0859b · claude/nice-cori-vdnre9 · 20b10ba07ac7e083f605c7288151e217cbfe2486 · run 51656197725 · queued 24 Dec 21:23
task 0876a · claude/affectionate-fermat-uj4pm3 · 03e3826dce8221960e1a4ab4b493f1bac34a3a2b · run 51655521186 · no version · queued 24 Dec 21:32
task 0859e · claude/trusting-ride-75jitb · 0f37a62253fd669d4883fe83695270a6217e939b · run 51654402798 · no version · queued 24 Dec 21:36
task 0859d · claude/gallant-lamport-jnn63w · 7bcda20abe885f204ae6ffc61918506524c2572c · run 51655360053 · no version · queued 24 Dec 21:38
task 0852g · claude/intelligent-johnson-esfys5 · 35b3f1df5233eb6c270d4ab8d72088f4af4e4c96 · run 51659009566 · queued 24 Dec 21:46
task 0866c · claude/stoic-dijkstra-6ia1tl · 5dbf8a0874e4e2521bae9e1ef908672335fe18e5 · run 51658619111 · queued 24 Dec 21:48
task 0856b · claude/brave-newton-wy99zo · 4bf2611df527311c84e3c8ee4d1a9f388482a0fe · run 51660525029 · queued 24 Dec 21:50
task 0860b · claude/peaceful-lovelace-b2va87 · faa2d143a59aea9753cfb6afe0314d75e1672f05 · run 51658550151 · queued 24 Dec 21:58
task 0857e · claude/pensive-babbage-093bhy · 8b13f503f9f71a141ca5ec6fabf8fb6ac75893ec · run 51663514755 · queued 24 Dec 22:11

## On the train

train 0.2.667 · train/0.2.667 · dfc8cce0999e9005b6df6978fa6907af26b742ff · tasks 0819, 0879a, 0846d, 0866b · started 24 Dec 21:30 · re-runs 1
task 0819 · claude/laughing-davinci-ytls42 · 64f89866ee5b771170c2ef38e7c9955432837fcc · run 51629602546 · queued 24 Dec 18:53
task 0879a · claude/stoic-noether-0tmvmx · 8a78d92b8cb866ae12fe2270e370876b15b11c9c · run 51631300670 · no version · queued 24 Dec 18:56
task 0846d · claude/hopeful-ritchie-1vqe8t · 2cd68c66da21d02bd70395b574e3d6527658c52b · run 51633035944 · queued 24 Dec 18:59
task 0866b · claude/relaxed-pasteur-170n72 · f62758664512c65d8929a06fa8b715de59682a8c · run 51635037241 · queued 24 Dec 19:09

## Left the train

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
- 24 Dec 06:05 train no version landed on main: tasks 0870c, 0859f (c4e7b83)
- 24 Dec 06:06 task 0856e sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 24 Dec 06:06 task 0871 sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 24 Dec 06:30 train 0.2.662 landed on main: tasks 0852j, 0868a (4224354)
- 24 Dec 17:33 train 0.2.663 (tasks 0868b, 0834c) red in run 51619280369 (realapp:locations, tools/ui_test_locations.py), no single task named: the next train takes at most 1
- 24 Dec 18:34 task 0868b sent back: train 0.2.663 (tasks 0868b) red in run 51627219437 (realapp:locations, tools/ui_test_locations.py) – fix, push, wait for green, queue again
- 24 Dec 18:39 task 0856e waits for the next train: a conflict with task(s) 0834c, 0833e in fresing_render/blender/lifting_path.py, which are not on main yet
- 24 Dec 19:22 train 0.2.663 (tasks 0834c, 0833e, 0847c, 0854b, 0866a) red in run 51636775886 (realapp:liftdrawing), no single task named: the next train takes at most 2
- 24 Dec 19:51 train 0.2.663 landed on main: tasks 0834c, 0833e (47367d4)
- 24 Dec 19:52 task 0856e sent back: a conflict with main in fresing_render/blender/lifting_path.py – merge main into your branch, push, queue again
- 24 Dec 19:52 task 0880a sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 24 Dec 20:19 train 0.2.664 landed on main: tasks 0847c, 0854b, 0866a, 0836b (5862a1b)
- 24 Dec 20:21 task 0873a sent back: a conflict with main in fresing_render/blender/maker_terrain.py – merge main into your branch, push, queue again
- 24 Dec 20:52 train 0.2.665 landed on main: tasks 0825a, 0880c, 0860g, 0841, 0857f (e24cead)
- 24 Dec 20:56 task 0861b sent back: a conflict with main in fresing_render/blender/copy.py, tests/test_find_in.py, tests/test_part_rows.py – merge main into your branch, push, queue again
- 24 Dec 20:56 task 0862b sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 24 Dec 21:29 train 0.2.666 landed on main: tasks 0880b, 0871, 0626a, 0863e (2260e2e)
- 24 Dec 21:30 task 0858g sent back: a conflict with main in fresing_render/blender/lifting_inhook.py, fresing_render/blender/lifting_wrap.py – merge main into your branch, push, queue again
- 24 Dec 21:30 task 0870b sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
