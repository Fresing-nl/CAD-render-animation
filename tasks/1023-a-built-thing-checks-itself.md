# 1023 – A built thing checks itself: parts that run through each other, ends in the air, ropes beside their wheels

**Started by:** owner, 30 Dec 2026, on the cutter dredger and the platforms: "check for clashes between parts", "check how the cables run for the cranes". On trucks the same day: do all lines go to real places (1019).
**Why one tool:** every maker's tests look at sizes, triangles and loose pieces. Nothing in the repository looks whether two parts of one vehicle, machine or ship stand in each other, or whether a rope runs over its sheaves. Each chat now looks by eye, and he finds the rest.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **a** | The check, proven on five things with known faults | GPT-6.3 Astra · High | **now** |
| **b** | All kinds gone through with it: a list with fix rows (findings only) | GPT-6.3 Astra · High | **now**, reads a's branch `task/1023a-a-built-thing-checks-itself` in a detached copy |
| **d** | The built-in cranes: the rope lies on its wheels and goes through nothing | GPT-6.3 Astra · High | **now**, from a's finished branch |
| **c** | It runs by itself in every new kind's tests, with a list of what is allowed | Opus · Medium | b; brief later (lead) |

---

# 1023a – The check

**Who:** second AI · **Branch:** `task/1023a-a-built-thing-checks-itself`, from `main` · **Area:** new `fresing_render/core/build_check.py`, `tools/build_check.py`, `tests/test_build_check.py`, note `tasks/layout/1023a.md`. **No shape of the app is changed**, no button, no version (`--no-version`)

It takes what a maker hands out before it is joined to one mesh (parts with name, faces, place, what they hang on): vehicles (`core/vehicles/kit.py`), machines, boats and ships (`core/boats/`), trains, cranes (`lifting_model/`). Find out first where each family still knows its parts one by one; where one does not, say so in the note and do the others.

1. **Two parts in each other.** Pairs by box first, then by faces: how deep, how large, where (a point), the two names. A weld, a bolt in its hole, a pipe in its flange, a pin in its eye are right: rules by kind and depth, and a list of allowed pairs that a maker can add to with one line of reason. **A false one costs more than a missed one:** a list of 300 that nobody reads is worth nothing.
2. **Through its whole travel:** the same at 5 places of every slider and joint (boom, ladder, spuds, forks, doors, steering, legs), and two at once where they pass each other.
3. **Ends in the air:** a pipe, hose, cable, rod or rail whose end touches nothing; a thing that stands on nothing; a ladder that ends nowhere or below its platform; a door without a floor behind it.
4. **Ropes and cables on cranes and winches:** drum → sheave → … → hook or anchor, in the right order; each length straight between two wheels, lying in the groove, tangent to it, on the side it can come from; the angle where it leaves the drum; not through a boom, a deck or another rope; the falls drawn = the falls said; still so with the boom up, down and turned. Wheels large enough for the rope (say the rule and its source).
5. **What it gives:** a list as text and data, worst first (seen from 3 m before what is hidden), and a picture per fault with the two parts in colour, small.

**Prove it** on `main` and on these finished branches in a detached copy: a cutter dredger (`claude/trusting-clarke-1jattx`), the crane platform (`claude/keen-cerf-d10wkl`), a telehandler (`claude/amazing-newton-jpvler`), a truck with a crane, a mobile crane. Look at the first 50 finds of each one by one: at least 9 of 10 are real faults, or the rules are not good yet. For each also a made fault (a part moved 80 mm, a rope end lifted off) that must be found.
**Time:** under 30 s for a ship at Close-up, under 5 s for a truck, on the 4-core machine, one state.
**Done when:** the tests · the five lists in `tasks/1023/FOUND-first.md`, sent to `main` with `[skip ci]` **as soon as each is there** (their chats start round 2 from them) · one `[full run]` · report · "READY FOR THE LEAD: 1023a".

# 1023b – All kinds gone through

**Who:** second AI, findings only · **File:** `tasks/1023/FOUND-all.md`. Every kind and three random ones of each, at Close-up; by family; fix rows with file, size and how much it is seen. Machines whose own task still runs go on a list "tell that task".

# 1023d – The built-in cranes: the rope lies on its wheels

**Who:** second AI · **Branch:** `task/1023d-crane-ropes`, from 1023a's finished branch · **Area:** `lifting_model/classes.py`, `lifting_model/equipment.py`, `lifting_model/rope_way.py`, their tests, `changes/1023d.md`. Not: charts, limits, the lifting plan
`tasks/1023/FOUND-first.md`, "AT-40": 15 finds, and in 1023a's report the falls that go through the carrier's deck and an outrigger beam with the boom low. **Repeat each first.**
1. **All built-in cranes, not only the AT-40,** through their whole working range (luff, telescope, slew, hoist, each number of falls; places with the hook under the ground left out): a list before and after with the checker.
2. **The rope touches its wheels:** it leaves the drum and meets every guide roller and sheave along its tangent, at every length of the boom, not at one angle for all; it runs through no plate, deck or beam. Where a real crane has another roller or a larger one, it gets it: guide rollers and sheaves in the size that the rope asks for by the project's own rule (M5), or a line with a source why a small one is right there.
3. **What must stay the same, shown by the tests that are there:** charts, weights used in a lift, hook heights and reach to the millimetre, falls and their numbers, the names of parts that saved projects use. A hook that would stand elsewhere: stop and say so.
4. Pictures: head, foot and hook block of each crane, before beside after, boom up and low, in `tasks/1023/d/`, small. Speed: moving the AT-40 beside 600 parts costs no more than today.
**Done when:** the checker's list for each crane is empty or each row has its reason · each mend a test that failed before · one `[full run]` · report · "READY FOR THE LEAD: 1023d".

---

## Reports

### 1023a · Second AI · 30 Dec 2026

**Chat and scope.** The assignment was GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 and does not expose the exact picker label or effort. High was appropriate for the geometry and the independent checks on the lifting drawing. No subagents. Built from main b45f854f6 on `task/1023a-a-built-thing-checks-itself`. All pushes, including the five separate findings updates, went only to that branch at the owner's request. No queue entry, app shape, version or UI changes.

**What changed.** [The checker](../fresing_render/core/build_check.py) works on the named parts before baking. [The command](../tools/build_check.py) selects the maker, checks a pose or paired travel and writes text, JSON and two views per witness in a small PNG. [The layout note](layout/1023a.md) gives the commands, allowed pairs, measurement rules and limits. [The five lists](1023/FOUND-first.md) give the coordinates, names, source files and controls for the makers.

**Measured on Linux, four CPU cores available, Python 3.13.5.** Detached Close-up models, one reference state each. The check column times the final checker on the already placed parts. The last column times separate command runs from maker selection through checking, before picture export. Some runs shared the machine with tests. The check met both budgets. Generating the truck and large platform from scratch took the complete command over those budgets.

| Drawing | Parts | Findings | Confirmed / examined | Check, s | With maker, s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Truck with M loader, main | 2,045 | 12 | 12 / 12 | 1.23 | 30.77 |
| AT-40, main | 291 | 15 | 15 / 15 | 0.30 | 31.14 |
| Cutter cafa003f1 | 582 | 23 | 22 / 23 | 0.65 | 6.06 |
| Crane platform 682522201 | 20,434 | 153 | 46 / 50 | 9.80 | 53.32 |
| Compact telehandler 9aed17555 | 471 | 3 | 3 / 3 | 0.32 | 169.21 |

**Evidence.** Examined the first 50 individually, or all when fewer. 98 of 103 confirmed against the drawings and stated rules. One cutter lead and four platform stay ends were uncertain and counted against the result. The remaining 103 platform findings are ungraded. The five 80 mm controls all produced the expected new finding, including the lifted rope end. Verified 206 PNGs against the result files. Also exercised a crew boat and an electric train. A stowed coil on the boat initially gave 116 repeated crossings. The checker now recognises stored turns and still detects a different wire crossing them.

**Travel and tests.** The AT-40 sweep covered 406 states including all two-control grids. With Luff 61.5° and Hoist 19,359.6 mm the falls pass through the carrier deck and a front outrigger beam. The grid includes hook positions below ground, so check the operating envelope before treating a travel hit as a build fault. Also checked the telehandler at 40° and 2 m out. The five-list precision figures cover the reference poses. The final focused suite passed 17 tests. A wider run during development passed 51 tests including the then-current 12, `test_flex_kinds.py`, `test_lifting_reeve.py` and `test_lifting_rope_way.py`, with Blender deprecation warnings. Local CI precheck passed with the release lookup unavailable. One `[full run]` push at [1f2579e9b](https://github.com/Fresing-nl/CAD-render-animation/commit/1f2579e9bd2739075317a7ddf633ba12b6e123c3). The cloud permits Git over HTTPS only for this repository and blocks GitHub API calls. The Actions verdict remains unverified.

**Open points.** The solid filters favour precision and can miss unrecognised names, small penetrations or already joined parts. Steering from axle flags is approximate. Full groove, order, fall and tangent checks require the reeving data available on the lifting model. Unlabelled ship and vehicle lines get geometric checks only. The D/d figures use the project's M5 rule and the angle limits are drawing checks. At 160 m the detached platform maker itself failed in `boats/ship_parts/semi_dress.py` line 154 with a reversed range for the roof fittings. Used the 201.6 m model for proof and left the maker untouched.

### 1023d · Second AI · 30 Dec 2026 · Stopped for the lead

**The hook itself enters the AT-40 carrier.** At 61.5° luff, zero extension and zero slew, Hoist 9,900 mm puts the hook saddle at 1,310.4 mm, inside the deck plate from 1,280 to 1,340 mm. At 11,000 mm the saddle is still 210.4 mm above ground. All five block sheaves intersect the chassis and front outrigger beam. The ten falls cross the deck or beam. Moving the lead or enlarging its wheels leaves this obstruction in place. Clearing the carrier at these settings would require changing the hook position or the carrier, or excluding obstructed poses. Stopped under point 3 and the scope rule in SECOND-AI.md.

**Evidence.** [Measurements, section picture and repeat commands](1023/d/README.md). Repeated all 15 AT-40 findings at rest and the original crossing with the saddle 8.15 m underground. Checked the drawn contacts in 1,037 sampled poses across all 12 built-ins. Only the AT-40 examples include the steelwork. All 12 have undersized wheels. Three twin-rope cranes also exceed the checker's fleet angle.

**Decision needed.** I recommend keeping the hook and limits exact, recording poses where the block itself collides separately from rope faults, and allowing the drawing code and shipped crane files in the repair. The maker writes a single set of angles in `lifting_model/rope_way.py:65–84`. The app reads those constants in `core/lifting_reeve.py:237–242` and binds the resulting vertices to the moving joints once in `blender/lifting_rope.py:249–310`. The angles cannot follow the moving contacts by changing the constants alone. The checker adapter must exercise the same drawing. The installed cranes also use prebuilt STEP and JSON files in `data/lifting/`.

**State.** Branch `task/1023d-crane-ropes` from 1023a at `ccce9b7a8`. Evidence only. No app, chart, mass, limit, hook or project changes. No queue or main push. The repair, regression tests, complete steel sweep, after pictures, 600-part timing and full run remain open. No subagents. The assignment names GPT-6.3 Astra · High. This session identifies as Codex on GPT-6 and does not expose the picker label or effort. High is appropriate for the geometry.

### 1023d · Second AI · 30 Dec 2026 · Report after the lead's answer

**Result.** [Before and after, twelve pictures and measurements](1023/d/README.md) · [Blocked hook positions](1023/d/obstructed.csv). Reproduced the 15 AT-40 rows and the deck and outrigger crossing before changing the drawing. Zero rope rows at rest on all twelve cranes. The two travel samples each cover 2,297 above-ground or ground-level poses. Every new line meets the wheel checks and no two lines cross. Every remaining steel hit is at one of the same 141 obstructed hook settings on both revisions. In 101 the hook assembly itself touches the vehicle. In 40 it is below the load bed with the falls through the floor. The list records the exact controls and a separate block intersection witness. Four support findings at rest are pivot pins in bored lugs on the crawlers. No unrelated finding was suppressed. These are sampled drawings, not a continuous clearance guarantee.

**Drawing.** At each span the two pitch circles share a tangent computed from the current axles and the working layer on the drum. Twin lines leave near the inner flanges. The crawler lead goes under the foot rollers. The loader's added return roller keeps the lead on the right side when the arm folds. The maker uses the project's M5 rule throughout, with no small-wheel exceptions. Geometry Nodes update the line during motion and rendering with no Python frame handler. The checker uses the same winding table and independently measures the spans. The separate web 3D player still follows its exported hook bindings and does not run Blender's tangent calculation.

**Unchanged.** Compared each installed equipment file with its 1023a counterpart. Outside the reeving table they agree exactly, including rig, limits, hook blocks and falls, weights, centres of gravity and charts. The radius and height tests check the independent formulas to 1 mm. All original part names and their joint assignments remain. Each loader has one extra ROPE GUIDE ROLLER on the last extension. A saved project reopens with the hardware and rope it saved. Remove and place the crane again to get the matching wheels and line. Reeve alone does not replace the steelwork. Older custom files retain their angle data.

**Should the plan warn?** Yes. Show a warning when the hook assembly first meets the carrier, an outrigger or the truck bed, including when a lowering path passes through it and ends below it. Name the part, show the first blocked position and preserve the operator's settings. A hook height above ground and an acceptable chart load can both look right at that point. Check the swept block as well as the final position, since a point at the hook saddle alone misses the cheeks and sheaves. No plan code changed here.

**Tests and motion.** The 12 pitch tests and 12 moving-contact tests all failed on 1023a. The final focused run passed 204 tests on the crane files, charts, fit, capacity, reeving, checker and tangents. The six default CAD steel tests and the two full Blender hook-move tests also passed. A first size check counted an unpacked STEP file during regeneration and failed at 25.8 MB. The completed library is 15.6 MB and passed the repeat. Repeated the 59 checker, reeving and tangent tests after simplifying the node graph. Three live Blender tests compare the evaluated line with the numerical drawing to 0.1 mm, including a reflected winding frame. [AT-40 beside 600 parts](1023/d/README.md#at-40-motion-beside-600-parts) measured 6.93 → 6.90 ms for a combined move and 5.53 → 5.61 ms for hoist alone. These are medians, with some additional CPU cost. The repeat measurements below show the cost.

**Branch.** Built from finished 1023a at `ccce9b7a8`. Fetched main and followed the lead's answer in Night, second part on main (224de922d). Only pushed to `task/1023d-crane-ropes`. No version claim, queue entry or merge. No subagents. The assignment names GPT-6.3 Astra · High. This session identifies as Codex on GPT-6 and exposes no picker label or effort. High was appropriate for the geometry and independent measurements.

**Setup animation.** The first [full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52837691987) at `27f0a87ef` caught the foot of the guide stand at the boom mouth. At rest the next section's collar lay beyond it. In motion the foot overhung the fixed section and met the sliding collar. Reproduced both rows locally on the AT-100, 5.0 mm at frames 1–2 and 1.8 mm at 43–44. Ended the stand feet 15 mm inside the fixed collar and rebuilt the four mobile STEP files. The same setup animation now passes. All four imports passed a new check against the sliding collar and the repeat steel sweeps agreed with the list above. The final web export checks passed ten tests. Two Chromium checks skipped locally because this environment blocks opening local HTML files.

**Re-reeving during swing.** The first run also caught a rope moving by 9.62 m on clearing a swing animation. Installing the drum table clears the baked keys. Clearing them before reading the wheel frames now binds the rope and its hooks in one pose. The repeat shift was 0.003 mm. Registered the two centreline attributes as derived mesh data. The local compatibility, swing and tangent group passed all 89 tests.

**Hook and link.** The saved pipe in two chokes lost four gear ratings. With the new steel and the old rope table it still failed. With the old steel and new table all six rows returned. The block maker used the wheel rim to size the hook itself, so the first AT-40 rebuild shrank the seat from 177.610 to 176.103 mm. Measuring the link on that seat changed the requested hoist travel by 0.109 mm. The second pipe section calculation at a ring of vertices then failed. Kept the original forging and crosshead dimensions independently of the wheel upgrade, checked clearance to the rim and rebuilt the six affected blocks. Six out of twelve new seat checks failed before that correction and all twelve pass now. The hoist setting is back at 3088.867653 mm and all link and sling checks return the original numbers. No changes to the rating rules, the pipe section calculation or their expected results. A section exactly at a ring remains sensitive to small changes in the rest transform.

**Final local checks.** All 38 saved-lift checks passed. The hook, tangent, mobile import and installed files run passed 88 tests. The tandem film in the tour passed both on its own and in the whole tour group. That group passed 20 of 21 at first. The unrelated boom-and-trolley lesson exceeded its 190 s scaled limit with other jobs running. It passed unchanged in a quiet repeat. The final sweep, block witnesses and pictures agreed with the published table and files.

**Speed target.** A repeat on the final models, again on four cores with the same 600 objects, gave 2.96 → 3.22 ms per combined move and 2.77 → 2.88 ms per hoist move. Median of the paired differences was +0.16 ms for each. The two sets of timings show a small cost for the live calculation. The strict target of no extra time is unmet.

**Check against the entire base revision.** Alternated two Blender processes in the order before, after, after, before six times, each loading its own version of the AT-40 from disk with its own code. Same four CPUs and cube scene as above, five warm-up moves and 80 timed moves per batch. Combined 3.03 → 3.11 ms, hoist 2.74 → 2.92 ms. Median paired changes were +0.11 and +0.12 ms respectively. The head and block move with the normal hook modifiers, with an additional Geometry Nodes calculation for the span from the working layer to the first fall.

**Full run.** [The corrected code at 26e9964f9 passed](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52852483161), including all six groups that failed in the first run. 163 jobs passed, eight skipped, 24.4 minutes elapsed. The final push adds this report and the repeat timings.

### 1023i · Second AI · 31 Dec 2026 · The lifting plan says where the hook cannot go

**Result.** [Progress](1023/i/PROGRESS.md) · [Measured section through the crate and beam](1023/i/crate.jpg). On 1023d the AT-40 gave no warning at 61.5° luff and 11 m hoist. Now all 141 settings in [the replay](1023/d/obstructed.csv) warn. All twelve cranes stayed quiet at rest and set up. The new PC check, `lifting.hook_room`, lowers the block through the carrier and lifts clear. Show it went to frame 34.29, where Now confirmed 1.0 mm into the deck.

**What changed.** The plan follows the complete block including its sheaves, the falls and the hanging load’s box relative to the moving steel. On the folded loader it also checks the last return span. The hook keeps moving while the load stands on the bed. The load follows its own baked position and rotation. The first overlap found gets one sentence and Show it. Earlier checks need running again. No change to equipment, joint limits, charts or lift settings.

**One new warning.** The 21 tour tests and 46 saved-lift and ground tests passed. Of the checks logged in those runs only `cad_crate_on_timbers` gained a row. At frame 970.79 the box overlaps OUTRIGGER BEAM FL STAGE 2 by 4.4 mm. Independently, at X −4.2473 m and Y 4.5382 m the actual crate bottom is at Z 1.4070 m and the beam top at 1.4125 m. They share 5.5 mm vertically there, 81.3 mm four frames later. The test casts rays along all three axes through both meshes at the frame shown.

**Local tests.** Linux, Blender 5.2.3 Python module. All 18 focused tests passed, including a sheave rim in a fast slew, a fall through a 3 mm plate, bed contact and 25 mm intrusion, a fixed hook and a tandem lift. All 67 function-list and PC-check tests passed after linking the new line to Lift path. The path, clearance, reopening, plan and tandem group passed 134 of 135 on the first run. The whole drag step exceeded its timing limit with other jobs running. All six path app tests passed on a separate run, 10.69 ms without the plan and 11.71 ms with it, the plan’s work 0.361 ms per step. The guide built and all 24 guide checks passed across runs, using Playwright with headless Chromium for the browser test after the command-line browser timed out. Verified the panel’s button binding and ran both operators. No desktop screenshot here. Repeated the eight unchanged-ground lifts after adding baked landing motion. Only the same crate warned.

**Timing.** AT-40, pump skid, set down 3 m farther in X and 5 m back in Y, four CPU cores. Compared the complete Check along the path against the 1023d path module in the same Blender process. Warmed up both, then five rounds in the order before, after, after, before. With the 600 added 100 mm cubes at Y 6–13.6 m the site check counted 619 obstacles. Mean wall time went from 6.809 to 6.897 s (+1.3%), median paired change +0.9%. The search alone averaged 4.958 and 5.077 s (+2.4%). The new check took a median 83 ms.

**Timing variation.** With the cubes at Y 16–35 m, the existing reach filter retained only 145 obstacles. Mean wall time in two runs rose 2.6% and 11.1% respectively. Timing the new check directly within each plan gave a median 2.2% in both. The closer arrangement above keeps all 600 within reach.

**Limits.** This is the still lift. For an irregular load, an empty corner of the box can reach steel. Surface contact within 0.5 mm is ignored. The check subdivides motion near the steel to roughly 5 mm of travel. Very brief or shallower contact can escape it. A measured overlap is not a prescribed hook move.

**Handoff.** `task/1023i-hook-has-room` from finished 1023d at `176853a89`. Only the running line went to main. The local precheck passed in full mode. The final push requests one full run. No queue or merge. Assigned GPT-6.3 Astra · High. The session identifies itself as Codex on GPT-6 without exposing the picker suffix or effort. High suited the moving geometry, independent measurements and timing work. No subagents.

**Full-run correction.** [The first run at a83b7eedb](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52879985248) passed the new tests in Linux group 48. I missed the two list snapshots. Groups 51 and 53 found the new PC check and its link to Lift path. Regenerated `pccheck_dump_0585d1.json` and `functions_dump.json` with the two split tests’ `--write` commands. Only the new line, its registration and the function stamp changed.

Group 45 reported two skips where it allows one. Adding a separate test file had repacked the existing tests. The job summary did not name the two skips. The print, web ride and meshopt tests with optional dependencies had all landed together. Keeping all 18 cases with the six existing lift-path app tests restores 1023d’s grouping, with those three files in groups 60, 58 and 62 respectively. No test removed, no limit or workflow changed.

All 24 path app tests passed together in 130 s, including the drag at 9.77 ms without the plan and 9.63 ms with it. Both snapshot suites passed, five tests in 75 s. The local precheck passed. The first run ended after 82 minutes with 159 jobs green, the three failures above and their verdict red. The correction requests a second full run under the failed-run rule in SECOND-AI.md. It changes tests, snapshots and this report only.
