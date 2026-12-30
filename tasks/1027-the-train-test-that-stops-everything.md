# 1027 – One test file stops the merge train: cut it up

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** `task/1027-train-test-cut` · **Status:** open – can start, **before everything else**
**Area:** `tests/test_train_frame.py` and its new parts, `tools/ci_times.json`, this file. No app code, no version, no `changes/` file
**Landing:** the **claim path** (`docs/dev/merge-train.md`), in so many words: at the back of the train's queue it would wait for the trains it has to save.

**What happens (lead, 30 Dec, read from the runs):** `tests/test_train_frame.py` is planned at 131.5 s (`tools/ci_times.json`: 50.6 · 131.5 · 129.1). On GitHub it took 289 s in 0.2.727 and since 0905d1 landed (0.2.729) 513 – 1,086 s in every train, 687 – 996 s of it processor time. The planner puts it beside other files, and the piece stops at its 19 minutes: 0.2.739 twice (suite 71, beside `test_ship_cargo_cranes.py` with 300 s), 0.2.738 once, 1013a, 0781. Nearly all of it is `test_a_sort_is_drawn_inside_its_size_and_its_limits`: 40 – 99 s for one sort (`double_end`, `diesel_car`, `fast_end`, `double_mid`, `coach` …), in `core/vehicles/coarse.py` (`ladder` → `coarser` → `ask` → `cost`).

1. **Cut the file** (CLAUDE.md, section 2, "A long test file"): the slow test over its sorts in as many files as it takes for each to stay under 4 minutes **on a slow machine** (count with 1.5 x the longest time above), `SPLIT_FROM = "test_train_frame"`, the sorts dealt out by their time, not by the alphabet. Every sort is tested once: a test that says so, and a new sort lands in a part by itself. Nothing is tested less.
2. **True times** in `tools/ci_times.json` for the parts, from the logs above or your run, so that the first plan is right. `test_full_plan_covers_everything_once_and_fits_the_target` must stay green.
3. **Which other files take more than twice what they are planned at?** Take three green full runs of today, compare, correct the numbers in the same push; one over 5 minutes that is quick to cut is cut too, the rest is a list in the report.
4. **One question, no mend:** 40 – 99 s to work out one coach. Does a user wait for that when he puts a coach down for the first time, or at a new choice? Measure one (`coach`, `double_end`) on your machine through the app's own way; the number in the report.
5. One `[full run]`, then land. Look at the train's state first (`python3 tools/merge_train.py --queued`): while one rides, the claim waits for it.

**Done when:** no piece of your full run is over 12 minutes · on `main` · report below.

---

## Report
