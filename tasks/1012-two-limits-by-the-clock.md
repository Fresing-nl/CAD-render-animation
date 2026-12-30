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

### 30 Dec, after run 52761719253

The yardstick can change twice as much as the work it measures. On the same Cloud machine with Blender 5.2.3 and NumPy 2.5.4, I built the three projects in the same order in two fresh processes. In the second I turned off NumPy's AVX-512 paths (`NPY_DISABLE_CPU_FEATURES="AVX512_ICL X86_V4"`). The yardstick fell from 0.3531 to 0.1542 CPU s. Its large-array sort and sine loop alone went from about 0.27 to 0.10 s. The builds used slightly **more** CPU.

| Set | Raw CPU s, default / changed | Scaled CPU s, default / changed | GitHub scaled CPU s, run 52761719253 |
| --- | --- | --- | --- |
| trailers | 57.64 / 61.18 | 13.06 / 31.73 | 31.62 |
| outdoor | 20.52 / 22.06 | 4.65 / 11.44 | 28.57 |
| road_junctions | 11.95 / 13.21 | 2.71 / 6.85 | 6.46 |

The GitHub checks (suites 7, 46 and 59) gave only scaled times. I recorded 31.62 and 6.46 in `tests/data/tour_set_seconds.json` for trailers and road_junctions. The local comparison supports those figures. It cannot tell which instructions GitHub used.

**Outdoor inherited vehicle work.** In piece 6, road_vehicles came immediately before outdoor. Vehicle helpers stay alive for 30 idle seconds. `steady.own_cpu()` adds their whole CPU time when the parent collects them. In that order locally, outdoor took 9.54 scaled seconds. Adding a 20 s wait before its final reading let the helpers exit. Road_vehicles then got zero child CPU and outdoor got 39.21 raw child CPU seconds, bringing it to 31.80 scaled. That reproduces a failure like GitHub's 28.57 without changing either build.

The timed test now closes the vehicle pool before each reading. In a fresh process with the same NumPy setting as the second column of measurements and the yardstick taken after both builds as in the test, road_vehicles got 38.19 raw child CPU seconds and outdoor 2.13. I recorded their separate scaled totals of 38.04 and 13.37. The app and steady.py are unchanged. The twofold rule stays. A failure now lists every overrun in the piece with raw CPU, clock and yardstick times.

All 181 CI tools tests passed. A Blender build of the four affected projects together passed in 123 s including setup. Replaying all four recorded times passed and doubling each failed. Eleven tour tests passed, including a check that the helper cost lands on the right set. The tour and Heavy timing tests passed ten times each beside four busy processes with simulated CPU readings, including the deliberate doublings. Those were checks of the rule. I did not repeat the complete Blender workloads ten times.

The first 1012 change took the plan from 160 to 162 jobs, one more each on Linux and Windows after recording heavy.motorway and splitting Heavy. The four Linux Heavy pieces including startup and prerequisites are estimated at 267–278 s each against 600 s. This follow-up adds no jobs. Other timeouts reported by the lead on 30 Dec were suite 41 in 52759283567 and suite 40 in 52759020044. Left to their tasks.
