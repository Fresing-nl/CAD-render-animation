# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0852o · claude/quirky-ritchie-jwvkw5 · ddaadec5e5fd099a892a212dc5b30c87bd5fb210 · run 51960167050 · queued 26 Dec 15:33
task 0878b · claude/fervent-curie-xoiw3e · 396acbc75b5d154f32c92d710cab6defef1a0df2 · run 51956960721 · queued 26 Dec 15:35

## On the train

train 0.2.688 · train/0.2.688 · a2d64070b05591e01d4d05506728eeeadd0e5975 · tasks 0857c, 0883i, 0844b, 0856d · started 26 Dec 15:25 · re-runs 1
task 0857c · claude/keen-goodall-9s6vde · 52791eb55cfa5a49346ace324c69c640010a3371 · run 51954748834 · queued 26 Dec 15:03
task 0883i · claude/tender-cori-ymozxx · 1ea542d7c37b5dcac72150945519d890e43c23db · run 51825598373 · queued 26 Dec 15:04
task 0844b · claude/amazing-cannon-99k2q8 · 955d3b96b2e3c0634191e1409cfb655402d095f0 · run 51955233131 · queued 26 Dec 15:19
task 0856d · claude/charming-cerf-mrh3gg · 3a542e1f5a4101dae965896d66eb102304d9830e · run 51955576745 · queued 26 Dec 15:23

## Left the train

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
- 26 Dec 14:32 train 0.2.685 landed on main: tasks 0883a, 0904b, 0906a, 0851e, 0858b, 0807e (b199a76)
- 26 Dec 14:35 task 0847e waits for the next train: a conflict with task(s) 0803c, 0895c in fresing_render/blender/web3d_drawn.py, which are not on main yet
- 26 Dec 14:35 task 0914 waits for the next train: a conflict with task(s) 0803c, 0895c in tests/test_merge_train.py, which are not on main yet
- 26 Dec 15:05 train 0.2.686 landed on main: tasks 0803c, 0895c (093fb96)
- 26 Dec 15:06 task 0847e sent back: a conflict with main in fresing_render/blender/web3d_drawn.py – merge main into your branch, push, queue again
- 26 Dec 15:06 task 0914 sent back: a conflict with main in tests/test_merge_train.py – merge main into your branch, push, queue again
- 26 Dec 15:06 task 0859i sent back: a conflict with main in fresing_render/pccheck/lines/scene.py – merge main into your branch, push, queue again
- 26 Dec 15:24 train 0.2.687 landed on main: tasks 0854c, 0883e, 0890a (843060d)
- 26 Dec 15:25 task 0857g sent back: a conflict with main in fresing_render/blender/props.py, fresing_render/blender/reimport.py, fresing_render/blender/ui_setup.py – merge main into your branch, push, queue again
