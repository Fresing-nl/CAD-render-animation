# 0386 – CI: every catch-up also runs the PC check and the test tour; 8 real-app groups; new test times

**Who:** worker · **Status:** done (29 Nov, no version) · **Branch:** `task/0386-catchup-pccheck-tour`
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

- [x] Precheck tests for row A; full run green (`[full run]`, tools task with no app version)
- [x] Rows B and C in; measured job counts and longest job, before and after, in the report
- [x] CLAUDE.md section 5: the catch-up line says it runs the PC check and the tour; the `[full run]` stop-gap line
      in section 2, if a worker added one, removed
- [x] Merge with the version claim (CLAUDE.md section 2) like every task

**Running beside it:** 0353 (merging, 0.2.278), 0377, 0379 (changes `tools/ci_check_pccheck.py` – hands off;
`ci_real_app.py` only after it merged).

---

## Report (filled in by the chat that did the task)

**Chat / date:** worker, Claude Code on the web, 28–29 Nov 2026. On `main` at 3a5bd26 (no version: tools and documents only).

**What changed:**
- **A** – `tools/ci_groups.py` `CATCHUP_ALWAYS` = pccheck, pccheck2, tour, tour2: every catch-up plan adds the real-app
  groups that hold them (looked up by test name in `ci_real_app.GROUPS`, so regrouping is safe); a catch-up's real-app
  jobs start slowest first. Lane runs and full runs unchanged. Tests in `tests/test_ci_tools.py`: a catch-up with no
  test named (and with only documents, a module, a branch test file) still runs the four; exactly the groups that hold
  them; a lane run still never runs them; a full run still runs every group.
- **B** – `tools/ci_real_app.py` `GROUPS` 10 → 8: paths-heavy's `pccheckheavy` joined `pccheck` (a group lane runs never
  pick – putting it in `ui` first would have made lane runs touching ui run Heavy; `test_lane_plan_every_group_is_valid`
  caught it), `panel` / `setup` / `firstsetup` joined `ui`, `callouts` joined `machines`. So every catch-up also runs the
  PC check Heavy (scaled down) on the merged code.
- **0387's group 3 note:** no hang – its re-run passed in 28.7 min (slowest: two `test_tour.py` tests, 233 + 210 s);
  the 40 min is our own `timeout-minutes` of the pytest job, and the two orphan Python processes are what ran at the
  cut. The two job slots row B freed went to the pytest groups: `PYTEST_GROUPS` 8 → 10. A full run still starts at most
  20 test jobs at once (10 + 1 demo + 8 + build).
- **C** – `tools/ci_times.json` recorded from runs 46188364624 (brief), 46195372703 (this task's first full run),
  46228279966, 46224887831, 46216801134 (29 Nov); groups rebalanced.
- CLAUDE.md sections 2 and 5: the catch-up line names the PC check and tour; group counts. No `[full run]` stop-gap line
  had been added, nothing to remove.
- `TASKS.md`: the lead had put 0386's row in the Done table, which broke the precheck's table check; moved it.

**Tested and measured:**
- `tests/test_ci_tools.py` 91 passed locally; `ci_precheck.py` clean.
- Before (run 46195372703, 8 pytest + 10 real-app): 30 jobs, 38.7 min, longest job pytest group 8 at 38.2 min; group 3
  took 22–38 min over 15 runs of 28–29 Nov and stopped twice at the 40-min limit (0387).
- After (run 46267146627, 10 pytest + 8 real-app, green): 30 jobs, **32.6 min**, 20 test jobs at once; longest job
  pytest group 6 at **32.0 min**; pytest groups 17.5–32.0 min; real-app groups 10.8–26.0 (machines with callouts 26.0,
  pccheck with Heavy 21.5).
- **D – the first real catch-ups** (before this change was on main): 46208318637 (ccr-2202f69f, 39.1 min) and
  46211624168 (task 0394, 30.1 min), both green, 20 jobs each. They saved little: main had brought many files, so they
  ran all 8 pytest groups and 8–9 of 10 real-app groups; skipped were the Windows jobs, the demo and one PC-check group.
  No catch-up went red, so nothing was added to the core list.
- Runs: 2 full (46195372703 rows A + C, 46267146627 all rows), then the merge of main (task files only, no run) and the
  fast-forward's docs run 46270241785.

**Open points / follow-up tasks:**
- One pytest group still reached 32 min on a busy evening (planned 23): `test_tour.py` alone is ~7–14 min. If a group
  nears 40 min again, split `test_tour.py` (its build and its automatic run) rather than add groups.
- The next record should come from a run on the new groups (`ui` and `machines` still carry the old groups' job times
  for "slowest first").
- Catch-ups save little while `main` brings many files at once; the saving is mostly the Windows jobs and the demo.
