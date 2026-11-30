# 0466 – CI: a waiting run gets more jobs when slots free up

**Who:** worker · **Status:** running (30 Nov, branch `ccr-94d1c0eb-iy6825`; 0438 merged 17:27). **`tools/ci_precheck.py`: push your changes to it only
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

- [ ] Report: the measured empty job-hours, the way picked and why, the real try with run ids, what is still open
- [ ] Merge path and claim unchanged apart from point 7 (tests show it); CLAUDE.md section 2 explains the new width in a few lines
- [ ] Merged through the claim / the train as usual

**Running beside it:** 0464 (merge train – it reads `ci_status.py`; tell the owner in your report push when your change
reaches `main`, so the train's session updates its branch), 0384 (prepared branch, unmerged – it changes addresses in
`ci_precheck.py` / `ci_status.py`; touch no address lines), 0465 (study, `[skip ci]`).
