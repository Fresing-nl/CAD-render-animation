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
