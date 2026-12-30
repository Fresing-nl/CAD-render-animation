# 1022 – A slow test machine stops no finished work

**Started by:** lead, 30 Dec 2026 · **Who:** worker · **Model:** Opus · effort High (merge and release tooling) · **Status:** open – can start · **Branch:** the session's
**Area:** `.github/workflows/tests.yml`, `tools/ci_layout.py`, `ci_times.json`, `ci_layout_times.json`, `tools/merge_train.py` (how it reads a stopped piece), the speed tests named below, `docs/dev/ci.md`, `github-runs.md`; tests of the CI tools. **Not:** 1012's files (`tests/test_tour.py`, `test_tour_go_*`, `ci_pccheckheavy.py`): read its branch first, build on its way of measuring

## What happened (lead, from the runs of 30 December)

| Run | What stopped it |
| --- | --- |
| Train 0.2.737, 52758259970 | suite 39 stopped at its 19 minutes, twice. No test failed |
| Train 0.2.738, second try, 52780939813 | red without a test's name; cancelled at the re-run |
| 0999a, 52764961049 | suite 40, the same. The re-run was green |
| 1000j, 52759283567 | suite 41, twice |
| 1016c, 52774284899 | suite 49 stopped (`test_train_frame.py`, `test_vehicle_found.py`, `test_ship_moves.py`: single cases of 20 – 30 s) · real app `liftingmake`: 1.52 s for 1.5 allowed |
| 0863f, 52781128467 | `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, a branch that touches no lifting |

Pieces are planned at about 9 minutes. In six green full runs of the same day the middle one took 8.7 – 9.4 minutes and **4 to 8 of about 83 took over 13, the longest 16.2 and 17.9**; on 29 December the middle was 7.4 and the longest 13.7. So the pieces grew towards the limit, and a machine that is twice as slow as the plan goes over it. **Guess, to be checked:** new vehicle and ship tests without recorded times, and GitHub's machines slower this week.

## And the search that found the guilty one, and did not say so

Train 0.2.738 was red twice by one real test (`test_train_frame.py::test_a_sort_is_drawn_inside_its_size_and_its_limits[diesel_fast]`). The train's search (52788806016) tried `main` and each task alone. In its log stands **"Search - 0979: 1 failed, 82 passed in 354 s"**, `main`, 1000e and 1000f passed; but each job ended with `{"tests": {}, "note": "stopped after 8 min"}`, so the train wrote "no single task named" and rode on with one task at a time, with 19 waiting. The file alone takes 6 minutes and is tried more than once.

## Goal

No finished task and no train is lost because a machine was slow; a real fault is still found the first time.

1. **Measure:** 20 runs of the last three days: planned against taken, by piece, by file, by machine kind; which files have no or an old time. A table in the report.
2. **The times recorded anew,** files without one named by the precheck as a fault, a long file cut (`SPLIT_FROM`). No piece planned over 8 minutes; the number of jobs within its limit.
3. **A piece that runs out of time is no red:** what is done counts, the rest is given to two new pieces by themselves; only a single test that hangs is a fault, named. The verdict and the train read it so. No limit raised without 1 and 2.
4. **Speed tests** that go by the clock: every one in the suite and the real-app tests listed; those that were red since 25 December go on the yardstick of `tests/steady.py` or count the work. Each still turns red when the thing is made twice as slow on purpose.
5. **The train:** when only such pieces are red it tries those again and does not send tasks away or halve the train.

6. **The search** (`tools/train_search.py`): runs the failing cases only (`file::test[case]`), not their whole file; writes down after each try what it knows, so that a stop at the limit still hands over what was red and green; one clear answer (red alone, `main` green) is enough to name the task. A search that knows nothing says so and is not read as "nobody". Tested with the logs of 52788806016.

**A Claude subagent tries to break it:** a test that really hangs, a piece killed by the machine, two slow pieces at once, a train with one real fault and one slow piece.
**Done when:** 1 – 6, tests · three full runs in a row without a stopped piece · the change is tried with `--step --dry` before it lands · report, queue. **It goes in first:** the lead puts it at the front.

## Report
