# 0466 – CI: a waiting run gets more jobs when slots free up

**Who:** worker · **Status:** done – merged into `main` 30 Nov 22:4x (2daa4c70, no version), branch `ccr-94d1c0eb-iy6825`. **`tools/ci_precheck.py`: push your changes to it only
after 0464 batch 1 has merged** (it is green and waits for the claim; update your branch to `main` first) ·
**Branch:** the session's own
**Started by:** lead, 30 Nov 2026 (owner 17:2x: "only Fresing Render is using GitHub now" – yet 14 of 40 slots were in
use while 8 runs crawled at 1–4 jobs each) · **Model:** Opus · effort High
**Area:** `tools/ci_precheck.py` (the width part: `share`, `count_wip`, `split_width` and what calls them),
`tools/ci_status.py` (only if a run's "green" check must learn about reused groups), `.github/workflows/tests.yml`,
`tests/test_ci_tools.py`, CLAUDE.md section 2 (the CI / width lines), CHANGELOG (no version raise of its own unless the
tools say so – follow 0400's and 0438's way).
**Not:** app code; `SLOTS`' value (0384 sets the organization's 60 on transfer day); the merge path (main and the
claim holder's catch-up keep every job at once – point 7 only adds the claim holder's full run to it); the version claim rules (0438).

## Why

Task 0400's width rule gives each work-in-progress run `(SLOTS − reserve) / runs going now` jobs at once, **fixed when
the run starts** (`max-parallel` can't change later). When ten runs start together, each gets 2 – and keeps 2 after the
others have finished. At 17:2x on 30 Nov: 8 runs, 14 of 40 slots busy, 26 empty, jobs held back for up to 3 hours.
Free slots must go to the runs that are waiting, without ever making a merge wait.

## Do

1. **Measure first (short):** from the last two days' runs (`gh api …/actions/runs`, jobs' start / end times), how
   many slots stood empty while jobs were held back by `max-parallel`, in job-hours. Put the number at the top of your
   report – it says how much this task is worth.
2. **Pick a way and say why** (in the report, before building). The lead's preferred way – check it, a better one
   wins:
   - **Groups that are already green on the same commit are reused:** each test group / real-app group / Windows part
     records its result keyed on the commit (tree) and group; a job that starts and finds its group already green on
     this exact tree ends in seconds as passed. (Also useful by itself: a red run's re-run only runs what failed.)
   - **A helper run picks up held-back jobs:** when slots free up (at the end of any run – its last job – and in every
     precheck), the tools look for work-in-progress runs with jobs still held back and, if at least N slots are free,
     start a **second run on the same commit** (`workflow_dispatch` with the run's own token) that runs only those held
     groups at the width that is free now. The first run's held jobs then find their groups green and end at once.
     Nothing that has started is ever cancelled.
   - Rejected unless you find otherwise: cancelling a narrow run and starting it again (throws away running jobs);
     jobs that wait inside a runner for a slot (they occupy the slot they wait for).
3. **Keep the merge path first:** a helper run is work in progress – it uses only the slots left after the reserve, and
   never starts while a claim holder's catch-up or a main run is waiting for jobs. Both runs on a commit must count as
   one green result for `ci_status.py` (the train 0464 and every task read "newest full run green on the branch head").
4. **Guards:** at most one helper per commit; nothing for runs with fewer than ~3 jobs held back; a `stale` run
   (newer push) gets no helper; GitHub not reachable → today's behaviour. Every decision printed in the precheck's
   "Width" line, so the lead can read it in a log.
5. **Tests** in `tests/test_ci_tools.py` (fake API answers, like 0400's and 0438's): the width numbers, when a helper
   starts and when not, reuse of a green group, both runs counted as one green result, the merge path untouched.
6. **Try it for real** on your branch: push `[full run]` while other runs are busy, show in the report that held-back
   jobs got picked up (run ids, slots in use before / after).
7. **Added by the lead 30 Nov 21:2x (owner's yes): a claim holder's FULL run is on the merge path too.** Today
   `ci_precheck.on_merge_path` gives every job at once only to `mode == "catchup"` of the claim holder's branch. A
   claim holder whose last push must run full (0432, 30 Nov: its push changed `tests/data/compat/fields.json` beyond
   the merge of `main`) got "Width: work in progress: 3 jobs at once" and its run 46462509723 took 3.5 h while every
   other task waited for the claim. 0438 did not change this. Fix: the claim holder's branch is on the merge path in
   mode `full` as well as `catchup` (and `wip_runs` keeps leaving it out, as today); a `[full run]` pushed **before**
   the claim stays work in progress. A test in `tests/test_ci_tools.py`: claim holder + full → merge path; another
   branch + full → work in progress; claim holder + lane → work in progress. One line in CLAUDE.md section 2's
   "Width" paragraph. This is the only change to the merge path this task makes.


## Done when

- [x] Report: the measured empty job-hours, the way picked and why, the real try with run ids, what is still open
- [x] Merge path and claim unchanged apart from point 7 (tests show it); CLAUDE.md section 2 explains the new width in a few lines
- [x] Merged through the claim / the train as usual

**Running beside it:** 0464 (merge train – it reads `ci_status.py`; tell the owner in your report push when your change
reaches `main`, so the train's session updates its branch), 0384 (prepared branch, unmerged – it changes addresses in
`ci_precheck.py` / `ci_status.py`; touch no address lines), 0465 (study, `[skip ci]`).

## Report (filled in by the chat that did the task)

**In short (for the owner):** when test slots free up on GitHub, a run that is crawling at 1–4 jobs now gets a
**helper run** on the same commit ("Helper for run N" in the Actions list) that runs its waiting test groups at once.
The run's own result still says everything: its jobs take the helper's results. Merges still go first.

**Measured (point 1):** 28 Nov 19:00 → 30 Nov 19:00, 172 runs of `tests.yml` plus the jobs of the owner's other
repositories (`tools/ci_usage.py`'s data, counted minute by minute): slots stood empty while jobs were held back by
`max-parallel` for **412 job-hours** (all 40 slots), **308 job-hours beyond the 6-slot reserve** – 295 of them on 30 Nov
alone (task 0400's width came in on 29 Nov; before it: 13). On 1,222 of the 2,880 minutes at least 3 jobs could have
run. 30 Nov 17:25: 11 jobs running, 36 held back.

**The way (point 2): the lead's preferred one, both halves, plus one change.**
- A **sweep** (`tools/ci_helper.py --sweep`) in every precheck and every verdict starts ONE helper run
  (`workflow_dispatch` of `tests.yml`, inputs `helper_for`, `sha`, `groups`, its own concurrency group, mode **helper**)
  for a narrow run with ≥ 3 held jobs while slots are free beyond the reserve.
- **Reuse by twin:** each test job's first step looks at the same job in the other run; whoever *started* the group
  first runs it. Change from the brief: not "a group already green is reused" alone – a group can be in the middle of
  running in the helper when the run's own job comes up, so the run's job **waits** for it (one look a minute) and
  takes its result. That holds a slot, but only one of the run's own width, never more than running it again would.
  Rejected, as in the brief: cancelling and restarting narrow runs; a "hand-over" that ends the job green and lets the
  verdict wait (the job's own result would lie, and a re-run of failed jobs could not help).
- Why it is safe for merges: helpers are work in progress (the reserve stays free; jobs about to get a runner and the
  sweeping run's own width are counted busy); nothing while a run on main, the claim holder's or a run by hand waits
  for a runner; a merge-path run's precheck starts no helper; the claim holder's own run, when it started narrow
  before its task took the claim, is helped first. Main and the claim holder's catch-up keep every job at once.
- Both runs = one result (point 3): the run's jobs carry the helper's results, so its verdict, `ci_status.py`
  (`find_run` never takes a helper), the reuse on main, the docs / catch-up basis and the train read the run as
  before; a helper run alone proves nothing (`run_is_proven`).

**Independent review** (a helper agent that did not write the code, two rounds): no false green, no deadlock in the
first round, but 8 points – slots double-counted (the sweeping run's own jobs, jobs about to start), the merge-path
guard ending after 2 min, a cancelled helper making the run red, API load while waiting, stale helpers left running,
the verdict's checkout able to turn a run red, the helper taking groups the run was about to start. Second round: my
"a report push is not stale" made a helper test the newer commit – `ci_status --wait` on that commit would have read
the helper as the branch's result (a false green) and helpers would have been started again and again. All fixed and
each pinned by a test (`tests/test_ci_tools.py`, 15 tests of task 0466; 126 in the file).

**Point 7 (claim holder's full run):** `ci_precheck.on_merge_path` now puts the claim holder's branch on the merge
path in mode `full` as well as `catchup`; a `[full run]` pushed before the claim, a lane run and another branch's full
run stay work in progress, and `wip_runs` still leaves the claim holder out
(`test_claim_holders_full_run_is_on_the_merge_path`). CLAUDE.md sections 2 and 5 say so.

**Real try (point 6):** GitHub was quiet when it could finally run (21:59 UTC, after batch 1): besides this branch
only train batch 2 and a main run. What the live runs show:
- `[full run]` 46511981276 (green, 33 min, 30 jobs): the precheck gave it 24 jobs at once and its sweep said "22 jobs
  running, 0 about to start, reserve 16 (claim held) → 2 of 40 slots free · this run starts 22 jobs itself → 0 left for
  helpers · no run has jobs held back". Its verdict's sweep, 34 min later: "21 jobs running, 13 about to start, reserve
  6 → 0 of 40 slots free · run 46513685097 (0340): 3 held – only 0 slots free: no helper".
- Merge of `main` after the claim, 46518156304 (lane, green); `main`'s run 46518714172: "main: every job at once ·
  helpers: this run is on the merge path: it takes its slots first – no helper started now".
- So the guards and the counting worked live; **a helper run itself was not seen yet**: no narrow run with free slots
  came up, and runs started before this was on `main` print no plan (they can't be helped). The first busy hour with
  branches that merged 2daa4c70 will show it – `ci_status.py` names a helper under the run it helps, the precheck's
  Width lines say why one did or did not start. The lead may want to read one such hour (`ci_usage.py --since`).

**Runs:** one `[full run]` (46511981276, green), the merge of `main` after the claim (46518156304, lane – a no-version
branch never gets a catch-up, as for 0400 / 0438 –, green), then the fast-forward of `main` to 2daa4c70 (30 Nov 22:4x);
`main`'s own full run 46518714172 tests the combination. No red run.

**Open:**
- Jobs of the owner's other repositories and of other workflows of this one are not counted; the reserve covers them.
- Group times are not recorded (`--record`) for groups that ran in a helper; `wip_runs` counts a helper as a run.
- A red helper run shows as a red "Tests" run in GitHub's list (read the run it helps; `ci_status.py` does).
- Windows parts are never taken by a helper (it has no build); the old runs of today print no plan, so only runs
  started after this reaches `main` (and branches that merged it) get helpers.
