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
| **f** | Digging and loading: excavators, wheel loaders, dumpers … | Opus · High | his OK on b, a's note, p | pictures |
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

# 0891c – g – All the kinds

**Who:** one worker each · **Status:** wait for his OK on b, a's note, and p's table for the part · **Area:** own files in `machine_kinds/` and `machine_parts/`; `machine_kit.py` only by additions at the end

The way of b with `MACHINE-WAY.md`: each kind in its real size steps, two looks where one sees both (today's and an old one), everything that moves shown at both ends. **Bold = shown on 0836f1's page.** What p calls too rare is left out and named.

| Part | Kinds |
| --- | --- |
| **c** | **diesel with cab · electric three-wheel · old gas · 16 t with twin tyres** · electric four-wheel · 8 t · 25 – 50 t for steel and stone · rough ground · side loader for long loads · four-way for pipes · narrow aisle, bent in the middle · carried behind a truck · warehouse: reach truck, order picker, stacker, pallet truck driven, walked and by hand, tow tractor with trolleys, one without driver |
| **d** | **site 4 t / 17 m · compact · with turning upper part** · farm · heavy, 10 – 30 t · **people up:** scissor lift electric and rough ground, boom lift bent and straight, mast lift, spider on tracks, on a trailer |
| **e** | reach stacker · empty-container handler · terminal tractor with its trailers · forklift with a container frame on top · log and pipe handler · mobile harbour crane as a picture without a chart |
| **f** | excavator on tracks 1 – 90 t, on wheels, with long arm · wheel loader small to large · backhoe loader · skid steer on wheels and tracks · dumper bent in the middle, stiff, small site dumper on tracks and wheels |
| **g** | bulldozer · grader · rollers · paver · trench cutter · concrete pump and mixer for the site · drill rig · piling rig · generator, compressor and light tower on skids |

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
