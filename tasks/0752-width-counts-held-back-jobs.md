# 0752 – Branch runs crawl: the width rule counts its own held-back jobs as waiting for GitHub

**Who:** worker · **Status:** open – can start · **Branch:** `task/0752-width-held-back-jobs` or the session's
**Started by:** lead, 16 Dec 2026 00:4x (owner 00:19: "check how github runs are doing") · **Model:** Opus · effort High
**Area (only these):** `tools/ci_precheck.py` (the width part: `busy_slots`, `job_census`, `slots_seen`, `width_line`, `share`, `split_width` and
their constants), `tools/ci_usage.py` ("Jobs at once"), `tests/test_ci_tools.py` (the width and 0653 tests; new ones at the end), CLAUDE.md (§2 "merge path first" bullet, §5 "Width")
**Not:** `decide` / `decide_plan` / `catchup_decision` and the merge-train text in CLAUDE.md §2 (0584e's open branch changes them); the workflow files, unless the proof shows it must be
**Waits for:** nothing. No version (`--no-version`)

## Goal

A branch's `[full run]` takes about 15 – 20 minutes again with 20 sessions open, not 75 – 110, and a merge still gets its jobs at once.

## What is wrong (measured by the lead on GitHub, 16 Dec 00:2x Amsterdam)

- 22 runs were open; every branch run had at most 9 – 11 jobs going and 10 was its width. Finished narrow runs took 101 – 108 min (21:23, 21:34, 21:39 UTC); full-width ones 10 – 13.
- **GitHub is not the limit.** Run 49672536914 on `main` (23:19 UTC) asked for all its 145 jobs: all started in the same minute, on top of ~125 others. Precheck jobs waited
  2 s (median of 61), the jobs of `main`'s runs 2 s (median of 473, longest 47 s). 345 – 358 jobs ran at one moment at 21:08 – 21:12 UTC; 267 at 23:23.
- **The rule's assumption is false.** `busy_slots` and `job_census` say "a job held back by max-parallel does not exist yet at GitHub and is not counted". It does exist: run
  49671157895 has 145 jobs, 144 of them created at 23:13 when its matrices opened, and the held-back ones are listed as `queued`, with `started_at` equal to `created_at` and no runner.
- So held-back jobs count twice against every new run: as jobs that "waited over 1 min" (→ a ceiling that is only the number we let run: 46, 73, 100, 98, 110, 108 tonight) and as
  `busy` (573 – 1,025 "slots busy"). Each narrow run makes the next one narrow. It feeds itself and only ends when nothing is open.
- A run's width is fixed when it starts: a run that began at 10 stays at 10 when 250 slots come free a minute later.
- The limit GitHub gives now: 360 standard jobs at once, full from 17 Dec 19:02 Amsterdam at the latest; 500 later by itself (CLAUDE.md §2). One pool for all repositories.

## Do

1. **Show it first** with a test that fails today: an API answer with two narrow runs (10 going, 120 `queued` since 10 min, their precheck started within 3 s) and nothing else → no ceiling,
   and `busy` is what really holds or wants a runner.
2. **Measure GitHub's limit only on jobs that nothing of ours holds back.** Lead's idea, better ones welcome: the `precheck` jobs (never in a matrix) and the jobs of runs that started at full width (`main`,
   claim holder, by hand). One of those queued over `WAIT_SEEN_S` → a ceiling, as today. A held-back job is never evidence.
3. **Count `busy` right:** jobs on a runner, plus what open runs will really start next (a full-width run's jobs that are still queued; a narrow run up to its own width).
4. **Choose the numbers by replaying a real evening, not by feel.** Take the runs of 15 Dec 20:00 – 16 Dec 01:00 UTC (arrival, jobs, job minutes – all in the API) and replay them at 360 and at 500 slots under:
   today's rule · the corrected count with `WIP_MIN` 10 · the same with a larger `WIP_MIN` (30, 40, 60) · every run at full width. For each: median and longest time of a branch run, and how long a
   merge run's jobs wait. A full run is ~145 jobs and ~670 job minutes, so ~2 minutes of all 360 slots: full width for everyone may be the best and simplest answer. Say so if the replay shows it, and take
   out what is then not needed.
   Target: branch run ≤ 20 min with 20 open, a merge run's jobs wait ≤ 2 min.
5. **The owner's rules from 0653 stay:** no fixed lower number, nothing stored between runs, the merge path never narrowed, the day GitHub gives more it shows by itself.
6. **The words:** the summary line and the notice no longer say "GitHub ran 110 jobs at once while 728 waited" when we held them. They say apart: on a runner · waiting for GitHub · held back by us.
   `ci_usage.py` "Jobs at once" the same.
7. CLAUDE.md §2 and §5 corrected, and one line in §8: held-back matrix jobs are listed as `queued`. Make these edits last, after merging `main` (0584e changes the same section).

## Already open branches

A run uses its own branch's copy of `tools/ci_precheck.py`: open branches stay narrow until they merge `main`. Check that a corrected run is not narrowed by old narrow ones beside it, and write in the
report the one line the lead can give to open sessions.

## Done when

- [ ] the test of step 1 failed before and passes now; 0653's other tests still hold or are changed with a reason
- [ ] the replay table is in the report, with the rule chosen from it
- [ ] a real `[full run]` of this branch beside ≥ 5 other open runs: its width, its time and the summary line in the report
- [ ] an independent test by a subagent that did not write the change: GitHub unreachable, a 502 on a job page, a ghost run with no jobs (47899524649, "queued" since 7 Dec), runs of other repositories
- [ ] queued and merged as CLAUDE.md §2 on `main` says at the moment the run is green; `main` contains the commit; report below; this row in TASKS.md "done"

## Not in this task

The merge train (0584e); the red clock check `test_lead_dropdown` (0657a and 0745b both fix it); fewer or shorter jobs.

## Report (filled in by the chat that did the task)

_Not started._
