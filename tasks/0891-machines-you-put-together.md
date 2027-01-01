# 0891 – Forklifts, telehandlers and working machines you put together (0891a – j, p)

**Started by:** owner, 25 Dec 2026, his answer to 0836f1's seven · **Replaces:** round 2 of 0836f1, and 0836f2, f3 · **Sister of:** 0883 (trucks), 0884 (trailers), 0887 (vans), 0889 (transporters): same frame, same page, same rules
**Order:** **p, a, b** now, side by side · **c, d, e, f, g** after his OK on b, with a's note `tasks/0891/MACHINE-API.md` on `main` and p's part for them · **h, i** on a's note · **j** last
**Not:** straddle carriers, boat lifts, gantries (0889e) · self-propelled modules and slab carriers (0889) · cranes with a load chart (0807) · machines on track sets that lay cables (0868): nothing of the owner's employer

## What the owner said

> "The forklifts and telehandlers should get the same treatment as the other vehicles we discussed today. I want the types it shows and even more. And the same for the boats."

(Spelling put right by the lead.) "The same treatment" = his answers of the day on trucks, trailers and vans: **like the real ones, more detail, real depth, cabs and glass right, sizes and set-ups to choose freely, a logical random, own set-ups saved, simple and detailed versions.** All seven stay as **types**; the looks are made again.

## What is wrong today (lead, from the pictures of `claude/confident-fermi-7seozl`)

- Proportions are fair and it is clear what each machine is: the best round 1 so far. Keep that.
- **Forklift bodies are plain boxes:** one flat red or orange side with two thin lines. No counterweight as a heavy cast piece of its own, no covers with hinges and gaps, no step plate, no seat bed, no filler, no vents with depth.
- **The mast is a bundle of black bars** in one black. Real: rails inside each other with rollers, chains over wheels, hoses on a drum or in loops, cylinders with bright rods, greasy and worn faces; one sees through it.
- **Cab:** thin posts, panes level in the frame, no rubber, no door as a piece; little to see inside.
- **Telehandler:** the boom is one smooth box; real ones show each section with its end collar, wear pads, chains and hoses, the big lift cylinder and its pins. The engine box at the side hardly exists.
- All black parts are the same black, so nothing stands out by its shadow.
- Sizes came from search results only, no data sheet was opened.

## Rules for every part

1. "Rules for every part" of 0883 hold: real proportions and build, our own badge, colours and face; links but no picture of a make in the repository or on a page; a module per file; a size is a number with a step, never a stretched mesh; one owner per file.
2. **Depth and the four levels:** `tasks/0885-simple-and-detailed-vehicles.md`, with the grey picture on every page. Close-up ≤ 200,000 triangles, Normal ≤ 60,000, Traffic ≤ 6,000, Far ≤ 300. Glass by the way of 0887b, cab pieces by 0883b's (`CAB-WAY.md`).
3. **What makes these machines is what moves.** Every mast, boom, bucket, leg and steering axle is a part with its hinge, limits and plain name, cylinders that really follow, hoses and chains that stay whole over the whole travel (0847's rig, `core/cylinders.py`).
4. Black is not one black: rubber, paint, cast iron, steel worn bright, grease, plastic.
5. **It is a picture, not a load chart:** what a machine lifts is a size class from the sheet; the page says so.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real machines there are: sizes, steps, what moves | Opus · Medium | **now** | – |
| **a** | The frame: a machine from modules, and what fits | Opus · High | **now** | – |
| **b** | The look, proven on two: forklift 3.5 t, telehandler for the site | Opus · High | **now** | **pictures** |
| **c** | Forklifts and warehouse trucks, all kinds | Opus · High | his OK on b, a's note | pictures |
| **d** | Telehandlers, and platforms that lift people | Opus · High | his OK on b, a's note | pictures |
| **e** | Port machines: reach stacker, empty handler, terminal tractor … | Opus · High | his OK on b, a's note, p | pictures |
| **f** | Digging and loading: wheel loaders, dumpers … (**excavators: `tasks/0908-excavators-you-put-together.md`**) | Opus · High | his OK on b, a's note, p | pictures |
| **g** | Building site, the rest: bulldozer, roller, grader, pump, drill … | Opus · Medium | his OK on b, a's note, p | pictures |
| **h** | What they carry in front: forks, clamps, buckets, hooks, baskets, loads | Opus · Medium | a's note | pictures |
| **i** | Ready moves: pick up and stack, load a truck, dig and tip | Opus · Medium | a's note; lands after c or f | clip |
| **j** | Random by use, on the page, own set-ups, starter set | Opus · Medium | 0883l, 0883m; c and one of d – f | line-up |

---

# 0891p – Which real machines there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec) · **Area:** `tasks/0891/REF-machines.md` only (findings, `[skip ci]` pushes to `main`)

For each number: opened at the maker's (link), from a search only, or an estimate. **One table per part, part by part on `main`: b's two first, then c, d, f, e, g.** Per kind two or three real ones of different size with the steps it is sold in: length, width, height with cab and mast down and up, wheelbase, wheels, ground clearance, reach, own weight, class of load; **what moves, how far, on which pin; which axle steers and how far;** what one sees of cylinders, chains and hoses.
- For b: cab and glass from the front and side by 0887b's table; mast rails, their depth and spacing; boom sections.
- Kinds as listed under c – g. Add what one often sees in ports, yards, factories, on building sites and wind farm sites; name what is too rare.
- **Uses** (for j): warehouse, factory, port, timber and pipe yard, building site, road works, farm, wind farm site: which kinds, sizes, attachments, loads, how clean.
- Rules read at the source: lights, marks, beacon, plates on the road.

# 0891a – The frame: a machine from modules, and what fits

**Who:** worker · **Model:** Opus · effort High · **Status:** built (25 Dec) – `claude/busy-hawking-o7mpj7`, queues when 0883a is on `main`
**Starts from:** `main`; as long as 0883a is not on `main`, merge `claude/gracious-mccarthy-qlbccp` first, then `claude/confident-fermi-7seozl` (0836f1: `machines.py`, `forklifts.py`, `telehandlers.py`); queue only after 0883a
**Area:** new `core/vehicles/machine_frame.py`, `machine_space.py`, folders `machine_parts/`, `machine_kinds/`; `modular.py` only by additions at the end (0888a, 0889a add there too: merge their pushes); tests; `tasks/0891/MACHINE-API.md` (**early on `main`**, in the style of `TRUCK-API.md`)

1. **Modules:** kind and size class · body and counterweight · **drive:** diesel, gas, electric, with what each shows (bottle, battery, exhaust) · wheels: solid, air, twin, foam, tracks; two, three, four, eight; which steer (rear, front, all, bent in the middle) · guard, half cab, closed cab, driver standing or walking, no driver · **the arm:** mast (two, three, four stages, free lift, side shift), telescopic boom (2 – 7 sections), digger arm (one or two pieces, with offset), loader arms, scissor, lattice · **in front:** quick coupler + h's attachment · legs and outriggers · upper part that turns · things: lamps, beacon, mirrors, camera, extinguisher, fire guard, marks.
2. **What fits:** mast height with the height under a door, size class with wheels, counterweight and attachment; legs that need room; what does not fit is not offered, with its sentence.
3. **The arm is worked out, not drawn per pose:** height, reach, tilt as numbers; every rail, section, cylinder, chain and hose follows, exact at both ends of its travel, in every size.
4. The seven of 0836f1 come out of the frame as **starts**, sizes within 10 mm, then freely changed. `offered=False` until a look has his OK.
5. Fields, "several at once", shared parts and levels are 0883a's, used and not copied.

**Independent tester (yes, saved projects are touched):** 5,000 random machines at random poses: none crashes, nothing inside another part, chains and hoses whole, each refusal a sentence.

## Report 0891a (25 Dec 2026)

**What there is.** A machine is one short text of choices; each choice with a shape is a module in a file of its own, found by its name. `machine_frame.py` (what modules say, the choices), `machine_space.py` (sizes, wheels, places, what fits, the pose), `machine_arm.py` (arms worked out from a few numbers), folders `machine_kinds/` (7 kinds, 23 size classes), `machine_parts/`, `machine_tools/`. Module notes: `tasks/layout/0891a.md`. **How to write a part: `tasks/0891/MACHINE-API.md`** (on `main`; its five examples are run by a test).

- **The seven of 0836f1** come out as starts: back, forks' tip, width, height and wheelbase **0 mm off** in the last measurement (10 mm allowed). Four more prove the frame on other machines: digger 22 t, wheel loader 12 t, rope crawler 50 t, scissor lift 5.6 m.
- **Arms:** mast (2, 3, 4 stages, small or full free lift), telescopic boom (2 – 5 sections), digger (one or two boom pieces, offset piece), loader with its link, scissor, lattice boom. Cylinders, chains, ropes and hoses follow; chains keep their length within 4 mm over the whole travel, a loader's link within 2 mm. Hoses are laid by the app's own hose solver (`core/flex.py`).
- **What fits:** every choice of every size class fits or says why in one sentence; what gives way to a new choice is worked out and said.
- **Triangles, all eleven starts:** close-up 21,000 – 57,000 (200,000 allowed), normal 16,000 – 32,000 (60,000), traffic 1,200 – 3,100 (6,000).
- `offered=False` on all: **nothing shows in the app** until a look has the owner's OK (0891b). So no version, no What's new, no tour stop, no PC-check line, no guide text.

**Tested here (4-core web machine):** 5,535 random machines at random poses: no crash, no broken chain or hose, no cylinder out of its range, every refusal a sentence (about 1 in 9 refused: tool in the ground or in the machine). The finished code once more, cut against itself as solids: 529 machines, 41 refused, three of the other 488 with a small overlap (one digger's cylinder rod, the chain wheels in narrow 4-stage masts). New tests: `test_machine_frame.py` (101), `test_machine_pieces.py` (13), `test_machine_note.py` (4); measuring tool `tests/machine_hits.py`.

**The independent tester** (a subagent that did not write the code) found 19 things while all my tests passed. Mended, each with a test where it can be tested: a guard that crashed the drawing; a cylinder that cannot be built (now a sentence); wheels turning into counterweight and chassis; hoses with sharp corners (99° before, at most 60° between two short pieces now); a door that did not count the arm as it drives; the size said smaller than drawn; parts inside each other in the arm; parts hanging in the air; a loader's link that grew 30 – 51 mm; an arm without a tool in the ground; a bucket wider than the machine. It was not sent back to the tester a second time; my own checks repeat its method.

**Left open**
- "Nothing inside another part" is not quite reached: rare poses of the digger, and narrow forklifts with a 4-stage mast (see above). 0891f and 0891c make the real arm and mast.
- The chain wheels of 3- and 4-stage masts are not held by an axle yet (0891c).
- A steered wheel turns about its own middle, not about a pin beside it: nobody sees it from outside.
- "Eight wheels" and "two wheels" are there but no kind offers them yet; the kind that takes them up checks them (c, d).
- The size said is worked out, not measured on the drawing: at a pose at most 0.15 m too small (a digger without a tool), and up to 1.3 m too large for tilted forks with a load guard (the corner of their box is empty). As it drives: 0.11 m too large at most.

**Runs:** 2 full runs. The first (51832548693): green but one job, which hung fetching the code from GitHub before any test started; the tester's faults were mended meanwhile, so the second was needed anyway. The second (51844176513): all green, 180 jobs, 28.8 minutes.

**Subagents:** 1 (the independent tester). **Model:** Opus · High – right: new geometry with many sizes; the most time went into parts that only touch in some sizes and poses.


# 0891b – The look, proven on two

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Starts from:** `main` + `claude/confident-fermi-7seozl`
**Area:** new `core/vehicles/machine_kit.py`, `machine_looks/forklift_diesel.py`, `telehandler_site.py` (or the place a's note gives), `tasks/0891/MACHINE-WAY.md`, `tasks/0891_page/b/`. 0836f1's files stay as they are, `offered=False`
**Reads, does not change:** `cab_kit.py` and `tasks/0883/CAB-WAY.md` on `claude/jolly-lovelace-vwrc7h`, `van_kit.py` on `claude/cool-gauss-s9znki`: take over what works
**Where it runs:** where pictures can be looked at (as 0887b)

**Goal:** the **3.5 t diesel forklift with closed cab** first, then the **4 t / 17 m telehandler**, taken for real ones from 3 metres.
1. **Look first, build second,** the way of 0883b points 1 and 6: two or three real ones each, a camera fitted to each photo, ours beside it from the same camera, ten largest differences, at least three rounds, the last by a subagent that did not build it.
2. **Measured:** outline from front, side and rear within 20 mm; cab glass by 0887b's table; steps in depth by 0885 rule 2.
3. **Forklift:** counterweight as one heavy cast piece with its edges, pocket and tow pin · covers with gaps, hinges, vents, filler · step with grip plate · guard posts as real sections, door and panes in rubber · mast: rails in each other, rollers, chains with anchors, hoses, cylinders, tilt cylinders to the body · fork carriage with its bars, notches, forks with heel and worn tips · seat, wheel, levers, pedals · wheels with their nuts and hub.
4. **Telehandler:** boom sections with collars, wear pads, rivets and hoses · lift, tilt and level cylinders with pins and grease points · engine box at the side with grilles · cab left with its curved glass · chassis, axles with their hubs, stabilisers with feet · head with its coupler.
5. **Up and down:** both shown low, half and at full height or reach.

**After the forklift stop once: "WAITING FOR YOU:"** page `tasks/0891_page/b/index.html`: before and after; front corner, side, rear corner; close at the mast, the cab door and the counterweight; mast low and up; the grey picture; the glass table; links to the real ones; a tick, a remark, a Copy bar; tables as HTML, checked at 390 px. The telehandler goes on the same page after his answer.
**Hand-over for c – g:** `MACHINE-WAY.md`, one page.

# 0891b, part 2 – Smooth surfaces and their check, land the forklift, then the telehandler (same session, branch `claude/blissful-goodall-75q6rt`)

**Owner, 25 Dec 2026, late evening:** "I like the new forklift. Only some of the surfaces at the back on the green/blueish part, there are some bumps/not fine curves. This should be made nice. And a check for these kinds of surfaces around the machine should be made."
**The look is his OK.** No second OK needed for the mend; the page is brought up to date with before and after.

1. **The check first, `tools/smooth_check.py`,** for any model made of `Part`s (machine, truck, van, boat), not only this one:
   - **Pictures:** the painted and plastic pieces in dark gloss under long, straight, striped lights, from eight sides, above and low, and close at each round corner. On a good surface the stripes run in even curves.
   - **Numbers, per smooth stretch** (between two edges that are meant): the bend must change evenly (no flat – kink – flat round a corner, no swing in and out); the direction the light sees (`N`) must agree with the surface; an edge that is meant to be straight or one curve must not waver. Each with its place, size and piece name.
   - **A map:** the machine grey, the faults red, and the twenty worst as a list.
   - **It must find the places of point 2 on today's forklift, and nothing on a true cylinder, ball and torus.** Limits are set from that, not guessed. What is meant (cast rough places, ribs, letters) is named, with its reason.
2. **What the lead sees** (`rear.jpg`, `weight.jpg`, `grey_rear.jpg`), all on the counterweight:
   - upright streaks and long wedges in the reflection round both rear corners, above the shoulder and beside the tail lamp
   - the shoulder's edge wavers beside and left of the lamp, and changes its bend in steps on its way round to the side
   - the mouth of the fins: its ends are wavy where the slanting cut meets the shoulder; its upper edge is not one line
   - small steps in the upper edge at the right rear
   - soft dents over and behind the wheel arch and down to the lower edge
   - to look at: the rings in the tail lamp's glass – meant, or the same fault?
3. **The cause, as the lead reads the code (check it):** `_plan()` is a line of straight pieces and small arcs, and `rounded(…, 10)` draws each arc as flats of 9°. `ext` measures the distance to that line of flats and `cast` takes its light directions from it, so every flat shows, exactly, however fine the grid. On top of that `tuck`'s steps end in a sudden change of bend. **Mend at the source:** the outline as a true curve whose bend runs on evenly (as real castings: no flat between two arcs unless it is meant), its distance and direction from the curve itself; steps that begin and end softly; cuts that meet the shoulder with one even fillet. Not by more triangles or by blurring the light. Outline still within 20 mm of the real one.
4. **All round the machine:** the check over every piece of the forklift at Close-up and Normal: hood, covers, fenders, guard, seat, tyres' sides, lamps. Mend what it finds.
5. **Early on `main` (`[skip ci]`):** **`tasks/0885/SMOOTH.md`** (how to use the check, limits, how a smooth outline is drawn; at most one page) and **`tasks/0891/MACHINE-WAY.md`**. **0891c – g start on these two notes** and from this branch. Say in the notes which commit they need.
6. **Into the frame:** merge 0891a's branch (`claude/busy-hawking-o7mpj7`, or 0891h's when that is green); the forklift's pieces as modules by `MACHINE-API.md`, same `id`s. A test keeps the check's numbers.
7. **Land the forklift alone:** `[full run]` green → report, queue when 0891a is on `main`. **Then** the telehandler, checked the same way before he sees it; it stops for his OK.

## Report 0891b, part 1 and 2: the diesel forklift (26 Dec 2026)

**What there is.** The 3.5 t diesel forklift with closed cab, drawn after a real one (Linde H35, own colour, name, badge, fins and lamps), with a smooth back; a check for smooth surfaces; the forklift as pieces of 0891a's frame.
Page: `tasks/0891_page/b/index.html`. `offered=False`: **nothing shows in the app yet**, so no version, no What's new, no tour stop, no PC-check line, no guide text.

- **The check, `tools/smooth_check.py`:** a list of places with size and piece, striped lights from all sides, a map grey with red. It finds nothing on a true cylinder, ball and ring, and it found the places the lead had named. The forklift at Close-up went from **439 places to 63**, small ones on dark parts and edges; Normal has 135. `tests/test_forklift_35.py` keeps these numbers.
- **The cause of the bumps** was as the lead read it: the outline was made of flats of 9°, and every flat showed. The back is now one long curve whose bend changes evenly, one shoulder, one line over the fins, one wheel arch.
- **Measured against the data sheet:** sizes within 5 mm, but the raised mast 52 mm lower. Outlines, largest distance: guard 14.6 mm, door 17.4, back of the counterweight 17.0, wheel arch 13.2, from above 17.9 (20 allowed). Windscreen 24 – 30 mm narrower (30 allowed).
- **Triangles:** Close-up 195,522 (200,000 allowed), Normal 56,935 (60,000), Traffic under 6,000.
- **In the frame:** `machine_parts/forklift_35.py`; other masts, a roof guard or half cab, gas or electric fit on it. How: `tasks/layout/0891b.md`.
- **Two notes on `main`:** `tasks/0891/MACHINE-WAY.md` (how to draw a machine after a real one) and `tasks/0885/SMOOTH.md` (how to use the check).

**Tested here (4-core web machine):** 664 tests of the vehicles, the frame and the check. **On GitHub:** full run 51878765167 green.

**The independent check:** a subagent that had not built it looked at the third round and named ten faults (hoses ending in the air, torn mirrors, tyres like gear wheels …). All ten were mended; it has not looked again.

**Left open**
- The raised mast ends 52 mm lower than on the sheet; the sheet does not say where that comes from.
- Axles are the frame's plain ones; rear lamps and beacon sit a few cm from the drawing.
- `tests/test_library_keep.py::test_mine_has_the_two_folders` can fail by chance on a slow runner: `core/locations.Reach.state` waits only 50 ms for its helper thread. Not from this task and not changed here; a small task for the Library lane.
- **The telehandler** (points 1 – 5 of the brief's second half) goes on as **0891b2** on the same branch and stops for the owner's OK.

**Runs:** one full run. Its first go had one chance failure (above) and three pieces that GitHub stopped at 15 minutes while they were still fetching the code, before any test; the four were run again and passed. One earlier push with `[full run]` started nothing, because it changed only the task list.
**Model:** Opus · High – right for the shapes; most time went into comparing with the real one and into the check.


## Report 0891b2: the 4 t / 17 m telehandler (26 Dec 2026; the owner's OK 29 Dec: lands with the forklift, as 0891b)

**Built:** `machine_looks/telehandler_site.py`, drawn after a real one (`tasks/0891/REF-telehandler.md`). Moves: boom up, four sections out, forks tilt, stabilisers down; cylinders and hoses follow. Page: `tasks/0891_page/b/index.html`.

- **Sizes against the data sheet:** all within 4 mm, but the width with the stabilisers down 25 mm less. Lift height 16,704 mm (sheet 16,700). The reach fits when it is measured to the middle of a load, 0.6 m out on the forks; the sheet does not say to where it measures.
- **Outlines, largest distance (20 mm asked):** nine of ten 13.8 – 19.8 mm; the folded stabiliser **22.5 mm** at one corner of its foot. Glass within 30 mm (the door's upper pane 29.5 narrower).
- **A reading corrected:** the counterweight's first read point lay behind the tower's side plate, so inside the machine's outline, and gave 37.7 mm. The line now starts where the edge comes out (looked at on the drawing): 15.4 mm.
- **Triangles:** Close-up 198,452 (200,000 allowed), Normal 59,892 (60,000), Traffic 5,970 (6,000).
- **Smooth check:** 143 places at Close-up, 238 at Normal (the forklift: 63 at Close-up): most on seals, dark edges and inside; a few small ones at the counterweight, the tank and the engine box.
- **The independent check** (a subagent that had not built it, after the third round) named 15 faults: hoses and a stay ending in the air, a gap behind the cab, arms running through the head, glitter at the glass … 14 mended, one left open (next line); it has not looked again.

**Left open**
- Nothing stops a pose that cannot be: with the boom fully down and fully out the forks go 1.04 m under the ground. Limits that depend on each other belong to 0891d.

**Tested here (4-core web machine):** 40 tests – its own 14, the forklift's and the looks' 26 –, all passed.

### Landing, 29 Dec 2026 (`tasks/answers/2026-12-29.md`, "Tenth part")

- **The lift lugs (0976f), repeated and mended:** with the forks between 0 and 30 mm both lugs stood 15 – 17 mm in the outer rails and 18 – 20 mm in their tie. The outer rails now end 71 mm under the inner ones and the tie is notched there, so the lugs pass over them; the upper rollers went down with the rails. Test: `test_forklift_35.py::test_nothing_cuts_the_mast_in_the_first_of_its_lift` (five masts, 0 / 30 / 70 mm; three of the five failed before). The lowered mast is still 2.42 m high, measured at the inner rails now. The telehandler has no such place: nothing cuts at the first 2 % of its lift, reach and legs.
- **`main` merged in:** 0915's files kept; from here only the finished look: `look` on a rig, a piece's own triangle limit, the forks as one more shape in 0891h's `forks.py` (the plain ones when they are spread or carry a load). `machine_kit.py`, `smooth_check.py` and `machine_sheet.py` on `main` were this branch's older ones (`8cba78504`); the newest are in.
- **Found while merging:** from far away the raised mast was missing (0891h's forks no longer stood in for it): the inner rails and the two forks have their simple shape there now.
- **Too many triangles with some tools:** 0891h's broom, bags on moving forks and others brought the forklift up to 62,780 at Normal (60,000 allowed). Counterweight 12,800 → 10,900, cab 12,700 → 9,000, body and wheels a little less. Its back stays as smooth: 19 places of the 32 its test allows (at 9,900 it was 35: do not go lower).
- **A material was lost in the merge** (the red of belts and stripes): only putting the machine in a scene showed it. Back in `looks/machine_red.py`; both looks' tests now ask for every material.
- **Telehandler:** three hoses inside the boom ran through the inner section when it is in; lifted. The three loops outside bent to a radius of 5 – 48 mm; they now leave their block sideways, 122 mm at the tightest at any lift (`test_the_hoses_to_the_boom_bend_like_hoses`). The page he OK'd shows the old loops.
- **Tested here before the run:** the machines' tests (frame, joints, loads, stand, tools, pieces, note), `test_vehicle_found`, `test_train_note`, the forklift's and the looks' 31 and the telehandler's 15; all passed after the mending.
- **Runs:** one full run for the landing (52606716328): green at the first go, 179 jobs passed and 8 skipped (release jobs and the like), 81 minutes from start to end with the wait for machines. Test files on GitHub: `test_forklift_35` 224 s, `test_telehandler_site` 184 s, `test_machine_looks` 158 s, `test_smooth_check` 9 s (`tools/ci_times.json` has estimates: 230, 110, 110, 45; to be recorded with the next change there).
- **Queued with `--as-merged`:** the branch's own row 0891b2 (the telehandler) was taken out of `TASKS.md` on purpose; both machines land under the one row 0891b, and `main` has no row 0891b2.
- **Model:** Opus · High, right for this kind of work.
- **For 0891c:** `forks.py`, `machine_arm.py`, `machine_space.py` carry the same lines as on its branch, but for the plain forks when they carry a load. `forklift_35.py`: keep `main`'s limits (its 9,900 for the counterweight brings bumps back).

# 0891c – g – All the kinds

**Who:** one worker each · **Status:** his OK on b's forklift is there (25 Dec); start when b's part 2 has put `MACHINE-WAY.md` and `tasks/0885/SMOOTH.md` on `main` (d also after his OK on the telehandler), from b's branch · **every kind passes the smooth check before he sees it** · **Area:** own files in `machine_kinds/` and `machine_parts/`; `machine_kit.py` only by additions at the end

The way of b with `MACHINE-WAY.md`: each kind in its real size steps, two looks where one sees both (today's and an old one), everything that moves shown at both ends. **Bold = shown on 0836f1's page.** What p calls too rare is left out and named.

| Part | Kinds |
| --- | --- |
| **c** | **diesel with cab · electric three-wheel · old gas · 16 t with twin tyres** · electric four-wheel · 8 t · 25 – 50 t for steel and stone · rough ground · side loader for long loads · four-way for pipes · narrow aisle, bent in the middle · carried behind a truck · warehouse: reach truck, order picker, stacker, pallet truck driven, walked and by hand, tow tractor with trolleys, one without driver |
| **d** | **site 4 t / 17 m · compact · with turning upper part** · farm · heavy, 10 – 30 t · **people up:** scissor lift electric and rough ground, boom lift bent and straight, mast lift, spider on tracks, on a trailer |
| **e** | reach stacker · empty-container handler · terminal tractor with its trailers · forklift with a container frame on top · log and pipe handler · mobile harbour crane as a picture without a chart |
| **f** | (excavators moved to 0908, 25 Dec) · wheel loader small to large · backhoe loader · skid steer on wheels and tracks · dumper bent in the middle, stiff, small site dumper on tracks and wheels |
| **g** | bulldozer · grader · rollers · paver · trench cutter · concrete pump and mixer for the site · drill rig · piling rig · generator, compressor and light tower on skids |

**Report 0891d** (telehandlers and work platforms, 30 Dec 2026): `tasks/0891/REPORT-0891d.md`.

# 0891h – What they carry in front, and the loads

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, waits for his OK on the pictures · **Area:** `core/vehicles/machine_tools/`, one file each

Forks in lengths, turned, spread · fork extension · side shift and positioner · clamps for bales, paper rolls, drums · crane jib, hook, winch · work basket · buckets: digging, ditch, sorting, loader, with teeth and wear · hammer, grab, auger, plate compactor, shears, magnet · container frames 20 – 45 ft · broom, snow plough · pipe and pole grab. Quick couplers that look closed. **Loads that fit,** also the user's own part: "Put on the forks" sets it on, carriage against it, forks at the right width. Loads shared with 0884k.

## Report 0891h (25 Dec 2026)

**What there is.** What a forklift, telehandler, wheel loader or digger carries in front, and 22 ordinary loads. List and how to add one: `tasks/0891/TOOLS.md`.
- **Forks** in lengths, with sleeves, side shift, positioner, turning · **clamps** for bales, paper rolls, drums · coil ram, bale spikes, pipe and pole grab · **jib, hook, winch** · **basket** · **buckets**: loader, digging, ditch (tilts), sorting; new, used, worn · **digger tools**: hammer, auger, plate compactor, shears, magnet, four grabs · **container frame** 20 – 45 ft · **broom, snow plough**: their frame slides down the last bit, so they stand on the ground · quick coupler and digger hitch, drawn closed.
- What moves has a hinge, limits and a plain name; its cylinders and hoses follow.
- **Put on the forks** (`blender/machine_loads.py`): the user's own model or a prop goes on: the forks into its pockets when it has them, else under it, against the carriage, forks at the right width. **No button yet** (0891j).
- **Nothing shows in the app** (`offered=False`) before his OK.

**Pictures for his OK:** `tasks/0891_page/h/index.html` – every tool from the front, close up, empty, loaded and at both ends, in colour and grey, with a tick, a remark and a Copy bar.

**Tests** (web machine, 4 cores): `test_machine_tools.py` 242 (every tool on every machine: clear of the machine at both ends, every choice drawn and light enough, no two sheets in one plane, nothing hanging in the air, broom and plough on the ground), `test_machine_loads.py` 7, `test_machine_frame.py` 101. Also all size classes tool by tool, and 280 random machines for their cylinders. No independent tester (the brief asks for none).

**Runs:** two `[full run]`s. The first (51844421172) was red in "Linux - test suite 16": two hose brackets 15 mm in the digger's rocker; "suite 5" was stopped at its 15 minutes in tests that are not of this task. The second (51852704691) is **green**: "suite 4 + packaged self-test" was stopped at its 15 minutes on a slow runner after its tests had passed; only that job was run again.

**Found with 0891a's finished frame and mended:** it asks that nothing hangs loose, and that found a broom without a shaft, a hood without arms and valve blocks beside their frames; all tools now grip at its four places (`hooks_at`).

**Open:**
- **Lands after 0891a** (its code is in this branch), which waits for 0836d1 → 0883a. Then: merge `main`, `git apply tasks/0891/h-next.patch`, take the patch file out, one `[full run]`, `--queue --task 0891h`.
- **`tasks/0891/h-next.patch`** = four small mendings found on the pictures after the one push (brackets that came through the plough's blade and the loader bucket's back, a clamp cylinder 1 mm thinner, one pose of the picture tool). The pictures show them; their own tests are green here, not yet on GitHub.
- A digger folded far in, further than it is used, can put a bucket or magnet into its own tracks or boom (up to 4 cm); set by hand only, the frame does not refuse it.
- A look at the chain wheels of a forklift's mast (3 – 6 cm beside their cross bar) is 0891c's.

**Model:** Opus · Medium was right for the shapes; much of the time went into fitting to a frame that was still being built.

# 0891i – Ready moves

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after c or f · **Area:** additions to 0884j's list of ready moves (by its brief if it is not there yet), tour, PC check, guide

Made of ordinary steps that can be changed: pick up a pallet, back off, drive, stack it · load a truck of 0883 from the side · telehandler sets a load on a floor · reach stacker takes a container from a trailer and stacks it · excavator digs and tips into a dumper, with the ground of 0861 when it is on · loader fills and tips · people platform up to a place clicked. The driver looks where he goes (0155's person). **Clip for his OK.**

# 0891j – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883l, 0883m on `main`, c and one of d – f · **Area:** rows in 0883l's use table, groups on 0883m's page, starter set, tour, PC check, guide

Uses of p as rows: kind, size, drive, mast or boom, attachment, load, colours of a fleet, wear (a warehouse is clean, a scrap yard is not), how often and where. Locks, own set-ups saved as for trucks. **Prove it** as 0883l: 5,000 random ones pass a's checks; 48 pictures on one sheet, looked at one by one. Sixteen ready machines.

## Design 0891f (26 Dec 2026)

Drawn directly as modules of the frame (`MACHINE-API.md`), the way 0908b does its excavators. **The wheel loader is the pattern** – read its files first.
Every module wears `@drawn` (`earth_kit.py`) and asks `pick(close, near, light)` per level. **One owner per file; nobody edits another one's or a shared one:**

| Who | Files (all in `fresing_render/core/vehicles/`) | Kinds |
| --- | --- | --- |
| the session | `earth_kit.py`, `machine_kinds/wheel_loader.py`, `backhoe.py`, `machine_parts/earth_cabs.py`, `earth_wheels.py`, `loader_*.py`, `backhoe_*.py`, every shared file, tests, page, notes | `wheel_loader` (5, 12, 20, 52 t; today's, nineties), `backhoe` (compact, normal, large) |
| helper "dumpers" | `machine_kinds/dumpers.py`, `machine_parts/dumper_*.py`, `site_dumper_*.py` | `dumper` (bent, 25, 29, 39 t), `site_dumper` (1, 3, 6, 9 t; tub tips in front or turns; roll bar or cab), `track_dumper` (0.7, 1.2, 3.7 t) |
| helper "skid" | `machine_kinds/skid_steer.py`, `machine_parts/skid_*.py` | `skid_steer` (on wheels), `track_loader` (the same on rubber tracks) |

Shared pieces to use, not to copy: `earth_cabs.py` (`cab(Look(...))`, `driver`, `seat`, `screen`, places `dumper_cab`, `site_cab`), `earth_wheels.py` (`wheel(style)`, runs `four_block`,
`four_bar`, `six_bent`), `loader_bodies.py` helpers (`fender`, `louvres`, `grille`, `ladder`, `rail`, `ears`, `lamp`, `groove`), `shapes.py` cylinders and hoses (0908b makes them better: leave them).
**Left out, too rare:** the stiff dumper of the quarries (40 and 63 t). Real sizes: `tasks/0891/REF-machines.md` section f.

## Report 0891f (26 Dec 2026)

Opus · High; right for new shapes and linkages.

**Built, none offered in the app yet (`offered=False` until the owner's OK):** wheel loader (5, 12, 20, 52 t), backhoe loader (6, 8, 9 t), skid steer (2.0, 2.8, 3.8 t), compact track loader (3.7, 4.7 t),
dumper that bends in the middle (25, 29, 39 t), site dumper (1, 3, 6, 9 t; the tub tips in front or also turns; roll bar that folds, or a cab), tracked dumper (0.7, 1.2 t walked behind; 3.7 t whose top turns).
A second, older look: wheel loader, backhoe, skid steer, bent dumper. **Left out, too rare:** the stiff dump truck (quarries only).
**His page:** `tasks/0891_page/f/index.html` (48 pictures, a table of sizes against the real ones, links in `tasks/0891/REF-*.md`).

**Checked:** `tests/test_earth_machines.py` (new) – sizes within 6 cm of the real ones, nothing in anything else or loose at rest and at both ends of every movement for every size and look, no piece thinned, no two
movements of one name; `test_machine_frame / _pieces / _note / _looks / _tools / _loads` green. `tools/smooth_check.py` at Close-up and Normal: clean for the standard size of each kind but for pieces that are not
this task's: `ram_tube` (0908b's `cylinders.py` takes its place) and the beacon (0891a). A few places 1 – 3 degrees over the limit stay on the small cabs (6 t backhoe, 5 t loader) and one on the
backhoe's digging stick; at Normal the wheel loader's cast weight has up to four of 7 – 9 degrees and the digging bucket's rim one edge of 2.4 mm.

**Changed outside its own files:** `machine_frame.py` (`Run.shapes`, `Run.fits`; no steering number on a machine whose wheels are fixed), `machine_space.py` (`trails` = the driver sits on the front half, the rear
half turns; the size over all follows a tool's own movements), `machine_tools/buckets.py`, `clamps.py`, `road.py` (smoother edges, `marks`). 0908a / 0908e own these: merge, do not overwrite.
**Two of one kind:** `earth_kit.py` grew from 0908b's `excavator_kit.py`; make them one when both are on `main`.

**Known differences from the real ones:** in the three REF files; the main ones – the big dumper's hinge does not turn lengthwise and its rocking beams stand still, rubber belts do not run, the backhoe's digging bucket
turns 115 instead of 187 degrees.
**Subagents:** one built the dumpers, one the skid steers and track loaders (own files each, own worktree); one that built nothing looked at the result last. It found twelve faults, all put right: the steering column and pedals stood
through the front window (all sizes of loaders, backhoe loaders and site dumpers: the seat, the wheel and the column now fit the cab), two hoses on the loader's arms and those over the site dumper's hinge ended in the air, the skid
steer's front door opened through the bucket (the arms now go up by themselves when it is open), a tub on a turntable turned to the side of a machine that is bent hit the driver's place (the app now says so), names that ran over
a seam, a rail or a round corner, the backhoe's name without its size, two pictures that did not show what they said. The column, the hoses, the door and the turned tub have a test each that would find them again; the names and pictures were looked at.
**Runs:** one `[full run]`, green the first time (run 51896139924, commit 89408d1f, 26 Dec 2026). `TARGET_MIN` 7 in `tools/ci_layout.py`, the same lines as 0908a: at 6.5 the plan had 181 jobs, over the limit of 178.
**His page as a private link:** https://claude.ai/artifact/4JgKyfTQoyEZs5tcEzrvVR
**Open:** his OK on the look, then `offered=True`; merging `main` once 0891a, b and h are on it (0891b's newer commits touch the same shared files: a new `[full run]` then).
**A fault in the merge tooling, for the lead:** `tools/merge_train.py --merge-driver` calculated for over 15 minutes on `tests/data/compat/fields.json` when the two branches had three merge bases (git first merges those,
and the driver gets a file of 44,000 lines); stopped by hand, `git merge-file` as the driver for that one merge did it in seconds. `tools/ci_times.json` held `test_vehicle_sheet`, `test_vehicles` and `test_vehicles_core`
twice after the merge of `main`; the measured numbers were kept.

### Report 0891f, round 2 (27 – 28 Dec 2026)

**The owner, 27 Dec:** "I want all the different types not happy with the looks/bodies yet. Look up the machine types front the internet and 2d drawings and pictures." Every body was drawn again after makers' side views, tables and
photographs (links in `tasks/0891/REF-*.md`), and the missing types were added. Nothing is offered or queued before his OK on the new pictures.

**New bodies:** wheel loader (5, 12, 20, 52 t), backhoe loader (6, 8, 9 t), skid steers and track loaders, all dumpers. The 5 and 20 t loader and the 8 t backhoe were laid over the makers' drawings.
**New types:** skid steer and track loader with a large cab (3.3 to 5.3 t; first drawn after a real type with one arm, changed to two arms on the owner's word), loader on steel tracks (17, 22 t), stiff dump truck (60 t), site dumper whose
driver's place turns (6, 9 t), site dumper that lifts its tub (1.5 t), tracked dumper with a cab (10 t), **yard loader** (1.9, 2.3, 2.7 t; seat under a roof, a cab, an arm that slides out), **wheel loader whose arm slides out** (5, 7 t).
**Checked:** `test_earth_machines`, `test_earth_skids`, `test_earth_dumpers`, `test_earth_yards` (sizes, nothing in each other or loose at the ends of every movement, no piece thinned, the bucket's height, the sliding arm stays in its box); half-way
through every movement and in 30 random poses with a script (`mid.py`, not kept) for the standard sizes.
**Faults found in shared shapes and put right:** `loader_bodies.ears` (the front half's hinge plates ended at the pin on every loader), `machine_tools/couplers.py` (the quick coupler's plugs hung 1 – 4 cm in the air on larger machines), `machine_tools/forks.py` (the load guard has a rail on the forks: it hung free on some sizes),
`machine_tools/jibs.py` (`marks`: a hanging load counts in the size).
**Known differences:** the two new kinds come from photographs and tables only (the makers' sites cannot be reached from here), their heights are partly estimated; the 1.9 t is longer behind than the real one; the 29 t dumper has 76 places with
a slightly uneven shine, not visible in a close picture. Real loaders of these two new kinds have **one** arm in the middle.
**Subagents:** two (skid steers and track loaders; dumpers), own files each.
## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0891c – g:** what is left on the drafts: COUNTERWEIGHT (9°), RIM (8°), FRAME (11°), HOOD (12°), CAB ROOF (10°). **0891h:** COUNTERWEIGHT (8°), GRAB ARM (5°), FRAME (11°), RIM (8°), PEEL LEAF (8°).

## Design 0891g (26 Dec 2026)

Modules of the frame, the way of 0891f and 0908b. **The bulldozer is the pattern** (`machine_kinds/bulldozer.py`, `machine_parts/dozer_parts.py`): read its files first.
**One owner per file; nobody edits another one's or a shared one:**

| Who | Files (all in `fresing_render/core/vehicles/`) | Kinds |
| --- | --- | --- |
| the session | `machine_kinds/bulldozer.py`, `paver.py`, `machine_parts/site_*.py`, `dozer_*.py`, `paver_*.py`, every shared file, tests, page, notes | `bulldozer` (8, 19, 48 t; today's, eighties), `paver` (small, normal) |
| helper "rollers" | `machine_kinds/rollers.py`, `grader.py`, `machine_parts/roller_*.py`, `grader_*.py` | `roller_soil` (one drum), `roller_road` (two drums, small and large), `roller_tyres`, `roller_hand` (walked behind; the plate), `grader` |
| helper "rigs" | `machine_kinds/drill_rig.py`, `piling_rig.py`, `trencher.py`, `machine_parts/rig_*.py`, `trencher_*.py` | `drill_rig`, `piling_rig` (one tracked base, two masts), `trencher` |
| helper "concrete and power" | `machine_kinds/concrete.py`, `power.py`, `machine_parts/concrete_*.py`, `power_*.py` | `concrete_pump` (on a trailer), `self_mixer` (loads itself), `site_mixer` (150 l), `generator`, `compressor`, `light_tower` |

**New in the frame:** role `extra` = a second thing that moves beside the arm (ripper, winch, a hood that opens): `Extra(id, label, None, rig=…, moves=…)`; `Run.moves` + `Run.more(v, rig)` = wheels that lean, a frame that
bends elsewhere; `Arm.digs` = its end may go below the ground.
**Shared pieces, to use and not to copy:** `site_shell.shell` (a hood or box with its shape, rounded edge, gaps, louvred pockets, grilles; `latch`, `grip`, `letters`, `tread`), `site_tracks` (runs `dozer_tracks`,
`rig_tracks`, `paver_tracks`; `frames(v, look)` belongs in the body), `site_places` (`dozer_cab`, `dozer_canopy`, `light_roof`, `roll_bar`; `canopy(Roof(…))`), 0891f's `earth_cabs`, `earth_wheels`, `loader_bodies`.
Real sizes: `tasks/0891/REF-machines.md` section g. **Left out, too rare:** the large trench cutter (18 – 27 t).
**Stands on** 0891a, b, h and f (their code is in this branch): lands after them.

### Report 0891g (26 Dec 2026)

**Built, `offered=False`, waits for the owner's OK on the page** `tasks/0891_page/g/index.html` (https://claude.ai/artifact/V4her7hJwgon1pEznDWzr5) (17 machines, 135 pictures). Model Opus · Medium: right for it.
**The kinds:** bulldozer 8 · 19 · 48 t; grader 12 · 16 · 24 t; rollers: one drum 7 · 12.5 · 20 t (smooth or pads), two drums 2.8 · 4 · 10 t, rubber wheels 16 · 27 t, walked behind 0.6 · 0.7 t; vibrating plate 100 · 250 · 500 kg;
paver 10 · 19 t; trench cutter 7.4 t; drill rig 50 · 93 t; piling rig 45 · 72 t; concrete pump 2.5 · 4.9 t; mixer that loads itself 2.5 · 3.5 m³; small mixer 150 · 190 l; generator 20 · 60 · 200 kVA; compressor 2.6 · 5 m³; light tower 7.5 · 8 m.
An old look beside today's: bulldozer, grader, the three big rollers, paver, trench cutter, both rigs, generator, light tower's lamps. One look only: pump, mixers, compressor, walked behind and plate (two forms each).
**Triangles** (limits 200,000 / 60,000 / 6,000): the largest is the 93 t drill rig, 198,370 / 55,707 / 5,172; bulldozer 48 t 114,844 / 30,700 / 2,700; grader 24 t 134,532 / 35,528 / 3,348. Single pieces a little over their own share, the whole machine well under: the bulldozer's ripper mount and beam in Traffic, the self-loading mixer's axle at Normal.
**Checked:** every size and look for what touches and what hangs loose: every movement at both ends, at seven places between and random ones; every cylinder's length; the smooth check at Close-up and Normal. `tests/test_site_machines.py` (29 tests) and the frame's, pieces' and 0891f's machine tests: 497 passed on the web machine.
**Not smooth yet, seen by the check:** the shared cab frame, steering column, cylinder and beacon (steps of 6 – 9°; 0910's), and of these machines: the rigs' rope over the top wheel (15°), the grader's drawbar at Normal (4 mm).
**The independent look (22 points) and what it led to:** drivers' places that stood through the windscreen of short cabs (0891f mended the same in `earth_cabs.room_for`; roofs and open seats use it now), two black sheets (a bevel as large as its corner's radius folds a slab's ends: the plate's base, the small mixer's yoke), levers instead of a wheel on bulldozers and rigs (`Look.wheel`), the grader's pipes, names clear of seams and bars, hoses on the bulldozer's lifting cylinders. Looking between a movement's ends found two more: the self-loading mixer's shovel went through its cab (longer arms, a higher pin, no mirrors) and its steered wheels left their axle (an arm to the pin, `mixer_knuckle`).
**Smaller than the real one:** the grader's blade turns ±48° (real: all round) and goes less far up, down and over; the rigs' masts lie down to 75° / 72° with their drive on, no folding top; the trencher on wheels steers like a skid steer.
**Left out, too rare:** the large trench cutter (18 – 27 t). **Estimated** sizes say so in the page's tables.
**For others:** the shared `spindle` turns about the wheel's middle and its inner end swings free of the axle (every steered axle of 0891a's frame; `Run.shapes["spindle"]` takes a shape of one's own now); `earth_check.py hits` looks at a movement's ends and at random poses only. 0891a's cylinder tube (Normal) and beacon (Traffic, its shine) are over their budget and not smooth on every machine: 0910's. A corner radius smaller than the rounded rim folds a sheet (a black crease the smooth check does not see).
**Subagents:** three built (rollers + grader; rigs + trench cutter; concrete + power), one that built nothing looked at all of it.
