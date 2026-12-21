# 0791 – Tests that fail at random

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0791-tests-that-fail-at-random`
**Area:** the tests named below and the code they test. Not `tests/test_tour.py` (0655e and 0772 change it), not the merge train and `tests/test_ci_tools.py` (0792).

## Goal

A red run means a real fault. Today a random red costs the task a second run, and every task behind it waits.

## Seen (16 – 21 Dec)

| What | Where |
| --- | --- |
| PC check `web3d.surroundings`: Chromium without a window "did not finish in 45 s" | run 50918685068, real app r35 |
| Real app `switch`: "the pill is drawn", 21/23 | the first attempts of runs 50890206799 and 49671162524 – green when re-run |
| "Workspace > Full access: the redo panel back", 146/148 | run 50905327374, r12 – the branch's next run was green |
| One piece hung past 15 min: `test_machining`, `test_queue_pc`, `test_maker_presets`, `test_update_floor_0697`, `test_travel_check` | run 50888730066, piece 30 – 3.7 min the second time |
| ToolBox inbox: a job's status file "not there yet", 3 tests | the owner's PC, 21 Dec (0770, pieces 44 and 48), six pieces at once; never reported on GitHub |

## Do

1. For each: find the cause (repeat under load: 6 at once, a slow disk, one core). Say which are test faults and which are app faults.
2. **ToolBox first in importance:** if the app can look for a status file before it is written, a user could lose a job. If that is the cause, fix the app, not the test.
3. Fix at the cause. No longer time limit without a measured reason; no automatic retry that hides a fault.
4. Read the red runs of 11 – 21 Dec (`tools/ci_usage.py`, `tools/ci_status.py --pieces`): add others that went green without a change.

## Done when

- [ ] every row: cause, and a fix or "not reproduced, here is what the next failure will now print"
- [ ] each fixed test 50 times green under load on the web machine
- [ ] tests green on GitHub, `changes/0791.md` only if the app changed, report below with a table, queued for the merge train (CLAUDE.md section 2; `--no-version` if the app did not change)

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
