# 1007d – Where a full run spends its time

Second AI · 30 Dec 2026 · main at `b6e93c8eb` · findings in progress

**Keep the tests.** Start by separating repeated set-up from the checks. The current plan is **159 jobs, 1,351 machine minutes** (1,227 Linux and 124 Windows), 10.0 minutes with machines free. The earlier 180-job figure predates 1004. These are estimates, excluding queue time, the optional trial job and release work.

## Set-up already in the plan

Run `python3 tools/ci_layout.py`, then count groups in its `--json` output. The cover check returned no problems. The 81 pytest jobs split 19 single, 31 double and 31 four-worker. Add one demo, 56 real-app jobs and 18 Windows, then precheck, build and verdict. At the rates in `tools/ci_layout.py:119–131,278–283`, the 156 matrix jobs budget **99.6 min** just to get ready (82 × 0.4 + 56 × 1 + 18 × 0.6). Add 16 Windows PC installs × 1.1, 81 pytest starts × 0.3 and 33 Linux + 16 Windows PC launches × 0.25. That makes **153.75 min** before counting starts inside individual scripts. It is a cost ceiling for these items. No change can recover all of it.

One difference to measure separately is the trial. A full run with recording on goes through `tools/test_reach.py each` (`.github/workflows/tests.yml:270–282`). A single start per pytest job does not describe that route.
