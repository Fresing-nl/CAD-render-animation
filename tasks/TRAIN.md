# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0833c · claude/determined-fermat-ekp7yq · bc70052a0c833396c7454ba5bc8347f0509174c0 · run 51194541548 · queued 23 Dec 00:45
task 0835e · claude/amazing-volta-9kwmdj · 9d98d4e013042966580e82c1eed433541fb2de58 · run 51194964814 · queued 23 Dec 00:47
task 0839a · claude/kind-mayer-k0a9hz · c425ffbba7ab34d3e3a0e3954470609cf694c6c2 · run 51195346497 · no version · queued 23 Dec 00:49
task 0832 · claude/fervent-ride-xln2u9 · 4f957f7747fc77c0a1e81b86352d7aa436bd6d11 · run 51195766107 · no version · queued 23 Dec 00:51
task 0813 · claude/exciting-pasteur-l57zkh · 1d59caba34212d8560a02f50b218620b52e7ff27 · run 51103975982 · queued 23 Dec 00:52
task 0834g · claude/gallant-allen-ys9pj6 · 8436190d49700761c0202c71ffc4d7dcab4b5509 · run 51194209994 · queued 23 Dec 00:53
task 0835i · claude/loving-heisenberg-aqrylf · 1478cf46939825f1e3b5f16cf4afb442eae166f3 · run 51197486934 · queued 23 Dec 00:58
task 0851d · claude/dazzling-edison-03211j · bdb07059caca9bcfaf8a9c42d8d9e00f3b3a124f · run 51200319396 · queued 23 Dec 00:59
task 0805 · claude/sweet-brown-s71x0m · 78910f62d57f9ca01df90e24421e739eee2475b1 · run 51198193134 · queued 23 Dec 00:59
task 0833a · claude/quirky-gauss-s7s2bc · 33ff41550d902c1bf88d80027f3eec50e9d41418 · run 51196513959 · queued 23 Dec 01:01
task 0852a · claude/gracious-mccarthy-8v7htt · 686a81ca080e9808ae019db9670c4a9515baa6ac · run 51202948598 · queued 23 Dec 01:13
task 0840a · claude/clever-turing-yxjhh0 · 1a8a709a3d13b2093d8cd9aeb4da3c0fb23266b1 · run 51202488008 · no version · queued 23 Dec 01:19
task 0842a · claude/tender-mayer-go85w7 · 0efef0c237461ff8166fba39e304826dcabc33e3 · run 51202405222 · no version · queued 23 Dec 01:21
task 0834a · claude/busy-knuth-p2ejw5 · f3642c93d8e11ebe6274990025d83946657fd93b · run 51197269305 · queued 23 Dec 01:21

## On the train

train 0.2.643 · train/0.2.643 · f248610cce975a9eefcd841a0fe2f9c8258cdbdd · tasks 0820b, 0835j, 0835h, 0835g, 0838a, 0845a · started 23 Dec 01:03
task 0820b · claude/optimistic-hawking-172ocz · 5c90bf3e6c5f0278e16eb8ce12e9cb1b07536d65 · run 51186471655 · queued 23 Dec 00:15
task 0835j · claude/relaxed-ritchie-o2k7ge · 741947fd320c88f07c1b5116fa8a8fc16005012a · run 51192412418 · no version · queued 23 Dec 00:19
task 0835h · claude/friendly-bardeen-gz2606 · fb3574acff5f9a4c899e679ea0be8d985f387af1 · run 51193319238 · queued 23 Dec 00:29
task 0835g · claude/trusting-galileo-3n9h0k · 6ebadcad6aeffdbe1df834c8d18d29b81ed798bf · run 51194177516 · queued 23 Dec 00:33
task 0838a · claude/sleepy-planck-4x2zkw · f02af411f64e288bd423eba7cccc6ef644d993bf · run 51192645493 · no version · queued 23 Dec 00:37
task 0845a · claude/peaceful-dijkstra-hqdaxs · dae97b12c0c5127a615d7854f04055abc1c21b55 · run 51194261856 · queued 23 Dec 00:42

## Left the train

- 22 Dec 09:15 task 0791 sent back: a conflict with main in .github/workflows/tests.yml – merge main into your branch, push, queue again
- 22 Dec 09:15 task 0779 sent back: a conflict with main in CLAUDE.md, tests/test_client_view_frozen.py – merge main into your branch, push, queue again
- 22 Dec 09:38 train 0.2.625 landed on main: tasks 0735, 0625d, 0748, 0638 (160ce35)
- 22 Dec 10:07 task 0797 sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 22 Dec 10:07 task 0798 sent back: a conflict with main in tests/data/compat/fields.json – merge main into your branch, push, queue again
- 22 Dec 10:31 train 0.2.626 red in run 51018481613 (no test named in the logs), no single task named: the next train takes at most 2
- 22 Dec 10:47 train 0.2.626 landed on main: tasks 0630b, 0812 (22d514a)
- 22 Dec 11:12 train 0.2.627 red in run 51026699515 (no test named in the logs), no single task named: the next train takes at most 2
- 22 Dec 11:55 train 0.2.627 landed on main: tasks 0657d, 0809 (6c904b6)
- 22 Dec 12:14 train 0.2.628 landed on main: tasks 0811, 0810, 0807a (bdf22d9)
- 22 Dec 14:11 train 0.2.629 landed on main: tasks 0797, 0814 (0794792)
- 22 Dec 14:12 task 0791 sent back: a conflict with main in CLAUDE.md – merge main into your branch, push, queue again
- 22 Dec 14:40 task 0624d sent back: train 0.2.630 red in run 51067886419 (its logs could not be read: gh api repos/Fresing-nl/CAD-render-animation/actions/jobs/157690606809/logs: the response contains terminal escape sequences; pass --allow-escape-sequences to o) – fix, push, wait for green, queue again
- 22 Dec 14:56 train 0.2.630 landed on main: tasks 0816 (b71060b)
- 22 Dec 15:15 train 0.2.631 landed on main: tasks 0629c, 0779 (69a8567)
- 22 Dec 15:30 train 0.2.632 landed on main: tasks 0817 (042283c)
- 22 Dec 15:52 train 0.2.633 landed on main: tasks 0624d (17b7b37)
- 22 Dec 16:08 train 0.2.634 landed on main: tasks 0791 (8d38d26)
- 22 Dec 16:48 train 0.2.635 landed on main: tasks 0822 (6a617e9)
- 22 Dec 17:06 train no version landed on main: tasks 0823 (0d934e2)
- 22 Dec 17:07 task 0780 sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/SEARCH-WORDS.md) – wait for that run, then queue again
- 22 Dec 17:32 train 0.2.636 landed on main: tasks 0780 (593c333)
- 22 Dec 19:28 train 0.2.637 landed on main: tasks 0821 (c099df4)
- 22 Dec 22:03 task 0813 sent back: train 0.2.638 red in run 51164446509 (realapp:crashstart) – fix, push, wait for green, queue again
- 22 Dec 22:25 train 0.2.638 landed on main: tasks 0732, 0824 (b3d5e7f)
- 22 Dec 22:37 train 0.2.639 landed on main: tasks 0798 (23da5e3)
- 22 Dec 23:03 train 0.2.640 landed on main: tasks 0736 (47be2e0)
- 22 Dec 23:32 train no version landed on main: tasks 0770 (996be54)
- 22 Dec 23:58 train 0.2.641 landed on main: tasks 0815 (75dd3f4)
- 23 Dec 00:50 train 0.2.642 landed on main: tasks 0835c, 0835b, 0835a, 0803a, 0834d (f1689bd)
