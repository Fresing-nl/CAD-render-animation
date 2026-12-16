# 0752 – Branch runs crawl: the width rule counts its own held-back jobs as waiting for GitHub

**Who:** worker · **Status:** done (16 Dec) · **Branch:** `task/0752-width-held-back-jobs` or the session's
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

- [x] the test of step 1 failed before and passes now; 0653's other tests still hold or are changed with a reason
- [x] the replay table is in the report, with the rule chosen from it
- [x] a real `[full run]` of this branch beside ≥ 5 other open runs: its width, its time and the summary line in the report
- [x] an independent test by a subagent that did not write the change: GitHub unreachable, a 502 on a job page, a ghost run with no jobs (47899524649, "queued" since 7 Dec), runs of other repositories
- [x] queued and merged as CLAUDE.md §2 on `main` says at the moment the run is green; `main` contains the commit; report below; this row in TASKS.md "done"

## Not in this task

The merge train (0584e); the red clock check `test_lead_dropdown` (0657a and 0745b both fix it); fewer or shorter jobs.

## Report (filled in by the chat that did the task)

**What changed** (`tools/ci_precheck.py` width part, `tools/ci_usage.py`, tests, CLAUDE.md §2 / §5 / §8; no version)
- The census is now `open_runs` (the API calls) + `census_of` (a pure count the replay calls too). A work-in-progress
  run's matrix job (`MATRIX_JOBS`: test suite, real app, Windows install) queued over `WAIT_SEEN_S` is **held back by us**:
  never evidence of a ceiling and not busy. Evidence of a ceiling = a job nothing of ours holds back queued over 60 s: a
  single job (precheck, build, verdict, release), a job of `main`, of a run started by hand, of the claim holder's push run
  (`never_held`), or of another repository. `busy` = on a runner + waiting for GitHub (outside this run).
- `WIP_MIN` 10 → **60** (from the replay below); `share` gives a run of ≤ `WIP_MIN` jobs all of them. Reserves,
  `SLOTS`, `CEILING_FLOOR`, the merge path: unchanged. GitHub's job status `waiting` (an approval wait) no longer counts.
- The words: "GitHub gives what we ask: 267 on a runner · 0 waiting for GitHub · 1074 held back by us. This run: 145 jobs
  at once." With a ceiling: "GitHub ran N jobs at once while M that nothing of ours holds back waited over 1 min – … Now:
  … held back by us (or waiting for GitHub)". `ci_usage.py` "Jobs at once" and "Busiest minutes": the same three columns.
- `tasks/0752/replay.py` = the replay (below); it calls the real `census_of`, `share`, `split_width`.

**Step 1 test** `test_0752_held_back_jobs_are_no_ceiling_and_take_no_slot`: with 0.2.573's code it failed (ceiling 21,
busy 260); now no ceiling, busy 20, held 240, width all 145. 0653's tests hold; changed with a reason: the summary
words (three apart), and `share`'s numbers for `WIP_MIN` 60.

**Replay** (`python3 tasks/0752/replay.py <ci_usage cache> --from 2026-12-15T17:00:00+00:00 [--squeeze 2]`): the 89
runs of 15 Dec 17:00 – 24:00 UTC (8,963 jobs, 19 on the merge path) from the API, each job its own minutes that
evening; GitHub = a pool of 360 or 500 runners handed out in the order jobs became startable. Today's rule in the replay
gives 104 – 110 min branch runs – what was measured that evening (101 – 108). "Squeezed 2 x" = the same runs arriving
twice as close (a busier evening). Branch runs = full / lane / catch-up runs of > 40 jobs not on the merge path.

89 runs from 15 Dec 17:00 to 16 Dec 00:00 UTC, 8963 jobs, 19 on the merge path
| Rule | Slots | Branch runs | Branch run min (median / longest) | Over 20 min | Width (median) | Merge runs | Merge job wait min (median / longest) | Merge run min (median) | Runs open (most) |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| today (0.2.573) | 360 | 51 | 104.5 / 109.9 | 32 | 10 | 19 | 0.0 / 2.3 | 10.0 | 25 |
| count, WIP_MIN 10 | 360 | 53 | 11.5 / 108.2 | 2 | 143 | 19 | 0.0 / 2.3 | 10.0 | 9 |
| count, WIP_MIN 30 | 360 | 53 | 11.5 / 29.3 | 2 | 143 | 19 | 0.0 / 2.3 | 10.0 | 8 |
| count, WIP_MIN 40 | 360 | 53 | 11.5 / 22.5 | 2 | 143 | 19 | 0.0 / 2.3 | 10.0 | 8 |
| count, WIP_MIN 60 | 360 | 53 | 11.5 / 18.7 | 0 | 143 | 19 | 0.0 / 2.3 | 10.0 | 8 |
| count, WIP_MIN 60, reserve 150 | 360 | 53 | 11.6 / 23.3 | 1 | 142 | 19 | 0.0 / 0.2 | 9.8 | 8 |
| every run full width | 360 | 53 | 11.5 / 18.7 | 0 | 143 | 19 | 0.0 / 2.8 | 10.1 | 9 |
| today (0.2.573) | 500 | 51 | 103.8 / 109.9 | 32 | 10 | 19 | 0.0 / 0.0 | 9.8 | 25 |
| count, WIP_MIN 10 | 500 | 53 | 11.5 / 109.9 | 3 | 143 | 19 | 0.0 / 0.0 | 9.8 | 9 |
| count, WIP_MIN 30 | 500 | 53 | 11.5 / 28.0 | 3 | 143 | 19 | 0.0 / 0.0 | 9.8 | 8 |
| count, WIP_MIN 40 | 500 | 53 | 11.5 / 20.8 | 3 | 143 | 19 | 0.0 / 0.0 | 9.8 | 8 |
| count, WIP_MIN 60 | 500 | 53 | 11.5 / 18.7 | 0 | 143 | 19 | 0.0 / 0.0 | 9.8 | 8 |
| count, WIP_MIN 60, reserve 150 | 500 | 53 | 11.6 / 18.7 | 0 | 142 | 19 | 0.0 / 0.0 | 9.8 | 8 |
| every run full width | 500 | 53 | 11.5 / 18.7 | 0 | 143 | 19 | 0.0 / 1.0 | 9.8 | 8 |
squeezed 2.0 x: 89 runs from 15 Dec 17:00 to 16 Dec 00:00 UTC, 8963 jobs, 19 on the merge path
| Rule | Slots | Branch runs | Branch run min (median / longest) | Over 20 min | Width (median) | Merge runs | Merge job wait min (median / longest) | Merge run min (median) | Runs open (most) |
| --- | ---: | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: |
| today (0.2.573) | 360 | 51 | 107.4 / 118.3 | 43 | 10 | 19 | 0.0 / 1.4 | 10.0 | 45 |
| count, WIP_MIN 10 | 360 | 53 | 13.2 / 121.2 | 16 | 141 | 19 | 0.1 / 2.3 | 10.1 | 19 |
| count, WIP_MIN 30 | 360 | 53 | 13.8 / 39.9 | 15 | 108 | 19 | 1.2 / 3.0 | 11.2 | 15 |
| count, WIP_MIN 40 | 360 | 52 | 13.8 / 38.0 | 16 | 104.5 | 19 | 1.4 / 2.8 | 11.7 | 16 |
| count, WIP_MIN 60 | 360 | 53 | 14.5 / 27.6 | 10 | 93 | 19 | 1.5 / 3.7 | 11.5 | 15 |
| count, WIP_MIN 60, reserve 150 | 360 | 53 | 17.3 / 25.5 | 11 | 60 | 19 | 0.8 / 3.1 | 10.6 | 15 |
| every run full width | 360 | 53 | 13.7 / 28.3 | 6 | 143 | 19 | 2.6 / 7.8 | 13.3 | 14 |
| today (0.2.573) | 500 | 51 | 105.8 / 115.1 | 43 | 10 | 19 | 0.0 / 0.0 | 9.9 | 44 |
| count, WIP_MIN 10 | 500 | 53 | 11.8 / 110.0 | 9 | 141 | 19 | 0.0 / 0.2 | 9.9 | 17 |
| count, WIP_MIN 30 | 500 | 53 | 11.8 / 33.7 | 12 | 133 | 19 | 0.0 / 0.3 | 9.9 | 14 |
| count, WIP_MIN 40 | 500 | 53 | 12.0 / 22.2 | 11 | 128 | 19 | 0.0 / 0.6 | 9.9 | 13 |
| count, WIP_MIN 60 | 500 | 53 | 12.1 / 18.9 | 0 | 141 | 19 | 0.0 / 1.1 | 9.9 | 13 |
| count, WIP_MIN 60, reserve 150 | 500 | 53 | 15.4 / 23.5 | 2 | 68 | 19 | 0.0 / 1.3 | 10.0 | 14 |
| every run full width | 500 | 53 | 12.0 / 18.7 | 0 | 143 | 19 | 0.0 / 3.2 | 10.1 | 13 |


**Rule chosen: the corrected count with `WIP_MIN` 60.** On the real evening it equals "every run full width" (branch
runs 11.5 min median, 18.7 longest, none over 20). At twice the runs it keeps the branch runs nearly as short (14.3 /
27.3 at 360) and merge jobs waiting much less (longest 3.5 min against 7.8 at full width; at 500: 1.2 against 3.2).
`WIP_MIN` 10 – 40 leave one run that started narrow crawling for 22 – 123 min (a width is fixed when a run starts). Full
width for everyone was not taken: it is the same on a quiet evening and worse for merges on a busy one. The merge
waits of 2.3 min at 360 slots on the real evening (21:08 UTC) are the same under every rule: main's own runs filled the
pool that minute. Not in the data: other repositories' jobs (the enterprise pool is shared), and Windows parts keep
their measured minutes (their wait for the build included).

**Real `[full run]`** 49683479305 (bb7ec2b, 16 Dec 00:27 – 00:42 UTC): **15.2 min** push to verdict, beside ~22 other
open runs (4 in progress, 19 queued at the run level). Its summary: "**Width:** work in progress: all 145 jobs at once
(266 slots busy in other runs)" and "**Jobs at once:** GitHub gives what we ask: 267 on a runner · 0 waiting for GitHub ·
1074 held back by us. This run: 145 jobs at once." 0.2.573 would have read a ceiling of 267 and given it 10. GitHub's 360
limit did bite: 96 of its jobs waited ~2 – 4 min for a runner, all running after ~5 min.

**Independent test** (a subagent that did not write the change): `tests/test_ci_width_0752_independent.py`, 78 tests –
GitHub unreachable (and the precheck's `main()` still writes `par`), a 502 on one job page (retried, then only that run
left out), a ghost run with no jobs, other repositories, malformed times, statuses, run ids, claims, `split_width` over
random sizes, `ci_usage.minute_rows`. It found one real fault: a **pull-request run of the claim branch** was taken as
full width (its queued jobs a false ceiling again) – fixed (`never_held` takes only the push run). Its notes, not changed:
`_org_repos` reads one page of 100 repositories; `job_census`'s default `api` is bound at definition.

**Runs:** 1 lane run (green), 1 `[full run]` (green, 15.2 min), the land run 49692770167 (lane mode: no version, green, 7 min), then the fast-forward of `main` to 0aa3949 (main had gained queue-file commits only).

**Already open branches:** a run uses its own branch's `tools/ci_precheck.py`, so they stay narrow (at 10) until they
merge `main` – but they no longer narrow a corrected run (their held-back jobs are not counted: 1,074 of them beside this
task's run). The line for open sessions: **"Merge `main` into your branch before your next push (`git fetch origin main &&
git merge origin/main`): until then your runs use the old width rule and may crawl at 10 jobs at once (task 0752)."**

**Open:** the claim holder's catch-up and a lane run on the claim branch look alike to other runs (the census takes the
claim branch's push run as full width; a lane push of it is still narrowed by its own precheck – unlikely after the
claim). A run's width stays fixed from its start (GitHub cannot widen a running matrix).
