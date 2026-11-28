# 0386 – CI: every catch-up also runs the PC check and the test tour; 8 real-app groups; new test times

**Who:** worker · **Status:** running · **Branch:** `task/0386-catchup-pccheck-tour`
**Started by:** lead, 28 Nov 2026 23:xx (owner: "sometimes 4–10 updates are made without me testing on my PC") ·
**Model:** Opus · effort Medium
**Area:** Quality & delivery lane – `tools/ci_groups.py`, its tests, `tools/ci_times.json`; **row B only after 0379
is merged:** `tools/ci_real_app.py` `GROUPS`. CLAUDE.md section 5 (the catch-up line) only. No app code.

## Why

0383 (done 28 Nov) added the catch-up run. Its report says the catch-up runs neither the PC check nor the test tour on
the merged code and leaves that to the owner's PC check after each update. The owner often installs only every 4–10
updates, so **every merge must run the PC check and the tour itself**. Until this task lands, workers put `[full run]`
on their merge push.

## Rows

- **A – catch-up always runs the PC check and the tour.** In `catchup_plan` / `lane_plan(..., catchup=True)`, always
  add the real-app groups that hold `pccheck`, `pccheck2`, `tour` and `tour2` (today: `pccheck`, `pccheck-b`, `tour`,
  `tour-b`). Look the groups up by those test names, not by group name, so row B can regroup safely. Precheck tests
  for this: a catch-up with no test named still runs these four, and a full run is unchanged. Starts now
  (`ci_groups.py` is free).
- **B – 10 → 8 real-app groups (0383's open point), after 0379 has merged:** tour 11.7 + paths-heavy 9.5, pccheck
  10.8 + machines 9.8 by 28 Nov's times, or what the new times say. A full run then starts at most ~18 test jobs at
  once. Keep row A's lookup working.
- **C – new test times:** `ci_status.py --run 46188364624 --record` (the 8 pytest groups took 18.6–38.0 min, balanced
  on 25 Nov times) plus the times from your own full run. Rebalance the pytest groups.
- **D – check the first real catch-up run** (0383's open point). Name it in the report: jobs, minutes, green or not.
  If one went red for a reason a full run would have caught, add the file that caused it to the core list.

## Done when

- [ ] Precheck tests for row A; full run green (`[full run]`, tools task with no app version)
- [ ] Rows B and C in; measured job counts and longest job, before and after, in the report
- [ ] CLAUDE.md section 5: the catch-up line says it runs the PC check and the tour; the `[full run]` stop-gap line
      in section 2, if a worker added one, removed
- [ ] Merge with the version claim (CLAUDE.md section 2) like every task

**Running beside it:** 0353 (merging, 0.2.278), 0377, 0379 (changes `tools/ci_check_pccheck.py` – hands off;
`ci_real_app.py` only after it merged).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured:**

**Open points / follow-up tasks:**
