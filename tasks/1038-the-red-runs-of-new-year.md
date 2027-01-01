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

### 1038a – What turns good work red · 1 January 2027

`task/1038a-causes-on-main` starts at `f1f272b2c`, with 1032 and 1036c. [Progress](1038/a/PROGRESS.md) · [Seconds per vehicle picture](1038/a/PICTURE-TIMES.md).

**For the lead.** This workspace can push Git but cannot read the Actions API. Please run `python3 tools/ci_status.py --run <green-full-run-id> --record` once. The figures below use the times already in the repository. The final push requests one full run. Its result and the new times remain open.

1. **Jobs.** Main had 1,702 test files, 174 jobs and an 8.4 min target. I joined 1036b (`6f8a76f4f`) and 1036d (`62e631f13`) locally, keeping main’s task notes, task list and generated tour dump where they clashed. Both named checks failed before the fix. With 1,749 files, 177 jobs fitted the width but a 9.5 min app job exceeded the 9.2 min target. The growth test needed 193 jobs. The planner now divides the work by available Linux slots, allows a fifth for growth and packing, and tries steps of 0.2 min until both width and longest job fit. The existing limit of 178 jobs stands. All five planning checks passed on the joined tree, with no gaps or duplicates.

   | Joined tree | Old jobs / target min | New jobs / target min | Planned elapsed min |
   | --- | ---: | ---: | ---: |
   | As joined | 177 / 9.2 | 169 / 9.6 | 10.4 |
   | 350 extra files, copying every fifth file and its timings | 180 / 10.0 | 176 / 10.2 | 11.0 |
   | 20% more pytest time | 181 / 10.0 | 178 / 10.2 | 11.0 |
   | 33% more pytest time, as in the growth test | 193 / 10.0 | 175 / 11.0 | 11.8 |

2. **Cab prints.** Single-threaded Nehalem changed nine part entries in the near long square cab, including the bunk. Haswell changed only the fog lamp rim. I fixed the cab subprocesses to Haswell before Python starts, keeping 1019c’s explicit Nehalem choice for its truck. From unchanged main geometry I recorded only the near high and sleeper rims, both 92 → 108 triangles. All 12 cab checks passed with a Haswell parent and the failing case also passed with a Nehalem parent. The saved long square truck passed too.
   Two PCs can still keep different triangles in a simplified truck because of rounding. I would not expect anyone to see that at normal viewing size.

3. **Assets.** Main, 1036a and 1036b took 609.7, 850.0 and 867.0 s for 28, 34 and 40 ready pictures (means 21.8, 25.0 and 21.7 s). The twelve buses alone took 363.4 s against the former 300 s timeout. Each UI list has one more saved truck. The test waits for the full list and the actual icon of “Our swoosh”, the row it clicks. Scrolling could leave those pictures behind older requests. The picker now uses the scroll position and estimated row heights to draw visible rows first, after any live preview. The scroll test failed before and passed after. The picture cache test passed too. The table gives each picture’s time and the measurement conditions.

4. **Blender stops.** On each of main and 1036b I ran seed 2 fifty times and seeds 3–22 once each in the same process per checkout. No crash in 140 runs of 350 attempted edits or Undo/Redo steps. All 42 panel and key bar checks passed. Blender reported three unfreed blocks totalling 0.00045 MB on exit. The tests now print and flush the action before it starts, including the real app’s key bar steps. The original stops remain unexplained.

5. **Lifting.** I counted calls and loop turns with `steady.steps`. The Make timer ran against a controlled, still-running child. The drag ran in bpy. Repeating each operation twice in a local probe exceeded every limit. The wide time checks still catch long waits and slow native work.

   | Work | Once | Limit here | Twice |
   | --- | ---: | ---: | ---: |
   | Make timer, scaled by windows and areas | 8 | 12 | 16 |
   | Joint move | 272 | 410 | 544 |
   | Recalculate the live plan | 4,275 | 6,400 | 6,726 |
   | Redraw from cache | 55 | 83 | 110 |

6. **Test reach.** Kept the trial. `collect` now reads one job at a time, holds the candidate pieces compressed until retries are settled and numbers repeated keys once. I used local downloads and a synthetic source tree, 160 jobs × 11 tests × 150 modules × 20 line hits. The metadata and coverage bits matched before and after in both runs. With hits spread across 200 modules, peak collector memory fell from 2,491 to 754 MiB (125 to 126 s). With varied hits across 2,000 modules it fell from 2,384 to 434 MiB (127 to 92 s, 4.26 MB compressed input, 1.78 MB output). These are parent-process peaks under shared load. All 55 tests passed. The numbers show a memory saving. They cannot establish why GitHub stopped the job.

7. **Railway tracks.** Making a real place settles tracks drawn earlier, before recording the new terrain. The new village test first found the rail stamp missing. It now finds the same tracks under the terrain, no second settling and no pending edits. All 34 Real place checks passed.

8. **Interrupted films.** Main completed ten repeats each of seed 65 (3.42–4.56 s, temporary read fault on frame 12) and 83 (3.79–5.34 s, persistent read fault on frame 9). Both restart the server. I could not tie either hosted timeout to one cause. The test now allows 75 s without progress, renewed only by a new picture made or received or by server completion.

   I did reproduce an endless wait after restart. Shorten frame 1 by one byte between listing and download. The sender asked for offsets 0, 70, 70, 70 and would keep asking at the new end. A reply declaring too few bytes now counts as a damaged copy. After three tries the job names the file, publishes no partial frame and keeps the render on the server. A broken connection still resumes from the right byte. All 27 server checks passed, including 100 interrupted films and the new regression.

**Local checks.** The full precheck passed (175 jobs, 8.4 min target, 9.8 min planned elapsed). The API also blocked the release listing. All 189 CI tool tests and 28 guide and compatibility checks passed. The guide and What’s new cover the three changes users see. Tests used Linux and bpy 5.2.3. The available desktop Blender was 4.3.2 and downloading the matching application was blocked. The full window tests, Windows and GPU checks remain for CI.

**Model and effort.** Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. The exact picker label and effort setting were unavailable to verify. High was appropriate for the crash investigation and protecting interrupted renders. No subagents.

### 1038b – Five in one · 1 January 2027

All five joined in order on `task/1038b-five-in-one`. Main at `1c4dfbdc4` includes 1036c and 1032. This branch also includes the completed 1038a at `dcf055298`.

- **1031a** · Recorded all four missing times (80 tests passed). Kept main’s terrain and driving instructions alongside cab movement, both tour entries and the crane checks.
- **1031c** · Kept main’s rail checks, rejected edits and fitted heights with the new regional furniture models and footprints. A bin planned at 1.25 m came out at 0 m before the fix. The test now checks all three coordinates. All 60 far-land Undo trials passed.
- **1020l** · Kept the deferred planting, saved placements and 1031c’s garden detail together. All nine town outputs matched across the change. The village still needs the extra memory.
- **1026d** · No page fell out. Exploded views was a subsection of Poses in a separate source file. Joined it to Poses with identical assembled text and links. Troubleshooting is present. Kept the ship and cab guide screens, both clash windows and the sea update order.
- **0863h** · Recorded the missing time (22 tests passed). Kept main’s network rows, added the forecast at 16 in both copies and restored the weather stop, PC check and lesson references.

**For the lead.** The following list includes all 23 tasks from the five branches and 1038a, which has its own Done row and change note here.

```
--also 1031a,0886,1013f,1013g,1023g,1023i,1031c,1015c,1015d,1015e,1015f,1015g,1028a,1028b,1020l,1026d,1026c,1026e,0890f,0864a,0862e,0838d,0863h,1038a
```

If 1038a lands separately first, bring that main into the branch, remove its already released note and omit the final `,1038a`. Nothing queued or merged into main here.

**Measurements around 1020l.** Compared `deabd4e8a` with `d5d6808b8` on Linux, Python 3.13, four CPUs shared with tests. Times in seconds, peak resident memory in MiB.

| Scene | Elapsed before → after | Process time before → after | Peak before → after |
| --- | ---: | ---: | ---: |
| 4 km² town, 5,002 buildings | 873.55 → 450.36 | 531.54 → 204.30 | 2,539 → 2,542 |
| 700 m village, 3,298 objects, paired repeat | 96.00 → 43.21 | 39.53 → 32.75 | 3,154.1 → 3,147.0 |

`tests/quicker_place.py 2000` with `--prebuilt` before and the ordinary path after gave the same nine hashes. Both raised the same comparison error against the older `1020l.json` for ground, extras, plants, plans and checks. Left that historical reference intact.

`tasks/1031/c/village.py` first took 41.55 and 78.78 s under uneven load, peaking at 3,174.0 and 3,174.9 MiB. The table repeats it with one CPU per process and includes process time. Main alone peaked at 1,866.9 MiB. The combined village uses 825.6 MiB for hedge arrays alone. Both sides reported the same repeated pose and roof row.

**Undo and checks.** Run 53012157304 reports `PL.stands(Scene)` false. It did not check whether Undo finished. The original case passed 30 times alone and 30 after the two preceding Blender tests in fresh processes. No evidence yet to attribute the failure to the app or the test. Kept the app unchanged here. Checked each Undo operation separately and added a test that turns off the actual switch and restores the tick, mesh counts and closed seam in one Undo. All 49 tests in the file passed.

The garden and planning files had 1,100 passes and one skip for a missing standalone Blender 5.2.3. Its child script passed all 21 checks with bpy 5.2.3, including save and reopen. The browser command timed out on a local file. The same guide test passed in headless Chromium with Playwright loading the generated HTML. The 11 crane curves flagged by `--settle` reproduced on unchanged main, so the existing crane references stayed. The new weather references are included.

The five missing test times are recorded at 17, 16, 177, 169 and 38 seconds in brief order. The railway, fog lamp, lifting drag and both CI plan tests passed with 1038a. Its last sender regression and all 16 server privacy tests passed together. All five workshop tests passed too. I also measured three older files extended here (maker extras, place extras and place things) at 192, 102 and 174 seconds. All 80 changed test files have times. The final plan covers every test in 178 jobs.

**Model and effort.** Codex (GPT-6). The brief names GPT-6.3 Astra · High. I could not verify the picker label or effort setting here. High suited the placement and Undo checks.
