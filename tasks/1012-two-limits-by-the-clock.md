# 1012 – Two limits by the clock that turn good work red

**Who:** second AI · **Model:** GPT-6.3 Astra · Medium · **Status:** open – can start · **Branch:** `task/1012-two-limits-by-the-clock`
**Started by:** lead, 30 Dec 2026, 04:1x · **Area:** `tests/test_tour_go_*.py` and the file they share, `tests/data/tour_set_seconds.json`; `tools/ui_test_pccheckheavy*` or the file that declares `pccheckheavy`, `tools/ci_real_app.py` only for how its lines are dealt; tests of the CI tools. **Not:** the app's own code, `tests/steady.py` (1003). How to work: `tasks/SECOND-AI.md`, "Building".

## Goal

No finished task is sent back or waits another hour because a test machine was busy.

1. **The tour's build limit:** `test_tour_go_2.py::test_the_tour_builds_every_project` was red in 0925's run 52653591836 (117, 114 and 136 s for 114), the same sets built side by side with and without 0925 take the same time. It takes clock seconds while four test programs share a machine, and which sets come together changes with every new set. `multi_window` (9 – 16 s) and `workshop_crane` have no line in the list of seconds; `crane_setup` (5.3 written, 7 – 14 taken) and `lifting_mixed` (6.0, 15) are too low.
2. **PC check Heavy, piece 1** (13 lines) did not finish within 10 minutes in train 0.2.730 (run 52662319369, "real app r36"), at `heavy_motorway`, new since 0.2.729; the second try was green. So it stands on the edge.

**Wanted:** each limit still catches what it is there for (a set or a line that became twice as slow), and does not depend on what else the machine does: count the work or take processor time, as `tests/steady.py` does; a set without a line in the list is told by name, not summed as nothing. The heavy lines are dealt over pieces by their recorded time, with room to spare. No limit simply raised.
**Look once for brothers:** any other limit in clock seconds that stood in a red run of 28 – 30 December (`tools/merge_train.py --red <run>`); a list, not mended.

## Done when

- [ ] Both, ten times each with four busy cores beside it: green; and red when one set or line is made twice as slow on purpose
- [ ] The number of jobs of a full run is no higher than before, or the report says why (limit: `test_full_plan_covers_everything_once_and_fits_the_target`)
- [ ] One green `[full run]`, report below, "READY FOR THE LEAD: 1012"

## Report
