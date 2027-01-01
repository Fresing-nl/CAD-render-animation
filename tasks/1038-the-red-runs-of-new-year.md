# 1038 – The red runs of New Year's night (lead, 1 Jan 2027, 04:00)

**Why:** 18 finished tasks went red on 31 December. Most of it is small, and much of it has one cause for several tasks. **a** mends what sits on `main`, so that nobody meets it again; **b** joins five tasks that each miss one or two small things into one branch, one run, one place in the train.
**Who:** second AI, one chat a part, side by side · every push `[skip ci]`, only the last one `[full run]` instead · do not queue: the lead does · end with "READY FOR THE LEAD: 1038a" (b)

| Part | What | Branch | Model | Starts |
| --- | --- | --- | --- | --- |
| **a** | Tests and tools on `main` that turn good work red | `task/1038a-causes-on-main` | GPT-6.3 Astra · High | **now**, from `main` |
| **b** | 1026d, 1031a, 1031c, 1020l, 0863h in one | `task/1038b-five-in-one` | GPT-6.3 Astra · High | **now**, from `main` |

# 1038a – The causes on main

In this order; push after each, so that another chat can take it in early. One that takes more than about two hours: report what you know, go on with the next.

1. **Too many jobs.** `test_ci_tools.py::test_pieces_grow_by_themselves_when_new_tests_make_a_run_too_wide` and `test_full_plan_covers_everything_once_and_fits_the_target` are red for 1036b (181 jobs) and 1036d (182; runs 53064777096, 53022328484). Nothing is wrong with them: `main` grows by about ten test files a task. When 1032 is on `main`: what does the plan say for `main` with 1036b **and** 1036d merged in (locally only)? Record the times of a green full run (`ci_status.py --run <id> --record`; where the Actions API is closed to you, say so at once: the lead runs that one command). Is it still too wide: say what a run with 20 % more tests needs, and make the limits follow from it rather than raise a number by hand.
2. **The cabs' prints hang on the processor.** `test_cab_full_c.py::test_nothing_changed_below[near-long_square]`: the fog lamp's rim has 92 triangles on one processor and 108 on another (runs 53014284167, 53019244036, 53017932135). 1019c found why and mended only its own test (`test_truck_integration.py`: one OpenBLAS kernel, one thread, before Python starts). Put the same into `cab_prints.PLAIN`, for every user of it, and take the prints again from unchanged `main` code where they differ: only the fog lamp may. Try it under two kernels. Say in one line whether the app itself may draw a truck differently on two PCs, and whether anyone would see it.
3. **The Assets window's vehicles** (`ui_test_truck_page.py`, step `s_listed`): red for 1036a and 1036b, which bring new ready vehicles. The list is there; `quiet()` waits until **every** picture is drawn, and that takes over 300 s on the test machine. Measure on `main`, with 1036a, with 1036b: how many pictures, seconds each. The test waits for what it checks: the list, and the picture of the row it clicks. **For the user:** the pictures in sight are drawn first, the rest after; if that is not so, mend it here with a test.
4. **Blender stopped** in `test_stale_panels_0875a.py::…[2]` (1036b, suite 82) and in `key_bars` (1035d, run 52992304589, first attempt). The first stands at line 207, in a random change followed by Undo or Redo. Run seed 2 fifty times, on `main` and on 1036b's branch; then 20 new seeds. Reproduced: find which change and mend it (CLAUDE.md section 8, "These stop Blender"); a crash the owner can meet comes before everything else here. Not reproduced: say how often you tried and write the last change's name to the output before it is done, so that the next one tells us.
5. **Two limits by the clock:** `ui_test` `liftingmake` (1.13 s, limit 1.1) and `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` (11.39 against 10.22 × 1.1). As 1032 did it: count the work (`tests/steady.py`), keep a wide limit by the clock beside it. Show that doubled work is still found.
6. **"Test reach" is red most of the time:** "Records of the run" is stopped by GitHub with a shutdown signal, without an error of its own (runs 53065337058, 53024637092). Most likely it runs out of memory or disk while it reads the run's records: measure `tools/test_reach.py collect` on one run's records (or on made-up ones of that size) and let it read them one after the other. It is a trial: if it cannot be had for little, switch it off and say so.
7. **A fault on `main`, found by 1033a:** railway tracks drawn before there is a terrain, then "A real place": the tracks are not laid into its ground, as "Make terrain" does. Three lines in `make_place.py` before the last `yield` (`maker_rails.into_ground`), and a test that failed before. This one gets a `changes/1038a.md`.

8. **`test_server_0990b.py::test_100_interrupted_films`, seeds 65 and 83:** not what 1032 mended. Both times the job still says **RUNNING** when the test's time is over: seed 65 "Opening project" with the sender stopped by its time limit (train 0.2.753, run 53077527698, first try, suite 34), seed 83 "The server does not answer since 16:16 – trying again" (run 52993064899, first try). Both were green at the second try. Is the machine only slow, or can a sender wait for ever after the server came back? Waiting for ever is a fault for the user (a render that never ends): then mend it in the app, with a test that makes it happen every time. Only slow: the test gives it time by what has been done, not by the clock.

**Done when:** each point mended or reported with numbers; one `[full run]`.

# 1038b – Five in one

`git fetch --unshallow origin main` first. Merge in this order, never push to the old branches; rules 1, 2, 3, 5, 6 of `tasks/1036-his-yes-of-31-december.md` hold. All five have his yes or need none. The lead tried them against `main`: only `TASKS.md` clashes; look for what git joins without a word (1031c and 1020l both work on how a place is made).

1. `task/1031a-small-ones` – its run stopped in the first minute: no times for `test_picture_privacy.py`, `test_server_1013f.py`, `test_vehicle_cab.py`, `test_vehicle_cab_app.py`.
2. `task/1031c-gardens-and-streets` – one red test (53012157304): `test_place_far_break.py::test_the_edge_follows_undo_and_a_second_scene_has_its_own`: after Remove and one Undo **the far land is not there again**. Run it 30 times alone and after its neighbours in the file. If Undo really can leave the far land away, that is a fault for the user: mend it, with a test that makes it happen every time. If only the test is wrong, say why.
3. `task/1020l-quicker-place` – its two red tests are not its own (the fog lamp: 1038a, point 2; the workshop's 2.15 s against 2.0: 1032 mends it). After joining with 1031c: the 4 km² town once more, time and peak memory, before and after, and the village whose peak was 1,255 MB higher with 1031c.
4. `task/1026d-one-order` – `test_guide_source.py::test_every_file_is_one_piece_named_after_its_anchor` (53021404838): the files of the guide and the order the test expects differ from place 40 on ("lead-motions" / "exploded-views"), and "troubleshooting" is missing on one side. Look whether a page of the guide fell out in the merge; if so it comes back. The two skipped tests are 1032's.
5. `task/0863h-real-weather` – stopped in the first minute: no time for `test_weather_day.py`.

Merge `main` at the end (1032 and 1036c must be on it: `python3 tools/merge_train.py --queued`), and 1038a if it is there. `python3 tools/ci_precheck.py` until it is quiet. Then one `[full run]`.
**Report:** one line for each task, what was mended; for the lead's queue line: `--also` with every number that lands (1026d's and 1031a's own joined ones too).

## Reports
