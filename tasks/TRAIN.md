# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0868b · claude/beautiful-volta-u51gl6 · ad4da92336cfc630d0bf0c22c5536b0f5c84790b · run 51682430079 · queued 25 Dec 01:30
task 0858g · claude/pensive-meitner-ymkqn6 · f16b4dc2599c91fd63017143401f6f1d24713949 · run 51689062276 · queued 25 Dec 01:31
task 0834b · claude/zealous-carson-z8jofg · 3c6384b38da1f5aa540835a022c11072bfcc2b08 · run 51690067007 · queued 25 Dec 01:32
task 0846e · claude/funny-babbage-tgwvwd · 210d70e860cfeafe49f28f5debdd24f23ff914b6 · run 51690062325 · queued 25 Dec 01:36
task 0835f · claude/friendly-cray-gwfpb4 · 4b51dcb07f542895c80837aaf12d9af2a8f2db74 · run 51689302647 · queued 25 Dec 01:39
task 0847b · claude/admiring-rubin-kjec77 · 915389bc91e69bc3b1d2dee77ecc2d27e1a50274 · run 51691139652 · queued 25 Dec 01:45
task 0866d · claude/sweet-hamilton-u4z2e6 · e85f5efd15a047ab357e08d1c800c5a7dcd750f2 · run 51692437802 · queued 25 Dec 01:56
task 0861b · claude/peaceful-ptolemy-3kq2eg · d47747b74553fcb462fc1f5393ba82d7f173a3b4 · run 51695208980 · queued 25 Dec 02:05
task 0840c · claude/beautiful-ramanujan-ypzk3m · 676c2b1c28b8d4a7a2541167579c5e5fb0dfad6c · run 51698318727 · queued 25 Dec 02:22
task 0847g · claude/zen-maxwell-q59zfg · 9e8e803e1bcbaa4e5370df2278e5bf66685ea58a · run 51699233925 · queued 25 Dec 02:26
task 0870b · claude/relaxed-planck-5qsglf · 6d6c73dad0cbea6c6b6de9390dbee9c91517081d · run 51700392550 · queued 25 Dec 02:40
task 0852n · claude/epic-feynman-b3s55x · ecf4881d2451e7e3663be465068645a8d3af08f3 · run 51697075173 · queued 25 Dec 02:41
task 0807e · claude/optimistic-pasteur-sgz4aj · d908afb7df75ef471a49c5fa8c9dadc3035e3467 · run 51706945390 · queued 25 Dec 03:21
task 0877b · claude/compassionate-ride-oj6fu0 · 0f0fcbd9c90d0c640b6f056a6b5732c07d0ff623 · run 51715746033 · no version · queued 25 Dec 04:57
task 0881a · claude/dreamy-heisenberg-op5nez · 5e17c13506a77f1248a9794bee29daea80ad9f4f · run 51764166716 · queued 25 Dec 11:02
task 0881b · claude/fervent-mccarthy-9j45ds · 625f93c02b1863bfb8ce73ed8eb587849ff9430d · run 51765147529 · queued 25 Dec 11:13
task 0881d · claude/hopeful-mayer-gqrrnn · cd670ef00e8c99ac5c2ebab6796518be9fccf6d1 · run 51764473965 · queued 25 Dec 11:18
task 0881c · claude/clever-heisenberg-v9p1a3 · 33341628d55920427d2467cbf6b761846f956258 · run 51770771992 · queued 25 Dec 11:47
task 0854c · claude/pensive-noether-firbaz · bd0f14696c3c1a329e9f454fc3925f5e1a9f8baf · run 51775236435 · queued 25 Dec 12:35
task 0875b · claude/exciting-brown-z7yfb1 · eddc8bf2f3b92069f4995e73b99451bbcc369c67 · run 51784502884 · queued 25 Dec 14:16
task 0836d1 · claude/dreamy-pasteur-ejw2ug · 7b1f13ba611b2ba8968fe05a911c936e1e4aa76e · run 51799903438 · queued 25 Dec 15:47
task 0859e · claude/trusting-ride-75jitb · aa127d9e4a216698ec0f621534bcd18be83b30b5 · run 51803202607 · no version · queued 25 Dec 16:41
task 0884b · claude/sleepy-euler-7igbbb · 47d1aa194c4d919cb41a617d3f7a317a04d87972 · run 51807243986 · no version · queued 25 Dec 17:11
task 0878a · claude/sleepy-newton-m22how · 796b8f42049dfc6fef3dd08706da7d7999e23470 · run 51786457071 · queued 25 Dec 18:00
task 0858b · claude/funny-mccarthy-1nwp28 · 021b66dfbe7dd66d4ef1d3c5dc98af360ec21ecf · run 51821078147 · queued 25 Dec 18:45
task 0852h · claude/adoring-brahmagupta-47tcel · 33a7b486277150d66a39c8bd0486b10792dbb2eb · run 51770309120 · queued 25 Dec 19:01
task 0880a · claude/festive-wright-2sq5mi · 30ba553948a10d1c70bec674d537b25597590197 · run 51823922596 · no version · queued 25 Dec 19:08
task 0856e · claude/gracious-cerf-kczixn · 3bf598418ed1af6b14431843315b75192ed5d1f9 · run 51825697524 · queued 25 Dec 19:27
task 0856g · claude/zealous-archimedes-jpfliz · 33efa90baccf672c39068dda46cd0af08aeeec47 · run 51826572565 · queued 25 Dec 19:32
task 0902 · claude/amazing-franklin-s3dnbz · d34db16ce1c379645d8aee65b78ca0cd616d23e4 · run 51832406615 · no version · queued 25 Dec 20:31

## On the train

train 0.2.674 · train/0.2.674 · be5b94f5c435e9c66b1c4b52a43d7785b3a74026 · tasks 0859c, 0859g, 0873a, 0862b, 0859h, 0843a · started 25 Dec 20:21
task 0859c · claude/wonderful-goldberg-30fi66 · 632ecb0e4f3931658cd032e2c77dfbce3300dd4b · run 51684268545 · no version · queued 25 Dec 00:07
task 0859g · claude/keen-lovelace-h6t945 · 9c42c4b7911311ba9c95ec7d772cccca8fb08dca · run 51827097657 · no version · queued 25 Dec 00:14
task 0873a · claude/blissful-galileo-iauq7y · 7a9f04a0314492ca6dbfbe8dc85355c1c5105c16 · run 51682404611 · queued 25 Dec 00:30
task 0862b · claude/jolly-ride-zmcm7u · 855447a6b1f18812faeb01f3d2cc946ccb668a4f · run 51683411789 · queued 25 Dec 01:01
task 0859h · claude/stoic-dijkstra-xz83ep · e787980877291268336d894b91d3a903b38ab69b · run 51685672999 · no version · queued 25 Dec 01:01
task 0843a · claude/bold-goodall-sp4vwm · 333eab376bffaeb21900837cc7993cc6534df576 · run 51686896605 · no version · queued 25 Dec 01:25

## Left the train

- 24 Dec 20:56 task 0861b sent back: a conflict with main in fresing_render/blender/copy.py, tests/test_find_in.py, tests/test_part_rows.py – merge main into your branch, push, queue again
- 24 Dec 20:56 task 0862b sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 24 Dec 21:29 train 0.2.666 landed on main: tasks 0880b, 0871, 0626a, 0863e (2260e2e)
- 24 Dec 21:30 task 0858g sent back: a conflict with main in fresing_render/blender/lifting_inhook.py, fresing_render/blender/lifting_wrap.py – merge main into your branch, push, queue again
- 24 Dec 21:30 task 0870b sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 24 Dec 22:11 train 0.2.667 landed on main: tasks 0819, 0879a, 0846d, 0866b (b6cc8f1)
- 24 Dec 22:50 train 0.2.668 landed on main: tasks 0875a, 0876b, 0866f, 0854d, 0866e, 0834e (b873316)
- 24 Dec 23:33 train 0.2.669 (tasks 0859b, 0876a, 0859e, 0859d, 0852g, 0866c) red in run 51673971643 (realapp:pccheck, tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 3
- 25 Dec 00:11 train 0.2.669 (tasks 0859b, 0876a, 0859e) red in run 51679854910 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 1
- 25 Dec 00:44 train 0.2.669 landed on main: tasks 0859b (23f6d03)
- 25 Dec 01:36 train 0.2.670 (tasks 0876a, 0859e, 0859d, 0852g, 0866c, 0856b) red in run 51689340305 (realapp:pccheck, tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 3
- 25 Dec 02:22 train no version (tasks 0876a, 0859e, 0859d) red in run 51696055044 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 1
- 25 Dec 02:47 train no version landed on main: tasks 0876a (e89b9a1)
- 25 Dec 03:26 train 0.2.670 (tasks 0859e, 0859d, 0852g, 0866c, 0856b, 0860b) red in run 51705055957 (realapp:pccheck, tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 3
- 25 Dec 04:01 train 0.2.670 (tasks 0859e, 0859d, 0852g) red in run 51710076033 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field), no single task named: the next train takes at most 1
- 25 Dec 04:32 task 0859e sent back: train no version (tasks 0859e) red in run 51714241142 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field) – fix, push, wait for green, queue again
- 25 Dec 05:07 train 0.2.670 (tasks 0859d, 0852g, 0866c, 0856b, 0860b, 0857e) red in run 51718346677 (realapp:pccheck, tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field): looks like main or the test, not the tasks (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field failed with task(s) 0859b, 0859e, 0876a on board too) – tasks 0859d, 0852g, 0866c, 0856b, 0860b, 0857e wait again in front, at most 3 on the next train
- 25 Dec 05:46 train 0.2.670 (tasks 0859d, 0852g, 0866c) red in run 51722928927 (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field): looks like main or the test, not the tasks (tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field failed with task(s) 0856b, 0857e, 0859b, 0859e, 0860b, 0876a on board too) – tasks 0859d, 0852g, 0866c wait again in front – NO NEW TRAIN until main has new code (the fix goes in by the claim path) or a step is started by hand
- 25 Dec 15:38 main has new code (fresing_render/blender/queue.py, fresing_render/pccheck/heavy.py, tests/test_parts_app.py): the train goes on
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
