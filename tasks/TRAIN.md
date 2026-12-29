# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0899a · claude/0899a-run · b542442ebc407741b4c52ae9642f981abc3ebb43 · run 52598005205 · no version · queued 29 Dec 21:24
task 0858e · claude/stoic-turing-ym5rks · ba130981f2a97f9e65a76f0a5fda162d765c689b · run 52594632466 · queued 29 Dec 21:29
task 0890d · claude/upbeat-darwin-3dnu2z · 0be0a9f31bfd0900f6777689c103aba3ea848166 · run 52600290183 · queued 29 Dec 21:34
task 0884m · claude/quirky-volta-nyq4k4 · 7d3272dd03cd0dc22df7036f4acbac29e8e54679 · run 52595013110 · queued 29 Dec 21:34
task 0825b · claude/bold-pasteur-xwoeet · b1370d0c5e1623ec27b4d9069c4f3481d345efe1 · run 52601176588 · queued 29 Dec 22:03
task 0966 · task/0966-stop-per-server · 7f43d834a40316f105104a587866299b838d0679 · run 52598071237 · queued 29 Dec 22:06
task 0971 · task/0971-film-stamp-the-rest · 4b97b7dc83ce1f72bb02babd247b760291e8127c · run 52588228681 · queued 29 Dec 22:07
task 0985 · task/0985-joints-say-it · f354deb690d633df67fad1a4ea230fd6086fca3d · run 52598290853 · queued 29 Dec 22:08
task 0629e · claude/zealous-lovelace-6tem3w · f5028b93297521f0a1ddee117383c07aae42161b · run 52601869098 · queued 29 Dec 22:09
task 0893d · claude/keen-gauss-cwfjim · 302deb437681528556aeebe1a6315abe1b46dd2d · run 52602732478 · queued 29 Dec 22:23
task 0925 · claude/eager-edison-kjqjri · a3930b78b988c52efd27e9d09c1d0564223b0948 · run 52601816421 · queued 29 Dec 22:39
task 0905d1 · claude/hopeful-edison-hgd7n3 · 3956a8410fda272f2b6a038188534514152c91f4 · run 52604612232 · queued 29 Dec 22:41
task 0891b · claude/blissful-goodall-75q6rt · 26c469bf878b3eaf60161ea1f36263670a8c4256 · run 52606716328 · no version · queued 29 Dec 22:52
task 0983 · claude/pensive-bohr-htymfd · 14982f9dd5af7f44dadff791eb22e9bf0536b100 · run 52608010354 · queued 29 Dec 22:53
task 0949b · claude/ecstatic-meitner-fzll8g · f2efd49a114ef9d591007cd603e69c0cc4b1be15 · run 52608124813 · queued 29 Dec 23:03
task 0838c · claude/optimistic-dirac-nyyi2f · 9ba6ff2c20b7b2bd7bb3d9fdb75aad137e4ee57d · run 52603002780 · queued 29 Dec 23:05
task 0855a · claude/blissful-faraday-p2qj9g · 6bcc5bc266ad54efa92b2d0e106d00fcad697b51 · run 52603921716 · queued 29 Dec 23:12
task 0979 · task/0979-vehicle-faults · f252ea5c20878f561128fbedc4b864b28638f349 · run 52599075467 · queued 29 Dec 23:33
task 0994c · task/0994cd-notice · f61e90f5cadc04f92dbbe33dab5567f77a11062e · run 52612245439 · no version · queued 29 Dec 23:34
task 0994e · task/0994ef-notice · 43946686761d59297168215c7b59d5b13790d8a5 · run 52612252855 · no version · queued 29 Dec 23:34
task 0994g · task/0994gh-notice · 45e7b83f3abd94d54f357d0018a35281689d3f93 · run 52612461804 · no version · queued 29 Dec 23:35
task 0989 · task/0989-places-three · 1d93c5a0267575f383337995f7b898610c441c4a · run 52616098148 · queued 29 Dec 23:47
task 1000b · task/1000b-parts-list-counts · 04e3a94be816dc7df0980ab430c3372a4f90fae7 · run 52618843917 · queued 29 Dec 23:48
task 1000c · task/1000c-what-the-customer-gets · 794f883748c4200987e1e2ea334629d05bb95bec · run 52618614568 · queued 29 Dec 23:48
task 0999b · claude/affectionate-franklin-ifbdcm · 30d11f12733b75685fcf3886f4c82deb9ceebe6c · run 52611822480 · queued 29 Dec 23:48
task 0888d · claude/affectionate-franklin-0agikk · 8abc1dea2014fbf8d25bd4832b39c1e13f9b1696 · run 52618794759 · queued 29 Dec 23:54
task 0990a · claude/nice-ritchie-6jqam1 · 9cee954959b5c24d96054fecee607c62ec2d9f18 · run 52627876007 · queued 29 Dec 23:55

## On the train

train 0.2.727 · train/0.2.727 · 48af6dcd656b0c9ff8fc7b873e85d2142d5d3c29 · tasks 0987a, 0984b, 0862c · started 29 Dec 23:31 · re-runs 1
task 0987a · task/0987a-what-one-hands-out · d9fad9ca8a7bbaad019b948b624bbe91e92f1ab3 · run 52592519832 · queued 29 Dec 20:54
task 0984b · task/0984b-milling-reading · aaae66764f803b28b1931fca10d252450b963c24 · run 52589429863 · queued 29 Dec 20:55
task 0862c · claude/peaceful-keller-y7jjsh · 98bc3293d13526e27d80b1bc2eaadc1e0ad089b6 · run 52593185508 · queued 29 Dec 21:09

## Left the train

- 29 Dec 00:49 train 0.2.708 landed on main: tasks 0893a (ed13a9b)
- 29 Dec 00:55 task 0905b sent back: a conflict with main in fresing_render/blender/ui_vehicles.py – merge main into your branch, push, queue again
- 29 Dec 02:59 train 0.2.709 landed on main: tasks 0852m, 0842c (3bc4fe7)
- 29 Dec 04:19 train 0.2.710 landed on main: tasks 0929 (e8126dd)
- 29 Dec 04:21 task 0905b waits for the next train: a conflict with task(s) 0936, 0931, 0890b, 0894b, 0934 in fresing_render/blender/vehicles.py, fresing_render/core/vehicles/page.py, which are not on main yet
- 29 Dec 04:51 train 0.2.711 landed on main: tasks 0936, 0931, 0890b, 0894b, 0934 (472cfbc)
- 29 Dec 04:53 task 0905b sent back: a conflict with main in fresing_render/blender/vehicles.py, fresing_render/core/vehicles/page.py – merge main into your branch, push, queue again
- 29 Dec 04:53 task 0870d sent back: a conflict with main in tools/ci_layout.py – merge main into your branch, push, queue again
- 29 Dec 04:53 task 0944 waits for the next train: a conflict with task(s) 0935, 0943 in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md, which are not on main yet
- 29 Dec 05:27 train 0.2.712 landed on main: tasks 0935, 0943, 0937 (8f5c90b)
- 29 Dec 05:29 task 0944 sent back: a conflict with main in docs/COMPANY-USE.md, fresing_render/licenses/COMPANY-USE.md – merge main into your branch, push, queue again
- 29 Dec 05:47 train 0.2.713 landed on main: tasks 0883m (4a96629)
- 29 Dec 08:55 train 0.2.714 landed on main: tasks 0951 (93b79fe)
- 29 Dec 09:59 train 0.2.715 landed on main: tasks 0939, 0930a, 0946 (cd1876a)
- 29 Dec 10:38 train 0.2.716 landed on main: tasks 0944, 0870d, 0905b, 0953 (5afa91c)
- 29 Dec 11:52 task 0945 sent back: tests/test_render_server_0945.py::test_the_steps_that_make_a_film_longer_are_known fails on main with this task alone, and passes on main without it «AssertionError: assert {'cable_lift....le_combos.py'} == {'drive.py', ...le_combos.py'}» (train 0.2.717, run 52493645103, search 52504366394) – merge main into your branch, fix, push, wait for green, queue again
- 29 Dec 11:52 train 0.2.717: tasks 0930b wait again in front, together
- 29 Dec 12:33 train 0.2.717 landed on main: tasks 0930b, 0969, 0938, 0963, 0957, 0964 (68757d2)
- 29 Dec 12:53 train 0.2.718 landed on main: tasks 0965, 0888b, 0968, 0960, 0956, 0945 (71b28ab)
- 29 Dec 12:54 task 0952 sent back: a conflict with main in fresing_render/server/farm.py – merge main into your branch, push, queue again
- 29 Dec 13:14 train 0.2.719 landed on main: tasks 0962 (600ed4a)
- 29 Dec 17:35 train 0.2.720 landed on main: tasks 0967 (37cacb2)
- 29 Dec 17:59 train 0.2.721 landed on main: tasks 0961, 0948, 0947 (fe19af2)
- 29 Dec 18:54 train 0.2.722 landed on main: tasks 0952 (27ae44f)
- 29 Dec 19:34 train 0.2.723 landed on main: tasks 0949a (329765a)
- 29 Dec 20:03 train 0.2.724 landed on main: tasks 0972, 0974, 0980, 0978a, 0978b, 0928 (0a8cfa2)
- 29 Dec 20:06 task 0966 sent back: a conflict with main in fresing_render/server/sender.py – merge main into your branch, push, queue again
- 29 Dec 20:48 train 0.2.725 landed on main: tasks 0978d, 0920, 0978c (91f13c2)
- 29 Dec 21:55 train 0.2.726 landed on main: tasks 0981, 0984a, 0973 (8ecd996)
- 29 Dec 23:30 train 0.2.727 (tasks 0987a, 0984b, 0862c, 0899a, 0858e, 0890d) red in run 52613608700 (tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target), no single task named: the next train takes at most 3
