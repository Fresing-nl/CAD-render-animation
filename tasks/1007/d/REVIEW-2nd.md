# 1007d – Where a full run spends its time

Second AI · GPT-6 Codex · 30 Dec 2026 · main at `b6e93c8eb`

**Verdict — follow-up needed.** The short lifting examples miss a point-label fault when the decimal separator is a comma. The last-frame PC check can accept a missing movie after a job says DONE. A single-passenger catch-up can omit Heavy. Do not use any of those checks as a full substitute. See the [fault comparisons](#which-breaks-a-cheaper-check-sees), [train decision](#what-a-task-can-leave-for-the-train) and [costs and order](#costs-and-order).

**Limits on the review.** This report distinguishes live local tests, replays at the result boundary and cheaper peers run alone. It does not claim 500 full end-to-end reruns or a verified chronological list from Actions. The brief requested GPT-6.3 Astra · High. Only the GPT-6 Codex identity is available here. High is appropriate for the lifting and clash risks. I cannot verify the exact picker label or effort used.

**Keep the tests.** Start with the lifting drawing loop. All 473,300 points took 1.50 thread CPU seconds in batches. The largest conditional saving, 188.1 machine minutes per task, requires changing how the train proves the final tree.

The current plan is **159 jobs, 1,351 machine minutes** (1,227 Linux and 124 Windows), 10.0 minutes with machines free. The earlier 180-job figure predates 1004. These are estimates, excluding queue time, the optional trial job and release work.

## Set-up already in the plan

Run `python3 tools/ci_layout.py`, then count groups in its `--json` output. The cover check returned no problems. The 81 pytest jobs split 19 single, 31 double and 31 four-worker. Add one demo, 56 real-app jobs and 18 Windows, then precheck, build and verdict. At the rates in `tools/ci_layout.py:119–131,278–283`, the 156 matrix jobs budget **99.6 min** just to get ready (82 × 0.4 + 56 × 1 + 18 × 0.6). Add 16 Windows PC installs × 1.1, 81 pytest starts × 0.3 and 33 Linux + 16 Windows PC launches × 0.25. That makes **153.75 min** before counting starts inside individual scripts. This is the allowance at planner rates. No change can recover all of it.

One difference to measure separately is the trial. A full run with recording on goes through `tools/test_reach.py each` (`.github/workflows/tests.yml:270–282`). A single start per pytest job does not describe that route.

### Local timings

Linux, four CPU quota, 16 GiB, Python 3.13. Three fresh destinations or processes, seconds in order. Other probes overlapped the later installs. The first four rows include process exit.

| Repeat | 1 | 2 | 3 | What can share it |
|---|---:|---:|---:|---|
| `git checkout-index --all --prefix=<empty-dir>/` | 7.18 | 10.00 | 9.32 | Local files only. At the median, 138 Linux matrix copies take 21.4 min, excluding network. A different runner still needs files. |
| `python -c 'import bpy'` | 1.11 | 0.81 | 0.79 | Blender module 5.2.3. Never assume every file imports it. |
| `python -c 'import bpy,OCP'` | 2.81 | 1.85 | 1.82 | Workflow lines 256–257 check imports before pytest. These times include the previous row. |
| `blender -b --factory-startup --python-expr "import bpy"` | 1.74 | 1.44 | 1.47 | Empty background launch, system 4.3.2 only. Not a GUI timing. |
| `tools/test_install_linux.py:24–53` build_linux_zip with the four pinned Linux wheels | 18.04 | 18.71 | 18.27 | Same 157,591,560-byte size all three times. Build once per tree, wheel set and Blender version, measure transfer before adopting. |
| Fresh BLENDER_USER_RESOURCES, install-file operator with enable on, same file as above (lines 70–78) | 17.42 | 18.63 | 23.42 | All three finished with the extension enabled. Keep this local to each job. |

The full-run path at `tools/ci_real_app.py:218–228,321–324` builds via Blender's CLI. The local zip used its 5.2.3 Python tool. The 5.2.3 executable and checksum both returned HTTP 403 here. At local rates, avoiding **55 builds saves at most 16.7 min** before moving about 8.67 GB. Break-even is under 18.27 s per extra download even with free upload. A build dependency can increase wall time. Study 0583 lines 135–141 measured only 15–17 s for build **and** install together on GitHub, so time a cached download there first. Do not copy a live profile across jobs (`ci_real_app.py:354–415` already needs special resets). Windows already shares its zip.

In the 81 pytest jobs I count **1,509 file invocations** with recording on (212 / 290 / 1,007 under 1 / 2 / 4 workers). `tools/test_reach.py:195–215,252–269` deliberately separates their memory, temp and settings. Even if every file loaded bpy, 0.813 × (212 + 290/2 + 1,007/4) / 60 is 8.2 machine minutes of import at that speed. Do not add that to the plan or trade isolation for it. The recorded file cost and start allowance can overlap. The optional trial's precheck of saved results is separate.

The PC check repeats prerequisites. Count `with` in Linux's pieces and `only` minus `own` in Windows' (`ci_layout.py:200–208,430–460,500–531`). Extra crane imports 12 Linux and 9 Windows, mesh 1 each, heavy import and scene 2 each, heavy web page 1 each. At recorded seconds that totals 44.5 + 51.4 = **1.60 min**. Group only where a dependency fits with its consumers. The 12 tour builds cover 149 set memberships for 145 distinct sets. Multiplying one recorded tour.build time by 11 would wrongly count different projects as the same work.

## First fault comparison – learning projects

For each of PC lines 1, 3, 4, 5, 6 I took one stop from its actual sixth (cutaway, copies, productvideo, sits_on, house). Built two real project files per stop under bpy 5.2.3. Called `fresing_render/pccheck/lines/workspaces.py:481–512` with that single stop and its saved build result, and `tests/test_tour.py:236–254` with the other file. Alternating files forces a fresh open. Both passed before and after each series. This isolates Go, excluding the build and the installed launcher.

After the real `blender/tour.py:1454` apply, change one result at a time in memory. All five PC checks caught the returned warning only. Pytest caught 19 of the 50 stop/fault pairs.

| One change | PC caught / 5 | Pytest caught / 5 |
|---|---:|---:|
| Clear camera | 0 | 5 |
| One frame late | 0 | 5 |
| Clear active shot | 0 | 3 (the stills) |
| Write a wrong tour tag after Go | 0 | 0 (checked before Go) |
| Drop active object | 0 | 1 (sits_on requests selection) |
| Return a missing-shot warning | 5 | 5 |
| Set render scale to 1%, force labels on, set fps to 1, or change output folder, separately | 0 | 0 each |

This is a reason to keep the direct Go assertions. For these five stops the installed check added no detection of those faults. The installed build, many stops in sequence and cancellation remain untested by this comparison. Keep them on the train.

## The fifty most expensive recorded checks

Rank individual cases, not files or whole shards. Use `tools/ci_layout_times.json` recorded through run 52600760184. Intersect with this plan's live keys, PC ids per platform and pytest files. Exclude the whole-PC wrappers and shared tour.build. Apply `usual` to pytest_big only (`tools/ci_layout.py:251–257,334–340`), use the planner's slower figure for app and PC. Sort seconds descending. This gives 26 pytest cases, 15 app scripts and 9 Linux PC lines. The first Windows line, heavy.liquid4, is 148.8 s. New unrecorded cases cannot rank. The sum, 176.84 min, mixes serial and one-core estimates and includes fixture costs. For instance, 33 pays for the bake used by the rest of the module. For file scheduling, `tools/ci_times.json` instead puts test_slots_shapes (893.4 s), test_vehicle_cabs_far (703.3) and test_van_frame_fits (571.4) first.

Read `test_…` under tests/, UI scripts under tools/, PC paths under fresing_render/pccheck/. A peer names the nearest narrower check I found. Unless a break is reported separately, these are source comparisons. No row has a demonstrated complete replacement.

| # | s | Check and source | What it exercises and what the peer leaves out |
|---:|---:|---|---|
| 1 | 470.8 | modalundo · ui_test_modal_undo.py:250 | Seventeen running picks, change, undo, redo, clicks. test_pick_undo:29–68 knows the key rules, cannot catch a crash on the next mouse event. |
| 2 | 456.3 | tour.make_3 · lines/workspaces.py:527 | Installed hub build, open, apply and check, including copies. test_tour:217,236 tests the source build and more Go state. |
| 3 | 430.9 | undo0683 · ui_test_undo_0683.py:147,228,313,429 | Quick look, crane Save, Check, cancel and undo. test_crane_check_job_0683:64 checks cancellation, misses dangling Blender pointers after repeated keys. |
| 4 | 302.9 | tour.make_5 · workspaces.py:539 | Same installed path, includes sitting on a moving part. test_tour:249 also checks selection. |
| 5 | 295.5 | truckpage · ui_test_truck_page.py:165–404 | Vehicle page, body choices, paint, own library, mouse placement, undo. test_vehicles_core:74–83 checks design and saved data only. |
| 6 | 255.0 | tour.make_4 · workspaces.py:533 | Includes product video. test_tour:244 checks baked animation, index and frame. |
| 7 | 252.9 | surroundings · ui_test_surroundings.py:191,351 | Click through scenery, props, deck queue, reopen. test_surroundings misses the live pick. The hall script renders a different job. |
| 8 | 250.1 | lessoni · ui_test_lesson_independent.py:284,432,549 | Lesson timers, undo, client lock, automatic steps. test_lessons_independent:146,317 misses whether the actual button appeared before each step. |
| 9 | 238.1 | setupcrane · ui_test_setup_crane.py:215–311 | Rig by name, draw steps, save, place, compare hook. test_setup_crane:91,103 exercises rig and hook without the window. |
| 10 | 235.7 | test_auto_joints.py:410 | Make and import >10k parts, score joints, peak memory and scaled speed. test_auto_joints_score:436 has the small guard only. |
| 11 | 233.6 | test_lifting_make_app_kb_d_long.py:15 [1] | Made KB 16, STEP to rig, axes, cylinders, hook, pose clashes. See K below. |
| 12 | 230.6 | test_van_break.py:70 | 110 designs/seeds × 12 changes, keep the option and round-trip the result. Two prescribed choices at :61 cover very few combinations. |
| 13 | 229.0 | ui1 · ui_test_app.py:145,316,423,509 | Import, hover, joint, play, queue, render, lock, reload. test_click_pick only checks the picking rules. |
| 14 | 226.3 | test_lifting_pose_clash_kb.py:54 [KB-200] | Real clash checker through every built-in pose change. test_lifting_cranes_own_poses:36 checks overlap changes, its :41 runs another class. |
| 15 | 217.9 | test_lifting_make_app_kb_c_long.py:15 [2] | Made KB 12. K, different geometry. |
| 16 | 213.2 | test_lifting_mixed_0926_c.py:8 | Mixed sling lengths seeds 100–149. L below. |
| 17 | 211.0 | tour.make_6 · workspaces.py:545 | Includes the house sample and sets with no stop (:477). Running only stop checks would lose the latter. |
| 18 | 211.0 | test_video_labels.py:455 | Queue to actual MP4, decode card and label pixels and measure sound fades. :90,105,397,423 cover timing and compositing separately. |
| 19 | 209.9 | test_lifting_make_app_kb_b_long.py:15 [3] | Made KB 8. K. |
| 20 | 204.3 | test_lifting_mixed_0926.py:18 | Seeds 0–49. L plus both kinds of refusal must occur. |
| 21 | 204.1 | paths · paths_test_blender.py:44–62 | Accents and spaces through queue, still, movie and STEP revision. ui1 also queues, lacks this path and revision combination. |
| 22 | 198.7 | test_lifting_pose_clash_kb_c.py:15 [KB-100] | As 14, different clearances. The KB-20 animation does not exercise this model. |
| 23 | 197.9 | test_web3d_own_bake.py:133 | Export GLB default, Fine, explicit Normal. Compare bytes, actual texture, growth and estimates. :169 checks budget maths only. |
| 24 | 192.4 | callouts · ui_test_callouts.py:215,282–310 | Queue with titles, still pixels, sound duration and reopening labels. 18 decodes the movie but misses UI and persistence. |
| 25 | 191.1 | lifting · ui_test_lifting.py:175,433,495 | Place by mouse, hook poses, panel chart use, saved boom length and cleanup. test_setup_crane:103 misses panel and mouse. |
| 26 | 190.6 | test_lifting_drawing_independent.py:1338 | Plan/side extents, real boom, load, pads, obstacles, every outline point and hook height. :537 fits synthetic views only. |
| 27 | 189.5 | test_site_thor_loop_9.py:23 [8] | Thor window 8. T below. |
| 28 | 188.0 | movingwaterfaults · ui_test_moving_water_faults.py:145,548,598 | Water timer versus fresh render after edits and undo, separate windows/processes. test_moving_water_app:137,277 misses timer wakeups. |
| 29 | 187.0 | test_lifting_make_app_kb_a_long.py:15 [4] | Made KB 4. K. |
| 30 | 186.2 | millundo · ui_test_mill_undo.py:188–241 | Update during playback, undo/redo, object references, cut and chips. test_machining lacks the live key sequence. |
| 31 | 184.1 | test_demo_vessel.py:147 | Rotating parts against fixed solids at several angles. Animation clash checks sample the film's motion only. |
| 32 | 183.2 | heavy.video_eevee · heavy.py:791 | Scaled Heavy import, animation, background queue, frame count and motion. 38 uses a small model. |
| 33 | 182.8 | test_house_blender.py:164 | One shared sample bake (:49–59) and independent pinned checker. :177 checks maps and moments, misses external format errors. |
| 34 | 182.5 | soil · ui_test_soil.py:368–499 | Scrub, edit, dig, delete, undo, reopen, compare tiles exactly. test_soil_app:168 covers jumps without this UI sequence. |
| 35 | 175.7 | render.eevee · lines/animation.py:885 | HD TEST job, seconds/frame and picture. 38 runs ANIMATION, no HD time-test message. |
| 36 | 172.5 | test_site_turbine_standin_project.py:34 [offshore] | Check animation, moving blades, door and davit, removal of temporary animation/shot. :20 checks regular build only. |
| 37 | 171.6 | test_site_thor_loop_7.py:23 [6] | Thor window 6. T. |
| 38 | 165.5 | queue.eevee · lines/animation.py:1156 | Six-frame EEVEE MP4 and saved frames through background queue. 35 makes no film. |
| 39 | 163.8 | windowareas · ui_test_window_areas.py:365,469,551 | Resize and close windows during sliding panels and file changes. test_form_window:205,375 misses live stale panel pointers. |
| 40 | 163.5 | maker_generate · ui_test_maker_generate.py:386,401,569 | Generate tile clicks, Again, ten undos, edit and second hall. test_maker_generate:110 checks generator sequence without actual Ctrl+Z. |
| 41 | 161.1 | test_site_thor_loop_3.py:23 [2] | Thor window 2. T. |
| 42 | 161.0 | test_lifting_mixed_0926_b.py:8 | Seeds 50–99. L. |
| 43 | 159.0 | video.labels · lines/animation.py:972 | Installed PC report, compare still with/without label, make short card/music video. 18,24 overlap, neither produces that report. |
| 44 | 158.8 | test_lifting_make_app_kb_a.py:29 [0] | Made KB 0. K. |
| 45 | 157.6 | tour.make_1 · workspaces.py:515 | Includes cutaway. test_tour:236 adds camera/frame assertions, lacks installed build. |
| 46 | 157.5 | test_render_kit.py:174 | Kit converts Thor, makes pose still, loop, poster and archive. :34 parses settings only. T never makes a movie. |
| 47 | 153.8 | test_site_thor_loop_2.py:23 [1] | Thor window 1. T. |
| 48 | 152.8 | test_site_thor_loop_8.py:23 [7] | Thor window 7. T. |
| 49 | 151.8 | test_site_thor_loop_4.py:23 [3] | Thor window 3. T. |
| 50 | 151.5 | test_site_thor_loop_11.py:23 [12] | Thor window 12. T. |

**K.** `tests/lifting_make_app.py:32–70` uses five sets per file and clashes only every fourth set by default. These are precisely the five KB indices 0, 4, 8, 12, 16. Picking only the fast siblings drops every generated KB clash check. `test_lifting_make.py:167` validates parameters, not moving solids.

**L.** `tests/lifting_said_lengths.py:19–24,85–125` tries 13 unit/precision choices, parses the offered words, hangs the load again, and checks refusals. It already caches repeated trial hangs and identical read-back lengths within a seed. `test_lifting_mixed_0926.py:32–85` has shorter examples. Different seeds need evidence before dropping any.

**T.** `tests/test_site_projects.py:141–195`, `tests/clash_piece_child.py:37–69`. Each child checks a different interval with a common initial overlap reference. `test_clash_windows.py:31,47` proves splitting on a smaller example. It cannot catch contact confined to a Thor frame. Keep all 20 intervals.

## 60 runs with a red attempt

**This is a reconstruction.** Cloud allows Git for selected repositories and blocks the GitHub Actions API. I could not verify the last 60 in repository-wide order, retry logs or unreported failures. I excluded 0956’s deliberate workflow trial and runs cancelled by a newer push. I used unique run ids with evidence of a red attempt, including jobs subsequently rerun green. I counted a run once, even when two tasks were sent back. No frequency extrapolation. A missing matrix number stays missing. The plan moves tests between numbers.

Sources are the named task reports at the review commit (1003 report at `6a571e8d7:23`, 1008 at `d5c83b25d:6–7`), plus `git log --first-parent -p -U0 -- tasks/TRAIN.md` (added log entries only, group by original run, ignore search ids and green queue entries). T means that history. P = Linux pytest, R = Linux real app including PC lines, W = Windows. Numbers after P or R identify a piece when recorded. Use these as historical evidence only.

| Run ids | Job and result | Evidence (task, line) |
|---|---|---|
| 52656725927 | P vehicle_faults, forklift door clearance failed with 0979 alone | T, 0.2.730 |
| 52646865151 | P ground_cut_slot, splash left in opening with 0925 alone | T, 0.2.729 |
| 52634650750 | P library_keep missing folder and W Heavy web3d_turn Edge timeout | 1004:46 |
| 52634248249 | W update u, stop d note and lock, passed on retry | 1003 report at 6a571e8d7 |
| 52618717656, 52618659105, 52574705856 | P library_keep missing folder, last P12 | 1008:6, 0976:166 |
| 52613608700 | P46 ci_tools, combined plan exceeded the job cap | 1004:7 |
| 52613075843, 52613001726, 52612600524 | P app_search top three, middle run also disagreed with the guide's first answer | 1005:13 |
| 52611822480 | P auto_joints stress time and R readyjoints Esc reported against the same id. Reports disagree on “only” | 1003:6, 1008:7 |
| 52607017021, 52603002780, 52599075467 | P auto_joints over scaled time limit | 1003:6, 0838:266 |
| 52588736653 | Linux hook scale rounding and changed warning fixture | 0982:170–171 |
| 52587236877 | P90 stale PC fingerprint | 0982:137 |
| 52581990657 | P pccheck_split stale copy, R readyjoints Esc | 0972:133 |
| 52515569630 | Light ship joints missing, P nasty_rails slow, two pieces timed out, W never started | 0890:220 |
| 52504157347 | P library_keep and P27 timeout twice | 0960:236 |
| 52494766806, 52494197800 | Checkout hung, R2 in the first | 0920:220, 0888:181 |
| 52493645103 | P render_server_0945 list of steps that extend a film, isolated to 0945 | T, 0.2.717 |
| 52482995997 | W Heavy slot 116 vs 71 ms, exceeded allowed delta of 40. Drawing work was reduced | 0920:81–88 |
| 52476019190 | P render_server_break, R16 lesson and five timeouts | 0870:317 |
| 52475663760 | R11/31 checkout, P26 time | 0943:127 |
| 52442086077, 52424254719 | P61 exceeded limit twice, P14 timed out twice even with 715 passes | 0888:181 |
| 52437314489 | Combined plan of 179 jobs, two more timeouts | 0888:181 |
| 52433387402 | Checkout stall and long P lifting_mixed_0926, two timeouts | 0883:619 |
| 52431425770 | P19 cleanup timeout after tests passed | 0943:123 |
| 52423092207 | PC line snapshot stale | 0883:619 |
| 52417232976 | 15 W waiting for build, three other pieces stopped before tests | 0931:52 |
| 52417011396, 52416943792, 52416581449, 52416492360, 52415037032, 52415030742, 52415025290, 52412494926 | W waiting for installer, last also P14 timed out | 0956:10, 0888:181 |
| 52416581157 | P queue_safety warning order and pccheck_split snapshot, W checkout/build wait and R35 checkout | 0943:119–123 |
| 52416287760, 52415635853 | W build wait plus checkout and test timeouts | 0934:91,55 |
| 52414855906, 52412536531 | Three timed out in first, checkout and late finish in second | 0905:116, 0934:132 |
| 52413088960, 52411383995 | Precheck checkout hung | 0956:12 |
| 52412272964 | P bus note and slow grille PC line | 0883:619 |
| 52407597774, 52402059381 | P bus note ahead of code, second also PC time limit | 0934:91, 0929:58 |
| 52398833398 | New test file and R tour.make_3 exceeded limits | 0931:48 |
| 52390754225 | Two stale lists and a turned truck wheel penetrating its arch by 4.5 mm after a train change | 0905:114 |
| 52389227031 | Guide search missed a truck save question, R PC piece 1 timeout | 0883:619 |
| 52202954556, 52198791143, 52194956487, 52189068281 | R motion.exploded_views and P ci_tools plan limit together | T, 0.2.696–697 |
| 52184754498 | R motion.exploded_views | T, 0.2.696 |
| 52181563635 | P ci_tools plan limit | T, 0.2.696 |

## Which breaks a cheaper check sees

Local only. One in-memory fault at a time, restore the original between variants. Numbers refer to ranks above. A replay says what the assertion does with that result. It cannot establish that the real model reaches it. No surviving variant counts as proof that a test is redundant.

### A bad length that still looks usable (16, 20, 42)

Run `tests/lifting_said_lengths.py:sweep` as in 20, 42, 16 respectively, with all 13 choices. Intercept only `fresing_render/core/lifting_mixed.py:460 tilt_words`. Cache unchanged hangs by (seed, choice) and the angle on re-hanging by (seed, sorted parsed lengths). Recompute for changed numbers. The clean controls on either side gave 42/43/44 off-level sets and 279/277/338 offers with no bad readings. The three first passes took 333/349/296 s locally, concurrent. The table gives the first assertion's seed, or the number of bad readings returned to the calling assertion.

| Single change | 0–49 | 50–99 | 100–149 | Short examples that failed |
|---|---:|---:|---:|---|
| “would level it” → “should work” | 1 | 51 | 102 | two, feet, metres |
| “off level” → “above level” | pass | pass | pass | none |
| “no length” → “any length” | 0 | 54 | 100 | off |
| “whole links” → “half links” | 1 | 61 | 101 | chain |
| point 1 → point 9 | 253 bad | 200 bad | 338 bad | km, feet, metres |
| “a sling of” → “a chain of” | pass | pass | pass | none |
| every offered length → 3.00 m | 279 bad | 277 bad | 325 bad | km, two, feet, metres |
| “on point” → “on pin” only for feet + half inches | 3 | 51 | 102 | feet |
| same only for km with 0 decimals | 1 | 51 | 102 | km |
| same only for decimal comma | 1 | 51 | 102 | **none** |

Short controls passed before and after. km, off, feet and metres are `test_lifting_mixed_0926.py:32,44,72` (both parameters at 72), two and chain are `test_lifting_mixed_check.py:225,236`. Each long sweep caught 8/10, all six quick cases together 7/10. Check the named point and gear as well as the metres. Keep the sweeps. This measures the final wording path, not whether different geometry can reveal a different solver failure.

### Clash and validation (11, 15, 19, 29, 44 and T)

* In `lifting_model/params.py:722 random_values`, set one returned KB field to −1 at a time. Use moment, max_cap, wind_max, main_len, outer_len, ext_stroke, boom_w, boom_h, wheel_r, width. Replay the same generated dictionaries and RNG states. All five real made-crane test entry points rejected all ten at `make.py:133` before building. So did the 20 cheap seed-4 validations at `test_lifting_make.py:167`. Original inputs passed validation before and after. That proves only the range checks overlap. None of those ten reaches the STEP, hook, pose or collision assertions.
* In `core/clash.py:1372 sort_rows`, damage only CLASH rows. On the real 6 mm arms fixture, `test_clash.py:95–122` caught all ten, with green controls. Remove the row, call it NEAR, call it MODEL, divide depth by 1,000, negate depth, set a=b, subtract one from frame_to, subtract one from t_deep, duplicate the row, or set frame_from to 1.
* Feed those resulting texts and kinds back as successful child stdout with nonempty times to `test_site_projects.py:184–195`, windows 8/6/2/1/7/3/12. Each rejected the positive control and variants 4–10, and accepted the **first three**. The clean-project gate asks whether there is a CLASH at all. The known positive is essential. This was an assertion replay with the arms, not a Thor run.

### Undo and the van loop (1, 12)

* Run `test_pick_undo.py:29,39,52,60` against `blender/hover.py:1290–1331`. Accept release instead of press (29,39 fail), ignore key type (29), assume Ctrl (29), assume no Shift (none, both Ctrl+Z and Ctrl+Shift+Z count), forget an undo already done (39), ignore the undo key (39), invert changed, drop PASS_THROUGH or finish after undo (52 for each), stop advancing the counter (39,60). Green controls, 9/10 caught. No window here. This leaves real redo, stale handles and post-undo mouse events to the UI tests.
* Run `test_van_break.py:70–87` unchanged, logging successful `core/vehicles/spec.py:581 change_said` calls by source design, multiple-choice field and last requested option. Seed 77, 1,320 calls, 1,030 accepted, **36 of 58** distinct triples in the first ten seeds and all 58 only by seed 56. Of 428.5 s locally, 425.7 went into change_said. The three writes per accepted change together took 0.13 s.
* On the first accepted input for each of the first five and last five new triples, let change_said clear that field on return only for that triple. All ten replays lost the option and meet the test's bad-row condition. Both prescribed choices at :61 and `test_van_frame.py:150` stayed green on all ten. Seed 0 covered van_old rear lamps, roof rack/beacon and rear lift/towbar. Seeds 42/47/50/51/56 first added van_old floor seats, van_large rear lamps, van_electric rear step and van_large_old/van_medium roof ladder. Cutting to ten misses five of these ten breaks. These are first-hit replays, not ten more complete walks. Even 57 seeds would say nothing about later combinations of prior choices.


## What a task can leave for the train

**No whole class of jobs is safe to drop from a proven task today.** The most promising duplication is Linux Full and Tour. They can fail first on the train instead, if the task result is provisional and the train must pass both on the actual merge before anyone may use it. A bug on one task could be masked by a second task. If the requirement includes proving every task in isolation, the saving here is zero.

1. With `PYTHONPATH=tools`, call `ci_groups.catchup_plan([], ["fresing_render/core/lifting_mixed.py"])`. I got 0 pytest pieces, 0 Windows, 18 Linux Full (436 line memberships) and 12 Tour (358 stops). **No Heavy.** Compare `ci_groups.py:124–128,430–484` with the last lines of catchup in `docs/dev/github-runs.md:65–70`. A versioned single-passenger train is deliberately shaped for catch-up (`merge_train.py:971–976,1049–1053`). A no-version train explicitly requests full. Never infer all combinations are full.
2. Keep Windows, Heavy, changed-file checks, all ordinary real-app and pytest coverage, demo, build and verdict. 52482995997 depended on Windows Heavy, 52390754225 crossed vehicle families, and 52184754498 shows an installed PC line can be the first alarm. The red sample includes startup stalls and timing failures. Deleting a check would make those rows disappear without fixing the stall.
3. In `ci_layout.plan(pick={"real": set(ci_real_app.TESTS) - omit})`, sum job minutes and count realapp entries. Empty omit gives 56 / 486.5 min. Omit pccheck alone → 44 / 370.7, tour alone → 49 / 416.5, both → 35 / 298.4. **21 jobs and 188.1 machine minutes per eligible task** before retries. Repack by id. 32 of 33 Linux PC pieces share a job with other checks. Skipping those job numbers would silently lose work. Leaving out Heavy too would gain a further 18.0 but fails step 1. Windows is another 124.3 with no general guarantee.
4. `ci_precheck.py:539–564,929–970` and `merge_train.py:2822–2829` require proof. Give any new provisional run a distinct verdict accepted only for queuing, never for a green ancestor, docs, reuse, catch-up proof, installer or release. Bind the omitted ids and full plan to the task tree. On **every** landing route, including a one-task retry, recompute on the final tree, run the union, require all expected results, fail closed on missing/cancelled/stale results or changed plan. If the task cannot be separated from a failing train, rerun it in full. Keep today's full path whenever that guarantee is unavailable.
5. Measure *extra* train work and send-backs before calling the difference a saving. E.g. if both suites already rerun, theoretical throughput at 60 interchangeable busy slots improves from 1,351/60 = 22.5 to 1,163/60 = 19.4 min of work per task. Neither figure predicts the queue, Windows availability or time to green. There is no evidence for promising an 80-to-11-minute change.

## Repeated work, waits and picture sizes

* **Same project twice.** Union `test_tour.part_sets(0…9)` and separately `test_tour_clash.sets_of(0…7)`. Both give the same 145 ids. Both call `tour.build_all` with 9.9.9 (`test_tour.py:138–148,217`, `test_tour_clash.py:68`). The two file families cost 25.52 and 41.03 raw minutes. The 129 ids with weights in `tests/data/tour_set_seconds.json` total 868 s for one build pass. Five local sets took 4.5, 2.0, 2.5, 1.5, 2.9 s. Try one immutable build per set in a balanced shard and fresh independent openings for Go and clash. Preserve the separate installed and versioned build and the per-set time limit. Do not share a changed scene.
* **Same Thor project.** `test_site_projects.py:141–195` builds via a module fixture. Its own module and eleven window modules can make 12 projects. The latter occupy nine jobs (5/7/9/18/19/21/41/47/51 in this snapshot) and total 39.18 raw minutes, including the actual checks. Each of 20 children reads a project. Try a read-only project per job and compare frame times, kinds, pairs and depths to the unsplit result. Keep the same start reference (`clash_windows_child.py:135–185`). No cross-run untrusted cache. Time the build separately first.
* **App launches.** Read `ci_real_app.TESTS` minus the three PC keys. 208 GUI, 3 background and 4 drivers. Even before extra queue processes, 56 installs + 211 direct cases + 33 PC starts + 19 moving-water starts (`ui_test_moving_water_faults.py:598–617`) make 319 launches, plus 56 CLI builds. Sharing a job already shares installation. Joining live sessions risks carrying a modal or a timer into the next test. In particular `test_video_labels.py:138–152` documents lost text after a second reset.
* **Waits.** Count `ui_test_modal_undo.py:250` and `ui_undo_cases.py:192–296,377–428`. Eight grouped opens × 3.5 s, 17 × 3 rounds × (0.4+0.3+0.5+0.8+0.6+0.8+0.6+0.4) s, plus 3+1+1 = 257.4 s of scheduled delays. `ui_test_undo_0683.py:47–50,147,228,313,429` adds 30 key waits × 1.3 = 39 s. Some work runs during waits. Replace fixed delays with bounded checks for modal entry, undo counter, restored state and redraw, keeping the next mouse event and real redo. Halving these waits would save 2.47 min. In contrast, `paths_test_blender.py:54` polls until done. The 900 s is a timeout.
* **One stale wait.** `pccheck/checks.py:136` still sleeps 1.05 s per call to prevent a same-second folder collision. `blender/queue.py:1541–1547` now appends a random suffix and refuses reuse. In a temporary root I called new_queue_dir 100 times in one second and got 100 distinct directories. Check two actual immediate starts and their output names before removing that sleep.
* **Pixels.** `ui_queue_small.py:1–27` already quarters animation dimensions for ui1, callouts and surroundings. `paths_test_blender.py:44–62` checks status and existence only. Try the same helper for its animation, keeping the accented path, still, actual MP4 and update. 960 × 540 → 240 × 136 cuts 93.7% of pixels, with an unknown time gain. Preserve 960 × 540 in `test_video_labels.py:489,508–519` (decoded card and box pixels), HD in 35, and the >2048 texture in `test_web3d_own_bake.py:133–165`. The Heavy run already scales down (`pccheck/heavy.py:35–41`).


## A finished queue result can fool the last-frame check (32, 35, 38, 43)

At `pccheck/lines/animation.py:1156–1172`, a reported successful job with a **missing MP4 and six surviving PNGs** still gives a frame rate and picture. The sibling Heavy check and the labels line both rejected that job. This is a gap in independent verification. The encoder already checks its temporary file at `blender/queue.py:3617–3624` before moving it. This experiment bypassed the encoder and cannot establish that the real queue loses a movie.

Repeat locally with bpy, the draft crane from `test_video_labels._scene`, and a queue result substituted at `_queue_job`. Use six 320 × 180 PNGs of a dark rectangle moving 22 pixels a frame on grey, H.264 at 24 fps with 0.25 s of AAC, expected count six. Use different stills for labels off and on, `runner.read_pixels` and `core.picture_problems` for the final picture with no GPU exemption, and the scaled `heavy._check_video` (:743) for the video part of 32. Clean controls passed at both ends. The production Heavy duration on CI has its own expected count. These are isolated result checks, not EEVEE renders.

| Fault after the job said DONE | 32 Heavy | 38 queue.eevee | 43 video.labels |
|---|---|---|---|
| Movie absent, 3 bytes, 1,500 bytes of junk, or .mov instead of .mp4 (four trials) | rejects all | passes all | rejects all |
| No saved PNGs | rejects | fails at last-frame indexing | rejects |
| Last two PNGs gone | rejects | passes | passes |
| Third PNG gone | passes | passes | passes |
| Last PNG black | rejects | picture flagged¹ | passes |
| Same picture six times | rejects | passes | passes |
| Only two frames in the MP4 | rejects | passes | rejects |
| Additional control, labels-on still identical to labels-off | passes | passes | rejects |

¹ Real `runner.py:427–450` records picture problems and can waive them for an expected missing GPU. Do not equate that flag to a CI failure on every host. The one-frame tolerance in Heavy and the 0.15 s audio tolerance in labels both matter. Inspect the final file and compare the actual count with the animation, never infer movie health from a PNG. Keep the sound test and the motion test.

For 35, substitute a TEST result with the same good PNG, a valid rough-time log and “Time 3.2 s per frame” as the control. Compare `render_eevee` and `queue_time_test` (:885,1178). Empty message, “no data”, comma decimal and “3.2 ms per frame” all failed both. **Zero, −1, nan and inf** followed by “ s per frame” all passed both. Bare “3.2” passed only EEVEE. Removing the PNG failed only EEVEE. `pccheck/checks.py:164–168` accepts whatever float parses before the separator, even when the separator is absent. Check the unit and a finite positive measurement before reporting it.


## Repacking changes the answer

For sensitivity only, run `ci_layout.plan` on in-memory copies of both timing files. Compare the sum of `jobs[*].minutes` with 1,349.39 before the extra summary allowances. Change one item at a time. For a pytest file take the larger of its usual time and its big-case total, subtract the specified seconds (floor one), use that as its one-entry history and scale big-case histories by the same ratio. This keeps the file lower bound in `ci_layout.py:303–314`. No timing file was saved.

| Assumption | New jobs | Machine minutes lower | Free-run wall |
|---|---:|---:|---:|
| Avoid one build per timed tour set, take its recorded weight off Go | 158 | 8.1 | 10.0 |
| Same saving charged to clash **instead**, not in addition | 157 | 18.7 | 10.0 |
| Each Linux real-app setup 18.27 s faster, before adding shared build or transfer | 157 | 18.3 | 10.0 |
| Each of eleven Thor window files 20 s quicker (illustration only) | 158 | 5.2 | 10.0 |
| Half of 26's 190.6 s saved by batching point checks (illustration only) | 158 | 4.7 | 10.0 |
| Take 128.7 and 19.5 s off modalundo and undo0683 | 159 | 2.1 | 10.0 |

The same 868 seconds gave very different answers because the longest file, worker count and rounding to whole jobs change. The Thor case assumes a shared build available to all windows. Sharing per job alone can eliminate only two of those eleven builds. A task should record actual per-stage deltas **and** repack, then compare queue-to-verdict times on similar days.

## Other checks on model and output data

* **10.** Build and import the actual 11,228-part and 1,643-part models once each. Run `test_auto_joints.py:410` and `test_auto_joints_score.py:436` with copies of the `core/auto_joints.py:361 find` answer, keeping identical STEP, import and subprocess results. Clean scores used five and three proposals respectively. Dropping every proposal, the first, the last, all turns, or all name-based proposals failed the large score only. Duplicating proposals, shifting origins by 0.1 m in each axis, cyclically permuting directions or changing all kinds to slide failed both. Empty moving tuples passed both scores. **9/10 vs 4/10.** The short test asserts zero wrong proposals. Even no proposals meets that condition. Keep the required five finds in the large test. Original scores passed. The later memory probe could not reset `/proc/self/clear_refs` here, so no green claim for the time and memory checks.
* **14, 22.** Import each real KB project once, save a clean copy before rigging, reload it between probes. Make `blender/sheet.py:83 Model.one` look up a missing name for one of the first ten distinct parts in `_order(joints)` at a time. Both `test_lifting_pose_clash_kb{,_c}` and `test_lifting_cranes_own_poses.py:36` raised at joint creation for all ten on both models. All four clean pairs got through to the cylinder stage, where I stopped this comparison. The common import guard says nothing about overlap between successive poses.
* **18.** Run `test_video_labels.py:455` through the real queue once, then return the recorded progress, PNGs and movie with one change at a time. Both clean controls passed, including decoded label, card and audio. Losing “labels” from progress, removing or adding one frame file, changing the suffix to .mov or muting the audio all failed this test alone. Three bytes, half the movie, no audio stream, half resolution or just ten frames also failed `core/video_file.py:118 check` with 28 frames, 24 fps, 960 × 540 and sound required. The timing examples at :90,105 passed all ten. A silent track passes the file check even though the sound is unusable.
* **23.** Run the tower and plate exports once, replay unchanged bytes and fresh copies of results, compare `test_web3d_own_bake.py:133,63,169`. The real Normal and Fine tower pitches were 52.18 and 11.61 mm. One trailing byte on explicit Normal, Fine reported as 15 mm, Normal as 1 mm, Fine size 1 byte, a spurious Fine hint on Fine, a missing hint on default, and setting Fine estimated mm or bytes equal to Normal all failed the tower. It passed zero reported own parts and zero seconds. The plate failed zero parts and missing default text. The core maths passed all ten. Both controls passed.
* **26.** In `core/lifting_drawing.py:520–527`, remove CRANE, LOAD, PADS, OBSTACLES or the boom from the plan, or drop the side hook-height dimension. These failed `test_lifting_drawing_independent.py:1338` only. Set the plan or side scale to 1, or shrink the returned plan box to 1 × 1. Both the app case and :527 for the 200 × 150 box failed. Empty title passed both. The largest-scale example :537 passed all ten. The clean app control took 243.6 s here.
* **31.** Build the real `test_demo_vessel.ves` once. In `demo_model/geom.py:573 resolve_joints` output, replace the parts list by a stale path on one of the nine motors at a time. Visit that joint first to stop at the first error. `test_demo_vessel.py:147` rejected all nine. Its :69 joint test saw only the four azimuth changes. Tenth change, clear the motor flags. The rotation test then checked nothing and passed, while :69 failed. Keep the two checks together.
* **33.** Bake the real house sample once. In `core/house_scene.py:1479` output, replace only bake.json in the archive per trial. Drop the last moment, reverse moments, empty the first maps or open storeys, or change sample count to 8. Only `test_house_blender.py:177` failed. Zero scale, curve 1, HARD light and a reported 160 × 120 photo failed both :164 and :177. A nonexistent page file failed :164 alone. **5/10 vs 9/10, together all ten.** The independent checker and the app-specific assertions already share the bake. The original archive passed before and after.
* **36.** In `test_site_turbine_standin.py:750` replay the child RESULT with the kit's public offshore sheet, matching counts, zero errors and the correct remaining animations. Add one to joints, poses, axis error in degrees, axis error in mm, decals, cameras or water level. Both project checks at :20 and :34 of `test_site_turbine_standin_project.py` failed all seven. A check clash or a leftover check shot failed only :34. An extra animation failed both. The controls passed. This exercises the summary contract without rebuilding the offshore project.
* **46.** Substitute the output of the kit render subprocess and call the real `site/render_kit/make_site_pictures.py:1161 make_zip` in a temporary directory. In `test_render_kit.py:135–181` remove the joint-count log text, still, MP4 or poster, change the video file field, kind, loop flag or poster field, clear app, or make all three media files empty. With a matching manifest and log the last one passed. The other nine failed. The settings test :34 saw none. This is a zip and manifest replay, with placeholder media in the control. It does not show the renderer produces empty files. The archive test should at least read media headers before relying on file names.

### A quicker all-point check for 26

In `test_lifting_drawing_independent.py:1354–1360`, every point goes through a Python loop over polygons. `_inside_convex:188` recalculates area, edge length and direction for each point. With the actual app and checked fixtures I measured **94,660 points and 23 polygons per step**, five steps. Use the same signed cross product, skip edges shorter than 1e−12, compare to −0.005, precompute each edge once, take 512 remaining points at a time in NumPy. In memory, thread CPU seconds for **all** points were 0.263 / 0.284 / 0.347 / 0.305 / 0.305. All inside. For 256 evenly spaced indices per step the original scalar calculation alone took 0.191 / 0.165 / 0.197 / 0.205 / 0.226. Zero differences on those 1,280 samples. This is the predicate only. Keep the independent scalar as a reference on known outside, boundary, reversed and degenerate cases and compare every verdict once before switching.


## UI peers — what fails without a real window

The following are **peer-only experiments**. I could run 5.2.3 as a Python module. There was no matching installed GUI executable for these probes. A failed peer here includes an exception or an expected refusal that no longer happened. It says nothing about an actual click or whether the UI case itself visits every line. Picking lines reached by the peer deliberately favours it. Some branches are irrelevant to the observed inputs or have equivalent outcomes.

Repeat using `tests/test_<peer>.py`, direct calls at the listed definition lines. Trace executed lines on a clean call. In `fresing_render/core/<module>.py` independently negate the stated `if` or inline conditional with Python's AST in memory, compile and substitute only the containing function's code, restore, rerun the clean control. Use separate clean processes for vehicle registrations. + means one or more of the specified peers failed, − means none. All final controls green. The sequences below are **ten separate changes per row**.

| Rank | Production module and changed lines | Peer and definition lines | Seen |
|---|---|---|---:|
| 5 | vehicles/spec 269+ 290+ 293+ 297+ 320+ 321+ 327+ 335+ 340+ 346+ | vehicles_core 74,83,197,207 | 10 |
| 7 | surroundings 96+ 97− 192+ 195+ 197+ 199+ 201+ 222+ 230+ 231+ | surroundings 28,80,86,92,98,115,128 | 9 |
| 9 | lifting_setup 52+ 53+ 65− 69− 77− 94+ 96+ 100+ 116+ 121− | lifting_setup 46,56,80,104,122,144,156,171 | 6 |
| 13 | pick 28+ 30+ 32+ 34+ 35+ 45+ 47+ 64+ 67+ next_depth advance two levels+ | click_pick 22,32,39,43,54,64 | 10 |
| 21 | queue_store 341+ 349+ 373+ 375+ 388+ 390+ 424+ 463+ 477+ 524+ | queue_store 162,178,191,202 | 10 |
| 24 | callouts 137+ 140+ 143+ 211+ 212+ 213+ 226− 228+ 238− 241− | video_labels 33,48,64,71,78,90,98,105 | 7 |
| 25 | lifting_reach 90+ 93+ 97+ 101+ 121+ 122 outer+ 122 inline− 124+ 134− 151+ | lifting_reach 96,114,123,130,154,171,180,188,212,221,229 | 8 |
| 28 | moving_water 97+ 115+ 122− 128− 129− 130+ 136− 148− 150− 260− | moving_water 70,79,92,99,108,122,136 | 3 |
| 30 | machining 120+ 122+ 140− 145− 153− 156− 157− 159− 170− 181+ | machining_core 88,95,104,111 | 3 |
| 34 | soil 135− 137+ 139+ 140+ 154+ 155− 165+ 170− 177+ 179− | soil 15,152,164,277,319,333 | 6 |
| 40 | workshop_gen 80+ 98+ 107+ 162+ 184+ 188+ 191+ 192+ 194+ 197+ | workshop_gen 61,71,94,132,143,163,196,208,224 | 10 |

* **1** has the ten hover changes above. **3** has its own ten. Remove UNDO or REGISTER individually on Quick look, crane Save and crane Check (`blender/ops_video.py:137`, `ops_setup_crane.py:761,893`), remove the setup cache handler from load_post, undo_post or redo_post, or leave its cache uncleared (`setup_crane.py:138`). `test_crane_check_job_0683.py:47,55` caught all ten under bpy. Removing REGISTER can fail a declaration check without emulating a live crash.
* **8.** Change `blender/lesson.py:793 tick` one guard at a time. Reverse the no-step check, skip point phase, presume already done, wait 10,000 s before fallback, omit do_step, skip done phase, ignore Play on, wait 900 s or omit next_step. `test_lessons_independent.py:317` caught all nine. :146 caught none. Removing tick's client-lock check was the tenth. Both passed. That result alone cannot show whether another layer also prevented the edit.
* **39.** `core/window_place.py:26 first_place`. Remove cycling, ignore step scaling, ignore left inset, ignore right inset, reverse horizontal step, divide spare room by three, clamp left with min, reverse vertical step, subtract height instead of adding, or lose top gap. `test_window_place.py:21–55` caught all ten. A window that closes during a panel redraw can still crash with correct placement numbers.

Two discarded exploratory runs matter for replication. A vehicle registration fault changed the next control in the same interpreter, so the numbers above use isolated children. Calling maker_generate without its registration fixture failed before mutation. The reported peer is the clean core workshop generator.


## What I could not prove

1. **Set-up** — measured local checkout, imports, zip, enable and background start, and counted what the planner charges. Network checkout, hosted machines, Windows, GUI startup at the pinned version, real cache misses and transfers are unmeasured. Several local experiments shared four cores. The plan is the fairer basis for comparing jobs.
2. **Fifty checks** — cost and coverage map complete. Ten probes per rank are documented, including shared fault sets. **Part of the requested comparison remains unverified.** Fifteen app cases have peer-only probes (1, 3, 5, 7–9, 13, 21, 24–25, 28, 30, 34, 39–40). The nine PC lines have single-stop or returned-job probes. All 26 pytest cases have local evidence, including limited-stage tests and result replays. In particular, the seven Thor windows and kit used substitutes because the external source in `tools/site_projects/fetch.py:17` was unavailable. These probes cannot establish that every injected fault reaches the expensive assertion or identify every other test that might fail. No removal follows from these counts.
3. **Repetition** — verified duplicate build inputs, fixed waits, resolution checks and the long van walk. No timed CI experiment established the benefit of a shared build, faster waits or smaller path-test frames. No deletion of seeds, geometry or views is justified.
4. **Train** — verified the local selection and proof rules. Sixty distinct failed attempts traced. The authenticated run list and job logs were unavailable, so their order and completeness as the *latest* sixty are unverified. For a strict repeat, take the latest 60 failed Tests run ids by creation time at the cutoff, include failed attempts of subsequently successful runs, match each job to its own plan and record the failing node or step. Keep cancellations and infrastructure failures separate. Without that and an enforced final-tree check there is no evidence for a new skip rule.
5. Findings only. All fault injections were transient in local processes or disposable test results. Only this findings file was pushed to main. No code, tests, timings, workflows or releases were changed. No Actions test run requested. The report contains public test names and results only.

## Costs and order

**Machine minutes per eligible task**, largest modelled saving first. No savings booked yet. The numbers overlap. S = local edit with tests, M = several files and a timing or equivalence trial, L = scheduling or proof changes across jobs. For rows with no measured gain, 0 means no credit taken.

| What | Minutes saved | What is lost or must be proved | Files | Size |
|---|---:|---|---|:---:|
| Make Linux Full + Tour mandatory on the final train, provisional on eligible tasks | 188.1 upper bound, 0 under current proof | Later discovery and possible masking by a neighbour. 52184754498 and the one-task catch-up show why the train must verify all ids. Never skip mixed jobs. | tools/ci_groups.py, ci_layout.py, ci_precheck.py, merge_train.py, .github/workflows/tests.yml, tests/test_ci_tools.py, docs/dev/github-runs.md | L |
| Build each pytest learning project once, open independent copies | 8.1–18.7 in alternate repacks | Lose an independent rebuild. Keep separate opens, versions, every stop, positive clash and per-set time box. Compare errors and saved state. | tests/test_tour.py, test_tour_go_*.py, test_tour_clash*.py, tools/ci_layout.py | L |
| Build one Linux extension archive per exact set of inputs | ≤16.7 local gross before transfer | Less independent packaging. Key by tree, wheels and Blender, verify bytes and enable in every fresh profile. Reject if upload or fan-out costs more. | tools/ci_real_app.py, test_install_linux.py, .github/workflows/tests.yml | M |
| Share a read-only Thor project across all window jobs | 5.2 if each saves 20 s | Adds transfer and a common failure point. All 20 windows and the known 6 mm hit must remain. First measure the actual setup. | tests/test_site_projects.py, test_site_thor_loop_*.py, clash_piece_child.py, tools/ci_layout.py | L |
| Batch lifting drawing containment, still check every point | 4.7 if case time halves | Floating-point boundary drift. Compare with the independent scalar on all steps and deliberately outside points. Keep every other assertion. | tests/test_lifting_drawing_independent.py:188,1354 | S |
| Wake the undo scripts on observable completion | 2.1 if waits halve | A premature next event could hide a crash. Retain redraw, real keys, redo, next mouse and timeout. | tools/ui_undo_cases.py, ui_test_modal_undo.py, ui_test_undo_0683.py | M |
| Pack repeated prerequisites with the PC lines that use them | ≤1.60 gross | Larger pieces can make the slowest job worse. Preserve every prerequisite and recheck cap and coverage. | tools/ci_layout.py, tests/test_ci_tools.py | S |
| Remove obsolete queue-folder delay after a two-start check | 0.0175 per call | Other filenames might collide. Verify both jobs and distinct outputs. | fresing_render/pccheck/checks.py:136, blender/queue.py:1541, tests/test_queue_folder_0952.py | S |
| Shrink only the path-test animation | 0 credited | Loses preview-size exercise in this path only. Retain the real movie, accents, reopen and full pixel checks elsewhere. | tools/paths_test_blender.py, ui_queue_small.py | S |
| Strengthen checks and correct the catch-up description | 0, may add time | Close the decimal-comma and gear-word, nonfinite rate, missing movie, empty archive and missing-proposal gaps before using shorter checks. | tests/lifting_said_lengths.py, test_auto_joints_score.py, test_render_kit.py, fresing_render/pccheck/checks.py, lines/animation.py, docs/dev/github-runs.md | M |
| Cut seeds, drop Heavy or Windows, or remove any top-50 check | 0 recommended | Loses demonstrated coverage or has no proven replacement. | Keep current tests and job selection | — |

**Order to do it in**

1. Correct the Heavy documentation, add the missing-output and wrong-number guards, and record checkout, build, install, startup, queue and useful work separately. Retain isolated controls.
2. Try the drawing calculation first. Then test the two-start delay, bounded undo waits and smaller path animation separately. Repack after each, checking the longest piece and the slower runners.
3. Measure one complete Go/clash pair and one Thor setup. Trial local sharing before any cross-runner transfer. Benchmark the Linux zip transfer and reject a slower path. Repack prerequisites only with headroom.
4. Last, compare provisional selection with full results in parallel on historical plans and live equivalent trees before enabling it. Exercise one-passenger, split, retry, docs, reuse and release paths. Count extra train work and time to first fault. Keep full proof if any required id can disappear.
