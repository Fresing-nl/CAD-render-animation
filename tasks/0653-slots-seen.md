# 0653 – Jobs at once: use the limit GitHub really gives, found anew at every run

**Who:** worker · **Status:** done · **Branch:** `claude/zealous-meitner-dwonm1`
**Started by:** lead, 11 Dec 2026 (owner 20:43) · **Model:** Opus · effort Medium · **Place:** Claude Code on the web
**Area (only these):** `tools/ci_precheck.py` (`busy_slots`, `share`, the run summary's width line), `tools/ci_usage.py`
(a "jobs at once" section), `tests/test_ci_tools.py` (append at the end), CLAUDE.md section 5 "Width" and the
"merge path first" bullet of section 2. Raises **no version** (`--claim --no-version`: nothing in the app changes).
**Beside:** 0584b (`ci_status.py`, `merge_train.py`) and 0585d1 may run at the same time – whoever merges second
merges `main` first (tests are appended at the file's end).

## Goal

The precheck sizes each run by the number of jobs GitHub **really** runs at once – measured at that moment, not a
fixed number – so a merge gets its jobs first while GitHub gives less than 500, and **the day GitHub lifts its limit,
the runs go full width by themselves**. Nothing may hide a fix from us or make GitHub think our own rule is the limit.

## Background

- `SLOTS = 500` (GitHub Enterprise since 10 Dec). Measured 11 Dec (lead): the organization ran **59 Linux + 17
  Windows = 76 jobs at once while 127 Linux jobs waited** (16:34 UTC); the morning's peak was 75. So the precheck thinks
  ~420 slots are free that do not exist: work-in-progress runs ask for every job, and the claim holder's catch-up waits
  behind them in GitHub's first-come queue (the 00h / 01h addenda's risk). Ticket #5132294 with GitHub: no answer yet.
- The owner's rule (20:43): **no fixed lower number.** A fixed 75 would stay after GitHub fixes the limit and we would
  never notice; and if our runs stop asking for more jobs, GitHub's engineers would see no waiting jobs and could think
  the only limit is ours.
- Today `busy_slots` counts this workflow's other jobs running or queued; `share` gives a work-in-progress run what is
  free of `SLOTS` beyond `MERGE_RESERVE` / `IDLE_RESERVE`, at least `WIP_MIN`; the merge path always gets every job.

## Do

1. **Measure the ceiling at every precheck.** `busy_slots` (or a sibling) returns running and waiting apart. When
   jobs have waited for a runner **longer than 60 s** (`created_at` / the job's own queued time) while others run, the
   number running then is **the ceiling seen** (count every repository of the organization the API lets you read;
   say in a comment what it cannot see). No waiting jobs → no ceiling seen → `SLOTS` (500) as today.
2. **`share` uses `min(SLOTS, ceiling seen)`** when a ceiling is seen, never below `WIP_MIN` for a work-in-progress run.
   No number is stored in a file or carried from run to run: the next run measures again, so a lifted limit shows at
   once. Guard against a moment when GitHub is short of runners for everyone (10 Dec evening: 3 h waits) – a ceiling seen
   below 60 counts as 60 (say so in the summary line).
3. **The merge path is never narrowed** (`main`, the claim holder's catch-up / full run, a run started by hand): it
   keeps asking GitHub for every job at once. That is also our standing test of the limit – a main run's 125 jobs show
   at once whether GitHub gives more than before.
4. **Say it in every run's summary** (one line, also as a notice annotation when a ceiling is seen): "GitHub ran N jobs
   at once while M waited over 1 min – Enterprise should give 500 (ticket #5132294). This run: W jobs at once." and,
   with no ceiling: "No jobs waiting – full width (SLOTS 500)."
5. **`ci_usage.py --since …`: a section "Jobs at once"** – per hour the most jobs running at one minute and how many
   waited then (`busiest` already counts both per minute), and the first hour in the window where more than 100 ran at
   once ("the limit looks lifted"). The lead runs it at status checks.
6. **Tests** (`test_ci_tools.py`, fake API answers): no waiting jobs → full width; 76 running + 127 waiting over 60 s →
   a work-in-progress run of 125 jobs gets what is free of 76 beyond the reserve (at least `WIP_MIN`); jobs waiting
   under 60 s → no ceiling; a ceiling of 12 → counted as 60; the merge path → 0 (all) in every case; the summary lines.
7. CLAUDE.md: the "Width" paragraph and the "merge path first" bullet say the ceiling is measured at every run.

## Done when

- [ ] the ceiling is measured at every precheck and never stored; with no waiting jobs every run is full width
- [ ] the merge path always asks for every job; work-in-progress runs fit under the ceiling seen
- [ ] every run's summary says the ceiling seen (or "no jobs waiting"); `ci_usage.py` has "Jobs at once"
- [ ] tests above pass; one real run of this branch shows the summary line (a lane run is enough)
- [ ] report: the line from that run, and `ci_usage.py --since <today 08:00>`'s "Jobs at once" table; merged with
      `--claim --no-version`

## Not in this task

Asking GitHub (the owner's ticket); helper runs (removed in 0583a); the claim and the merge queue (0584b).

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 11 Dec 2026 (branch `claude/zealous-meitner-dwonm1`)

**What changed:**
- `tools/ci_precheck.py`: `job_census` counts the organization's jobs at the moment of the precheck (every repository
  `orgs/Fresing-nl/repos` lists – 6 on GitHub; private ones the token cannot read are not counted, said in the line):
  running, waiting, waiting over `WAIT_SEEN_S` (60 s), and busy (outside this run). Jobs waited over 60 s → the number
  running is the ceiling; `slots_seen` = min(500, max(60, ceiling)), none waiting = 500. `share(..., slots)` sizes work in
  progress against it; the merge path stays 0 (all). Nothing stored. `width_line` = the summary line "Jobs at once"
  (also a `::notice` when a ceiling is seen). `busy_slots` is kept (its test) but no longer used.
- `tools/ci_usage.py`: section "Jobs at once" (`jobs_at_once`: per hour the most running at one minute, waiting then,
  first hour with more than 100); `busiest` now built on `minute_rows`; `gh` asks a failing call twice more (a 502 on a
  job page ended the first try).
- `tests/test_ci_tools.py`: 5 tests (no waiting → full width; 76 running + 127 waiting → a WIP run of 125 gets
  WIP_MIN, merge path all; waits under 60 s → no ceiling; a ceiling of 12 → 60; GitHub down → nothing; never stored;
  the usage table). CLAUDE.md: the merge-path bullet (section 2) and the Width paragraph (section 5).

**Tested and measured** (web machine, 4 cores; GitHub):
- `tests/test_ci_tools.py`: 164 passed locally.
- Lane run 48862868625 (green), its summary: "**Jobs at once:** GitHub ran 95 jobs at once while 13 waited over 1 min –
  Enterprise should give 500 (ticket #5132294). This run: 10 jobs at once. Counted: 6 repositories of Fresing-nl
  (private ones the token cannot read are not counted)." Width: "work in progress: 10 jobs at once (108 slots busy in
  other runs, 95 in all)".
- `ci_usage.py --since 2026-12-11T07:00`, "Jobs at once" (it listed runs from 16h on only):

  | Hour (UTC) | Most running | Waiting then | At |
  | --- | ---: | ---: | --- |
  | 11 Dec 16h | 80 | 200 | 16:58 |
  | 11 Dec 17h | 86 | 65 | 17:58 |
  | 11 Dec 18h | 88 | 0 | 18:29 |
  | 11 Dec 19h | 96 | 31 | 19:51 |

  No hour with more than 100 jobs at once: the limit is not seen lifted.
- Runs: 1 lane; 1 `[full run]` (10 jobs at once while GitHub ran ~95 – this task working; ~70 min) whose r37 (lessons undo, `lessoni`, not touched here) failed once and went green on "Re-run failed jobs"; 1 lane run of the merge with main (green); the fast-forward of main runs it again.

**Open points / follow-up tasks:**
- `ci_usage.py` counts this workflow's runs only (the precheck counts the organization); its window began at 16h UTC
  although `--since` was 07:00 – worth a look if the lead needs the morning.
- With the ceiling at ~90 a work-in-progress full run gets ~10 jobs at once while others run: a `[full run]` then takes
  far longer than 11 min. That is the brief's intent (merges first), but the lead may want to watch WIP waiting times.
