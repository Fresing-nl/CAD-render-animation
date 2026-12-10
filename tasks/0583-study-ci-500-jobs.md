# 0583 – Study: the automatic tests for 500 jobs at once – split every slow job, start every job at once (findings + prototype)

**Who:** worker · **Status:** open – can start (findings only) · **Branch:** `task/0583-study-ci-500-jobs`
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

- [ ] the report: In short (numbers first), time per job and per sub-step, the 2–3 layouts with expected times, the
      xdist result, the slot maths, what the prototype changes, proposed build tasks, Choices for the owner, "For the
      lead"; scripts + results in `tasks/0583/`
- [ ] TASKS.md: this row "done – findings"; pushed to `main` (`tasks/`-only, `[skip ci]`); the branch keeps the prototype

---

## Report (filled in by the chat that did the task)
