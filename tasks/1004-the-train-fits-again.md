# 1004 – The merge train is stopped by its own size limit

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/relaxed-johnson-klo27s`
**Area:** `tools/ci_layout.py`, `ci_layout_times.json`, `ci_times.json`, `ci_precheck.py` (the limit only), `tests/test_ci_tools.py`; `docs/dev/github-runs.md` where a number changes. No app code, no `changes/` file.
**Way onto `main`: the claim path, in so many words** (`docs/dev/merge-train.md`, read it first). The train cannot bring it: it is what stops the train.

**What happened** (train 0.2.727, run 52613608700, "Linux - test suite 46"): `tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target` is red. The six tasks together bring new test files, the full plan has 180 jobs, `layout_too_big` allows 178. It is no flaky test: every train with new tests goes red now, and 0994a – h bring more test files.

**Counted by the lead** (`ci_layout.plan(target)` on `main` / on `train/0.2.727`): 8.8 → 177 / 180 jobs, 10.0 min · 8.9 → 176 / 179, 10.0 · 9.0 → 175 / 177, 10.2 / 10.1 min · 9.2 → 171 / 173, 10.7. So a longer target alone breaks the other rule of the same test (at most 10 minutes).

1. **Now, small:** what makes the plan fit with room for at least 15 more jobs. Look first at files without a recorded time (they count with a guess): record them from green full runs (`ci_status.py --run <id> --record`). Then at what sets the longest piece at a target over 9 (that one piece cut, the target can rise). Only then at the two limits themselves, with the reason written beside the number.
2. Check it on a merge of the six branches on the train **and** of 0994a – h, not on `main` alone.
3. **So that it does not come back:** the precheck of a branch says in one line how many jobs are left before the limit; the train, before it starts a run, works the plan out for its merged tree and takes fewer tasks when it would not fit, instead of finding out an hour later. If that takes longer than the first point: land point 1 alone, then this by the train.

**Done when:** the plan of today's `main` with all waiting tasks and 0994 fits both rules · the tests of the CI tools pass · one green run · on `main`; then look that the train goes on, and say so.

## Report

**Result:** a full run of `main` has **155 jobs** (limit 178, so room for 23), planned 10.0 min. With the 20 tasks that waited on
29 Dec 23:20 and 0994a – h merged in: **157 jobs**, room for 21. Neither limit was touched; the target stays 8.8.

**Why it was too full**
- **Fresh times alone made it worse.** 37 test files on `main` had no recorded time. Recorded from the green trains 0.2.724 and
  0.2.726, `main` with the stopped train and 0994 would have had 195 jobs, not 180: the times on `main` were partly too low.
- **The planner added up each file's slowest of three runs**: 1322 minutes. The three runs themselves took 1044, 1077 and 1088.
  For test files it now takes the middle of the three (adds up to 1086). The real app and the PC check keep the slowest.
- **~90 long test files (3.5 – 8.5 min) ran one at a time on a 4-core machine** and used 1.35 cores (median of 190 measured in three
  runs). They now run two at a time, filled up with short files. Files that measure time still run alone.

**So that it does not come back**
- The precheck of every branch says "Room for new tests: a full run has 155 jobs, room for 23 more (at most 178)".
- Before a train starts its run it asks its merged tree the same (`tools/ci_layout.py --fits`). Too many: it builds itself again with
  half the tasks, the others keep their places in front. One task alone always rides.

**Measured where:** two at a time on the 4-core web machine, six long files: four took 0.7 – 1.06 x their time alone, a pair that
computes on several cores 1.2 x and 1.8 x. The planner counts with 1.3 x. On GitHub (full run 52628152560,
green, 26 min): the 29 pieces with two at a time took 8.6 min in the middle, 12.3 the longest; the 30 with four 9.0 / 14.1; the 19 with one
9.1 / 13.3. A piece is stopped at 19.

**Tests:** new `tests/test_merge_train_1004.py` (8) and four in `tests/test_ci_tools.py`; the CI-tool and train tests pass.

**Left open**
- `tour.make_3` (PC check, Linux) took 369 – 516 s in four runs; its piece is stopped at 10 minutes. It is the next to be cut.
- A train that goes red for its size after all (a tree the planner cannot read) is judged as before.

**Runs:** one full run, green at the first try, and the catch-up of the claim path (52634650750), green at the second
attempt: two jobs were red for reasons outside this change and only those ran again – `test_library_keep.py::test_mine_has_the_two_folders`
(task 1008 mends it: the app waits 0.05 s for a folder's answer; four copies side by side on the 4-core web machine
failed 7 of 8 times, one alone never) and `heavy.web3d_turn` on Windows (Edge did not answer in time).
**On `main`** 30 Dec 01:06 (fe0b6ac8b). The next train, 0.2.728, started at once with six tasks: its precheck is green, 157 jobs, room for 21. Model Opus, effort High: right.
