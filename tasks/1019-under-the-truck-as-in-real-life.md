# 1019 – Under the truck, everything is connected and works as in real life

**Started by:** owner, 30 Dec 2026, on 0896a: "all pipes/hoses and such should be checked if they actually go to real places", on 0896b: "all parts should be checked if they actually interact as in real life". Before that, 26 Dec: all vehicles checked from an engineer's view, "cabling, mechanical transfers, hydraulics, sizes".
**Goes on from:** 0896a, 0896b (engines, gearboxes, axles, springs), 0883e (frame), 0886 (the cab's springs), 1017 (the level Full)

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | An engineer's reading of what is drawn: every line and every moving part (findings only) | GPT-6.3 Astra · High | **now**, from the two finished branches |
| **a** | Lines with two ends, parts that drive each other: in the data, with a check that finds what is wrong by itself; the faults mended | Opus · High | 1019c on `main`, p's file there |
| **c** | The four truck branches (1017a, 0896a, 0896b, 0903b) made one that builds, with one motor choice and shafts to every driven axle | GPT-6.3 Astra · High | **now** |
| **b** | The same for vans, cars, buses, machines, trailers, trains, cranes | later (lead) | a |

**1017d** (on and under the frame, level Full) starts after **a**: it draws its pipes and cables with a's lines.

---

# 1019p – The reading (findings only)

**Who:** second AI · no test run, no code changed, no branch · **File:** `tasks/1019/REF-connections.md`, to `main` with `[skip ci]` early and again as it grows
**Read:** `claude/clever-cerf-oazsuk` (0896a, `tasks/0896/DRIVE-API.md`), `claude/modest-gauss-jo8um1` (0896b), on `main` `core/vehicles/chassis/`, `truck_rig.py`, `cab_springs` and what the frame carries. Work in a detached copy.

1. **Every line, one row:** pipe, hose, cable, belt, shaft, rod. From where to where in the drawing (measured: distance of each end to the nearest part it should enter), from where to where in reality, right / ends in the air / ends in the wrong part / goes through something / missing. For all engines, gearboxes, electric drives, axle sets and springs, on at least three trucks (4 x 2 tractor, 8 x 4 site, electric).
2. **What is missing altogether** that somebody who knows trucks sees at once: coolant both ways, charge air both ways, fuel there and back, exhaust through its treatment, urea, compressed air from compressor through dryer to tanks to valves to brakes, steering pump and box, starter and alternator cables, the high-voltage way in the electric one. In order of how much it is seen.
3. **What moves with what:** engine – gearbox – shaft – axle – wheel with ratios and directions; both wheels of an axle; through drive; retarder and power take-off; steered axles with their rods and angles; each kind of spring from empty to loaded, with dampers, bellows, rods and shaft joints (do they stay in their eyes? does a shaft get longer than its slide allows?); brakes; the cab's tilt with its lines. For each: what the drawing does, what is right, with the number.
4. **Sizes against sheets:** the twenty that are the furthest off.
5. **A table for the build:** fault · file and line · how bad at arm's length, at 5 m, in a game · how much work.

Say for every fact where it comes from: opened, from a search, worked out, guess. Links only.

---

# 1019a – In the data, checked, mended

**Added 30 Dec, evening:** `tasks/1023/FOUND-first.md`, "Truck with loader crane", holds 12 confirmed faults on `main` (six brake hoses, two lamp cables and a steering hose end in the air; the crane's oil tank stands in its slewing cylinder): mended here. The checker `tools/build_check.py` (1023a) runs in the test.

**Who:** worker · **Status:** waits for 1019c on `main`; `tasks/1007/j/REVIEW-2nd.md`, "Before each starts", 1019a, belongs to this brief
**Area:** `core/vehicles/drivelines/`, `core/vehicles/chassis/`, `truck_rig.py`, new `core/vehicles/lines.py`, tests, `tasks/1019/LINES-API.md`. **Not:** the cab's inside and behind its panels (1017b, c)

1. **A port** is a named place on a part, with a kind (coolant, air, fuel, 24 V, high voltage …), a direction and a size. **A line** has two ports, a kind, a thickness, a smallest bend. Its way is found along the frame in clips, round what hangs there.
2. **The check, a test over all trucks that can be put together** (10,000 by chance): no line with one end; both ends the same kind; it enters its port (≤ 2 mm) along the port's direction; it goes through nothing; it bends no sharper than it may; what a part must have is there (an engine without a way for its coolant is refused, with a sentence).
3. **What drives what** as a chain with ratios: one turn of the engine turns the wheels as the gear says, both sides, forwards and backwards. Tested against sums, in the app's own rig.
4. **Over the whole travel** of springs, steering and cab tilt: hoses are long enough and do not pull off, shafts stay in their slides, dampers and bellows between their real lengths, nothing touches.
5. **p's table mended from the top** until what is seen at arm's length is right; the rest listed.
6. The levels keep their limits (0885); no slower than 1.1 x.

**An independent tester** hangs, swaps and removes parts and looks for a line that ends in the air.
**Page for his OK** (`tasks/OWNER-PAGES.md`): from below, from the side with the cab tilted, three trucks, **each kind of line in its own colour with its two ends named**; a short clip of the drive turning and the axle travelling. Then "WAITING FOR YOU:".

# 1019c – The trucks' four branches made one

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1019c-trucks-in-one`, from 1017a's branch `claude/ecstatic-maxwell-bhkjic` · then merge, in this order: `claude/clever-cerf-oazsuk` (0896a), `claude/modest-gauss-jo8um1` (0896b), `claude/nice-darwin-wvpwht` (0903b). **The owner has said OK to all three; their old chats do not go on:** this branch lands them, the lead queues it with `--also 0896a,0896b,0903b`
**Area:** what the merges touch; else `truck_drive.py`, `truck_space.py`, `truck_rig.py`, `cab_kit.py`, `drivelines/`, `chassis/`, their tests. Not: new shapes, cooling, lines (1019a), inside and behind (1017)
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
**The reading is your map:** `tasks/1007/j/REVIEW-2nd.md`: "Detached merge record" says for every clash what to keep; every number to repeat stands there.
1. **It builds:** the three stops (engine's key that cannot be hashed; the room that is asked of `site` and `long_round`; the engine-room values of the three cabs that were replaced). 60 trucks by chance at all levels, nothing thrown.
2. **One motor choice:** "electric axle" and "motor on the axle" are one thing, chosen once, weighed once, at the right place; the four combinations of the reading give the same as the user chose or are refused with a sentence.
3. **Every driven axle has its shaft, and it moves with the axle:** 4x4, 6x6, 8x6, 8x8, 10x8, through drive, both fronts; the shaft's end stays in the flange (at most 2 mm) from empty to full bump, loaded, crossed and steered. The test first says which shafts there must be, then compares.
4. **The differential stays out of the sump** through the whole travel of the 6x6, or the frame or travel says so.
5. **The limits of all levels** (0885, 1017): the rails take 0896a's lower number, Close-up under 300,000 for `long_round` and `site`, tested for every cab.
6. Full shows the whole engine and its cooling below the cab by itself, without changing the saved choice; the tank and hoses that come through the floor go to 1019a, as a row with numbers.
7. What a saved project with a truck of today shows after it: unchanged at Normal unless a new choice is made (stored prints).
**An independent agent** builds and breaks 1,000 by chance. Pictures: three trucks from below and beside, before beside after, `tasks/1019_page/c/`. `changes/1019c.md` in plain words for all four. One `[full run]`, report, "READY FOR THE LEAD: 1019c".

---

## Reports

### 1019c design

The builder owns the integration, implementation, saved Normal prints, travel and budget tests, comparisons and report. The independent tester owns only a scratch harness outside the repository. Use the public vehicle choices, layout, pieces and rig, try to break 1,000 seeded builds and report seeds, coverage and failures to the builder. No changes to the task list or pushes by the tester.

### 1019c report · 30 December 2026

**Chat and branch.** Second AI, Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. The picker name and effort are unavailable in this session. High was appropriate for the geometry, loading and saved-project checks. Branch `task/1019c-trucks-in-one` starts at 1017a `ff759d29f` and includes the current cab definitions from main, then 0896a `7e86ea74f`, 0896b `45445612d` and 0903b `666338e48`, in that order. Only the running row went to main. The lead owns the queue with `--also 0896a,0896b,0903b` and landing.

**What changed.** The port cache keys on the identity and revision of the installed engine or gearbox. Cab surveys pass through the part renamer. The replacement electric, bonnet and town cabs carry the engine room limits of 0.39, 0.95 and 0.46 m. The two rotation paths, guard spots, slot masses and the low front cross tube are retained. The lifting eyes on a stand have a separate name from the lift flag on an axle.

**One motor choice.** Choose the motors under Engine. A compatible `final_drive=electric` reads as the same choice. The axle pair rides on its beam and adds 350 kg there, once per driven rear axle. The separate motor drawing remains available on the display stand. On the 4×2 electric tractor at 3.60 m, load 0, the four inputs give these results.

| Engine / driven axles | Empty, t | On front, t | Drive |
| --- | ---: | ---: | --- |
| auto / auto | 9.81 | 6.519 | Frame motor, shaft and pinion |
| auto / electric | 10.16 | 6.519 | One pair on axle 2 |
| electric_axle / auto | 10.16 | 6.519 | One pair on axle 2 |
| electric_axle / electric | 10.16 | 6.519 | One pair on axle 2 |

**Movement.** One list of spans supplies the drawing and the rig. The 8×6 goes to front station 2 alone. The 8×8 and 10×8 continue from station 2 to 1. The transfer behind the second front has its own feed. A bearing belongs to the frame. The halves on a moving span pivot at their own flanges. The regression specifies the front and rear routes first and checks the moving ends within 2 mm on 4×4, 6×4, 6×6, 8×4, 8×6, 8×8 and 10×8. Loads are 0 and 8 t, including steered, crossed and full-bump poses.

**Room over the axle.** The first driven front lifts the power unit 75 mm. The stop uses the remaining room after the leaves settle. The first damper stands upright on steel springs and the stabiliser eye clears the retarder pipe. On the site 6×6 tipper at 3.60 m with six_11 and auto_12_retarder, the old drawing first cut the sump at 40 mm of the sampled lifts. The test moves the placed differential and housing through the rig against pan, ribs, rail and bolts. There were zero intersections at 41 evenly spaced lifts from droop to the stop, both wheels level and either wheel held at the stop, empty and at 8 t.

**Measured on Linux, Python 3.13, bpy 5.2.3.** All 19 cab sizes returned a room. The independent tester built seeds 0–999 across all six cabs, 15 axle sets, both steering sides and all front and rear spring choices. It checked the Normal and Full piece lists, save and read back, 1,502 accepted edits, 109 refusals with reasons and 1,000 deliberately damaged specifications. All passed. Seeds 0–100 also exercised 73 distinct mesh samples, seven axle motor checks and 94 moving rigs. The greatest discrepancy in 170 driven flange comparisons was below 0.001 mm.

**Placed triangles.** Unsplit assemblies, with every repeated shape counted, standard choices except the 8×4 site tipper. The site frame allows 64,000 at Normal. The other five allow 60,000. The rail allowance is 1,920. Traffic uses the current modular limit of 15,000 and Far allows 300.

| Cab | Far | Traffic | Normal | Close-up | Full |
| --- | ---: | ---: | ---: | ---: | ---: |
| Electric | 256 | 7,512 | 51,873 | 276,180 | 352,102 |
| Long round | 268 | 7,641 | 52,161 | 259,718 | 424,033 |
| Long square | 266 | 7,543 | 50,874 | 263,044 | 414,890 |
| Old bonnet | 240 | 7,507 | 50,186 | 267,237 | 416,539 |
| Site | 300 | 9,136 | 63,641 | 272,998 | 452,815 |
| Town | 292 | 8,186 | 51,744 | 259,206 | 408,609 |

**The 60 builds.** Seeds 0–59 with the six designs in shelf order, no replacements. All 60 and the six references assembled with finite vertices using `pieces_at` and `assembly.put_together`, reusing the shape cache. Normal also makes Traffic and Far. All were within the limits, including the Normal allowances for extra axles and a crane. Maxima across the 60 were 300 Far, 9,192 Traffic, 64,106 Normal (seed 17), 291,891 Close-up (37) and 623,252 Full (58). Full totalled 26,819,883 triangles. The loaded crane truck at seed 58 initially gave 314,392 at Close-up. Its bed contained 640 parts with 108 triangles apiece, below the usual 150-triangle threshold. When a piece needs to lose over half its triangles, the small parts now contribute too. Seed 58 came down to 247,602.

**Local checks.** The 203 selected axle, drive, chassis and frame cases gave 199 passes and four failures on the first run. All four passed on rerun after testing the unloaded electric option, checking per-station front drive and clearing the site damper and stabiliser. The final 31 shaft and sump cases passed, as did 21 engine, gearbox and support checks, the split tipper assembly and 500 random placement checks. The integration fixtures also cover the motor matrix, room survey, stored prints and detail limits. The local CI precheck passed with the GitHub release list. The last push requests the full GitHub run.

**31 December · [First full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52861226161).** The new fields changed the meaning of the test helper’s random index 207. The side door test now builds the original low 8×4 furniture truck explicitly. The loaded tractor and trailer have 52 visible meshes with the moving suspension and drive. The measured size stays 20.22 × 3.11 × 4.29 m. The town truck needs the inclined damper on air springs to clear the exhaust bellows. The comparison pictures and all 66 assemblies were refreshed for the changed front axle.

For versions 3 and 4 of the truck table, seed 174 lost its 6.50 m body when 0903b reserved 0.86 m for the low rear of the suction excavator. A new 8×4 can use the short 4.25 m wheelbase, leaving 1.58 m behind the wheel centre. A saved drawing keeps the original 5.10 m wheelbase and 0.73 m overhang. The four recorded versions stay unchanged.

The town grille test counted only triangles strictly on one side of the centre line. It now divides each crossing triangle’s area between the two sides, includes the previously skipped panels and uses the same detail level for the drawing tools and the cab part. The 3% and 7% limits are unchanged. All 15 cab tests passed, including six symmetry checks. The local reruns also passed 16 body and tyre checks, 26 truck selection checks, four loaded size checks, 74 drive and excavator cases and 23 integration and selection cases with some overlap. The first run also flagged server cleanup in r45 and a disk full during the interrupted film test in suite 65. Neither involves truck code. The corrective push requests a fresh full run under the red-run rule in SECOND-AI.

**31 December · Lead’s answers.** The [corrective run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52870680994) was already running when the answers arrived. Suites 26, 47, 54, 57 and real app r45 passed. The server disk failure did not recur. Suite 65 reported thirteen skipped cab checks. Suite 62 reported two failures in the child process for saved Normal prints, electric and long square. Both had passed in the first run. GitHub did not provide the inner exception through the available annotations. Both passed locally with two different Python hash seeds.

The numbered test helper and the app’s Random page use different draws. The helper now samples the earlier fields, cab shelves and axle and spring options for old cases, including number 207. That case once again draws a low site 8×4 furniture truck with a side door, 6.10 m wheelbase and 5.5 t load. The clearance test uses the helper again. The 500 placement tests ran on each of the earlier and current choice lists. The earlier list reproduces the edit attempts. Retired plain parts stay off the truck and the current rules can still refuse an old edit, for example a driven front on the electric truck.

The app’s table now has version 5. We compared the use, design, axles, body, crane, body length and trailer design of numbers 0–1999 against main `47ba7b702` for each of versions 1 to 4. All 8,000 matched. The first 400 codes happen to give the same digest in versions 4 and 5. Number 1869 shows the difference. Its 6.45 m suction excavator first fits the short frame in version 5. Numbers saved with versions 3 or 4 keep automatic length. The 27 selection tests passed.

The loaded combination had 21 tractor meshes and 18 trailer meshes on main. The new tractor has 34. Both shaft ends, plate, flange, rear stay, four arms and four stabilisers account for the difference. The test checks ownership as well as the total of 52. Both assemblies measured 20.219929 × 3.114277 × 4.287917 m.

I ran the 1017a recorder in a separate checkout of main `47ba7b702`. All 76 measurements were identical. Only the reference file’s bake code changed from 5 to 6.w1. All 27 cab tests passed with no skips. For the six saved trucks I grouped the original main triangles by part name, using 0903b’s new labels for the long round and site cabs. Counts remain exact per name. The coordinate test uses the same precision as 1017a per name. The test sets one OpenBLAS thread and now prints the failed assertion from the child process. All six saved comparisons and the other 36 integration tests passed locally.

**After 0905g.** I verified that 0905g `8c8b6c663` landed in 0.2.742 and brought main `541e283fb` into the task branch. Both tour stops are present, with Full detail at 291.75 and trains at 291.8. Both function entries, PC checks and sets of undo exceptions are kept. Saving a train visits each car. Saving a truck or trailer resets quality and lights as before. The repository’s settle tool reconciled the task rows and rebuilt the shared lists. Both tour checks ran directly. Another 71 combined train, vehicle, Full detail, undo, room and draw checks passed locally. The precheck passed against 0.2.742. The lead has the queue and landing. The [post-0905g full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52897771669) on `f94ef6936` passed 174 jobs including the saved drawings and cab prints. Suite 58 failed because the text readers found the truck before the train, while PC check ran the train first. The overall verdict was red.

**PC check correction.** I reproduced the mismatch at index 443, set the truck order to 2650.72 between the row and train, and regenerated the PC check list. Only the two positions changed. The eight PC check, function list and tour tests passed together. In the 31 other files of suite 58 there were 624 passes and one skip, within its allowance of one. The correction carries `[skip ci]` under the one-run direction. GitHub has no full result on this correction. The lead owns the next run and the queue.

**Saved trucks.** For the six reference trucks the Normal prints from main `769db51e2` matched in part count, triangle count and sums of the absolute triangle corner coordinates. The direct comparison also checked corresponding corners. A missing engine field keeps the old drawings. Paint and a trip to Full and back preserve that absence. An explicit engine choice, including automatic, selects the new build. This preserves even the old site truck’s 64,019 triangles until edited.

**For 1019a.** Full includes the whole engine and cooling group even with `engine_seen=outside`. Returning to Automatic keeps that choice. With the high long_round tractor, choose right-hand drive, deep_lip, led_matrix, hatch_folded, honeycomb, visor_lamps, arch_bolted, step_alu and painted_mirrors in the order of [1007j](1007/j/REVIEW-2nd.md#the-cab-with-the-new-parts-and-the-whole-engine). The split Full truck had 408,262 triangles and 36 lamps. These are intersecting triangle pairs at rest with zero margin.

| Follow-up | Water tank | Water hoses | Fan shroud | Shroud ring | Tank cap |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1019a · floor / engine tunnel | 126 / 68 | 103 / 61 | 26 / 10 | 12 / 18 | 0 / 24 |

**Open points.** The tank and lines still cross the floor. Routing, connections and the rest of the 1019p fit work belong to 1019a. The shaft tests measure flange attachment. Drive ratios and clearances of other equipment still need separate checks. Cab interior work stays with 1017. [Three trucks from the side and below](1019_page/c/index.html) compare the earlier Close-up with the new Full drawing using studio colours.

### 1019c report · 31 December 2026, afternoon

The lead’s [run 52958806783](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52958806783) passed on `0ef96840c`. I brought main `8797efd75` into `task/1019c-trucks-in-one` and ran `python3 tools/merge_train.py --settle`. The truck stop, the train stop and the other new stops on main are present. Only the running row went directly to main. The lead has the queue and the merge.

**Parts and motion.** Both requested tests failed before the fixes. A thinned part lost its panel mark. A half-open sloping hinge added 90 metres to each coordinate. The same vehicle now turns the hinge and shaft a quarter turn and slides the door a quarter of its travel. A part carries its rotated axis and panel mark through placement and thinning. The test checks five thinning paths, joins and repeated wheel parts.

**Two more clashes found by 0979.** On the site truck the upper feet of both side mirrors were mistaken for parts of the fixed mirror above the windscreen. The arms went 18.49 mm into them as the doors opened. Both feet now follow each door. In Traffic the electric motor started 100 mm behind the joint but used the full length from the joint again. The shaft went 49.03 mm into the motor. The motor now ends at the shaft flange. The sweep found neither clash again. The two existing door lining contacts with the site wheel arches remain at 7.09 and 9.56 mm, exactly as recorded on main. The limits and expected failures are unchanged.

**Saved drawings.** I measured the six saved Normal trucks and the 19 cab sizes at four levels in a separate checkout of main `1c8a6d2c2` with the same vehicle code as `8797efd75`. All six truck references and 40 of the 76 cab references changed after 0979, including the steering wheel, springs and town arch. The two cabs with slots use their new part names. All six saved inputs are unchanged. The site reference now has 64,013 triangles. No tolerance changed.

**Local result.** On Linux with Python 3.13 and Blender 5.2.3, 169 distinct checks passed after the fixes. These cover 45 truck integration cases, 41 vehicle checks, 27 Full cab checks, 46 cab parts and project field checks, eight shared-list checks, train thinning and the motor’s detail limits. The site sweep has the one expected failure described above. The precheck passed with the GitHub release list. Main advanced to `375faae3e` with task and train records only. Those are included. [Run 52985169864](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52985169864) stopped at the 1022 precheck. Nine new test files needed times.

**Timing.** I ran `tools/ci_status.py --time`. The two longest files took 423 and 401 seconds. I separated the Close-up and Full truck limits and moved the Normal and Traffic cab comparisons into their own file. All 372 cases passed across the resulting twelve files. The recorded times run from 64 to 203 seconds. The full-run timing check now finds no missing time on this branch.

**Main through `d6fd650c3` (0.2.749).** 1023f moved the dampers inside the rails on twin tyres. I applied its change to the saved and current axle drawings and their rig points, keeping the front suspension choices. Both use the new sensor cable route. I measured the six saved trucks again on that main and replaced the 28 cab prints for the town and long square cabs. All six inputs and the tolerances remain the same.

**Motion in the clash check.** The two new truck checks stopped before inspecting a single fitting. The checker looked up a spinning shaft in `xyz`. The mixed-motion test also caught a tuple treated as a letter. The checker now reads the shaft axis and turns per revolution, and accepts a sloping hinge axis. The test compares every vertex of the three moving pieces with the renderer.

**Final checks on 0.2.749.** The site damper passed. On the town cab, five out of six sensor cables touched their hub carriers. Moving the start of the cable 3 mm inwards made all six touch. Both truck fitting checks pass, including the air pipe and filter mount. All 45 truck integration cases, 43 axle cases, ten drive clearance cases, 17 build checks and nine cab cases passed. The two truck sweeps passed. The selected trailer sweep has an existing expected failure. The three shared lists were regenerated by `--settle` and matched. The local precheck passed with the GitHub release list. Tour and version stamps stay with the lead. [Run 52988474600](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52988474600) passed precheck and found the following.

**Joined shelves, suite 62.** I treated parallel axes as one axis. A pair of lamp shelves at different heights and another pair on opposite sides of the ship then kept extra triangles. The 288 m ship with a jacket had 80,003 triangles at Normal, over the 80,000 limit. `kit.join` now keeps a shared axis for concentric parts with common ends. Separate shelves keep their panel marks and have no common end rings. I tested both arrangements and compared the triangles of every named part with main. The totals match at 79,939.

**Long square, suite 86.** GitHub’s annotation stopped at the subprocess traceback and the log download returned 403. I reproduced the failed comparison locally by switching OpenBLAS kernels. With NumPy’s CPU settings held constant, the four fog lamp rims had 92 triangles on SkylakeX and 108 on Haswell and Zen. The saved truck comparison now sets the same baseline OpenBLAS kernel on x86 before Python starts. I measured all six trucks again on clean main `d6fd650c3` with that setting. The site drawing has 64,057 triangles with this kernel. All names, piece counts, saved inputs and test tolerances are unchanged. This setting applies only to the truck comparison process.

**Windows update.** The interruption check returned 77 with the lock absent at stop d. The task changes no installer or update code. Only GitHub can repeat that Windows check here.

**Retest.** I ran the two failed Linux groups locally with `tools/test_reach.py each`. All 36 files in suite 86 passed. In suite 62, 35 files passed, including the ship and the Blender link after allowing its local socket. The two cases in `test_site_thor_loop_5.py` require AngelLM/Thor. Its download returned HTTP 403 here. The local precheck passed. Main through `7374693f3` has the same app, tests, tools and workflows as the base above. Full run requested on the task branch for these fixes. The lead handles the queue and merge.

**Session.** Codex (GPT-6). The brief calls for GPT-6.3 Astra · High. The exact picker label and effort are unavailable here. High was appropriate for the geometry and saved comparisons. The earlier independent 1,000-build check is reported above. No new subagents ran this afternoon.

### 1019a report · 1 January 2027

Second AI, Codex GPT-6, on `task/1019a-lines-two-ends` with 1036b and 1017j. See the [pictures and clip](1019/a/README.md), [engineering report](1019/a/REPORT.md) and [lead's task file](1039-new-year-next.md#1019a-report--1-january-2027).

A missing, swapped, loose or unsuitable registered line now gives a reason. The loader, frame and drive checks passed locally. The 10,000 layouts had 370,291 lines and no reported connection faults. Independent checks found tight and crossing hoses, loose supports and missing picture detail, addressed on this branch. The report lists the remaining services beyond manifolds, the limits of the travel checks and the timings. The owner reviews the pictures and clip before full CI. The lead handles the queue and merge.
