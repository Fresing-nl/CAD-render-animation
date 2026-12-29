# 1004 – The merge train is stopped by its own size limit

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start, **before everything else** · **Branch:** `task/1004-train-fits-again`
**Area:** `tools/ci_layout.py`, `ci_layout_times.json`, `ci_times.json`, `ci_precheck.py` (the limit only), `tests/test_ci_tools.py`; `docs/dev/github-runs.md` where a number changes. No app code, no `changes/` file.
**Way onto `main`: the claim path, in so many words** (`docs/dev/merge-train.md`, read it first). The train cannot bring it: it is what stops the train.

**What happened** (train 0.2.727, run 52613608700, "Linux - test suite 46"): `tests/test_ci_tools.py::test_full_plan_covers_everything_once_and_fits_the_target` is red. The six tasks together bring new test files, the full plan has 180 jobs, `layout_too_big` allows 178. It is no flaky test: every train with new tests goes red now, and 0994a – h bring more test files.

**Counted by the lead** (`ci_layout.plan(target)` on `main` / on `train/0.2.727`): 8.8 → 177 / 180 jobs, 10.0 min · 8.9 → 176 / 179, 10.0 · 9.0 → 175 / 177, 10.2 / 10.1 min · 9.2 → 171 / 173, 10.7. So a longer target alone breaks the other rule of the same test (at most 10 minutes).

1. **Now, small:** what makes the plan fit with room for at least 15 more jobs. Look first at files without a recorded time (they count with a guess): record them from green full runs (`ci_status.py --run <id> --record`). Then at what sets the longest piece at a target over 9 (that one piece cut, the target can rise). Only then at the two limits themselves, with the reason written beside the number.
2. Check it on a merge of the six branches on the train **and** of 0994a – h, not on `main` alone.
3. **So that it does not come back:** the precheck of a branch says in one line how many jobs are left before the limit; the train, before it starts a run, works the plan out for its merged tree and takes fewer tasks when it would not fit, instead of finding out an hour later. If that takes longer than the first point: land point 1 alone, then this by the train.

**Done when:** the plan of today's `main` with all waiting tasks and 0994 fits both rules · the tests of the CI tools pass · one green run · on `main`; then look that the train goes on, and say so.

## Report
