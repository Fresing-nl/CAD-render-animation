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

**Who:** worker · **Model:** Opus · effort High · **Status:** running (25 Dec) – `claude/busy-hawking-o7mpj7`
**Starts from:** `main`; as long as 0883a is not on `main`, merge `claude/gracious-mccarthy-qlbccp` first, then `claude/confident-fermi-7seozl` (0836f1: `machines.py`, `forklifts.py`, `telehandlers.py`); queue only after 0883a
**Area:** new `core/vehicles/machine_frame.py`, `machine_space.py`, folders `machine_parts/`, `machine_kinds/`; `modular.py` only by additions at the end (0888a, 0889a add there too: merge their pushes); tests; `tasks/0891/MACHINE-API.md` (**early on `main`**, in the style of `TRUCK-API.md`)

1. **Modules:** kind and size class · body and counterweight · **drive:** diesel, gas, electric, with what each shows (bottle, battery, exhaust) · wheels: solid, air, twin, foam, tracks; two, three, four, eight; which steer (rear, front, all, bent in the middle) · guard, half cab, closed cab, driver standing or walking, no driver · **the arm:** mast (two, three, four stages, free lift, side shift), telescopic boom (2 – 7 sections), digger arm (one or two pieces, with offset), loader arms, scissor, lattice · **in front:** quick coupler + h's attachment · legs and outriggers · upper part that turns · things: lamps, beacon, mirrors, camera, extinguisher, fire guard, marks.
2. **What fits:** mast height with the height under a door, size class with wheels, counterweight and attachment; legs that need room; what does not fit is not offered, with its sentence.
3. **The arm is worked out, not drawn per pose:** height, reach, tilt as numbers; every rail, section, cylinder, chain and hose follows, exact at both ends of its travel, in every size.
4. The seven of 0836f1 come out of the frame as **starts**, sizes within 10 mm, then freely changed. `offered=False` until a look has his OK.
5. Fields, "several at once", shared parts and levels are 0883a's, used and not copied.

**Independent tester (yes, saved projects are touched):** 5,000 random machines at random poses: none crashes, nothing inside another part, chains and hoses whole, each refusal a sentence.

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
| **f** | (excavators moved to 0908, 25 Dec) · wheel loader small to large · backhoe loader · skid steer on wheels and tracks · dumper bent in the middle, stiff, small site dumper on tracks and wheels |
| **g** | bulldozer · grader · rollers · paver · trench cutter · concrete pump and mixer for the site · drill rig · piling rig · generator, compressor and light tower on skids |

# 0891h – What they carry in front, and the loads

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note · **Area:** `core/vehicles/machine_tools/`, one file each

Forks in lengths, turned, spread · fork extension · side shift and positioner · clamps for bales, paper rolls, drums · crane jib, hook, winch · work basket · buckets: digging, ditch, sorting, loader, with teeth and wear · hammer, grab, auger, plate compactor, shears, magnet · container frames 20 – 45 ft · broom, snow plough · pipe and pole grab. Quick couplers that look closed. **Loads that fit,** also the user's own part: "Put on the forks" sets it on, carriage against it, forks at the right width. Loads shared with 0884k.

# 0891i – Ready moves

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after c or f · **Area:** additions to 0884j's list of ready moves (by its brief if it is not there yet), tour, PC check, guide

Made of ordinary steps that can be changed: pick up a pallet, back off, drive, stack it · load a truck of 0883 from the side · telehandler sets a load on a floor · reach stacker takes a container from a trailer and stacks it · excavator digs and tips into a dumper, with the ground of 0861 when it is on · loader fills and tips · people platform up to a place clicked. The driver looks where he goes (0155's person). **Clip for his OK.**

# 0891j – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883l, 0883m on `main`, c and one of d – f · **Area:** rows in 0883l's use table, groups on 0883m's page, starter set, tour, PC check, guide

Uses of p as rows: kind, size, drive, mast or boom, attachment, load, colours of a fleet, wear (a warehouse is clean, a scrap yard is not), how often and where. Locks, own set-ups saved as for trucks. **Prove it** as 0883l: 5,000 random ones pass a's checks; 48 pictures on one sheet, looked at one by one. Sixteen ready machines.
