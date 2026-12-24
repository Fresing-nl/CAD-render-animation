# Merge train – green tasks waiting to merge (task 0584d)

A task whose `[full run]` is green runs `python3 tools/merge_train.py --queue` and ends its turn. The workflow
"Merge train" (`.github/workflows/merge-train.yml`) takes up to 6 waiting tasks at a time, merges them onto main,
writes ONE version for them, tests that on `train/<version>` and fast-forwards main when it is green. A task that
does not merge or turns the train red is sent back: its line leaves, the log at the bottom says why.
`tools/merge_train.py` writes this file – never edit it by hand. A `tasks/`-only push starts no test run.
Waiting: `task NNNN · <branch> · <green commit> · run <id> · queued <dd Mon HH:MM>` (Amsterdam time).

## Waiting

task 0856e · claude/gracious-cerf-kczixn · f51b15730660681c733c6b82fd15d4744b72de3a · run 51619877942 · queued 24 Dec 17:26
task 0836b · claude/gracious-archimedes-jgjw35 · 3f313ef82fd8d0a145a184e430bae5a521333b5b · run 51621980046 · queued 24 Dec 18:11
task 0880a · claude/festive-wright-2sq5mi · a69cc47fe387573c338ba49953db12ce61ef69f4 · run 51622112756 · no version · queued 24 Dec 18:16
task 0825a · claude/intelligent-turing-nnzobo · 6f98b0a0a4a9f36460add148a803134cfb7c21dc · run 51634096832 · queued 24 Dec 18:24
task 0880c · claude/ecstatic-hopper-aqh112 · 13a61726fdf851ecae8092005f9ee5547407179e · run 51621054303 · no version · queued 24 Dec 18:25
task 0873a · claude/blissful-galileo-iauq7y · b7c571c51777c1ce58533add8c98806225929ecc · run 51625193149 · queued 24 Dec 18:25
task 0860g · claude/exciting-cerf-of74uv · d9a3ac17d9ea5d13834d7aaca106a200864e5cb8 · run 51623839101 · no version · queued 24 Dec 18:30
task 0841 · claude/fervent-tesla-1gfute · bc91642575eaab51e624cc68e5a6b17a7d10f965 · run 51627645507 · queued 24 Dec 18:38
task 0857f · claude/practical-curie-azigr6 · 2b94d68561374ef2f1506cbe9813769d07848477 · run 51627850918 · queued 24 Dec 18:39
task 0880b · claude/festive-tesla-a3f3ex · 93a26c0ac2f08bcffde9224b864495a610624c0e · run 51634457762 · no version · queued 24 Dec 18:45
task 0861b · claude/peaceful-ptolemy-3kq2eg · b3b27d99af7416d0074d08ee2bc8f95a4b4566e3 · run 51626978823 · queued 24 Dec 18:46
task 0871 · claude/laughing-hamilton-440ab2 · 91d62e920d28cd42e5d3c5700dbe8cd95340cbd3 · run 51628743819 · queued 24 Dec 18:46
task 0626a · claude/confident-rubin-r5mrty · 47af906ba32fb48b53d2c08b3711ce91a471f3a6 · run 51629758850 · no version · queued 24 Dec 18:47
task 0863e · claude/quirky-meitner-ixrqe1 · e6120a217fcc35d3b1bddbaad1848a8674a6bbb2 · run 51628821933 · queued 24 Dec 18:47
task 0862b · claude/jolly-ride-zmcm7u · e3b46565aeaed38ca48534e954bd79974a111ba0 · run 51636010742 · queued 24 Dec 18:51
task 0819 · claude/laughing-davinci-ytls42 · 64f89866ee5b771170c2ef38e7c9955432837fcc · run 51629602546 · queued 24 Dec 18:53
task 0879a · claude/stoic-noether-0tmvmx · 8a78d92b8cb866ae12fe2270e370876b15b11c9c · run 51631300670 · no version · queued 24 Dec 18:56
task 0846d · claude/hopeful-ritchie-1vqe8t · 2cd68c66da21d02bd70395b574e3d6527658c52b · run 51633035944 · queued 24 Dec 18:59
task 0866b · claude/relaxed-pasteur-170n72 · f62758664512c65d8929a06fa8b715de59682a8c · run 51635037241 · queued 24 Dec 19:09
task 0858g · claude/pensive-meitner-ymkqn6 · 1af6c1d8648b58cc08a62f283915098b94bfd460 · run 51635364920 · queued 24 Dec 19:16
task 0870b · claude/relaxed-planck-5qsglf · 63f9c004e24d6dfe80bda28d1518229ceae11943 · run 51640842484 · queued 24 Dec 19:21
task 0875a · claude/sleepy-sagan-rgbssv · 8b7d7526e0ab6cc5b0d0f60cd9b51efe0af7f68b · run 51638763639 · queued 24 Dec 19:21

## On the train

train 0.2.663 · train/0.2.663 · 7dcfbbb2484f208f7947cce62eca759a3a86fb5e · tasks 0834c, 0833e, 0847c, 0854b, 0866a · started 24 Dec 18:39 · re-runs 1
task 0834c · claude/magical-ritchie-rkn0od · 75152935357f74eac27bb0bf9e8f3a1ae68028d6 · run 51455383867 · queued 24 Dec 16:51
task 0833e · claude/fervent-euler-91j62s · a2b66975fe1c215d021304fb0056893a95785e3a · run 51463759197 · queued 24 Dec 16:57
task 0847c · claude/funny-archimedes-n19ynl · fb83479af213ecd316419c649eb67afe3f4b9246 · run 51621028531 · queued 24 Dec 17:41
task 0854b · claude/elegant-hopper-n9brl7 · 41d257f6714d241d517029f150accffeb9428d59 · run 51619968610 · queued 24 Dec 17:56
task 0866a · claude/happy-hawking-ge0ool · d7c8657d51dc62b4fa12edf239f0206ffac73854 · run 51620701946 · queued 24 Dec 18:06

## Left the train

- 23 Dec 23:48 task 0857f waits for the next train: a conflict with task(s) 0857b, 0870a, 0838b in fresing_render/blender/animation.py, fresing_render/blender/props.py, fresing_render/blender/review_motions.py, which are not on main yet
- 24 Dec 00:21 train 0.2.659 landed on main: tasks 0857b, 0870a, 0838b (a5e2427)
- 24 Dec 00:22 task 0846d sent back: a conflict with main in fresing_render/blender/props.py – merge main into your branch, push, queue again
- 24 Dec 00:22 task 0866a sent back: a conflict with main in fresing_render/core/web3d_env.py, tests/test_web3d_workshop.py – merge main into your branch, push, queue again
- 24 Dec 00:22 task 0857f sent back: a conflict with main in fresing_render/blender/animation.py, fresing_render/blender/props.py, fresing_render/blender/review_motions.py – merge main into your branch, push, queue again
- 24 Dec 00:43 train 0.2.660 landed on main: tasks 0863b, 0856c, 0867 (6acb220)
- 24 Dec 00:44 task 0854b sent back: the lists every task writes again: tests/data/steps_0585g/dump.json.gz: crane / Every function / step 2 (LEAD): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[9]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Every function / step 2 (LEAD): list row has a row nobody's change explains: "[\"L\", \"op.set\", \"path\", \"fresing.animations[10]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Finished video / step 1 (JOINT): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[11]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Finished video / step 1 (JOINT): list row has a row nobody's change explains: "[\"L\", \"op.set\", \"path\", \"fresing.animations[12]\"]"; tests/data/steps_0585g/dump.json.gz: crane / Queue video / step 1 (JOINT): list row lost the row "[\"L\", \"op.set\", \"path\", \"fresing.animations[12]\"]" (and 23 more)
- 24 Dec 00:49 task 0873a sent back: its branch moved on after it queued (CHANGELOG.md, CLAUDE.md, docs/SEARCH-WORDS.md) – wait for that run, then queue again
- 24 Dec 01:16 train 0.2.661 (tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c) red in run 51467574699 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question): looks like main or the test, not the tasks (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question failed with task(s) 0643 on board too) – tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c wait again in front
- 24 Dec 01:51 train 0.2.661 (tasks 0869a, 0837b, 0873b, 0834c, 0868b, 0870c) red in run 51472597851 (tests/test_user_guide.py::test_our_search_beats_minisearch_on_every_question), no single task named: the next train takes at most 3
- 24 Dec 02:24 train 0.2.661 landed on main: tasks 0869a, 0837b, 0873b (01bfe4b)
- 24 Dec 02:25 task 0856e waits for the next train: a conflict with task(s) 0834c, 0868b, 0870c in CLAUDE.md, which are not on main yet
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
