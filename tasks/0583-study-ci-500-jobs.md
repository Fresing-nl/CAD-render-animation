# 0583 – Study: the automatic tests for 500 jobs at once – split every slow job, start every job at once (findings + prototype)

**Who:** worker · **Status:** done – findings (10 Dec) · **Branch:** `task/0583-study-ci-500-jobs`
**Started by:** lead, 10 Dec 2026 03:3x (owner: GitHub Team → Enterprise Cloud on 10 Dec; research overnight, the lead
compares 0583 / 0584 / 0585 in the morning) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0583-study-ci-500-jobs.md`, `tasks/0583/` and this task's
TASKS.md row, each `[skip ci]`. The prototype lives on the branch only (see "Trial runs"). No version, no claim, no merge.
**Not:** changing `main`'s CI; the merge / claim process (that is 0584); the app's code.
**Running beside it:** 0584 (merges without waiting) and 0585 (many small tasks at once) – findings only, no shared files.

## The owner's words (10 Dec 03:22)

> "So the plan is now update to the new plan with 500 concurrent jobs. Split the jobs, start jobs quickly. And use the
> 500 jobs as quickly as possible. Some additional total preparation time per job is definitely okay."

Machine time is free for standard runners in this public repository; **a full run that uses 3× the runner minutes to
finish in half the time is a win.** Aim: the shortest possible full run / catch-up run (the merge run) with ≤ 500 jobs.

## Facts the lead found (10 Dec 03:1x)

- **Plans:** GitHub Team = 60 concurrent standard jobs (5 macOS); **Enterprise Cloud = 500** (50 macOS); 50,000 Actions
  minutes a month for private repositories (Team 3,000). The owner upgrades `Fresing-nl` on 10 Dec (day). **Until the
  lead says "Enterprise is on" in this session, the organization has 60.**
- `tools/ci_precheck.py:761` `SLOTS = 60`, `:762` `MERGE_RESERVE = 16`, `:763` `IDLE_RESERVE = 6` (task 0470);
  `tools/ci_groups.py:55` `PYTEST_GROUPS = 10`, `:58` `DEMO_GROUPS = 1`, `:165` `WINDOWS_PARTS`; real-app groups in
  `tools/ci_real_app.py` `GROUPS`. Recorded times: `tools/ci_times.json` (run 47349269623, 4 Dec).
- **The 0520 merge run, 9 Dec (run 48344130356, 17:03 → 17:31 Amsterdam, 28 min; red on test suite 5 – the times hold):** precheck 48 s; build of the Windows
  zip 1 min 8 s (Windows waits for both: ~2 min); Windows set-up + checkout ~20–24 s + artifacts ~15 s + Blender from the
  cache 6 s; **Windows A's one step "update, install, icons, self-test, PC check Full, uninstall" 23 min 42 s**; Windows
  B (install + Heavy scaled down) 8 min 39 s; **the last job: Linux real app pccheck 27 min**, then tour-b 25.6, test
  suite 4 25.8, motion 25, machines 24.5, test suites 1 / 3 / 10 ~24; demo 5 min.
- `ci_times.json` (4 Dec): pytest files sum ~242 min over 507 files; the longest files `test_tour_clash.py` 548 s,
  `test_tour.py` 544 s, `test_air.py` 480 s, `test_video_labels.py` 424 s, `test_site_projects.py` 414 s. Groups ran
  18–36.5 min (unbalanced). **No pytest-xdist**: each pytest job uses one of the runner's 4 cores.
- The version claim (5 → 9 Dec): 72 merges, the claim held a median **41 min** (p25 38, p75 52) – the merge run is
  most of it.

## Do

1. **Where the time goes, per job** (from the job logs of 3–5 recent green full / catch-up runs – `python3
   tools/ci_status.py --run <id> --log "<job>"`; the "Minutes" / clock lines): fixed set-up per job (checkout, Python,
   pip / wheels, Blender from the cache, the demo project, xvfb) vs. the tests; per pytest file and per real-app test
   (the slowest 30); **Windows A's sub-steps** (update test, install, icons, self-test, PC check Full line by line,
   uninstall) and B's.
2. **The layout for 500.** For each kind of job, how small it can be cut and what the floor is: pytest groups by
   recorded time (and a file that alone is > ~5 min: can it be split by test, e.g. `-k` / node ids, without changing the
   test?), real-app groups, the demo, **Windows: A split** (update test · install + icons + self-test + uninstall · the
   PC check Full lines over N machines, each installs first), B, and the build. **Start quickly:** jobs that do not
   need the precheck's answer start at once; Windows does not wait for the Linux build (build on the Windows runner, or
   prepare while the build runs – measure which is faster); cache what every job downloads. Give 2–3 layouts (e.g. ~50,
   ~100, ~200 jobs) with the expected wall time of a full run and of a catch-up, the runner minutes, and the per-job
   overhead you measured.
3. **More cores inside a job:** try pytest-xdist (`-n 4`) on the standard 4-core runner for 2–3 groups, locally first
   (your session has 4 cores). Which tests break or share files / Blender state? Is it faster per minute than more jobs?
   Say whether it is worth it **on top of** the split.
4. **The slot maths after the upgrade:** new values for `SLOTS`, `MERGE_RESERVE`, `IDLE_RESERVE`, the Width rule, and
   how many full runs + lane runs fit at once with your layout (e.g. 15 sessions building + one claim). What else in
   `tools/` assumes 40 / 60 (grep), and the precheck / verdict / `ci_status.py` / `ci_helper.py --sweep` changes the
   layout needs (`PYTEST_GROUPS`, `MIN_LINES_FULL`, the "Width" line, the groups test in `tests/test_ci_tools.py`).
5. **Prototype** on your branch only: the new `tests.yml` + `ci_groups.py` layout (and what `ci_precheck.py` needs to
   plan it), so the build task can start from it.
6. Proposed build tasks (file sets, model · effort, order – the first one ready to brief right after the upgrade) and
   **"Choices for the owner"** (≤ 4 questions, a ★ recommendation each).

## Trial runs (allowed, with limits)

- Only from your branch, never `[full run]` of the real flow, never the claim. **On your branch only**, add
  `branches-ignore: ['task/0583-*']` to `tests.yml`'s `push` trigger and run the trial as its own workflow file
  `.github/workflows/trial-0583.yml` (`on: push: branches: ['task/0583-*']`), so a push starts only the trial. Check
  before the first push that nothing else starts.
- **Before "Enterprise is on":** the owner runs no other tasks tonight (10 Dec 03:2x), so trials may use most of
  Team's 60: at most **5 trial runs**, each **≤ 50 jobs at once** (`strategy.max-parallel` / a concurrency group) –
  the rest stays free for `main`'s own runs.
- **After the lead's "Enterprise is on":** up to 3 full-width trial runs of your best layout; record wall time, the
  longest job, runner minutes.
- Cancel a trial at once if `main`'s run or a claim holder's run waits for slots (`python3 tools/ci_status.py`).

## Done when

- [x] the report: In short (numbers first), time per job and per sub-step, the 2–3 layouts with expected times, the
      xdist result, the slot maths, what the prototype changes, proposed build tasks, Choices for the owner, "For the
      lead"; scripts + results in `tasks/0583/`
- [x] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); the branch keeps the prototype

---

## Report (filled in by the chat that did the task)

**By:** worker session, 10 Dec 2026. **Runs:** 2 trial runs on the branch (both ≤ 48 jobs at once, `main` and the claim
quiet throughout; "Enterprise is on" was not said in this session, so no full-width trial). Data and scripts:
`tasks/0583/`. Prototype: branch `task/0583-study-ci-500-jobs`.

### In short

- **Today:** a full run is 25–38 min when alone; its last job is one of five ~25-minute jobs (real-app pccheck median
  27.6 min, machines 27.0, motion 26.7, Windows A 24.8, the pytest groups 24.2 – medians of 27 full runs, 8–9 Dec).
  It costs ~465 runner minutes (Linux 431 + Windows 34).
- **Trial 1, the ~50-job layout (measured, run 48462281670):** 53 jobs, **every job 1.4–15.0 min**; wall 19.3 min
  only because the trial was capped at 48 jobs at once (7 jobs started late) – **with every job at once it would have
  been ~16 min** (the last job's start + length). **487 runner minutes (+5 % on today)**. Set-up per job: pytest
  0.4 min, real app 0.9, Windows 0.55. So: **the merge run goes from ~30 to ~16 min at almost no extra cost.**
- **Below ~15 min, six long single tests set the floor** (the real-app test ui1 13 min, test_air's queued render
  6–10 min, the Thor site project 7, test_node_sockets 5–7, the test tour's automatic run 3–5 + its 2–4 min build,
  callouts 5–10). Cut those (a build task), and the planner gives **~8 min at ~125 jobs** and **~7.3 min at ~200 jobs**
  (then the floor is plan + build 1.7 min + the Windows install job ~5–6 min) – ~760 / ~850 runner minutes.
- **pytest-xdist (`-n 4`)** works and pays: two of today's groups ran **2.3× and 2.9× faster on a 4-core GitHub runner**
  (29.1 → 12.8 min and 36.8 → 12.8 min), with no test broken by it (~2,550 tests). It does not lower the floor (one
  long test stays one long test), but it gives the same wall time with ~2.5× fewer pytest jobs and runner minutes.
- **Slot maths:** with 500 slots and the ~50-job layout, ~7 full runs fit at full width beside a claim holder's run;
  capacity is ~30,000 runner minutes an hour, ~60 full runs. **The slots stop being the limit**; the Width rule becomes
  "a run gets all its jobs when they are free". The helper runs of task 0466 have nothing left to do.
- **Two things found on the way:** (1) the test tour's stop **"Lifting: plan and drawings" fails when it runs right
  after "Lifting: clearance and zones"** (`'BOOM BASE SECTION' is between the camera and the CoG`) – today the two
  never run one after the other on GitHub (they are in different halves), but on the owner's PC the whole tour runs them
  in that order (seen once, trial 1); (2) **the merge runs of 8–9 Dec ran mode full, not catch-up** (5 of 5 checked: 48350710028,
  48334295083, 48324868298, 48317455334, 48274088337).

### 1. Where the time goes today

Medians of 27 green full runs, 8–9 Dec (`tasks/0583/analyse.py` → `per_job.json`; minutes):

| Job | Whole job | Set-up before the tests | Longest |
| --- | --- | --- | --- |
| Real app pccheck | 27.6 | ~1.0 | 36.4 |
| Real app machines / motion | 27.0 / 26.7 | ~1.0 | |
| Windows A | 24.8 | 0.6 | 31.1 |
| pytest group (10) | 24.2 | 0.5 | 39.1 |
| Real app ui / tour-b / pccheck-b / scenes / tour | 19.3 / 18.5 / 18.4 / 16.6 / 16.4 | ~1.0 | |
| Windows B | 7.6 | 0.6 | |
| Demo | 3.7 | 0.4 | |

- **The chain in front of Windows:** precheck 0.6–0.8 min, build 1.1–1.4 min → Windows starts ~1.9 min after the run.
  Queue wait was ~0.1 min per job (Team's 60 were enough when the run was alone; many runs' walls of 57–128 min came
  from the Width share and re-runs).
- **Real-app set-up (48–108 s):** checkout 7 s, Python 5 s, **the pip cache 473 MB restored only to install
  `markdown`**, Blender from the cache 6 s, apt (xvfb …) 12 s, wheel downloads 2 s, building + installing the extension
  15–17 s. pytest jobs restore the 619 MB venv (4–6 s).
- **Windows A (run 48350710028):** set-up 0.6; kit window checks 35 s; old install 32 s + in-app update 20 s; install
  18 s + repair 19 s; toolbox W2/W3 ~50 s; icons 7 s; **self-test 2.1 min; PC check (the Windows lines of Full) 18.5
  min** (biggest lines: e-mail clip 91 s, time test 87 s, quick look 81 s); uninstall. **Windows B:** install ~1 min,
  repair 0.3, Heavy 5.4 (coolant 116 s, demo 89 s).
- **Real-app tests, slowest of 3 runs (s):** pccheck 1484, pccheck2 923, tour2 999, tour 845, ui1 762, pccheckheavy
  636, callouts 592, surroundings 385, video 289, tourui 289, start 282 – all 70+ tests ~205 min.
  **PC-check lines:** tour.make (the Learning hub's Go of every stop) 413 s, tour.build 237 s (every set), Big machine
  EEVEE video 207, labels MP4 176, EEVEE queue video 135, coolant 4th axis 124.
- **Slowest single pytest tests (s, 3 runs):** test_air's queued render 631 / 337 / 362; test_node_sockets 429 / 281 /
  284; test_site_projects[thor] 425 / 434 / 379; test_tour automatic run 321 / 206 / 173 (+ its module build 261 / 153 /
  145); test_video_labels 299 / 207 / 304; test_idprops 263 / 145 / 145; render kit end-to-end 227; 0x phase2 222;
  fast 3-axis 207. All in `tools/ci_layout_times.json` (branch) and `tasks/0583/real_app_times.json`.

### 2. Layouts for 500

`tools/ci_layout.py` (branch) plans a run for a target number of minutes per job from the recorded times: pytest files
packed into pieces, **a file longer than the target cut by test** (`tools/ci_shard.py`, a pytest plugin: piece i of k by
node id, slow tests alone); real-app tests packed into jobs, **the PC check Full / Heavy and the test tour cut into
pieces of lines** (each piece installs, runs only its lines + the lines they `require`, and **builds only the tour sets
its stops use** – 40 s instead of 237 s); Windows in parts **u** (in-app update), **i** (install, repair, icons,
W2/W3, self-test, uninstall), **p1…pN** (install + a piece of the PC check Full – every Full line not skipped on Windows,
not only today's Windows subset), **b1…** (Heavy).

| Layout | Jobs | Full run, planned | Runner min (Linux + Win) | What sets the length |
| --- | --- | --- | --- | --- |
| Today | ~32 | 25–38 (measured) | ~465 (measured) | pccheck, machines, motion, Windows A |
| **A: target 12 (trial 1)** | **53** | **14.8; measured ~16** | **557 + 35 planned; 446 + 41 measured** | ui1 13.3, pytest 10 15.0, Windows p2 14.6 |
| B: target 6, after cutting the 6 long tests | ~126 | 8.0 | 716 + 41 | Windows p pieces ~6 |
| C: target 4, after cutting | ~207 | 7.3 | 799 + 54 | plan + build 1.7 + Windows i ~5 |

- Without cutting the long tests, every target below 12 stays at 14.8 min (ui1 alone is 12.7 + set-up).
- **Per-job overhead measured in trial 1:** pytest 0.40 min (0.30–0.60), real app 0.87 (0.48–1.13), Windows 0.55,
  demo 0.35, build 0.47. Planned vs measured per job: median 0.89 (the plan takes the slowest of 3 runs); worst
  over-runs: Windows b1 +3.9 (Heavy pieces on Windows were planned without the install), Windows p2 +3.7 (lines that run
  only on Linux today were planned with their Linux times), pytest 10 +3.2.
- **Catch-up with layout A:** the catch-up always runs the PC check and the tour (task 0386), i.e. their pieces: ~25–35
  jobs, the same ~15–16 min as a full run. So with A a catch-up saves runner minutes, not time – and the merge runs
  of 8–9 Dec were full anyway. Worth weighing in 0584: one kind of merge run (full) is simpler and no slower.
- **Windows not waiting for the build:** today Windows starts at ~1.9 min (plan 0.2 + build 1.4 + start). Its own
  set-up is 0.55 min. **Build on the Windows runner (measured, trial 2, run 48465058752):** the whole job 1.4 min – pip 31 s, build 16 s,
  old build + test pack 15 s – the same as the Linux build job (1.4 min). Each Windows part would then start its tests
  at ~1.5 min instead of ~2.3 min (gain ~0.8 min), but every part would test its own zip, not the one that is
  released, and pay the 1 min each. **Prepare while the build runs** (start with the
  plan, check out, Python, Blender zip from the cache, then wait for the build job and fetch its artifacts through the
  API) saves the set-up: ~0.5 min off the Windows chain, and every Windows part keeps testing **the one zip that is
  released** (a reuse release ships the tested installer). Recommended: prepare while the build runs.
- **Cache everything:** the real-app jobs should drop the 473 MB pip cache (only `markdown` is installed); the venv,
  Blender (Linux + Windows zip) and the assets pack are already cached. With ~125 jobs the restores are ~125 × 5 s of
  cache traffic per run – fine.

### 3. pytest-xdist (`-n 4 --dist loadfile`)

Measured (trial 2, run 48465058752; locally on the web machine's 4 cores; `tasks/0583/xdist_*.txt`):

| Group (today's plan) | Plain | `-n 4 --dist loadfile` | Faster | Tests |
| --- | --- | --- | --- | --- |
| 6, GitHub | 29.1 min (Xeon 8573C) | 12.8 min (EPYC 9V74) | 2.3× | 1031 passed both ways |
| 9, GitHub | 36.8 min | 12.8 min (Xeon 6975P) | 2.9× | 1512 passed + the same 2 prototype text checks failing both ways |
| 6, web machine | 27.3 min | 11.2 min | 2.4× | 1031 passed both ways |
| 9, web machine | (stopped) | 13.6 min | – | as on GitHub |

- **Nothing broke** in ~2,550 tests: no shared files or Blender state between files (`loadfile` keeps a file's tests in one
  worker). 8 of the 10 groups were not tried; the build task runs all of them once with `-n 4` before turning it on.
  Processors differ per runner (as task 0487 found), so the factors are ±20 %.
- **Worth it on top of the split: yes, for pytest.** With 4 cores and xdist, a pytest job does ~2.5 job-minutes of
  work per minute: layout A's 25 pytest pieces of ~12 min become ~10 pieces of ~12 min (or the same 25 at ~5 min). It
  cannot cut a single long file (use `ci_shard.py` for that) and adds ~10–20 s of start per worker. **Not for real-app
  tests** (one Blender with a window each; the PC check's lines share one Blender on purpose).
- Needs `pytest-xdist` in `tools/requirements-dev.txt` (the venv cache key changes once).

### 4. Slot maths with 500

- **Per run:** layout A holds ≤ 53 jobs for ≤ ~16 min; B ≤ ~126 jobs for ~8 min. Capacity 500 × 60 = 30,000 runner
  minutes an hour = ~60 full runs of A (~490 runner min each) or ~40 of B (~760 each).
- **15 sessions building + one claim:** lane runs are 2–10 jobs; if all 15 pushed a full run at the same minute, A
  would need 15 × 53 = 795 slots: 8 start at full width, the rest within ~16 min (the reserve keeps the claim holder's run
  and `main` going at once). With B, 3–4 at full width at once, but each done in 8 min – the same throughput.
- **Proposed values:** `SLOTS = 500`; `MERGE_RESERVE` = one whole merge run of the layout + `main`'s chain (A: 60,
  B: 135); `IDLE_RESERVE` = 30 (a `main` run that starts while nobody holds the claim, the other `Fresing-nl`
  repositories); **Width rule:** a work-in-progress run gets **all its jobs** when that many are free beyond the
  reserve, else what is free (at least 10) – `WIP_MAX` goes (or = the run's own jobs). `share()` then needs the busy
  count (it already exists in `ci_helper.py`'s sweep) instead of dividing by the number of runs.
- **Helper runs (task 0466)** exist because runs started narrow; with whole-run width they never trigger. Their twin
  check in **every test job** costs 1–3 API calls a job: with ~53 jobs a run that is up to ~160 calls, and GITHUB_TOKEN
  allows 1,000 an hour per repository on Team. GitHub's documentation (docs.github.com, "Rate limits for the REST API", read 10 Dec) gives
  15,000 an hour for resources that belong to an Enterprise Cloud account – whether `Fresing-nl` counts as one after the
  switch was not checked in a run here (`gh api rate_limit` from a job shows it). Recommended: take the twin step out
  of the test jobs and the sweep out of the precheck / verdict when the layout lands.
- **What assumes 40 / 60 or the old groups** (grep): `tools/ci_precheck.py:761-765` (`SLOTS`, `MERGE_RESERVE`,
  `IDLE_RESERVE`, `WIP_MIN`, `WIP_MAX`) and its docstring `:41`; `tools/ci_usage.py:18` (docstring); `tools/ci_helper.py:4`
  (docstring); `tests/test_ci_tools.py:1269, 1456-1458` (`SLOTS == 60`), `:1654-1761` (the sweep tests written for 40);
  `tools/ci_groups.py:55` `PYTEST_GROUPS`, `:58` `DEMO_GROUPS`, `:165` `WINDOWS_PARTS`, `matrix_*`, `lane_plan` /
  `catchup_plan` / `pack_real_app` (they emit today's groups); `tools/ci_real_app.py` `GROUPS`, `MIN_CHECKS` (per test;
  a piece's minimum = its number of lines, done in the prototype), `LONG_MIN`; `tools/ci_pccheck_lines.py` (linux1 /
  linux2 / windows / tour1 / tour2 halves – the planner replaces them; the precheck must check instead that **the pieces
  together name every Full line** – today `MIN_LINES_FULL` in `tools/ci_check_pccheck.py`); `tools/ci_status.py` (the
  SLOW flag per job name from `ci_times.json` – piece names change per plan: judge by the plan's minutes; `--record`
  must write the per-file / per-test / per-line times the planner reads); `.github/workflows/tests.yml` `TIMEOUT_MIN: 40`
  (`:164`, `:345`) and the jobs' `timeout-minutes: 40` (20 is enough with A); the precheck's "Width" line; the two
  `test_ci_tools.py` tests that read `tests.yml` / the installer script as text (both failed in trial 1, as expected).

### 5. The prototype (branch `task/0583-study-ci-500-jobs`, not for `main` as it is)

- `tools/ci_layout.py` – the planner (table: no arguments; `--target T --json | --show`; `--if-cut` = as if the long
  single tests were cut); `tools/ci_layout_times.json` – its times (real-app tests, PC-check lines on Linux and Windows,
  tour stops → sets, single pytest tests ≥ 20 s), made by `tasks/0583/make_layout_times.py` from 3 runs' logs.
- `tools/ci_shard.py` – pytest plugin `-p ci_shard`, `FR_SHARDS` = `{file: {"i": [..], "k": k, "alone": [...]}}`.
- `tools/ci_real_app.py --pcc '<pieces>'` – pieces of the PC check / Heavy / tour, each judged by its own line count.
- `fresing_render/pccheck/tour.py` – `FRESING_TOUR_SETS` builds only the named sets (3 lines; app code, so the build
  task carries it).
- `tools/ci_windows_install.ps1` – parts `u`, `i`, `p` beside `a` / `b` / `all` (Windows code: needs the independent
  review before `main`; it ran green in trial 1: u, i, p1, p2, b1).
- `.github/workflows/trial-0583.yml` – the layout as a workflow (plan → pytest / demo / real app / build → Windows) and
  the xdist trial; `tests.yml`'s push ignores `task/0583-*` (branch only).
- **Not in it:** the precheck's modes (lane, catch-up, docs, reuse, stale), the verdict, the release chain, the helper.

### 6. Proposed build tasks

1. **0583a – the ~50-job layout on `main`** (Opus · High; lane CI): `tests.yml`, `tools/ci_precheck.py` (plan with
   `ci_layout`, the new Width, the pieces-cover-every-line check), `tools/ci_groups.py` (lane / catch-up plans as pieces),
   `tools/ci_layout.py` + `ci_layout_times.json` + `ci_shard.py`, `tools/ci_status.py` (`--record` → layout times; SLOW by
   the plan), `tools/ci_real_app.py`, `tools/ci_windows_install.ps1` (independent review), `pccheck/tour.py`,
   `tests/test_ci_tools.py`; drop the real-app pip cache; Windows prepares while the build runs; helper twin step out; pytest pieces with
   `-n 4` (after one run of every piece with it; `pytest-xdist` into `tools/requirements-dev.txt`).
   Expected: full / merge run ~16 min. Ready to brief now.
2. **0583b – fix the tour's order dependence** (Sonnet · Medium; tour lane): "Lifting: plan and drawings" after
   "Lifting: clearance and zones" (each stop's Go sets its own camera / crane pose). Before or with 0583a: the pieces
   run stops in new neighbours.
3. **0583c – cut the six long single tests** (Opus · Medium; touches test files of several lanes – one lane at a time, or
   when they are free): ui1 into 2–3 scripts, callouts, test_air's queued render, test_site_projects[thor],
   test_node_sockets, the test tour's automatic run / module build, test_video_labels. Each ≤ ~5 min.
4. **0583d – ~125 jobs** (Opus · Medium; lane CI, after a and c): target 6, the Windows install part split further,
   timeouts 15 min. Expected ~8 min.

### Choices for the owner

1. **How far now?** ★ **Layout A first (~16 min, ready to build right away), then cut the long tests and go to ~125
   jobs (~8 min)** · or stop at A.
2. **Runner minutes:** ~125 jobs cost ~+60 % runner minutes for half the time (free in this public repository). ★ **Yes.**
3. **Windows:** ★ **prepare while the build runs** (every part tests the one zip that is released) · or build the zip on
   each Windows runner (~0.3 min faster still, but each part tests a zip that is not the released one).
4. **Helper runs (task 0466):** ★ **remove them with 0583a** (nothing left for them to do; fewer API calls) · or keep.

### For the lead

- The trials ran with ≤ 48 jobs at once; nothing else waited (checked every 2 min). No full-width trial: "Enterprise
  is on" was not said in this session. The first full-width run is best the first run of 0583a's branch.
- 0584: with layout A a catch-up is as long as a full run; the merge runs of 8–9 Dec were full anyway.
- One flaky timing check seen in trial 1: `ui_test_gear_nodes.py` "a drop at 190 nodes drawn in ≤ 150 ms" – 150.8 ms.
- The tour stop order dependence (above) can also show on the owner's PC in the whole tour.
- Leftover branch for the owner to delete after 0583a: `task/0583-study-ci-500-jobs`.
