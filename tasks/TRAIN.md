# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0965 · claude/gracious-newton-zqdf1z · b76e630eebf3cc7520968f89bae04edcf39c1eb9 · run 52495362339 · queued 29 Dec 11:42
task 0888b · claude/nifty-wright-x9ghjh · 9d0dfe1cf03fb9ef4e3c32f2939876483f2ac4b3 · run 52494197800 · queued 29 Dec 11:42
task 0968 · claude/sweet-gates-jimogn · 4724a72c9e6698c75908eb56dff94d634a814f37 · run 52496318931 · queued 29 Dec 11:44
task 0960 · claude/funny-ramanujan-7isji0 · 197456d88377669d36f7cfa41684a241d571ccd8 · run 52496182840 · queued 29 Dec 11:51
task 0956 · claude/awesome-galileo-fha246 · 68c358baa8c1f9159cff5359dec4a7e4e9ffde62 · run 52499319181 · no version · queued 29 Dec 12:09
task 0945 · claude/nifty-hawking-5b6z8e · 492d129dab9f77e41c94173b5edce36db5f3092d · run 52500145224 · queued 29 Dec 12:18
task 0952 · claude/nifty-gates-0b97sh · 01f385f4b1ae78706f86ef8c758bb9f8150f9b3b · run 52500043022 · queued 29 Dec 12:24

## On the train

train 0.2.717 · train/0.2.717 · 3e42127d0286261680b9f2e9931a5fbab0fb15d7 · tasks 0930b, 0969, 0938, 0963, 0957, 0964 · started 29 Dec 11:54 · re-runs 1
task 0930b · claude/determined-ride-osupkt · 52e2473f195d53d435bf086b0ea694fc594d2e1e · run 52478883607 · queued 29 Dec 10:13
task 0969 · claude/inspiring-davinci-k04ybq · 6113a01e43c6715b1e11b24ca45befcded618874 · run 52484299142 · queued 29 Dec 10:46
task 0938 · claude/zealous-curie-95gio9 · b593ac4c8f826eca9be6d1a843958da8527fe993 · run 52483175032 · queued 29 Dec 10:49
task 0963 · claude/optimistic-meitner-ngq7ou · 997bce9d966331b2eb7b1c3f8fef7665eefa23f9 · run 52484321233 · queued 29 Dec 10:53
task 0957 · task/0957-parts-say-what-they-are · 1bbfae3c0888b1cc49b40aad6b44aece8891bbd6 · run 52477627029 · queued 29 Dec 10:59
task 0964 · task/0964-film-stamp-sees-more · 591ae9bbfee47425d12e614668592e187eac3716 · run 52481985644 · queued 29 Dec 11:00

## Left the train

- 28 Dec 13:35 task 0889c sent back: a conflict with main in fresing_render/blender/drive.py, tests/test_tour.py, tools/colour_inventory.py – merge main into your branch, push, queue again
- 28 Dec 13:35 task 0861c sent back: a conflict with main in tools/guide_screens.py – merge main into your branch, push, queue again
- 28 Dec 16:01 train 0.2.698 landed on main: tasks 0861c (1d06fa7)
- 28 Dec 16:37 train 0.2.699 landed on main: tasks 0857g (53c97e4)
- 28 Dec 17:53 train 0.2.700 landed on main: tasks 0656b (4357dc5)
- 28 Dec 18:08 train 0.2.701 landed on main: tasks 0859i (02f3b13)
- 28 Dec 18:32 train 0.2.702 landed on main: tasks 0803b (cc9587f)
- 28 Dec 18:53 train 0.2.703 landed on main: tasks 0889c, 0831b (673547d)
- 28 Dec 19:42 task 0836g sent back: a conflict with main in fresing_render/blender/vehicles.py, tests/test_tour.py – merge main into your branch, push, queue again
- 28 Dec 20:12 train 0.2.704 landed on main: tasks 0858f (2a8b7cb)
- 28 Dec 21:07 train 0.2.705 landed on main: tasks 0836g (67f3691)
- 28 Dec 22:21 train 0.2.706 landed on main: tasks 0926 (f401886)
- 28 Dec 23:18 train 0.2.707 landed on main: tasks 0859j (9a047ac)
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
