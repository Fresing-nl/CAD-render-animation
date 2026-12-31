# 1023 – A built thing checks itself: parts that run through each other, ends in the air, ropes beside their wheels

**Started by:** owner, 30 Dec 2026, on the cutter dredger and the platforms: "check for clashes between parts", "check how the cables run for the cranes". On trucks the same day: do all lines go to real places (1019).
**Why one tool:** every maker's tests look at sizes, triangles and loose pieces. Nothing in the repository looks whether two parts of one vehicle, machine or ship stand in each other, or whether a rope runs over its sheaves. Each chat now looks by eye, and he finds the rest.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **a** | The check, proven on five things with known faults | GPT-6.3 Astra · High | **now** |
| **b** | All kinds gone through with it: a list with fix rows (findings only) | GPT-6.3 Astra · High | **now**, reads a's branch `task/1023a-a-built-thing-checks-itself` in a detached copy |
| **d** | The built-in cranes: the rope lies on its wheels and goes through nothing | GPT-6.3 Astra · High | **now**, from a's finished branch |
| **e, f** | What b found on ships, and on wheels and rails: mended | GPT-6.3 Astra · Medium | **now** |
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

# 1023e, f – What the scan found, mended

**Who:** second AI · **Model:** GPT-6.3 Astra · effort Medium · **Branch:** `task/1023e-ships-mended`, `task/1023f-wheels-and-rail-mended`, from `main` with 1023a's branch merged in for the checker · **Area:** the files of your rows in `tasks/1023/FOUND-all.md`, "Fix rows", their tests, `changes/<task>.md`
- **e – Ships:** the big crane's cab and wire pairs, ramp wires and bridge doors, the hopper dredger, cargo cranes and deck pipes, door landings and the cable's opening, bell and whistle, the service hoses in `boats/fit.py`.
- **f – On wheels and on rails:** the old telehandlers that stop at Close-up (**first: they may stop the app; try it through the app's own way**), the crawler's pendants, forklift fender and grab feeds, van tyres and brake hose, the truck's damper, sensor and intake (not its pipes: 1019a), bus, trailer flaps and silo line, transporter hoses, wagons, locomotives, coaches.
- **Not here:** the crane's ropes (1023d), the knuckle boom's ram (a task of its own), the checker's own noise (1023c).
1. "Tell that task" in the same file: look at the branch of each task named there first; what its new drawing has mended already is left to it and said.
2. Repeat, mend, repeat: the part gets its real fixing or its real way, it is not just moved until the checker is still. Through its whole travel, and for the seeds of the scan. The table's numbers before and after for every kind you touched.
3. Sizes, weights, names, joints, saved projects and the levels' limits stay. A picture per row at 3 m, before beside after, in `tasks/1023/<part>/`, small.
4. Each mend a test that failed before; one `[full run]`; report; "READY FOR THE LEAD: 1023<part>".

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

### 1023f · Wheels and rails · 30 Dec 2026

Built on `task/1023f-wheels-and-rail-mended` from main `224de922d` with 1023a `ccce9b7a8`. Only [the findings](https://github.com/Fresing-nl/CAD-render-animation/blob/c12c49e574/tasks/1023/FOUND-f.md) went to main, with `[skip ci]`. No queue entry. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as Codex on GPT-6 and does not expose its picker label or effort. Medium suited the local fixes. No subagents.

**First check.** All four original telehandlers added to a Blender 5.2.3 scene with `blender.vehicles.add(..., lights=False)` on Linux. That path bakes Near and Light. The separate Close-up maker stopped at the empty tyre join on all four. It now draws the specified 18 or 20 lugs per side. The newly reachable nose and head cylinder overlap is in the findings. The rig substitutions in 1023b are different drawings.

**Recheck.** Same 1023a detailed check, no allowances, using the [1023b recipe](1023/FOUND-all.md). Each cell gives visible/all flags before → after. A single number means unchanged. Zero means no flags. The held column uses the three seeds in order with the chosen design's usual body.

| Kind | Default | 10231 | 10232 | 10233 | Held |
| --- | --- | --- | --- | --- | --- |
| [telehandler](1023/f/telehandler0.jpg) | stop → 3/5 | stop → 3/5 | stop → 4/5 | stop → 3/5 | |
| [rope_crawler](1023/f/rope_crawler0.jpg) | 2/2 → 0 | 2/2 → 0 | 2/2 → 0 | 2/2 → 0 | |
| [forklift](1023/f/forklift0.jpg) | 1/2 → 0 | 0 | 0 | 0 | |
| [wheel_loader](1023/f/wheel_loader1.jpg) | 0 | 2/2 → 0 | 0 | 0 | |
| [spmt](1023/f/spmt2.jpg) | 0 | 0 | 6/12 → 0 | 6/12 → 0 | |
| [van](1023/f/van0.jpg) | 2/3 → 0 | 2/3 → 0 | 0 | 0 | |
| [truck](1023/f/truck1.jpg) | 44/48 | 9/16 → 9/14 | 6/10 | 8/15 → 7/12 | |
| [bus](1023/f/bus1.jpg) | 0/1 | 2/2 → 0 | 0 | 0 | |
| [semi_tank](1023/f/semi_tank4.jpg) | 0 | 0 | 0 | 0 | 2/2 → 0 · 2/2 → 0 · 0 |
| [rail_wagon](1023/f/rail_wagon0.jpg) | 14/14 → 6/6 | 8/8 → 0 | 7/9 → 2/4 | 2/2 → 0 | 12/12 → 4/4 · 4/4 → 0 · 2/2 → 0 |
| [rail_loco](1023/f/rail_loco3.jpg) | 0 | 2/2 | 0 | 4/4 → 2/2 | |
| [rail_coach](1023/f/rail_coach0.jpg) | 4/4 → 0 | 12/14 → 0 | 0/2 | 0/1 | |

**Pictures and motion.** The links show the relevant maker meshes in isolation, perspective from 3 m, orange for the part to follow. The first tyre view records the stop. Verified both pendant ends on the tapered boom's pin clear of the wheel at 49 boom angles, 30–78°. Both hoses meet the grab feed block at 76 opening angles, 0–75°, varying lift, tip and steering with the opening. The fender ends behind the sliding fork bars. Both van tyres clear the floor mesh at every degree from −30° to +30°. The handbrake equaliser clamps to the rear axle. The dual-wheel dampers hang inside the rail, the sensor lead runs forward of the beam and the intake ends in a filter on the rail. The transporter manifold sits on the deck rib clear of the turn motor. The roof pipe meets all five bottle valves. The silo air line goes from the front saddle fitting to the powder discharge. Wagon levers carry the rods, the web supports the plates and a draw pocket joins the fixed bar to the end beam. The automatic coupler pipes reach the bearing. The coach spring seats carry the roll links and the pipes turn up into the floor. No changes to limits, nominal dimensions, masses, control names or saved fields.

**Other drawings.** Compared the relevant branches before editing. 0891d `9aed1755` and 0891c `1f1c75eb` draw newer machines and leave the legacy calls. 0891f `13c3ee62` retains the grab feeds. 0905c2 `746b0b36` retains the goods brake rods and container plates. 0884f `9f8e4500` retains the open silo line. The following replacements stay with their tasks. The counts above use this branch, without importing those replacements.

- 0888e `a9772b41` replaces the rest with a panel between floor poles. 0905c1 `c1b78ae3` has the upper lamp housing and foot in `trains/walk.py`. 0905c2 replaces the plain tank ladder with a platform and ladder or a side climb in `trains/body_tank.py`.
- 0884d `1f93caef` and 0884i `ab1aeddb` supply the flap rail and guard arms, including the small wheels. 0884g `851dc1fd` and 0884h `876bbe79` still use the common flap. The original scan still flags flaps on semi_flat, semi_container, semi_tipper, semi_low, trailer_drawbar, trailer_car and trailer_link pending those branches. Recheck the combined drawings after landing.
- Truck lines remain with 1019a. The wagon loop, tank saddle and bridge beam, coach door probes and unrelated warnings remain for separate checks. No change to crane reeving, the knuckle ram or the checker. The pose samples do not certify every possible combination.

**Tests.** Linux, Blender 5.2.3 Python. Reproduced the four join errors and the original contact failures before the edits. All 18 new cases passed across `test_wheels_rail_fits.py`, `test_van_wheel_fit.py` and `test_rail_fits.py`. Repeated the three affected cases after the final filter bracket and spring cap adjustments. Both app insertion checks passed for all four draws. The wider run started during development and passed 366 tests covering truck chassis, machine tools, SPMT, train and coach drawings, bus drawings and the checker. A focused selection including the trailer body limits passed 62 tests and the legacy machine selection passed 13. These runs overlap. The guide built and the local CI precheck passed.

**For the lead.** One [full run requested at 33098d38b5](https://github.com/Fresing-nl/CAD-render-animation/commit/33098d38b5921e8a05f9f3eb056a252fe89179db). Git over HTTPS works here. The Cloud repository setting blocks the GitHub API (HTTP 403), so the Actions verdict and Windows results remain unverified. Please check that run before queueing.

#### 1023f · Follow-up to run 52835411533 · 31 Dec 2026

Fetched main at `211cbeea0b` and read the 31 December answer. The owner asked to leave merges and queueing to the lead. All changes stayed on `task/1023f-wheels-and-rail-mended`. The session reports Codex on GPT-6 and exposes no picker label or effort.

Reproduced all six failing cases on the original branch. The existing tolerances and triangle budgets stayed in place.

- Long Square and Town omitted the canister and bracket at Light and Far. The largest outline errors were 119 / 128 mm and 178 / 158 mm respectively. Both levels now draw the filter and its saddle before simplifying the pipe. Only Close-up rounds the saddle edges. Both cabs pass the 35 / 110 mm limits.
- The Town crew cab's moulding reached into the 245/70R17.5 tyre envelope at −30°. The Town lip now projects 20 mm into the arch instead of 30 mm. The other cabs keep their profiles.
- On the 16 t forklift with the pipe grab, the feed block overlapped the upper fork bar by 17 mm at 1.47 m lift and 44° opening. It now sits on top of the lower grab beam. The loader test checks contact with that beam as well as both hoses.

Linux, Blender 5.2.3 Python. On the revised parts, 32 Town and Long Square Near and Far tests passed, including all seven sizes and steering from −50° to +50°. Five more Town tests passed for wheel room, cab motion and agreement between levels. All eight machine collision cases and the three truck and loader fitting cases passed. The loader case ran in both machine and fitting checks and is counted once. Left the local-run and timeout cases to their owners.

The two intermediate pushes used `[skip ci]`. The final push requests one full run. The Cloud repository setting blocks reading the Actions result here.
