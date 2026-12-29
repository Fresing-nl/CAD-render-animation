# What `CLAUDE.md` said once and no longer needs to (task 0880a)

Taken out on 24 Dec 2026, word for word, sorted by the task it came from: measurements and ways of working that a later task
replaced. No rule of today is only here – the report of 0880a says where each one went. The whole old file:
`git show d5072b73:CLAUDE.md`.

## 0347

(28 Nov: 0347 pushed 7× in an hour)

## 0400

(2 days to 29 Nov: 20 cancelled full runs threw away
  4,000 slot-minutes, 13 % of all)

## 0400

Measured 27–29 Nov: a full run was ~24 jobs and ~330 slot-minutes; tasks ran 2–7 of them.

## 0400

Task 0400 made them real (before it, 2 of 126
  runs were lane runs): a test

## 0466

(Helper runs, task 0466, widened narrow runs while there were 60 slots; task 0583a removed them.)

## 0466

**Helper runs** (task 0466: a second run on the same commit that took a narrow run's held-back
groups, `tools/ci_helper.py`, twin steps in every job) existed until task 0583a; with 500 slots they were removed.
The precheck still refuses an old helper run as the green basis of a docs or reuse run (`HELPER_MARK`).

## 0470

; Team had 60, task 0470

## 0487

Before 0583a (task 0487, 4 Dec 2026): 25–34 min in ~24 longer jobs, the same job ~1.4 x longer on an AMD EPYC 7763
runner than on an Intel Xeon 6975P – the planner allows 1.5 x for that in the timeouts.

## 0583a

(task 0583a: ~50
jobs, ~16 min)

## 0583d · 0487 · 0470 · 0108 (the head of "Working efficiently")

GitHub's minutes are free (public repository); the owner's *waiting time* and AI usage are not. **Since task 0583d
(10 Dec 2026, GitHub Enterprise: 500 jobs at once) a full run is ~125 short jobs of ≤ ~5 min of plan each, all at once:
about 11 minutes** (measured 10.7–10.8 min in runs 48604530381 and 48609993143, ~8 planned: among ~125 jobs a few always draw a slow runner; while GitHub is short of runners a run waits far longer – 10 Dec evening: 3 h) (section 5, "Jobs"; task 0583a: ~50 jobs of ≤ 12 min, about 16 minutes). Before it a full run took 25–34 minutes (task 0487, 4 Dec 2026: 25 on Intel Xeon 6975P runners, 33–38 when a long job draws an AMD EPYC 7763 – GitHub picks the machine; 12 in task 0108's day; more while other tasks' runs share GitHub's job slots (60 since 1 Dec 2026, was 40); a docs-only run about 2), but a task is often run several times. **28 Nov 2026 measured:** a full run is ~32 jobs
and the owner's account (GitHub Pro) ran 40 jobs at a time for all its repositories (since 1 Dec 2026 the organization `Fresing-nl` is on GitHub Team: 60, task 0470). With ≤ 6 tasks a full run took 30–35 min; with more,
55–75 min, and its jobs waited ~10 min on average (up to 24) for a runner. That day: 31 green, 9 red, **14
cancelled** runs. Every wasted full run costs every other task's waiting time. So:

## 0585a (the counts of before 11 Dec 2026)

- **Wave 0 (task 0585a, 11 Dec 2026): counts are gone.** `MIN_LINES_FULL` / `_HEAVY` / `_TOUR` and the `MIN_CHECKS` /
  `TESTS` lists no longer exist. A branch made before that which still raises one: when it merges `main`, drop that
  edit (take `main`'s `tools/ci_check_pccheck.py` / `tools/ci_real_app.py`) and put a `META` header on its own new
  real-app script instead – its `"checks"` = the number it reports.

## 0031 (where the chats run)

It is the same usage limit as the chats – the place saves nothing by itself.
Tasks that already run in a chat finish there.

## 0471 (the set-up script's time)

since task 0471 it takes about 0.5–1.5 minutes from nothing, 0 s when everything is there: Blender, apt and the venv run side by side

## Saving usage, 5 Nov 2026 (replaced by Round 2 of 21 Dec and by the merge train, 0584e)

- **Helper agents** (independent reviews, independent test lists) only for Windows-only code and
  for risky changes; say in the report when one was skipped.
- **Update your branch to `main` once**, right before merging – not after every other release.
