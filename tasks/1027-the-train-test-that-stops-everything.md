# 1027 – One test file stops the merge train: cut it up

**Who:** worker · **Model:** Opus · effort Medium · **Branch:** `task/1027-train-test-cut` · **Status:** done, on `main` 30 Dec 2026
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

**Built (30 Dec 2026).** Branch `claude/funny-clarke-tutz47` (the web session's own; not `task/1027-…`). Opus · Medium was right.

**1. The file is cut.** The slow test sits in seven files, `tests/test_train_frame_sorts_1.py` … `_7.py`; `tests/train_sorts.py` deals the 83 sorts
out by their seconds (measured one by one). On the 4-core web machine, four files at a time: 113 – 154 s each. GitHub's slowest so far for the whole
file, 1,086 s, x 1.5 / 7 = 233 s. `test_train_frame.py` keeps the rest (88 s) and two new tests: every sort is tried once, and a
new sort gets a file by itself. Nothing is tested less: 551 tests in the three cut files before, the same 551 names after, and the 2 new ones.

**2 and 3. True times.** Read from six green full runs of today, not three (52803294160, 52808041191, 52806501210, 52805288587, 52801217846,
52815933877). `test_train_frame.py` was one of many: **63 test files had no time at all and counted as 30 s** (no run was recorded since 0.2.726), and
more had one far too low. 88 files got the middle of today's runs: every one without a time, every one over twice its plan, and those over 200 s that
took over 1.3 x. Files over twice their plan (planned -> today, seconds alone on a machine):
- cut in this push, over 5 minutes: `test_machine_tools` 142 -> 362 (the forklift's tools in `_forklift.py`), `test_ship_moves` 199 -> 403 (the joints in
  `_joints.py`)
- had a time: `truck_bodies_special` 116 -> 274, `tour_go_4` 106 -> 264, `fast3axis_hole` 96 -> 238, `ship_ropes` 81 -> 194, `lifting_pose_clash_at` 90 -> 182,
  `soil_look` 37 -> 75, `machine_loads` 15 -> 49, `print_pieces` 8 -> 33, `web3d_film_blender` 11 -> 29, `machine_note` 6 -> 23
- had none (63): `coach_noses` 240, `coach_looks` 166, `print_moves` 143, `size_with_load` 141, `lifting_ship_rows_independent` 124, `ship_dredge` 122,
  `film_stamp_0971` 119, `vehicle_trains` 117, `hidden_weights_0999b` 97, `truck_tanks` 97, `lifting_ship_path` 94, `lifting_ship_rows` 91,
  `lifting_ship_rows_independent_b` 87, `print_window` 84, `update_random_1000g` 75, `rail_draw` 73, `maker_interchange` 73, `no_file_lost` 72,
  `work_kept_models_0983` 72, `drive_sea` 69, `lifts` 68; the other 42 under 60
- over 5 minutes, not over twice their plan, not cut: `slots_shapes` 1,070, `vehicle_cabs_far` 652, `van_frame_fits` 615, `tour_clash` 603,
  `ship_frame` 572, `truck_frame` 415, `review_motions_sets_b` 411, `vehicle_cabs` 403, `vehicles_core` 353, `tour_clash_4` 344, `slots_random` 340,
  `review_motions_sets_a` 338, `lifting_in_hook_app` 337, `parts_kinds` 320, `van_break` 319, `ci_tools` 302 (the longest are already dealt out over
  several pieces by the planner)

The new plan replayed with the times of those six runs: 0 or 1 piece over 12 minutes in each, before 4 – 12. A full run has 169 jobs (at most 178).
**For the lead:** the test files of tasks still in the queue have no time either (`test_lifting_0982`, `test_vehicle_cab_app`, `test_make_place` …). Somebody
should record a green full run every few days (`ci_status.py --run <id> --record`), else this comes back.

**4. Does a user wait? Not today, but he will.** No user meets it yet: none of the 83 sorts is offered in the app. Put down through the app's own way
(`vehicle_ahead.ensure`, then `vehicles.add`) on the 4-core web machine, the app stands still for:

| | coach | double_end |
| --- | --- | --- |
| first time on a PC | 10.9 s | 15.1 s |
| again in the same project | 0.0 s | 0.0 s |
| in a new project, shapes kept on the disk | 3.3 s | 3.4 s |
| another number of doors | 3.3 s | 3.1 s |
| other lamps at the front | – | 6.0 s |
| bogies with or without motor | 1.2 s | 1.1 s |

The test takes longer because it also works out Close-up and runs beside others. **For the lead:** trucks' cabs are made by helper programs while the app
stays usable; for trains the helpers got 0 jobs (`core/vehicles/ahead.py` `_groups` knows only `cab` and `part`), so the app freezes. Worth
a small task before trains are offered. Not mended here, as the brief says.

**5. Runs.** One `[full run]` (52834867190), green the first time; then the landing run (52854085193, the merge of train 0.2.739; it ran in full, not as a
catch-up), green too. On `main` as 5071e8098, no version. **"No piece over 12 minutes" is not met:** six pieces took 12.1 – 14.9 minutes in the first run,
eight 12.3 – 17.5 in the second; before, the slowest of a run was 15.2 – 17.4 and two trains stopped at 19. No piece was stopped. The train test's seven files
took 114 – 282 s in the first run (the slowest, `_1`, on a slow machine: over the 4 minutes asked for). What is still packed too full:
- `test_truck_frame` 336 planned, 792 in the second run (352 – 575 in the six runs before): the piece of 17.5 minutes, and the next one to cut.
- `body_places_break` 22 -> 287, `truck_booms` 30 -> 150, `render_server_app` 129 -> 257, `transporter_second_lot_1000e` 30 -> 185: landed or grew during the day.
  Recording the landing run would mend these: `python3 tools/ci_status.py --run 52854085193 --record`. Not done here: a change of the times after the green
  run needs a run of its own.

**Seen on the way:** train 0.2.738 sent 0979 back for `diesel_fast` (Close-up 4.005 m high, Normal 3.958, 30 mm allowed). 0979 rode on all three red trains
of that version, and the six runs above are green without it, so it looks like 0979's own; not looked into further.
