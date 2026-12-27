# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0859i · claude/loving-carson-lx2ah1 · 928ae8658845f469607e78ac6994e1b86892c110 · run 52175781469 · queued 27 Dec 23:11
task 0626b · claude/gifted-keller-ezlbrc · da329bf53a1d6d41b60f77d01a3a2ce16a1619eb · run 52176990959 · queued 27 Dec 23:13
task 0857g · claude/inspiring-meitner-i1z19w · 2bd5b1544586110985032edb9c558d4e39c9e032 · run 52176476710 · queued 27 Dec 23:15

## On the train

train 0.2.695 · train/0.2.695 · 0da363d2036c627a0d7ef4f4b005bd7448be2753 · tasks 0854e · started 27 Dec 22:54 · re-runs 1
task 0854e · claude/awesome-darwin-53j6vm · 3b824f0202cccad05fd153c4e050fbc29e2a827d · run 52175208690 · queued 27 Dec 22:53

## Left the train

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
- 26 Dec 19:20 train 0.2.691 landed on main: tasks 0914, 0917, 0916b, 0833b, 0915 (b3c8bc1)
- 26 Dec 19:22 task 0874 sent back: a conflict with main in fresing_render/pccheck/lines/motion.py – merge main into your branch, push, queue again
- 26 Dec 19:22 task 0626b sent back: a conflict with main in tests/test_tour.py – merge main into your branch, push, queue again
- 26 Dec 19:22 task 0857g sent back: a conflict with main in tests/test_tour.py – merge main into your branch, push, queue again
- 26 Dec 19:42 train 0.2.692 landed on main: tasks 0831a, 0856f, 0833d (56bcae8)
- 26 Dec 20:10 train 0.2.693 landed on main: tasks 0916a (6202fb3)
- 26 Dec 20:21 main red in run 51995048644 after a re-run (fresing_render/__init__.py, fresing_render/blender/registry.py, fresing_render/blender/vehicle_crane.py, fresing_render/core/vehicles/__init__.py, fresing_render/core/vehicles/forklifts.py): no new train until main is green – the fix goes in by the claim path
- 27 Dec 22:08 main green again (green, run 52169850100): the train goes on
- 27 Dec 22:08 the train (tasks 0869b, 0854e, 0858d, 0922a) could not be written: 0854e alone is the cause; the other 3 ride
- 27 Dec 22:08 task 0854e sent back: with this task alone on main tests/data/steps_0585g/dump.json.gz could not be written «crane / Fly over, focus pull, follow / step 1 (CAMERA_MOVE): step box has a row nobody's change explains: "[\"L\", \"operator\", [\"fresing.more_rows\"], {\"icon\": \"TRIA_UP\", \"text\": \"Mor…; crane / Fly over, focus pull, follow / step 2 (CAMERA_MOVE): step box has a row nobody's change explains: "[\"L\", \"operator\", [\"fresing.more_rows\"], {\"icon\": \"TRIA_UP\", \"text\": \"Mor… (and 2 more)» – merge main into your branch, write the list again (~/venv/bin/python tools/steps_dump_0585g.py --write), push, wait for green, queue again
- 27 Dec 22:44 train 0.2.694 landed on main: tasks 0869b, 0858d, 0922a (7df57d3)
