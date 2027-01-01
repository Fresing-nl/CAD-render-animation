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

# 1023g – The checker sees more and cries less

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1023g-checker-better`, from `task/1023a-a-built-thing-checks-itself` (queued) · **Area:** `core/build_check.py`, `tools/build_check.py`, `tests/test_build_check.py`, `tasks/layout/1023a.md`. No shape of the app, no version (`--no-version`)
**GitHub is short of test machines (30 Dec: 1,000 pieces waiting).** Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
From `tasks/1007/j/REVIEW-2nd.md` ("Three stops", 3; "What the checker counted") and `FOUND-all.md` (last fix row, "Report noise"):
1. **Every truck and machine, not one:** design, level (also Full), number and choices from the command line; a part that **spins** is turned round its axle, not refused.
2. **It misses:** a cable, hose or pipe of any name that runs through **itself** (a coil bent too tightly); a hose in a fan or a belt; thin sheets; an end that touches the wrong part (it says which part it touches).
3. **It cries for nothing:** coils and arcs meant so, pins in their eyes, the wheel's own rope groove, 393 head-wheel hits, 663 crossings a work boat, the floor behind the door of `long_round` (its ray starts below the floor). At least 9 of 10 of the first 50 rows are real, looked at one by one, on the ten things of 1023a and 1023b.
4. **A maker's own list of what is allowed,** one line with a reason beside the thing; a line that is no longer needed is named.
5. As one call for a test: `check(thing, level) -> rows`, quick enough for every kind at Normal (say the times): 1023c hangs it into all kinds' tests.
One `[full run]`, report with the counts before and after, "READY FOR THE LEAD: 1023g".

# 1023h – The knuckle boom's cylinder goes round the outer boom

**Status:** open – can start (31 Dec): from 1023d's finished branch `task/1023d-crane-ropes` (green, queued) · second AI · GPT-6.3 Astra · High · **Area:** `lifting_model/knuckle.py`, the knuckle classes in `lifting_model/classes.py`, tests, `changes/1023h.md`
`FOUND-all.md`, fix row 2: in all four classes the ram stands in the outer boom while it folds. Look at ten real ones first (links): where the cylinder sits, its linkage, its eyes. Then: clear through the whole fold at every slew and load place, stroke and force possible by its own size, charts, reach and hook heights the same to the millimetre, names kept. Pictures folded, half, out. One `[full run]`, "READY FOR THE LEAD: 1023h".

# 1023i – The lifting plan says where the hook cannot go (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · High · **Branch:** `task/1023i-hook-has-room`, from 1023d's finished branch `task/1023d-crane-ropes` · **Area:** the lifting plan's checks (`python3 tools/notes.py --area lifting` names them), its words in the panel, one PC-check line, guide, `changes/1023i.md`, tests. Not: charts, limits, the cranes' shapes. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
1023d found 141 places where a lift that the plan calls fine has the hook in the crane's own deck, an outrigger or the truck's bed (`tasks/1023/d/obstructed.csv`). A hook height over the ground and a load in the chart both look right there.
1. **The whole hook block with its sheaves,** the falls and the load's own box, against the crane it hangs on, on the whole way of the plan, not only at its end.
2. **Said in one sentence:** what it touches, at which moment, how much is missing, with "Show it". It warns and changes nothing.
3. **No false alarm:** a load that is set down on the truck's bed, a hook at rest in its place, a tandem lift. All sample lifts and saved lifts of the tests stay as quiet as they are, or each new row is right and shown.
4. Quick: at most 5 % on the plan's time beside 600 parts.
One `[full run]`, "READY FOR THE LEAD: 1023i".

# 1023j – The 3D page's ropes follow too (31 Dec, lead)

**Who:** second AI · **Model:** GPT-6.3 Astra · Medium · **Branch:** `task/1023j-web-ropes`, from 1023d's finished branch · **Area:** the web export of a crane's rope and `fresing_render/web/`, tests, `changes/1023j.md`. Every push carries `[skip ci]`; only the last one, when all is done, carries `[full run]` instead.
Since 1023d the rope of a built-in crane meets its wheels at every boom position in the app; the 3D web page still carries the old fixed ways. The page's rope leaves drum and wheels along their tangents at every position its sliders and film allow, within 2 mm of the app's; also with the page opened from a file. Page size and speed before and after. One `[full run]`, "READY FOR THE LEAD: 1023j".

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

### 1023j · Second AI · 31 Dec 2026

**Change.** Built on 1023d at `176853a89`. The export reads the wheel centres, signed pitch radii, lanes and head directions from the crane's saved tangent nodes. The page calculates the common tangents and short arcs as the parts move. The drum winding's scale gives the current layer. Hoist sliders now carry that scale and include both ends of each layer change. Film uses its existing scale track. Falls, slings and older ropes keep their hook points. Updated the guide and What's new.

**Before and after.** The old test turned off the tangents along with the tube. Keeping the tangents on exposed eight failures, up to 187.86 mm on the tandem lift. The new test compares every vertex before the tube is swept. Across 924 rope positions on the 12 built-ins, including both lines on the three twin winches, the page's Python calculation differed from evaluated Blender by at most 0.025 mm. The sweep varies slew, boom joints and winding with exact carrier matrices. Separate tests include the exported clips and their rounding.

**Environment.** Four CPU cores, Linux, software Chromium. Direct file navigation here returned `ERR_BLOCKED_BY_ADMINISTRATOR`. For local browser checks Playwright supplied the exported HTML in memory and blocked other requests. The committed browser tests still open the files directly. The guide built and the new paragraph is in the HTML.

**Playback.** All 15 web rope tests passed. The two AT-100s at five slider positions were within 0.129 mm in Chromium. The AT-40 Film at four frames was within 0.063 mm. Its 12 m hoist crosses a layer change. Five slider settings in the exported data agreed with Blender to 0.144 mm. Switching from Film to the slider and back across the layer in Chromium agreed with the page calculation to 0.029 mm. These are sample maxima against a 2 mm target. The contacts are solved at each pose, without interpolating between recorded contact points.

**Other checks.** 57 tangent and lead motion tests passed. Of 24 additional slider, composite and follower tests, 23 passed together. One existing slider check read the previous frame after 300 ms. It passed on repeating with the local probe waiting for the frame and playback to finish. The rope tests now wait for a drawn frame. JavaScript syntax and git diff checks passed.

**Size and speed.** The same tandem export grew from 3,321,009 to 3,322,649 bytes (+1,640). With both files loaded, alternating before / after / after / before, 100 slider positions per batch, two warm-up rounds and six measured rounds, median time for the pose and tube update went from 1.24 to 0.86 ms. The ranges overlapped widely (0.66–2.36 and 0.56–3.22 ms). On the original short AT-40 Film the page grew from 4,070,746 to 4,073,473 bytes. Median mixer and tube update time went from 0.076 to 0.154 ms across ten warm batches of 500 updates per version. These are CPU timings without drawing the picture. The machine was shared with tests. No speed gain claimed.

**Handoff.** One final [full run] push on `task/1023j-web-ropes`. GitHub Actions status is unavailable under this environment's Git-only access. The lead should check the verdict and direct-file browser tests. Only the running row went to main. No queue entry or merge into main. No subagents. The brief names GPT-6.3 Astra · Medium. The session identifies as Codex on GPT-6 without a verifiable picker label or effort. Medium was a reasonable fit for adapting the existing solver.

#### 1023j · Midday follow-up · 31 Dec 2026

Reproduced [run 52877721997](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52877721997) on Linux with Blender 5.2.3. At 25% West was 187.43 mm off. Both checks used the right page calculation but compared it with the positions of Blender's hooks, before the wheels moved the contact points. The export already included the wheel data. The finished 1023d commit `176853a89` is an ancestor of both this branch and main.

The PC check and Learning hub now read each evaluated rope with just its tube hidden. The hook and tangent modifiers stay on. The tube returns to its previous state even if the read fails. Both checks keep their 1 mm limit. Added 25% to the tandem sweep and compared the two ropes there with a separate mesh read. No change to the exported page in this follow-up.

The Learning hub built the multi-crane project and passed `tour.multi_lift_page` at 50%, including the CPU render.

With Playwright supplying the startup and exported pages in memory, `web3d.multi_lift` passed. At 25%, 50% and 100% the worst rope difference was 0.14 mm. Chromium also matched the app’s part positions at 50%. Only the local browser launch and page delivery differed. All comparisons ran unchanged.

Across `test_web3d_rope`, `test_lifting_tangents`, `test_lifting_rope_way` and `test_lifting_place_0687`, 80 passed and two browser tests skipped. Both passed separately in software Chromium with Playwright supplying the exported HTML in memory and blocking other requests. This covered six tandem positions, four Film frames and the return to slider control. Managed Chromium blocked direct file and data URLs. The ordinary PC check passed the comparisons but timed out starting Chromium. Direct file opening and Windows still need the GitHub verdict.

This is the second full run for 1023j after the first exposed the stale comparisons. Git-only access here excludes the Actions API. No queue entry or merge. No subagents. Codex reports GPT-6 without a verifiable picker label or effort setting. The brief's Medium effort fits this correction.

#### 1023j · Afternoon follow-up · 31 Dec 2026

Brought main through `c5b73c538` into the task branch, including 1022. Kept both branches’ reports. Reproduced both list failures from [run 52965427306](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52965427306). Regenerated each list with its test’s `--write` command. The diff and a separate JSON comparison against main showed exactly two changed values. The PC check’s `web3d.multi_lift` code fingerprint and the tour’s `multi_lift` set fingerprint now cover the corrected rope comparison. The only tour function changed was the page check. No app, test logic or tolerance changes this afternoon.

**Render server.** Tried `ci_real_app.py --only renderserver` once after bringing in main. It stopped before the checks. The installed Blender 4.3.2 rejected the extension, which requires 5.2, and the virtual display failed to open. The official Blender 5.2.3 download returned HTTP 403. All nine panel tests passed with bpy 5.2.3 and a local receiver, including Remove and the row disappearing. The full real-app sequence including server cleanup still needs the GitHub result. Left the server untouched.

**Local results.** All five split-list tests passed, including both earlier failures. Together with the web rope and lifting tangent tests, 71 passed and two direct-file browser checks skipped because the browser probe failed. With the panel tests, 80 passed in total. Git diff checks passed.

**Handoff.** Third full run for 1023j, requested after the second exposed the stale lists. This environment permits Git access only for GitHub, so the Actions verdict is for the lead to check. No queue entry or merge into main. No subagents. Codex identifies as GPT-6. The picker label and effort are unavailable here. The brief’s Medium effort suited this correction.

### 1023e – Ships mended

**Branch** `task/1023e-ships-mended`, from main 224de922d with 1023a merged. Only [the findings](https://github.com/Fresing-nl/CAD-render-animation/blob/6ed0c9d72/tasks/1023/FOUND-e.md) went to main, with `[skip ci]`. No queue entry.

**Results.** Repeated all 20 Close-up drawings with units and no allowances. Each cell gives visible / total before → after. Zero means no warnings.

| Kind | Default | 10231 | 10232 | 10233 |
| --- | --- | --- | --- | --- |
| Heavy | 0 → 0 | 0 → 0 | 39/40 → 24/25 | 0 → 0 |
| Cargo | 111/111 → 34/34 | 57/58 → 32/33 | 22/22 → 22/22 | 22/22 → 22/22 |
| Carrier | 25/25 → 6/6 | 19/19 → 7/7 | 0 → 0 | 0 → 0 |
| Offshore | 7/7 → 1/1 | 76/76 → 22/22 | 10/12 → 0 | 7/8 → 0 |
| Platform | 10/12 → 0 | 20/24 → 0 | 20/24 → 0 | 20/24 → 0 |

**What changed.** The [big crane](1023/e/crane.jpg) has a narrower cab on an outboard shelf, a stepped bed and transverse pins. [Ramp wires](1023/e/ramp.jpg) run to the drum, wheels and eyes clear of the beams. The bridge lamps sit aft of the doors. The [hopper](1023/e/hopper.jpg) uses the actual wheel spacing, hose headers and pump unions. The [service hoses](1023/e/service.jpg) meet manifolds on the boom. [Cargo crane wires](1023/e/cargo.jpg) meet the wheels and luff pin. The hook suspension point stays put. Pipe runs turn into their decks or coamings, including the ends traced to cargo_gear.py and dredge_bow.py. The [heavy transport](1023/e/house.jpg) has guarded recessed landings and an opening in the beam web above the cable tray. The [bell](1023/e/bell.jpg) and [whistle](1023/e/whistle.jpg) have brackets.

**Other drawings.** Checked 0890c at 530c8c4d4, 0890e1 at 3fb97871a and 0890f at 869d90880 first. The first two substitute other cranes. Left those to their owners and repaired the selectable originals. The third added flaps and kept the old wire paths. The pictures isolate the affected parts at 3 m. An independent agent compared them with the photos in 0890/REF-ships.md. The broad layouts agree. The photos cannot establish individual fits or groove contact.

**Checks.** All seven original regression cases failed before. All 14 new tests passed after. The boom cleared cab, glass and bed at 17 positions from 0 to 80°. Checked five rebuilt angles per crane, both ramp positions, five door positions and all three dredging states. Existing ship tests covered the moving ramps, pipe, crane travel, room and triangle limits. Normal needed simpler elbows and a shared landing unit. All 20 saved specs, ship dimensions, weights, draught, GM, module placements and motion node names compared equal. No joint, saved format or level limit changed.

**Limits.** 484 raw warnings fell to 172. The findings list groups those remaining, including wall fittings, rails and joint contacts. The wire checks cover the makers' drawn positions. The ramp and pipe options specify no spanning wires for films. Manually rotating a finished crane does not re-reeve its fixed luff lines. These are geometric checks, not a lifting assessment.

**Runs.** The first full run caught a guide search ranking change and the missing landing in the API note. Reworded the guide and listed the unit. Local ship, checker, app search and ship note tests passed. Local Chromium timed out even on a blank page. The browser test passed on GitHub in the [second full run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52855892388) at e7bc73aa7, green including Windows. The brief specified GPT-6.3 Astra · Medium. The session identifies itself as Codex, GPT-6, without an exact picker or effort readout. Medium was adequate for these repairs.

### 1023h · The knuckle cylinder clears the outer boom · 31 Dec 2026

Built on `task/1023h-knuckle` from finished 1023d (`176853a89`). Only the running row went to main (`29ddb9218`). No queue or merge. [Ten real cranes](1023/h/REFERENCES.md) · [progress and pictures](1023/h/PROGRESS.md).

**Change.** The four built-in KB cranes pull their outer arm straight. Two plates carry the rod eye behind and above the hinge. The barrel eye is further back on the main arm. Both eyes now have wider forks and matching pins. The barrel has a working bore, a smaller guide at the mouth and a piston on the rod. Rebuilt all four STEP files and their rigs. Bespoke cranes can fold beyond 90° and keep their original layout.

**Clearance.** In the main arm's plane, let a be 1.4 times the box height. The rod pin swings from (−a, a) when straight to (a, a) when folded. Both ends of the ram stay at least a above the main arm centreline and at least a behind the hinge in the outer arm's coordinates. Even the barrel and oil pipe fit inside that space. The cheeks straddle the eye, with 5 mm each side. Raising or slewing turns both arms and both pins together. Extension and hoist cannot move either pin.

**Pull and travel.** The moment arm is shortest at the two ends of the fold. Allowed the entire class moment at the elbow plus the whole outer arm and hook block at full horizontal extension. Used the annular area on retraction, sized at 300 bar and checked at 320 bar. Static estimates for the SAMPLE models only. The piston retains two barrel radii of engagement at full extension.

| Class | Pin centres, mm | Stroke, mm | Bore diameter, mm | Shortest arm, mm | Required pull, kN | Pull at 320 bar, kN |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| KB-20 | 1,999–2,951 | 952 | 190 | 476 | 554 | 591 |
| KB-50 | 2,609–3,841 | 1,232 | 272 | 616 | 1,232 | 1,330 |
| KB-100 | 3,219–4,731 | 1,512 | 356 | 756 | 2,215 | 2,387 |
| KB-200 | 3,773–5,677 | 1,904 | 460 | 952 | 3,770 | 4,053 |

**Before and after.** All eight new knuckle tests in `test_lifting_cranes.py` failed on 1023d. At −90° the rod and outer boom shared 2.20, 4.49, 7.96 and 14.55 litres of steel respectively. The tests check 901 angles per class and intersect the actual light solids at eight angles, including the two reported positions. All 50 charts (755 rows), masses, limits, hook points, joint definitions, poses and reeving compare equal. Only two pin positions changed in each JSON. All STEP product names match in order. Compared 181 hook positions per class with 1023d, varying all controls with seed 10232. Maximum change in any coordinate was 0 mm.

**Imported steel.** In Blender 5.2.3 the draft mesh of the first KB-200 drew the edges of both eye holes through the pins. Increased the radial clearance from 0.5 to 1 mm to match the cheeks and rebuilt all four again. A new check in `test_lifting_cranes_knuckle.py` tests the two halves against each other, both booms and all cylinder pins after slew. The [folded](1023/h/folded.jpg), [half](1023/h/half.jpg) and [straight](1023/h/out.jpg) pictures show the KB-50 before that internal clearance adjustment.

Repeated with the final STEP files on Linux, using the app's rig and draft import. Checked the rest pose, both published witnesses and every half degree from −90° to 0° with the other independent controls varied using seed 10232. Across 736 poses, no triangle intersections between the ram halves or with the two booms, pins, winch stand, drum or first extension. Largest difference between the app's hook and the calculated position was 0.010 mm.

**For the lead.** The detailed checker gave no rows at rest or either witness on the first rebuild. A separate raw triangle sweep using `tools/build_check.py:_mobile` showed spurious pin contacts after slew. That adapter turns the cylinder by the shortest rotation between its old and new directions, which can tilt the eye off its pin. The app carries the pin axis with the main boom and locks to it. Used the imported rig for the measurements above. The checker is outside 1023h.

**Session.** The brief assigns GPT-6.3 Astra · High. This session identifies itself as Codex on GPT-6 and does not expose the exact picker label or effort. High fits the geometry and force checks. No subagents. The independent picture comparison stays with the lead.

**Tests.** All eight new tests passed after the repair. The crane, chart, fit, rope and tangent group passed 168 tests. All 17 KB detail checks passed. Repeated the four extended Blender import tests on the final files, all passed. Built the guide and checked the new paragraph. The local CI precheck passed. All seven local animation clash tests passed too. That makes 200 different local tests.

**Full run.** Both jobs with the new checks passed in [the first run](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52878535846). Adding a separate file changed the test groups. In group 45, pytest passed but the verdict counted two skips where it allows one. The packaged self-test then ran out of time. GitHub refused the single-job retry (403). Reproduced the exact skip verdict locally with `test_print_files` (trimesh missing) and `test_web3d_keys` (meshopt bridge missing). Moved all eight checks beside the existing cylinder tests. This restores 1023d's grouping, with those files in groups 60 and 62. No CI changes or exclusions. The combined crane file passed all 109 tests locally. The same eight checks failed again against 1023d. The [corrected full run](https://github.com/Fresing-nl/CAD-render-animation/actions/workflows/tests.yml?query=branch%3Atask%2F1023h-knuckle) is the second push for tests after that red result.

### 1023g · The checker sees more and cries less · 30 Dec 2026

**960 → 285 rows on ten drawings.** I examined the first 50 of each, or all if fewer. **149 of 156 confirmed (95.5%)** against the placed geometry and the project's rope rules. Every drawing cleared 90%. Seven uncertain rows count against the result. The remaining 129 platform rows are ungraded. No allowances in the comparison. A row is a witness, so several rows can describe one repair.

The first five are the [1023a examples](1023/FOUND-first.md) at the same revisions. For the other five I chose defaults from 1023b covering the two largest sources of noise, cab access, a mast and boom pendants. Both passes used the same Close-up parts at rest. The base is `ccce9b7a8`. The branch is `task/1023g-checker-better`. No app shapes or versions changed.

| Drawing | Before | After | Confirmed / read | Check s |
| --- | ---: | ---: | ---: | ---: |
| Truck with M loader | 12 | 16 | 16 / 16 | 1.358 |
| Compact 6 m telehandler | 3 | 5 | 5 / 5 | 0.555 |
| Cutter dredger | 23 | 24 | 23 / 24 | 0.590 |
| AT-40 | 15 | 15 | 15 / 15 | 0.414 |
| Crane platform | 153 | 179 | 46 / 50 | 8.596 |
| Long round tractor | 48 | 15 | 14 / 15 | 0.774 |
| Work boat 2 | 681 | 12 | 11 / 12 | 1.113 |
| CC-100 | 21 | 12 | 12 / 12 | 0.589 |
| Diesel cab forklift | 2 | 5 | 5 / 5 | 0.112 |
| Rope crawler | 2 | 2 | 2 / 2 | 0.071 |

**What the rows showed.** Numbers below are ranks in this run. For tube folds I also joined coincident vertices and counted intersecting face pairs with no shared vertex. For separate pieces I checked the actual faces and the location of the witness.

- **Loader.** 1 is the tank in the slew cylinder. 2, 15 and 16 are the tank and both straps through the 35 mm base plate (104, 76 and 80 triangle pairs). 3–8 and 10–14 are the eleven gaps in the first list. 9 is the charge pipe in the belt (32 pairs).
- **Compact.** 1–3 are the steering rod ends. 4–5 are the two head hoses folding across spans 2 and 14, with 64 and 65 face pairs.
- **Cutter.** 1–4 are the boom ends, 5–7 oil pipes, 8–9 and 12–13 hoses, 14–17 stay ears. 10 is the oil pipe through the ladder plate (372 pairs). 11, the simplified lead to the frame head, remains uncertain. 18–19 and 21–24 are falls through the jib and booms. 20 is the floating hook.
- **AT-40.** 1–3 are rollers at D/d 8, 4–12 and 15 the ten sheaves at 19.49 against 20. 13–14 are the drum and first roller at 12.8° and 28.2° off tangent.
- **Platform.** 1, 14, 19 and 28 are the four uncertain third-boom stay terminals. 2–9 are the eight wire gaps. 10–13, 15–18 and 20–27 are the sixteen under-pipe ends. 29–39 are eleven bent tank vents in `platform_units.py`, each with 12 intersecting face pairs at a bend. 40–47 and 50 are supply hose gaps. 48–49 are the two wire pairs crossing at the crane frames.
- **Tractor.** 1–6 and 13–15 are brake, lamp and steering gaps. 7–10 are two air hoses and two trailer cables with 240 face pairs each, one row per run. 11 is the tunnel and rear beam, 76 pairs but possibly a welded fit, counted uncertain. 12 is the charge pipe against the belt. Both door probes now reach the floor at 1.635 m.
- **Work boat.** 1 is the mast cable above its lamp, 46 mm clear. 2–3 are the stored rope cutting the sloping deck. Its tail reaches 63 mm below the surface. 4 is a cable just entering the roof, possibly a feed, counted uncertain. 5–6 and 11–12 are four folded hoses (9, 6, 25 and 12 pairs). 7–10 are the boom in the ram, rod, ram collar and lever (56, 81, 8 and 14 pairs). All 663 turn-on-turn reports disappeared.
- **CC-100.** 1–2 are the two rollers at D/d 8 and 3–12 the ten sheaves at 19.48. The shared lead wheel counts once. The auxiliary drum and the pin with running clearance are gone from the list.
- **Forklift.** 1 and 5 are the 60 mm fender clashes. 2–4 are the three hoses folding at the mast top with two face pairs each. **Crawler.** 1–2 are the two 243 mm pendant gaps.

**Controls.** Replayed the hoist drawings only for the 12 classes and four poses each in 1023b, using its seeds, control order and hook-height limit. Same-line head-wheel crossings **393 → 0**. All five deliberate 80 mm changes in the first list still register. Tested Full on the long round flat truck with 1017a `efa1d9dbf` (1,631 parts), a seeded Normal rope crawler and Close-up on the legacy site telehandler with 1023f `8f2f71596` (229 parts). The older base still has the legacy tyre maker failure at Close-up. A checkout without 1017a warns when Full shares Close-up. I tested the signed spin interface from 0896a separately, without combining the conflicting truck branches.

**For 1023c.** [The note](layout/1023a.md) gives the one-call interface, maker rules and all 36 Normal times. On four Linux cores with Python 3.13.5, checking existing parts took 6.113 → 9.134 s total, 0.016–1.201 s each with the new checks. Making them took another 276 s. Reuse the drawing in each test. Normal rows went from 707 to 256. Those are raw totals, outside the precision sample. The city bus merits a look at the air tanks and straps through its floor and wheelchair plate. Without a declared destination the checker cannot tell similar outlets apart. Tube recovery needs the kit's cap and strip layout. Very small, rotated or simplified sheet cuts can escape the grid.

**Tests and handoff.** The first 14 added cases failed on 1023a. All 39 final checker cases passed. A wider run during development passed 70 tests including the then-current 31 checker cases, flex kinds, reeving and rope way, with Blender deprecation warnings. Local CI precheck passed with the release lookup unavailable. One final `[full run]` push. GitHub Actions status is unavailable under this environment's Git-only access. No queue or merge. Second AI, Codex GPT-6. The brief requested GPT-6.3 Astra · High. The exact picker label and effort are unavailable here. High was appropriate for the geometry and precision checks.

### 1023g · Follow-up with 1023d · 31 Dec 2026

**Combined on `task/1023g-checker-better`.** Brought in main at `dc99838a1` and 1023d at `176853a89`. The checker follows the working layer on the drum and the moving wheels, including the reversed axis where a rope runs underneath. Only `HOIST WINCH DRUM` can carry the hoist. When Blender supplies that drum separately, the CAD index stays empty. Auxiliary and guy hardware are excluded.

**What changed in the checks.** The old CC-100 test expected 12 small wheels. Running the same command on both complete 496-part drawings gave 12 on `f084b8467` with `--source` and zero on the repaired crane. The separate test with an undersized wheel split across two arcs reports it once. A test with a guy sheave placed beside the moving AT-500 line caught the checker selecting it for the hoist. The regression now checks that both lines follow identical paths and contacts with and without meshes, even with other hardware nearby.

**Local results.** 119 passed. These cover 95 checker, tangent and reeving cases, 18 flexible-part cases and the six default rope sweeps against CAD steel. Blender gave deprecation warnings. The repository precheck passed with the release lookup.

**Handoff.** [The full run at `a4e70ffb1` passed](https://github.com/Fresing-nl/CAD-render-animation/actions/runs/52875037386). GitHub counted 171 successful jobs including the verdict and eight skipped. Only this report and the [progress log](1023/g/PROGRESS.md) follow that run. No version change, queue entry or push to main for this follow-up. The lead handles landing with `--no-version`.

**Model.** Codex on GPT-6. The picker label and effort are unavailable here. The requested GPT-6.3 Astra · High was appropriate for checking the contact geometry and both drawing paths.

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
