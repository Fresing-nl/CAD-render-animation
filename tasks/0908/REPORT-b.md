# 0908b – report (22 t and the walking one, round 3)

**State (28 Dec 2026):** round 3 is ready for his look: page `tasks/0908_page/b/index.html`, private: https://claude.ai/artifact/DCGJKvRg85VSTXT4jh5c4t. Branch `claude/awesome-euler-96bbmz`, `main` merged on 28 Dec (0915, 0836g are in).
After his OK: `main` once more, one `[full run]`, queue – only when 0891b is on `main`. **This session has grown very long;** everything it knows is in this report, `EXCAVATOR-WAY.md` and `tasks/layout/0908b.md`: a new one can go on from the branch.

## Round 3 (28 Dec 2026)

**22 t, right side** (looked at first: the brochures of EC220E, PC220, R 938)
1. One skin: doors, oil tank, fuel tank, tool box and counterweight in one plane, gaps 7 mm, edges 7 – 10 mm, one lower edge, one top line with two clear steps on the tank. Filler neck, drain cover, hinges, locks. In front an open step: grip plate, three brackets, a second step hung below. Left side and rear the same way.
2. Rails: every foot a plate with two bolts on a flat place; the front rail from the open step to the tank's top.
3. A choice by the new rule: `body_handrails` = handrails on the deck: both sides, right side, none (a `Field`, so the vehicle window shows it).

**The walking one, legs**
1. Lift cylinder on top, all four legs: from an ear on the turning block into the leg's back, between two cheek plates. The arm under the pin is gone, the underside closed with a wear plate.
2. Travel as before, −28 … 61°. Cylinder 0.63 – 1.02 m (1.61 ×; limit 1.8), lever 0.16 – 0.28 m. All four together lift 14 t at 294 – 306 bar over the whole travel. That is worked out, not measured on a real one; one leg with a third of the weight at rest would need about 400 bar to *lift* it.
3. Hoses start at a turning joint on the upright pin and keep 2 cm clear at every angle; nothing touches at both ends of every move.
4. **Can a stone hit the other two?** The swing cylinders lie flat beside the frame, over its bottom plate, as on the real ones in the brochures; each has a guard plate below now, 63 cm over flat ground. A small steering cylinder at the wheel is on several real ones (at the fork, behind the wheel); ours turns the wheel by a drive on the upright pin of the leg's head, 69 cm over the ground, 14 cm higher than the leg's underside. Lower than the leg there is only the wheel's fork itself, on real ones too.

**New tests**
- `tests/test_machine_fittings.py`, every machine: rail feet, steps, brackets touch what holds them (2 mm) and go through nothing (5 mm). It found 1 bracket and the mirror on the 22 t and 12 steps and brackets 7 – 11 mm deep in the frame and box on the walking one: mended.
  **On other machines, not mended:** forklift (0891b): the two step hangers hang 10 mm beside what holds them; scissor lift: two ladder rungs 8 mm beside the ladder's holder, railing posts 6 mm deep in the toe board. They stand in `KNOWN` there. The other five: nothing.
- `tests/test_walker_underneath.py`: on the flat, 20, 35 and 45°, up, down and across: no cylinder, hose or joint of a leg lower than its leg.

**Measured** (web machine, 4 cores)
- Triangles: 22 t Close-up 286,716 (limit 350,000), Normal 50,047 (60,000); walking one Close-up 349,523 – 477 under the limit, so the next detail there has to be paid for.
- Smooth surfaces, Close-up: 22 t counterweight, hood, cab, tanks, tool box, doors, deck 0, only the rubber deep in the gaps; walking one 0, one faint line on the cab's grab rail as before. Edges of 10 mm need ten steps in the round, four showed.
- Tests: fittings 10, walker underneath 8, walker look 31, excavator 22, frame 111, joints 30, joints tester 19, stand 26, tools 242, wear 5, pieces 13, loads 7, vehicles found 6 passed. `test_machine_looks.py`: 9 pass, 1 fails by 2.4 mm at the forklift's wheel arch as in rounds 1 and 2 (older state of 0891b here).

**Open:** choices still to come for excavators (0908c, d): kinds of counterweight, exhaust, lamps, cameras, tank steps, extinguisher; paint schemes and own logo by 0883k.

## Round 2 (26 Dec 2026, his answer "decent, but could get some more details")

**His list, point by point** (everything new is Close-up only)
1. Bucket: heel wear plates, blocks low on the side, beads round ribs and ears, eye with its weld, cutting edge, adapters with pins and rubber locks, rolled plate beside the ears.
2. Arm: seams, bolted hand-hole covers, grease lines from one block to the pins, lifting eyes, hose guards, hammer and rotator lines with taps and couplings.
3. Tracks: bolts on every shoe, mud holes, sprocket teeth, tensioner valve, bolted roller guards, motor cover and hoses.
4. Under: ring with bolts and seal, swivel, travel hoses, bottom plates.
5. Upper part: door rubber, locks, hinges, cooler behind the grille, caps, extinguisher, two cameras, walkway edge, battery switch, plates, own signs.
6. Cab: wiper with motor, hatch on struts with blind, lit screen, levers with buttons, belt, mat, foot rests, vents.
7. Paint: `blender/machine_wear.py` + `core/vehicles/wear.py` – six numbers with the names and values of `tasks/0921/WEAR-API.md`; at 0 nothing is left (tested). 0921b connects them to the sliders; `fr_w_…` is written only by the picture tool now, in one place.

**Measured** (web machine, 4 cores): Close-up 278,452 triangles after the slimming (291,840 on the pictures; limit 350,000), Normal 50,563 (60,000), Traffic 1,848 (6,000); no piece over its own limit. The seven main sizes as before (within 29 mm). Smooth surfaces: counterweight, hood, cab, doors, roof, tanks 0 faults at Close-up;
at Normal two spots of 3 and 10 cm on the window frame (light 7.7° off). Named: the new door rubber (hidden in the gap), welds, hose guards, tracks.
Nothing touches or hangs loose in digging, far and transport pose; the tests of 0891a and 0908a pass on these shapes (frame 111, joints 49, stand 26, tools 242, excavator 21).

**Changed in others' files, to be said to them**
- `machine_frame.py` `BUDGET`: Close-up limits raised to the owner's 350,000 (0891, table in `MACHINE-API.md`).
- `digger_arms_more.py` (0908a): his seven other arms now aim at the ears my stick and boom have; hoses start at the pipes over the boom's foot; a wide stick (long reach, demolition) narrows to its end. `test_machine_joints.py`: a pose the app itself refuses is no longer looked at for touching pieces.
- `truck_rig.suspension`: a forklift's axle is no truck axle (came up with `main`'s new suspension).

**Open, not 0908b's**
- Telescopic boom: its ring and brackets touch the tanks and the tool's hoses by 12 – 32 mm; sliding stick: collar against the hose brackets 15 mm; thumb and peel grab against tools folded in: `digger_arms_more.py`, `tilt_heads.py` (0908a / 0908c).
- `test_machine_looks.py` (forklift, 0891b): one check fails here by 2.4 mm at a wheel arch, as in round 1: this branch holds an older state of 0891b. The 9 others pass. It settles when 0891b is on `main`.

## The walking excavator, 14 t (first round)

Drawn by a helper in a worktree from `tasks/0908/WALKER-BRIEF.md`, merged, checked and slimmed here: frame, four legs, two feet, wheels with lugged tyres, body, cab with its inside, sliding arm with every hose. Files `machine_parts/walker_*.py`, pictures `tools/walker_sheet.py`, test `tests/test_walker_look.py`.
- Triangles: Close-up 346,021 (limit 350,000), Normal about 58,400 (60,000), Traffic about 4,800 (6,000). With the richer bucket and arm of round 2 it was 373,000: pins, hoses on straight stretches and the bucket's cheeks now spend less, on the 22 t too.
- Sizes: held against the table "Walking excavators" in `REF-excavators.md`. The cab is 2.765 m high (real ones 2.61 – 2.63 m).
- Smooth surfaces at Close-up: counterweight, hood, engine door and cab body 0; one faint line on a grab rail.
- Nothing touches at both ends of every move from the standing pose.

**Open, for the joints' owner (0908a)**
- The sliding stick folded in to its end (seen at -150 of -157 degrees): its cylinder runs 13 – 32 mm into the boom's eye plates. At rest and down to -130 it is free (the closing plates between the tail's cheeks are shorter now).
- Slewed to the back, the stick can go through its own rear tyre (117 mm in one random pose) and the app does not refuse it: the stick has no feel points.
- Legs set to 2.2 – 2.4 m and wheels turned or legs swung in 10 degrees: tyre and leg touch by up to 31 mm.
- No steering cylinder in the joints, so the kingpin is drawn as a turning drive.

## Round 1

**What is new:** house, counterweight, engine side, cab, tracks, cylinders, boom, stick, links, pipes and hoses, bucket and coupler, all drawn from numbers (`tasks/0908/EXCAVATOR-WAY.md` says how, `tasks/layout/0908b.md` where).

**Rounds against photos of real ones** (links on the page): three; the last by a helper that did not build it. Its ten largest differences, all mended: hoses missing at the boom's foot · the bucket's ears and beam ended bluntly · bucket sunk in the floor in the pictures · thick bar in the front window and a roof like a lid ·
few and equal hoses at the stick · black strips like tape on the bucket · loose-looking plates at the rollers · closed exhaust, plain hood · mirror too low · thin lettering.

**Measured** (web machine, 4 cores)
- Against the maker's sheet: every main size within 29 mm on the page (the test allows 32) (`tests/test_excavator_22.py`), the list is on the page.
- Triangles: Close-up 199,552 (limit 200,000), Normal 50,571 (60,000); no piece over its own limit, so none is thinned.
- Smooth surfaces (`tools/smooth_check.py`): counterweight, hood, cab roof, doors and sides 0 faults. Left and named: rubber seals of the panes, bucket edge, cylinder eyes, levers, arm rests, seat, air cleaner: rims of a few mm drawn in few steps. Uneven on purpose: grip plates, tracks, bolts, hoses.
- Nothing touches anything: boom at −45 / 0 / 30 / 55° × 3 stick × 3 bucket positions, with and without coupler and two-piece boom; every tool on it from end to end. Nothing hangs loose.

**Faults found on the way, mended**
- `kit.py` (shared): some corners of a smoothed piece had no direction at all → black spots, on the forklift too.
- With the boom fully up its hoses went through the valve cover (22 mm). A crane jib slid out did not count in the machine's stated size.

**Open**
- A boom in two pieces has no hoses to its two lower cylinders yet (they lie flat there and need another way): 0908c.
- The hammer's chisel can be folded into the boom (stick below −147°, tool below −85°): the frame checks a tool against the machine, not against its own arm (`machine_space.py`, 0908a's file).
- `test_machine_looks.py` (forklift, 0891b) fails here by 2.4 mm at one wheel arch: this branch holds an older state of 0891b; its newest passes. Taking it in now clashes with 0891h's files; it settles when both are on `main`.
- Queue only when 0891h and 0891b are on `main`.

**Who did what:** one session; one helper for the last look (findings only). Model and effort as in the brief.
