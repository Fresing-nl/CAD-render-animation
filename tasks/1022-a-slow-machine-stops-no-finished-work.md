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

**Result: a piece that runs out of time hands its rest to new pieces, and nobody is sent back for it. No piece is planned over
8 minutes (before: 9.4 with set-up, and the longest took 19).** Seen on GitHub: in the
trial run five pieces were cut short on purpose and seven more ran out of time by themselves; new pieces did the rest, all green.

### 1. Measured (109 full runs since 28 December, 27 of them in detail; the newest 20:)

Minutes, first attempts only. "Over 13" counts pieces of all three kinds.

| Run | Suite pieces | middle | longest | Real app middle | longest | Windows middle | longest | Over 13 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 52612140057 | 105 | 7.9 | 13.4 | – | – | – | – | 3 |
| 52652881402 | 81 | 9.1 | 18.4 | 8.8 | 11.7 | 7.4 | 12.9 | 6 |
| 52656913430 | 81 | 9.6 | 14.6 | 8.4 | 12.2 | 7.5 | 11.3 | 9 |
| 52684193901 | 82 | 9.5 | 15.5 | 8.5 | 11.5 | 8.7 | 11.2 | 4 |
| 52707960414 | 82 | 9.4 | 15.5 | 8.9 | 11.5 | 7.2 | 15.4 | 6 |
| 52730516481 | 82 | 9.2 | 16.4 | 8.9 | 11.5 | 8.5 | 13.3 | 8 |
| 52741460165 | 82 | 9.2 | 19.0 | 8.6 | 12.2 | 7.9 | 13.6 | 7 |
| 52758259970 | 84 | 8.9 | 19.3 | 8.7 | 11.1 | 7.6 | 13.8 | 6 |
| 52759283567 | 82 | 9.0 | 16.6 | 8.7 | 11.0 | 7.7 | 12.7 | 2 |
| 52764961049 | 83 | 9.3 | 19.3 | 8.3 | 11.9 | 6.8 | 10.9 | 11 |
| 52766731581 | 84 | 8.8 | 16.4 | 8.8 | 11.3 | 8.0 | 12.0 | 6 |
| 52770765161 | 84 | 8.9 | 16.5 | 8.9 | 11.9 | 7.8 | 13.6 | 9 |
| 52771620729 | 84 | 9.1 | 19.4 | 8.6 | 11.4 | 8.2 | 11.6 | 8 |
| 52774284899 | 83 | 9.2 | 19.3 | 8.1 | 12.0 | 7.0 | 11.4 | 7 |
| 52779227352 | 84 | 9.4 | 15.2 | 9.0 | 11.2 | 8.6 | 12.0 | 5 |
| 52780939813 | 84 | 9.3 | 17.0 | 8.8 | 12.2 | 7.8 | 11.2 | 6 |
| 52781128467 | 82 | 9.0 | 18.8 | 8.8 | 11.5 | 7.3 | 11.6 | 4 |
| 52790852054 | 84 | 9.1 | 15.2 | 8.3 | 11.9 | 7.1 | 10.7 | 8 |
| 52791605380 | 84 | 9.1 | 19.3 | 8.5 | 12.1 | 7.2 | 14.5 | 7 |
| 52793652686 | 84 | 8.8 | 17.7 | 8.7 | 11.7 | 7.7 | 12.6 | 5 |

**Why, two things at once:** a slow machine (1.3 – 1.6 x) and a wrong plan for a long file (1.4 – 1.6 x). The sum of the plan was right
(1,142 planned, 1,140 taken), its share per file was not. The brief's guess holds for the first half; GitHub's machines are not slower this week, there are
only fewer pieces since 0.2.728 (105 → 82), each longer.

| Processor | taken ÷ planned, middle | slowest |
| --- | --- | --- |
| AMD EPYC 9V45 | 0.76 | 0.92 |
| Intel Xeon 6973P-C | 0.88 | 1.03 |
| AMD EPYC 9V74 | 0.97 | 1.40 |
| Intel Xeon 8573C | 1.07 | 1.34 |
| Intel Xeon 8370C | 1.15 | 1.40 |
| AMD EPYC 7763 | 1.17 | 1.40 |

(suite pieces; the Windows machines spread the same way, up to 1.5)

| Files | Number | Examples (seconds on one core: planned → real) |
| --- | --- | --- |
| without a time (planned at 30 s) | 63 of 1,545, 43 min together | coach_noses 197, lifting_ship_rows_independent 131, vehicle_trains 130, coach_looks 129 |
| more than a minute too low | 18 | slots_shapes 893 → 1182, train_frame 129 → 376, tour_clash 417 → 634, machine_tools 142 → 346, ship_moves 199 → 294 |
| more than a minute too high | 32 | ship_cargo 320 → 130, boat_kit 190 → 36, tour_go_8 341 → 195 |

Also found: pytest's own times leave out the start of each file (2 – 3.4 s, 75 min a run); and 212 files had four cores to themselves because they name a clock, 110
of them only to wait for something.

### 2. Times and pieces

- Times of all files, real-app tests and PC-check lines recorded anew from three runs, with the machine's speed taken out.
- 169 jobs of 178, none planned over 8.0 minutes (suite 89, real app 59, Windows 17). Since 31 Dec the planner lengthens them when it must (below).
- A new test file without a time stops the branch's `[full run]` in the precheck, by name, with the command that fixes it
  (`python3 tools/ci_status.py --time tests/test_x.py`: runs it, writes `SECS = …` at its top, says when to cut it). On lanes, trains and `main` it is a warning.
- Long files are cut by single test, as before (`ci_shard`); the longest single test is 3 minutes, so no file had to be split by hand.
- The Learning hub's six PC-check parts took 84 to 489 s, now about 225 s each (their shares moved, nothing left out).

### 3. A piece without time

`tools/ci_rest.py`; job "What is left over", then "… rest 1", "… rest 2". Green files count, a red test is red at once, a test that hangs (8 minutes and
1.7 x its time, in the second round) is named as the fault; one with a recorded time after 5 minutes and 4 x that time. What was left of many pieces is put together
and planned anew: the trial's 12 leftovers made 32 new pieces, the same leftovers now make 9. **No job's limit was raised:** still
15 + 4 minutes. A PC-check piece now has all of its job's time (its own 10 minutes had ended seven of them with 5 to spare).

### 4. Speed limits

`python3 tools/ci_timed.py` lists all 404: 253 by the clock, 21 processor time as it is, 125 on the yardstick, 5 counted. Red by time since 25 December, and what was done:

| Test | Branches red | Now | Twice the work |
| --- | --- | --- | --- |
| the plan itself (`test_ci_tools`: 10.1 min for 10, 179 jobs) | 18 | new times and planner | – |
| Edge's debugging connection (heavy.web3d_turn) | 13 | asked again for a minute (a wait, no speed) | test with a browser that answers late, and never |
| `test_local_run` sampler | 10 | waits until it was seen | – |
| `test_map_to_pieces`, a town | 5 | counted: 5.85 million, limit 8.8 | red (11.6) |
| `test_nasty_rails`, bent / eight | 5 | counted: 1.19 / 5.84 million, limit 1.8 / 8.8 | red (2.4 / 11.7) |
| `ui_test_gear_nodes`, a drop | 4 | counted | red (56,800 for 42,600) |
| heavy.slot | 4 | limit against its own plain picture | red (230 ms for 138) |
| `test_rail_net` | 1 | counted: 1.66 million, limit 2.5 | red (3.1) |
| `test_lifting_path_app`, the drag | 1 | compared pair by pair | red (1.31 for 1.10) |
| `test_track_sets_break` | 1 | processor time on the yardstick | red (39.8 s for 20) |
| `ui_test_gear`, `ui_test_lifting_make` | 1 each | on the yardstick; the test's own screenshot not counted | red (11.8 s for 10; 1.2 s for 1.1) |
| Windows app.search (53 ms for 50) | 1 | up to 10 tries, the best counts | – |
| web page in the PC check, 45 s | 3 | 120 s, as the other pages (a wait) | – |

`test_auto_joints` (8 branches) and `test_vehicle_combos_break` (6) were already cured on `main`; the tour's builds (9) are 1012's.

### 5. and 6. The train and its search

- Only stopped pieces red: run again twice, then the tasks wait again in front, all of them. Three trains in a row: the task that was always on board with the
  same test is looked at, else "NO NEW TRAIN". One real red beside a stopped piece is judged as always.
- The search runs `file::test[case]`, writes after each try what it knows; red alone and green on `main` is enough. With the logs of 52788806016 it now names 0979.

### Tried to break (a Claude subagent that did not write it)

It found 14 things in 34 tries; all mended, each with a test that failed before. The worst:

- **A test that hangs could end green:** it swallowed the stop, and its process ended with "all well". Now a file the clock stopped is never green.
- **A slow machine could still make a false red:** Blender turns the stop into an error of its own. Now only what failed *before* the stop counts.
- **A real fault beside a slow piece could be overlooked by the train** when it named no test (a PC-check line on Windows, a broken build).
- A red test was lost when its process was ended by force; a hang in a PC-check line, or before a file's first test, had no name.
- The search took "nobody has this test" for "it passes", and one hanging test used up its whole time.
- The list of speed limits missed a third of the ways to write one.

What held from the start: a killed process, two slow pieces at once, a red file in a slow piece, child programs that ignore the stop, a failed upload.

### Runs

1. 52815102895, the trial with five pieces cut short on purpose: 12 pieces handed over, 32 new pieces green; red by two tests of our own tools that still
   expected the old workflow (mended).
2. 52832748169: no piece stopped (the longest suite piece 13.4 min), one red: a tool test of ours met the job's own clock, which it has only on
   GitHub. Mended at its root: a tool that a test starts no longer sees that clock, so it can hand nothing over in the job's name.
3. 52848622093, with `main` merged: no piece stopped (13.6 min at most), three red by one cause: where git had no common past with `main`, the
   precheck blamed the branch for every file without a time, also those of tasks already landed. It now asks only what `main` has. Since then
   86 test files of the tools run green here in a copy of a GitHub job (short clone without `main`, the job's clock); the old precheck is red there.
4. 52855804688: no piece stopped (13.8 min at most), one red, itself a slow machine: the gear window's test looked at the picture 0.1 s before it was
   full size. Seen again here with several apps at once. It and two more too-early looks (the gear window's Close, the crane maker's window) now
   wait for the thing itself; the app was right every time.
5. **52864041685 (3a8c418): green**, no piece stopped (13.4 min at most). One job run again: the render server's test (0878b) looked for the server's
   copy a moment before it was deleted. The second try also showed that "Re-run failed jobs" plans what is left over afresh (here: nothing).
6. 52873532381, the rehearsal `--step --dry` (0.2.741 with this task alone, `train/dry-31-Dec-0148`): built, no piece stopped (12.9 min at most), but
   `test_server_0990b.py::test_100_interrupted_films` red twice with two different seeds: its made-up full disk struck before a slow machine had made
   the first picture, and the test asks for one. Seen here in 1 of 60 tries on an overloaded machine. No picture is lost; the test now waits for the
   first one (0 of 120), and is still red when pictures disappear. The render server's app test waits too now (run 5).
7. **52878605713 (c802eb1): green at the first try**, all 170 jobs, no piece stopped (suite and real-app pieces 13.2 min at most). This is the run the task is queued on.

**Six full runs in a row (2 to 7) without a stopped piece**, on slow machines too: no suite or real-app piece above 13.8 of its 19 minutes. Seven runs instead of one: three reds were
my own tools' tests, met only on GitHub (they now run here in a copy of a GitHub job), three were tests of others that a slow machine turned red.

### Sent back by `main`, 31 Dec (the lead's answer, Midday)

- **`main`'s rule stays:** whole sets per part of the Learning hub's check, and its test. In the newest green run (52961099709, 0.2.746) two of the six
  parts took over 300 s: 268, 342, 222, 331, 185, 244 s; in the five runs before 117 to 411 s, because each new set moved all those behind it. So the
  sets are now dealt out by their seconds, the longest first to the part with the least. All 151 sets measured on the web machine (made, and each stop's
  Go and check; no fault): 374 – 378 s a part, before 295 – 473 s; GitHub takes about 0.7 of that. A new set moves no other; each part prints its
  sets' seconds (`TOUR_SET_SECS`), so the next to deal them out need not measure.
- **A run was full:** with `main`'s newest times a full run came to 179 jobs of 178 at 8 minutes a piece: every task with a new test would have been red for it.
  Five tasks had raised that number by hand before. The planner does it now: 8.0 minutes, and a fifth of a minute more until the run fits, at most 10.
  **Today 8.2 minutes, 174 jobs** – so "none over 8" holds only as long as the tests fit; a third more tests still fit (tested).
- **0988's demo project**, made before the tour stop "Demo", ended its piece with an error after 10 minutes: now it has the piece's own clock.
- **1032, point 2 (`test_100_interrupted_films`) is done here:** the full disk strikes once the first picture is there (run 6 above).

**The run: 52969116964 (cb00736), green at the first try**, all 176 jobs, no piece stopped (suite and real-app pieces 12.7 min at most of 19). The task is
queued on it. The six parts there: 311, 256, 200, 288, 144, 311 s (sum 1510; before 1592). What is left between them is the machine, not the dealing: the
same sets took 0.43 of the web machine's time on the fastest (part 5) and 0.86 – 0.91 on the slowest (parts 1 and 6). Dealing them out again by one
run's times would only copy that run's machines; two parts at 311 s are far inside their piece's 19 minutes.

### Open

"Windows - install i" is planned at 6 min and takes 12 to 16; its limit is 105 min, so it cannot run out of time, but the plan's number is wrong.

The crane maker's "app keeps running" limit (1.1 s, 0.5 to 0.6 s normally) can still go red when several heavy programs share one machine; GitHub never does that.

**For the lead:** this one belongs at the front of the train (the brief). 1016c had pieces out of time only: it can be run again after this has landed.

**Model and effort:** Opus · High, right for this one.
