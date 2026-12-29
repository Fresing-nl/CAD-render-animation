# 0883 – Trucks you put together (0883a – m)

**Started by:** owner, 25 Dec 2026, his answer to 0836c1's six trucks · **Replaces:** 0836c1 round 2 and 0836c2
**Order:** **a** and **b** now, side by side · **e, g, h, i, j, k, l** as soon as `tasks/0883/TRUCK-API.md` (from a) is on `main` · **c, d, f** after his OK on b · **m** last
**Not:** trailers' own shapes (0884) · vans, cars, machines (0836e, f) · driving (0846, 0847) · the lifting cranes' charts (0807)

## What the owner said

> "I think the different 6 truck categories / types are OK. But still not a fan of the looks. They should look more like the real-life counterparts. And the windshield shape of some of them needs a redo. And trucks are normally very configurable: length, amount of wheels / axles, frames, trailer or built-on accessories, cranes on the back. Each should get different ones, resizable, and all kinds of configurations, and additional visual parts and paint schemes. And the parts more detailed and realistic. This should be multiple tasks. Everything should work with a truck randomizer and be logical, and let the user make their own configurations and also save them. And also different cab sizes and all."

(Spelling put right by the lead, nothing else.)

| Wish | Part |
| --- | --- |
| The six types stay; look like the real ones; windscreens again | b, c, d |
| Different cab sizes | b, c, d |
| Length, axles, wheels, frames | a (rules), e (shapes) |
| Built-on bodies, resizable | g, h, i |
| Cranes on the back | j |
| Trailers | 0884; what fits which truck: a |
| Additional visual parts | f |
| Paint schemes | k |
| Randomizer that is logical | l |
| Own configurations, saved | m, with 0836g |

## His answer to the pages of e, g, h, i, j, k, l (owner, 25 Dec 2026, evening)

| Part | He said, in short | What happens |
| --- | --- | --- |
| **e** chassis | "Looks good so far." | **OK.** Lands as it is. Its raised limits stand; 4,000 more triangles at Normal for each axle over three. Engines, hub reduction, kinds of springs, off-road: **0896** |
| **g** closed bodies | nothing turned down; wants curtain on top, a closed car box, race team, doors set freely, every option on the page | **OK as they are,** lands. The new: **0893a, b** |
| **h** open, tipping | all of them, more settings, timber by kind, size and length, more kinds | **OK as they are,** lands. The new: **0893a, c** |
| **i** special bodies | all types and more, "all of them need a lot more work to look good" | lands as a start with **`weight=0`** on all eighteen; types stay, looks are made again: **0894**; cars driven on: **0895** |
| **j** cranes | "looks decent", the folded hook can go through the arm, more sizes, small ones for vans | **mends the hook** (0897, top: every size, tool and pose, with a test), then lands. The new: **0897** |
| **k** paint | "none where I instantly think it looks bad", again in detail when the vehicles are nearly done | **OK,** lands. Round two: **0901a** |
| **l** random | "looks decent", again later | **OK,** lands after g and h (rows for i's bodies stay off until 0894). Round two: **0901b** |

Vehicles that dig, carry, empty and spray: **0898**. Lifts for garages: **0899**. Boat lifts and launching: **0900**, 0889e.
**From now on every page he gets shows every option of every choice** at least as a small picture, named as in the app (owner).

## His answer to the page of b, the two cabs (owner, 25 Dec 2026, evening): he likes both

> "I like the two. I want more configurability and accessories … Traffic, seen from 60 m, needs to be better for both. And there could possibly be one for traffic even further away. And some edges could have some clean-up to look more round / straight; in some places there are some strange bumps, rough places."

(Shortened, spelling put right by the lead.) **The look is his OK:** c, d, f, 0886 and 0896c are open by it, each with its other waits. What is to be mended: **"0883b, part 2"** below; he sees it again but it lands without waiting. Other bumpers, lamps, grilles, presets and random over them: **`tasks/0903-change-any-part.md`**. Bull bars and lights all round: **f**, made larger. Levels: **0885a**.

## What is wrong today (lead, from the 36 pictures and the code of `claude/brave-fermi-bcgoau`)

**1. A truck is one block.** Every design file writes cab, axles, tanks, boxes and fifth wheel at fixed places for one length. Another wheelbase or a fourth axle means another file. The choice `extra` holds one thing at a time. Each different truck is a mesh of its own: 4 – 8 s to make, nothing shared with its neighbour.

**2. The windscreens** (numbers from the design files, metres):

| Type | Height in the middle | What is wrong |
| --- | --- | --- |
| 1 round nose | 1.21 | 2.2 wide below but only about 1.7 between the top corners; the lower edge hangs down in the middle by 0.13: a bus or a toy |
| 2 square | 0.91 | shape right in kind; a flat pane in a flat wall |
| 3 town | 0.94 | tapers upwards, large round corners, lower edge hangs down |
| 4 site | 0.77 | a letterbox: low, with much paint above and beside it |
| 5 electric | 1.07 | as 1: about 1.6 between the top corners; the black frame has kinks |
| 6 old | 0.53 | one low slit |

**3. The rest of the cab:** wide smooth paint with hardly a joint; grilles shallow and small in a large plain face; lamps too small; the door ends as a drawn line, no door frame, no seal, no lower door part; the steps are a black hole; the back wall is a smooth pillow; mirrors are two blocks.
**4. The chassis:** nearly empty between the axles, the same wheels, mudguards, tank and rear lamps on almost all of them. The box is a plain block.
**5. 60,000 triangles for the whole truck** is used up already (59,000 – 60,000). More detail needs another way of counting, see a.

## His taste (owner, 25 Dec 2026)

**"I normally like Volvo and Scania."** So these two come first as the real ones to look at, for every type; other makes only for a size or a detail that no Volvo or Scania sheet gives. Rule 2 below stays: their proportions, screens, door lines and build, never their badge, name, grille pattern or lamp signature.

## Rules for every part

1. The house rules of `tasks/0836-vehicles-build.md` hold: sizes from real ones, three levels, lamps by 0836a, moving parts with their hinge, pictures for his OK, one `[full run]`.
2. **"Like the real one" means:** proportions, windscreen, pillars, door lines, wheel arches, steps, joints, how things are mounted. **Our own stay** badge, name, grille pattern and lamp signature. No reference picture in a repository or on a page he gets, only links.
3. **Everything is a module** and says what it needs (a). No module knows another one by name.
4. **A size is a number with a range and a step,** never a stretched mesh: a longer box gets more posts, a longer frame more cross members, a longer curtain more straps.
5. **Depth** (owner, 25 Dec): built from pieces in front of and behind each other, by the rule in `tasks/0885-simple-and-detailed-vehicles.md`; the grey picture is on every page.
6. One owner per file. `truck_kit.py` is not edited by anyone: a takes its chassis half, b its cab half into new files; the last of c and d removes it.
7. The second AI reviews after the merge. An independent tester only where a part says so.

## Who waits for what

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | The frame: a truck from modules, what fits | Opus · High | **now** | – |
| **b** | The look, proven on two cabs: round nose and building site | Opus · High | **now** | **pictures** |
| **c** | Cabs: square long distance, town | Opus · High | his OK on b | pictures |
| **d** | Cabs: electric, old with bonnet | Opus · High | his OK on b | pictures |
| **e** | Chassis, axles, wheels | Opus · High | a's note on `main` | pictures |
| **f** | Things on the truck | Opus · Medium | a's note, his OK on b | pictures |
| **g** | Bodies 1: closed | Opus · Medium | a's note | pictures |
| **h** | Bodies 2: open and tipping | Opus · Medium | a's note | pictures |
| **i** | Bodies 3: tank, mixer, special – **done, report: `tasks/0883/REPORT-i.md`** | Opus · Medium | a's note | pictures |
| **j** | Cranes on the truck | Opus · High | a's note | pictures |
| **k** | Paint schemes | Opus · Medium | a's note | pictures |
| **l** | The randomizer | Opus · Medium | a's note; lands after g and h | line-up |
| **m** | The truck page: put together, save as mine | Opus · Medium | 0836g and a on `main` | screenshots |

"a's note on `main`": the worker merges a's branch into its own first and queues only when a is on `main`.

---

# 0883a – The frame: a truck from modules, and what fits

**Who:** worker · **Model:** Opus · effort High · **Status:** built, `[full run]` green (25 Dec); queues when 0836d1 is on `main` · **Branch:** `claude/gracious-mccarthy-qlbccp`
**Starts from:** `main`, then merge `claude/brave-fermi-bcgoau` (0836c1) and `claude/dreamy-pasteur-ejw2ug` (0836d1, it changed `kit.py`, `spec.py`, `parts.py`, `far.py`)
**Area:** `core/vehicles/spec.py`, `kit.py`, `bake.py`, `far.py`, `trucks.py`, new `truck_frame.py`, `truck_space.py`, `blender/vehicles.py`, tests, `tasks/0883/TRUCK-API.md`
**Not:** `cab_kit.py`, `cabs/` (b, runs beside this) · nice shapes: plain ones that are the right size will do

**Goal:** any sensible truck can be described, checked and drawn from parts, and a second truck that shares parts with the first costs almost nothing.

**First, within the first third of the work: `TRUCK-API.md` on `main` (`[skip ci]`).** Eight parts here and 0836g wait for it. It says how to write a cab, an axle set, a thing on the frame, a body and a crane, each with one short example.

1. **The modules of a truck**, each one file found by its name, like the designs today:

   | Module | Choices |
   | --- | --- |
   | Cab | the six types × their sizes (short day, day, sleeper, high roof, extra high, crew; bonnet short / long) |
   | Axles | 4×2, 4×4, 6×2 (tag, steered tag, lifting pusher), 6×4, 6×6, 8×2, 8×4 with two steered axles, 8×4 with three at the rear, 10×4 |
   | Frame | wheelbase, rear overhang, height (low, normal, high), air or steel springs |
   | Wheels | tyre size and tread, rim style, single, twin, wide single |
   | On the frame, left and right | tanks, battery box, exhaust, air tanks, tool boxes, spare wheel, side guard, skirts |
   | Behind the cab | nothing, crane, deflectors, spare wheel, rack, exhaust stack |
   | On the frame | fifth wheel, or a body with its own length, height and doors |
   | At the rear | underrun bar, drawbar coupling, tail lift, crane, lamps |
   | On the cab | roof, front and side things, several at once |
   | Trailer | as today |

2. **Two new sorts of field:** a **number** (from, to, step, unit) and **several at once**. A page draws them without knowing trucks (0836g, m).
3. **Space, so it is logical.** Every module says how much room it takes and where: metres along the frame per side, behind the cab, on the roof, under the body, at the rear. The frame hands out places from front to back round the wheels. What does not fit is not offered, with a sentence why ("A 600 l tank needs 1.5 m; between the axles 0.9 m are free"). A change keeps the newest choice, moves or shrinks what can give way and says what went.
4. **Sizes that belong together:** the wheelbase follows the body's length, the rear overhang stays within what real ones have, the axles follow the use and the load, a heavy crane asks for a third or fourth axle. Real ranges, from makers' body-builder sheets, with links. Legal sizes as today; over them only with "Wide or long load", which brings its marks and beacons. The rule for five axles and for weights is read at the source (RDW and Directive 96/53), not from memory.
5. **Which trailer fits:** height of the fifth wheel, swing of the trailer's front round the cab, drawbar length, total length.
6. **Shared parts.** A truck is put together from shared meshes: cab, wheel, frame piece, body. To the outside nothing changes: `vehicles.add / change / spec / of_hit / set_level / rig` work as before, one vehicle is still picked, moved and painted as one thing, with parts (`parts=True`) for driving, and from points on a road.
7. **Four levels, triangles counted per module** (changed 25 Dec, owner: "simple and detailed versions"; table in `tasks/0885-simple-and-detailed-vehicles.md`). Today's `near`, `light` and `far` stay as they are for the whole truck (≤ 60,000 / 6,000 / 300); **a level `close` is added above them:** cab ≤ 120,000, wheel ≤ 10,000 (one mesh for all), frame with its things ≤ 80,000, body ≤ 80,000, whole truck ≤ 300,000. A module draws `close` once; `near` comes from it by leaving out and thinning. Here only the level itself and its place in the note; choosing it in the app and by the camera is 0885.
8. The six trucks of 0836c1 are taken apart into this frame as they are, `offered=False` until a cab has his OK. `truck_draft` and the vans still work; a project with them opens unchanged.

**Measure** (web machine): the first truck, the second one that shares its cab, 50 and 200 all different: time, project file, memory, a frame. Aim: a new combination of known modules within 0.5 s, 50 different ones within 60 s; say what was reached.
**Independent tester (yes, saved projects are touched):** 10,000 random texts of choices: none crashes, none has two things in one place, each refusal is a sentence; older texts read as before.
**Queue** when 0836d1 is on `main` (the owner took all twenty trailers on 25 Dec, so none has to come out). Trailers get the same frame in 0884a: keep what is true for every vehicle (fields, space, shared parts, levels) apart from what is true for trucks only.

## Report 0883a (25 Dec 2026)

**What there is now.** A truck is put together from modules: 6 cabs, 11 axle sets, things on the frame, bodies, cranes, wheels, each found by its file. A change keeps the newest choice; what
no longer fits moves, shrinks or goes, and each of those is said in a sentence. What does not fit is refused with a sentence and is not offered. In Blender every module is one shared shape;
a truck is a few points that carry them. `vehicles.add / change / of_hit / set_level / rig` work as before, also `parts=True`. Nothing is on offer yet (`offered=False`): the shapes are plain on
purpose, b – l draw the real ones. What they need is in `tasks/0883/TRUCK-API.md` (its five examples are run by a test).

**Four levels.** `close` is there for every module but the six first cabs (they have none, `close=False`), with its limits; nothing asks for it yet (0885).

**Measured** (web machine, 4 cores, no graphics card; Blender as a Python module):

| | |
| --- | --- |
| First truck, nothing on the disk yet | 6.2 s; its shapes are kept on the disk, then 1.9 s at the first start and 0.1 s after |
| Second truck with the same cab | 0.25 s |
| A new combination of known modules | 0.05 s (median of 29, at most 0.07) – aim 0.5 |
| 50 all different, from nothing | 44 s – aim 60; 16 MB project, +0.46 GB memory, 6.5 ms per frame |
| 200 all different, from nothing | 83 s; 29 MB, +0.96 GB, 56 ms per frame (809 shared shapes; the frame time is the real lights' drivers) |
| One more truck among 100 | 0.02 s, a change 0.1 s. Before it 17 s among 200: every lamp's light in the scene was made again (`lamps.refresh`, now only the new truck's) |
| Triangles, whole truck | 41,000 – 51,000 Normal, 3,800 – 5,400 Traffic, at most 300 Far |

**Rules read at their source.** Directive 96/53/EC, Annex I (18, 26 or 25, 32 t; 5 t per metre; a trailer's front swings 2.04 m); five axles: RDW, "Overzicht maten en gewichten in Nederland",
version 2025-01 (50 t for one truck, limited by its axle loads; the 10 x 4's own 43 t is lower). In the Netherlands a truck on two to four axles may weigh more than the directive's numbers, too; the
directive's are used, they hold everywhere in the EU. Wheelbases, own weights and frame lengths: Volvo's model sheets; cranes: Palfinger's product pages.

**The independent tester** (a subagent that had not seen the code: 13,000 random texts, 2,550 random trucks measured on their drawn shapes, 78,000 "does this fit?" questions, 9,000 changes, 3,000 older
texts against `main`, 58 trucks in Blender) found what my own tests had not, and it is mended, each with a test:

- a change crashed on a text with a value of the wrong kind; two such texts crashed the reading (that one was older);
- about a dozen pairs of things stood in each other: the roof deflector in the box, a rack before the deflectors, the site cab's rear beam in the body, the tail lift's arms, a second steered axle under the old cab …;
- 1,006 of the answers "does not fit" were wrong: the usual tank fills its side and then left no room. A list to add to is now `V.listed`, not `V.value` (in the note);
- a height or crane size that went along with a body was not said; some sentences read badly ("-0.87 m behind the last axle");
- a company's logo: with the driver's door open both lay on the right. Now that side has none while the door is open (the van and the drafts too);
- 6 x 4 with wide single tyres and steel springs was given 26 t; the directive says 25;
- a truck text without a design (none was ever saved by the app) read as a new truck; it is the old draft again.

After it, on new random numbers: 3,000 broken texts and 18,000 changes without a crash, 86,780 questions without one wrong answer, 2,207 trucks with three small overlaps left (3 cm), mended too.

**Found by the new tests and fixed on the way:** the tipper's canopy stood in the cab, the crane's support legs in the tank, the raised air intake in the body; low beams of three first cabs 5 – 15 mm too far
from the side behind a 2.55 m body; one far shape with 304 triangles; a truck made after a module got a better shape was given the old one.

**Open.** A vehicle added in a second scene shows in the first as well: both use one collection "FR Vehicles" (older than this task; for the lead). In Close-up of the plain first cabs an axle's
air springs reach a little into the cab's floor, a bull bar and marker boards stand 4 – 9 cm before it: b – f draw those. "Yes" to a permit does not go with a roof deflector (the beacons need its place): 0883f. The six first cabs are a little over a cab's own limits (up to 27,400 Normal, 3,430 Traffic); the whole truck keeps its limits, and b – d replace them. `truck_kit.py` is untouched.
The kinds of truck cannot tell a choice picked by hand from the same one that was there by itself: another cab then brings its own.

**Tests.** 97 for the frame, 9 for the parts in Blender, 7 for the note, and the vehicle, trailer, lamp and format tests that were there. **Runs:** one `[full run]`, green at the first try (51809257946: 180 jobs, 31 min).
It holds 0836d1's finished branch. Its What's new is `changes/0883a.md`. **Model:** Opus · High, right for this one.


# 0883b – The look, proven on two cabs

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Starts from:** `main` + `claude/brave-fermi-bcgoau`
**Area:** new `core/vehicles/cab_kit.py`, `core/vehicles/cabs/long_round.py`, `cabs/site.py`, `tasks/0883/REF-cabs.md`, `tasks/0883_page/b/`
**Where it runs:** where pictures can be looked at (as 0836c1)

**Goal:** two cabs, type **1 (long distance, round nose)** and type **4 (building site)**, that he takes for real ones from 5 metres. He was not happy with the look twice (0836b, 0836c1). So the look is settled on two, one round and one angular, before the other four are made.

1. **Look first, build second.** Per type two or three real trucks of today, with the makers' front and side drawings and photos from the same corners as our cameras (`tasks/0826/FROM-PICTURES.md`: scale from the wheelbase, a camera fitted to each photo). **Volvo and Scania first (his taste):** for 1 the Volvo FH Aero and Scania S; for 4 the Volvo FMX and Scania's XT building-site cabs (G, R). `REF-cabs.md` holds sizes and links.
2. **The windscreen is measured, not judged:** lower edge, height in the middle and near the pillar, width at the top and bottom, corner radius, how far it bends round the corner, slope, width of the pillar seen from the front. Table real / ours / difference; within 30 mm. The same for the side window, door outline, wheel arch, bumper, lamp places and the outline from front and side.
3. **What makes it real close by:** screen in a black printed border with a rubber edge, wipers that lie on it, a bent pane with the right reflection; door with frame, seal, handle in its recess, lower part down to the steps; panel joints of even width with a dark depth; grille with a second layer behind it; lamps as large as real ones with housing, lens and reflector; steps with grip plate and light; mirrors with housing, glass and hinge; wind deflectors at the corners; roof with gutter, hatch, marker lamps; back wall with ribs, window or engine tunnel, dampers and lock of the tilting cab; inside: dashboard, seats, wheel, curtains, bunk.
4. **Cab sizes from one body:** type 1 sleeper, high, extra high; type 4 short day, day, sleeper low. Made by the shape's own rows of numbers, not by scaling: doors, screen and lamps stay as they are.
5. **The seam to the chassis** (fixed here, so a and b can run side by side): front axle's middle at x = 0, road z = 0. The cab owns everything ahead of its back wall and above the frame, with bumper, front wheel arches and steps. Frame, front axle and wheels are a's. The cab says: back wall x, underside z, roof height, and its **mount points** (roof front, roof rear, over the screen, bumper, grille, door side, back wall) as place + direction, for f.
6. **Compare and repeat, at least three rounds:** ours and the real one from the same camera side by side on the work machine; write the ten largest differences, mend them, again. The last round is done by a subagent that did not build it: it gets the two pictures and names what gives ours away. Its list stands in the report.
7. Level `close` ≤ 120,000 triangles a cab; from it `near` (about 25,000) and `light` (about 2,500) for traffic, same outline (0885's table). The page shows the cab at each from the distance it is meant for.

**Owner, 25 Dec, on the first pictures of the blue cab (15:2x): more depth, as the Volvo has; and the cab's suspension.** The depth rule in `tasks/0885-simple-and-detailed-vehicles.md` is now the first thing his OK hangs on. For this cab:
- **More than one shell.** The front below the screen is one `Shell` today. Make it from the pieces in rule 1, each with its own surface in front of or behind the next. What `Shell` cuts well (panes, doors, recesses) stays.
- **Seen in the pictures, to mend:** the creases on door and side break up into dark dashes · the paint reflects in waves, so the surface is not even · the handle is a bar stuck on flat paint · the lower vents and the flap are only cut in · the roof goes over into the front without visor, deflectors or a joint · the mirrors are plain blocks · large plain paint between screen and grille.
- **The cab stands on springs (new, yours: everything above the frame).** Four points: front mounts with the tilting hinge, anti-roll bar and springs; rear cross member with air bellows or coil springs, dampers and the two cab locks; the tilt cylinder; hoses and cables in a loop from frame to cab. Long distance: air or coil on four points; building site: as its real one has. The gap between cab, frame and wheel housing is open and one sees the springs in it from the side and from behind.
- **Ready to move:** the cab is one part with its pivot and travel written down (up and down, nodding, leaning, and tilting forward for the engine), springs and dampers named so they can follow. The movement itself is 0886.
- Pictures for his OK: the grey one of rule 5 for both types, one from behind and below at the cab's springs, one with the cab tilted. Do not go on to the second cab before the first one passes rule 5 in your own comparison.

**Then stop: "WAITING FOR YOU:"** page `tasks/0883_page/b/index.html`: both types, before and after, front corner, front, side, rear corner, close at the door and at the lamp, every cab size, by day and at dusk; links to the real ones beside them; a tick, a remark, a Copy bar. For the page the cab stands on 0836c1's chassis.
**Hand-over for c and d:** `tasks/0883/CAB-WAY.md`, one page: how to go from drawing to cab, what fooled the eye, the tools.

## Report 0883b (25 Dec 2026, up to the picture page; not yet merged)

**Made:** two cabs, type 1 (sleeper, high, extra high) and type 4 (short day, day, sleeper low), and the kit they are made with (`cab_kit.py`). Below the screen each front is separate blocks that stand before and behind each other. Each cab stands on four springs with dampers, hinge, roll bar, tilt cylinder, locks and hoses. It is one part with its pivot and travel written down, for 0886. `CAB-WAY.md` is the hand-over for c and d. The page: `tasks/0883_page/b/index.html`.

**Measured** (`tools/cab_measure.py`, against the makers' drawings; web machine):
- Sizes: all 35 within 30 mm (largest: wheel arch of type 4, −30). Triangles: `close` under 120,000, `near` at most 25,000, `light` at most 2,500.
- Steps between the pieces: 14 of 22 in the range read from the pictures, 8 outside it by 2 – 15 mm: hatch over bumper 38 (drawing 25), lower grille of type 1 behind its frame 115 (40 – 100), lip 44 (20 – 40), panes 19 and 20 (8 – 14), guard bars 72 (50 – 70), site wheel arch 37 (40 – 50), site hatch before the band 47 (25 – 40). The table on the page has them all.
- Tests: `tests/test_vehicle_cabs.py`, 21 green on the web machine. New: at rest, at every end of the travel and at three tilting angles the large pieces of the cab go through nothing of bumper, lamps and steps.

**Compared:** three rounds. The last by a subagent that had not built it (the one subagent of this task). Its list, all mended afterwards:
- *Type 1:* the hatch like a pillow, 37 mm slot to the door · corner vane only a line on paint · hatch corner lumpy, creases from nowhere · hatch over the bumper the wrong way round · daylight between cab and side fairing · the bottom of the side muddled · bare back wall · mirrors on plumbing · lamp a black hole with two balls · wheel arch stops in mid-air · door handle longer than its bowl · roof fairing one thin sheet, open at the sides · roof lamps like loose tiles.
- *Type 4:* too soft · lamp a small square in a plain panel · bumper a receding chin · black door trim does not fit · black peg on the bumper corner · short day: headrests through the back wall · bare back wall · steps two loose bars · fog lamps like ping-pong balls · skid plate and tow eye like toys · sun visor and band one black cap. *Both:* no steering wheel to be seen through the screen.
- *By numbers:* door, front wall and roll bar went through bumper parts when tilted or fully down.

After that round I looked at the mended cabs myself; no second outsider did.

**Open:**
- How far the cab moves is an assumption (type 1: 20 mm down, 50 up; type 4: 22 and 40; about 1° nodding and leaning; tilt 60° and 55°): no source was found.
- The chassis under it is still 0836c1's; the brackets for springs and tilt cylinder are e's.
- Wheels steered to full lock were not checked against bumper and steps.
- After his OK: `changes/0883b.md`, `[full run]`, the merge train.

**Model · effort:** Opus · High, right for this: the shape work needed it.

# 0883b, part 2 – Mend, then land (same session, branch `claude/jolly-lovelace-vwrc7h`)

1. **Edges and rough places, both cabs, all sizes, Close-up and Normal.** Find them all, not only these: render grey and with a striped sky (the stripes must run on without a kink) all round from 1.5 m, list every place, mend, same pictures again. The lead sees in the page's pictures: *long distance* – the fold from hatch corner to grille ends in a dent; the corner vane stands off the body like a loose sheet, its lower edge does not meet the hatch; light bits show through the slot between hatch and bumper; the lower door reflects in waves · *site* – the upper edge of the hatch waves left and right of the badge; the slot between hatch and bumper is uneven, with a lump in the middle. Straight things straight, round things in one even curve; slots of even width.
2. **Traffic, new limit: 6,500 triangles a cab** (was 2,500; table in 0885). By outline, not by number: nowhere more than 10 mm off Normal's outline, no hole, no spike, no bent edge. Seen now: the side deflector of the long-distance cab is a split spike with daylight behind it; roof, wheel arch, grille and lamp corners are bent; both side window outlines have lost corners; the site cab's wheel arches are angular.
3. **Traffic, further away: 900 triangles a cab,** nowhere more than 27 mm off (0885's fifth level `distant`; until 0885a has it in the frame, as a level of `cab_kit`). Far as it is.
4. **Pictures from 25, 60, 70 and 150 m,** at the size a film shows them, and the same from close by; before and after.
5. **Into the frame:** merge 0883e's branch (`claude/nice-davinci-nob6wi`, holds 0883a); both cabs as `MODULE = Cab(…)` by `TRUCK-API.md`, on e's chassis; steered wheels checked against bumper and steps. `CAB-WAY.md` gets what was learned on edges and on Traffic: c and d work by it.
6. `[full run]` green → report, the page brought up to date in `tasks/0883_page/b/`, queue when 0883a and 0883e are on `main`. **No second OK needed;** what he still finds goes into 0903b.

## Report 0883b, part 2 (25 Dec 2026)

**Page:** `tasks/0883_page/b/index.html`: edges before and now, Traffic before and now at the size of a film, every cab size and door choice named as in the app, six whole trucks on e's chassis. It asks for no OK.

**1. Edges.** Both cabs looked at all round from 1.5 m, grey and under a striped sky, at Close-up and Normal. Mended: the dent at the end of the hatch fold, the corner vane (closed, meets the hatch), light through the slot over the bumper, waves in the doors, the hatch edge beside the badge, the uneven slot of the site cab. Most rough places at Normal came from the thinning, not the drawing: it is now thinned by how far a shape is really off, not by a share of its triangles.

**2 – 3. From far away** (`tools/cab_outline.py`, ten sides, against Normal):

| | Triangles | Outline off by | Asked |
| --- | --- | --- | --- |
| Normal | 24,680 – 24,973 | – | 25,000 |
| Traffic | 6,261 – 6,489 | mostly 12 – 20 mm, at worst 31 | 6,500 · 10 mm |
| Traffic, further away | 774 – 890 | mostly 45 – 75 mm, at worst 105 | 900 · 27 mm |

**The two distances asked are not reached.** What is off most is small, dark or left out: mirror arms, step box, lamp bars, handle pocket, a strip at the foot of the wheel arch. Beside Normal at 70 m the doors, windows, front and paint look the same to me; the pictures are on the page. Reaching 27 mm needs about 1,400 – 1,500 triangles (estimate from the ladder of versions).

**5. In the frame.** `MODULE = Cab(…)` for both; six trucks (tractor, box, tipper, flat bed with crane, 8x4) come out of the frame without a problem. Steered wheels, 50° each way, two tyre sizes each: bumper, steps and linings stay free. Only with the wheel 5 cm up as well does it touch the wheel house (up to 31 mm), and on the short day cab with 385/65 tyres the rear spring's seat (7 mm).

**Changed in others' files** (small, named in `TRUCK-API.md`): `kit.py` `Model.made` · `modular.py` leaves such a model alone · `truck_frame.py` Traffic budget of a cab 6,500, `Seam.behind`, `free`, `longer` · `truck_space.py`, `spec.py` a longer nose by article 9a · `chassis/behind_cab.py` no second deflectors or intake · `tests/test_truck_frame.py`.

**For the next ones**
- **0885a** changed `modular.py` and `truck_frame.py` too: whoever lands second settles those two and `tests/test_truck_frame.py`. The cabs bring `distant` themselves; the frame has to ask for it.
- **0903b:** the sleeper of the round nose has no `roof_rear` mount (its own deflector stands there): beacons, horns, spoiler are refused.
- **0883e:** the wheels of Traffic have twelve corners and a flat hub; from 25 m that shows more than the cab.
- A cab takes 9 – 12 s the first time at each level (Traffic was 2.4 s), then it comes from the disk.

**Tests:** 54 in three files (limits, outline, panes, steered wheels, springs, tilt); the truck and vehicle files green on the web machine. **Runs:** two full runs. 51856056568 (9bd50c3e) green, 34 min. Its shape for further away was not good enough at 70 m (bent window corners), so that was made anew and needed a second: 51862253615 (0bc7f660), green after one re-run of four jobs that had nothing to do with the cabs (two hung in GitHub's fetch, `lessoni`, `test_library_keep::test_mine_has_the_two_folders`: seen red for the first time, 31 of 31 here). No subagent; nobody but me has looked at part 2.

**Model · effort:** Opus · High, right for this.

# 0883c – Cabs: square long distance, town and region · 0883d – Cabs: electric, old with a bonnet

**Who:** worker each · **Model:** Opus · effort High · **Status:** his OK on b is there (25 Dec); can start (26 Dec; from where: the rows in `TASKS.md`), with 0903a's note `tasks/0903/PARTS-API.md`
**With slots from the start:** the front, lamps, grilles, mirrors and visor are parts by that note, at least two choices for bumper, headlamps and grille per cab. Traffic and Distant traffic by 0883b part 2, points 2 and 3.
**Area:** c `cabs/long_square.py`, `cabs/town.py` · d `cabs/electric.py`, `cabs/old_bonnet.py`; `cab_kit.py` only by additions at the end

The same way, points 1 – 7 of b, with `CAB-WAY.md`.

| Type | Look at, for example | Sizes |
| --- | --- | --- |
| 2 square long distance, 10 – 20 years old | Volvo FH (first shapes), Scania 4 series / R | day, sleeper, high |
| 3 town and region | Volvo FL, Scania P | day, long day, sleeper, crew with four doors |
| 5 electric | Volvo FM Electric, Scania's battery-electric R / S, Scania L (low entry) | low entry, day, sleeper, high |
| 6 old with a bonnet | Volvo N, Scania-Vabis and Scania with a bonnet | day, sleeper; bonnet short, long |

Type 6: flat screens, often in two halves with a middle bar, and its body is much narrower than its wings.

## Report 0883c (26 Dec 2026)

**Page:** https://claude.ai/artifact/Gy2d2syhGH9fYvi6M6KLkV (the same as `tasks/0883_page/c/index.html`): before and now, both cabs in every size, every choice as named in the app, close-ups, day and dusk, grey, doors and lid open, tilted, from below; links to real ones. A look is welcome, it holds nothing up.

**Made:** `long_square` (day, sleeper, high) and `town` (day, long day, sleeper, crew with four doors), the way of 0883b, with 0903a's slots. Parts that fit both cabs: 3 bumpers, 2 headlamps, 3 grilles, 2 mirrors, 2 sun visors. `cab_kit.py` only has additions at its end.
Three small mends in other tasks' files: `slots.py` (slices were thinned twice far away), `bodies/fifth_wheel.py` (the hose panel hung in the air behind every cab: it stands on two stays now), `tools/cab_sheet.py` (dusk, single cameras, choices).

**Measured** (`tools/cab_measure.py`, web machine): sizes within 30 mm of the makers' drawings. Triangles, the most of all sizes with everything that opens apart (square · town · limit): close 118,325 · 114,900 · 120,000; near 24,860 · 24,980 · 25,000; light 6,400 · 6,500 · 6,500; distant 890 · 890 · 900. Another part in a slot can add some on top.

**Compared:** three rounds, the last by a subagent that had not built them (the one subagent). Its list, and what became of it:
- *Mended, both cabs:* doorway closed by a black wall · door lining one flat sheet · no grab handles · wheel arch in pieces that do not meet · badge and hose panel float in the air · behind the front lid only a slab, the corners went up with it · air stack ends in nothing · bumper laid over the steps ·
  round and square lamps empty from the far side · visor feet through the visor · dash not to be seen through the screen.
- *Mended, one cab:* square: roof spoiler with a spike, over the roof hatch · red sliver at the arch · a tread more in the doorway. Town: side lamp across the rear door · strip of green inside the screen · line of green under the door trim · mirror's indicator stuck out.
- *Left:* the thick black corner post beside the square cab's screen · the painted mirror shows flat facets close by · lamps on the visor stand on it instead of in it · the crew cab's rear door has only the box's own step · the splitter's lip ends in a small peg at the steps · no rear window in the day cabs.

After that round I looked at the mended places myself; no second outsider did.

**Tests:** new `tests/test_cabs_0883c.py`; the vehicle, cab, slot and frame tests green on the web machine with `main` merged. GitHub: one `[full run]`, green (51889223118, f588bf02, 166 jobs, 40 minutes). Before it one push without the words ran in full too, because the bases changed shared files; it showed that 0903a's independent test needed cabs with slots. `TARGET_MIN` 7, the same line as 0908a's: a full run had more jobs than the rule allows.

**For 0903b** (it changes the same test): `tests/test_slots_random.py`, 0903a's independent test, now tries its parts on these two cabs, because 0883b's cabs have no slots until 0903b. No cab offers a place for a bumper with lamp openings of its own; that lamp check comes back with the first cab that does.

**Queue:** when 0883b and 0903a are on `main` (they wait for 0883a, 0883e, 0887a): `git fetch`, merge `main`, `python3 tools/merge_train.py --queue --task 0883c`. If the merge brings other code, push it first and wait for its run.

**Open:**
- 0883b's two cabs still have the black wall in the doorway: one call of `doorways` each, for 0903b.
- How far these cabs move on their springs and tilt is an assumption, as in b.

**Model · effort:** Opus · High, right for this.

## Report 0883d (26 Dec 2026): the electric cab, the old one with a bonnet

**Page:** `tasks/0883_page/d/index.html` (his copy: https://claude.ai/artifact/CvRJYnZ3Si2Jm57WxBHwXq): both cabs from every side, close by, grey, striped sky, dusk, six whole trucks, every size and every part one can choose with its name from the app, from 25 to 150 m, cut through, measured. It asks for no OK (his OK of 25 Dec counts).

**What there is**

| | Electric (type 5) | Old, with a bonnet (type 6) |
| --- | --- | --- |
| Sizes | day, sleeper, high roof, low entry | day, sleeper; bonnet long or short |
| Opens | doors, front hatch; tilts | doors, bonnet with the engine under it; does not tilt |
| Can be changed | bumper, lower grille, headlamps, front hatch, upper grille, sun visor, mirrors, steps, wheel arch edges, side markers | bumper, headlamps, grille, sun visor, mirrors, steps, side markers |
| Own new kinds | bumper 3, headlamps 2, upper grille 3, lower grille 1, visor 2, mirrors 1, wheel arch 1 | bumper 2, headlamps 2, grille 2, visor 1, mirrors 1 |

**Measured** (`tools/cab_measure.py`, sources in `REF-cabs.md`): every size within 30 mm of the real one, but one. The old cab's headlamps stand 58 mm lower on purpose: the app keeps every dipped lamp under the 1.20 m of UN R48, and the real one is older than that rule (the test names it).
The electric cab was read off Volvo's drawings (± 10 mm). **For the old one no maker's drawing was found:** its sizes come from two photographs brought together (± 30 – 100 mm). How long its sleeper is and how short the short bonnet is, is our own choice.

**Triangles and outline** (`tools/cab_outline.py`, against Normal)

| | Close-up | Normal | Traffic (outline off by) | Further away (outline off by) |
| --- | --- | --- | --- | --- |
| Asked | 120,000 | 25,000 | 6,500 (10 mm) | 900 (27 mm) |
| Electric, day | 79,751 | 24,763 | 6,425 (at worst 30 mm) | 883 (108 mm) |
| Electric, sleeper | 87,491 | 24,578 | 6,499 (30) | 883 (108) |
| Electric, high roof | 88,993 | 24,665 | 6,225 (30) | 874 (67) |
| Electric, low entry | 85,672 | 24,968 | 6,450 (42) | 828 (69) |
| Old, day | 109,018 | 24,811 | 6,447 (30) | 843 (90) |
| Old, sleeper | 110,527 | 24,566 | 6,264 (30) | 885 (90) |

As in 0883b the two distances asked (10 and 27 mm) are not reached; what is off is mirror arms, wipers and steps.

**Smooth surfaces** (`smooth_check.py` of 0891b, Close-up): electric 287 places, old 118; the two cabs he said OK to have 326 and 298 with the same tool. Nearly all are the rounded edges of a cut, as there. A crease in the electric windscreen and ripples in the old bonnet's side were found by eye and are gone.

**The independent look** (a subagent that did not build them, about 60 pictures and rays into the shape; its 15 points):

| # | Found | Now |
| --- | --- | --- |
| 1 | Open door: a black wall behind it | one looks in (`cab_kit.doorway`, both cabs) |
| 2 | Electric: open slot beside the lamp corner | closed: the corner runs on round the cab |
| 3 | Black splinters at the door's corner | gone (a seal and a shield stood through the skin) |
| 4 | Open door is a bare board inside | arm rest, pull, pocket, speaker; the split end of the chrome strip is whole |
| 5 | Board with the trailer's plugs floats when the cab tilts | stands on a hoop on the frame |
| 6 | No face of its own at night | the long line in the lamp is the position lamp. The line under the screen stays unlit: it is higher than the law allows for one |
| 6 | Dusk pictures had their lamps off | mended in `cab_sheet.py` (0883b's dusk pictures had it too) |
| 7 | Old: a toy engine | six cylinders with pump, pipes, exhaust, filter, tank and hose (four with the short bonnet) |
| 8 | Old: a hole between nose, wings and bumper | a panel closes it, the bumper's ends are closed |
| 9 | Electric: the arch edge ends blunt; wavy on the low entry | runs down to the arch's foot; stands clear of the skin; the amber lamp moved |
| 10 | Lamp cut-out runs into a joint; low entry: light bar across a lens | both have room |
| 11 | From far away the wheels show twelve corners | **not mine:** 0883e's wheels (0883b said it too) |
| 12 | Electric: a dead white face | dark upper grille, covers over the tow eyes, the brakes' sensor |
| 13 | Old: the way in stands loose | one pressed panel from the wing to under the door |
| 14 | Old: modern parts | chrome mirrors, painted roof lid, bright wiper arms, the plate on the bumper. The blue strip on the plate is the frame's |
| 15 | Facets at the old wing's edge | twice as many points. The coiled hoses behind the cab are 0883e's |

**For the others**
- **0883b, 0903b:** the same black wall stands behind the open doors of the round nose and the site cab; one line in each after `c.inside(…)` mends it: `doorway(c, s, x, arm, pocket)`.
- **0903b:** `tests/test_slots.py` and `tests/test_slots_random.py` spoke of `truck_long_round` and `truck_site`, which have no slots on this branch; they now use these two cabs. Whoever lands second keeps both. My parts are `nose_…` and `old_…` in `closed_nose.py`, `bonnet_front.py`, drawn with `_front.py`; I changed `_plain.py` a little (steel bumpers as a channel).
- **0903a:** `slots.py`: a slice keeps what the type says about its thinning (`made=`), else Traffic was thinned twice.
- **0883e, day cabs:** a cab that ends over the wheel has its springs behind its back wall, so the plugs' board stands about 30 cm behind it.
- `truck_kit.py` stays: 0883c's two old cabs and `chassis/_kit.py` still use it. **0883c is the last.**

**Tests:** `test_vehicle_cabs*.py` measure, open, tilt, steer and thin both cabs in every size (the low entry has its own table), `test_slots*.py` put their parts on. **Runs:** three on GitHub. 51877205751 (work in progress; it ran everything because 0883b's and 0903a's shared files are in the branch) found the lamp's height, a seat and two van cases. 51884023102 (`[full run]`) was green but for one check: the run had 180 jobs, 178 fit. `main` alone stood at 178, so the next task with tests would have met it too: `ci_layout.TARGET_MIN` is 7.0 now (was 6.5; 164 jobs, the planned length of a run the same, 9.6 min). 51889076749 (`[full run]`, b3b89860): **green**, 172 jobs, 38 min.

**Model · effort:** Opus · High, right for this.

# 0883e – Chassis, axles, wheels

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note
**Area:** `core/vehicles/chassis/` (one file per axle set and part), `wheels.py`

Every axle set and frame size of a, drawn as real ones are built: channel frame with cross members, bolts and holes, that follows wheelbase and overhang; leaf springs or air bellows with arms and dampers; axle housings, hubs, propeller shaft; brake cylinders, pipes and cables along the frame. Lifting axle up and down, steered axles turn. Tanks from 200 to 1,000 l in aluminium, steel and plastic; AdBlue, battery and air tanks; battery packs and hydrogen or gas bottles for type 5; exhaust low or upright; spare wheel carriers; side guards that follow the free length; mudguards in three makes. Tyres for road, site and winter; six rims (steel, polished, painted, covers), hub caps, nut pointers. The fifth wheel with its jaw, plate and slide; drawbar couplings, high and low. The brackets on the frame that carry the cab's springs, dampers and tilt cylinder (their upper half is b's).
Every moving part is one 0847's rig can use (`tasks/0847/RIG-API.md`). Pictures: one frame at three lengths, every axle set from the side, one from below.

## Report 0883e (25 Dec 2026) – done; the owner's OK 25 Dec ("looks good so far")

**There now:** frame, every axle set of a, wheels, tanks and all that hangs on the frame, drawn piece by piece at Close-up and Normal, simpler for Traffic. Pictures: `tasks/0883_page/e/index.html` (tick, remark, Copy bar; links to the
real ones; the measured steps in depth). Sizes and sources: `tasks/0883/REF-chassis.md`. Where what is: `tasks/layout/0883e.md`.

- **Frame:** C rails 270 x 80 x 8 mm that follow wheelbase and overhang, holes, bolts, cross members, pipes and cables, engine and gearbox (or the electric motor), steering gear, the cab's bearings.
- **Axles:** steered, driven, tag and pusher axle; bellows or leaves with arms, stays, dampers, stabiliser, brake cylinders; lifting axle down or 80 mm up. Three makes of mudguards.
- **Wheels:** road, site, winter tyre; six rims; nut caps, nut pointers. **Tanks** 150 – 1,000 l: aluminium, round, steel box, plastic. Battery box, AdBlue, tool box, exhaust low or upright, air tanks, spare wheel carriers,
  battery packs, gas and hydrogen bottles, side guards, skirts, chocks, lamps, underrun bar, couplings high and low. Fifth wheel fixed or on a slide.
- **For the vehicle rig:** an axle's moving parts are nodes of their own; `core/vehicles/truck_rig.py` writes the rig's text for them, tested in the scene.

**Changed in 0883a's files (small, only added to; for a's worker and the lead):** `truck_frame.py` (new facts, `Thing.around` and `shuts`: the side guard fills only what is free, rim "painted", tyre "winter", the fields `hubs`, `guards`, `lift_axle`, the limits below), `truck_space.py` (lift, shaft, facts per
piece), `modular.py` + `assembly.py` (`Piece.prefix`), `kit.py` + `bake.py` (`Axle.up`), `looks.py` ("mark_blue"), `blender/vehicles.py` `rig()`, `tests/test_truck_frame.py`, `tasks/0883/TRUCK-API.md`. `chassis/base.py` is gone.

**Limits raised – more than a planned:** wheel 15,000 Close-up / 3,100 Normal, axle 25,000 / 3,300, frame 30,000 / 2,700, a thing 1,800 Normal. The whole truck's 60,000 at Normal holds up to three axles; with four or five the test allows
4,000 more an axle (8x4 with crane: about 64,000). Accepted with his OK.

**Checked** (on the 4-core web machine): `test_truck_chassis.py` (30, new: no rod ends in the air, nothing floats, lengths, litres, lifted axle, side guard, the page), `test_truck_frame.py` (81), `test_truck_pieces.py`, `test_truck_note.py`, `test_vehicles_core.py`, `test_vehicles.py`, `test_vehicle_rig.py`, `test_vehicle_sheet.py`, `test_compat_fields.py`: green, again after 0883a's finished branch and `main` were merged in (with the tests 0883a's independent tester added).

**Open:** engines, hub reduction, kinds of springs and off-road trucks are 0896's. The fifth wheel's plate does not rock yet; springs and bellows do not change length with the load, only the rig moves the axle; sizes of brakes, dampers and couplings are by eye from photographs; the tail lift is 0883g's.
**Model:** Opus · High; right for the shapes and the tie to the vehicle rig. No subagents. **Runs on GitHub:** 51806769794 and 51810732480 (work in progress; full because shared files changed): two of this task's own tests red in the first, both mended; in each one job hung while GitHub fetched the repository. The one `[full run]`, 51824398658: green (28.8 min). Queued when 0883a is on `main`.

# 0883f – Things on the truck

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (a's note and his OK on b are there)
**Starts from:** `main`, then merge `claude/nice-davinci-nob6wi` (0883e, holds 0883a) and `claude/jolly-lovelace-vwrc7h` (b's cabs, for the pictures; merge its part 2 when it is there); queues when 0883b is on `main`
**Area:** `core/vehicles/extras/`

**Owner, 25 Dec: "different bumper types, bull bars, headlights, lights around the truck, able to change many kinds of parts".** Bumpers, headlamps and grilles are 0903; **the rest is here, and it is what he asks for most:**
- **Bull bars and guards, at least eight:** low tube under the bumper, tube with lamps, two- and three-tube bar, full front guard, moose guard for the north, building-site beam, plough plate, stone guard before screen and lamps; polished, black, body colour; each with 0, 2, 4 or 6 lamps.
- **Lights all round, each a choice:** roof bar in three heights with round, square or LED lamps · row in the visor · grille and bumper lamps · marker rows along roof, cab side, skirts and frame · step and door lights · lights in the wheel arches and under the skirts · work lamps rear, sides and behind the cab · beacons, long amber bars, flashing lamps in the grille · lit name board · reversing lamps. They shine (0836a); what R48 does not allow on the road is offered as "show" and said in its sentence.
- Each choice as a picture on the page, plus eight whole trucks that show them together, by day and at dusk.

The list as written before:

Many at once, each on a mount point of the cab or a place on the frame: light bars on roof, grille and bumper (they shine: 0836a) · beacons, long amber bars · sun visors, three shapes · horns · roof and side deflectors · bull bar, stone guard, plough plate · camera mirrors · name board, lit or plain · aerials, air conditioner · side skirts · chequer-plate deck, ladder, headboard with chains and straps on it · tool boxes, broom and shovel holder, wheel chocks, fire extinguisher, cones, water can · mud flaps, plain or with a print · number and warning plates, orange plates, "Wide load" boards and flags · flags on the roof · curtains and little things behind the screen. Each says which types and uses it is seen on, so random does not hang a long-distance light bar on a dustcart.

# 0883g, h, i – Bodies

**Who:** one worker each · **Model:** Opus · effort Medium · **Status:** wait for a's note · **Area:** `core/vehicles/bodies/<name>.py`, one file per body, found by itself

Every body has its length, height and width in the real steps, two or three looks, its own things (locks, hinges, lamps, marker boards, number of posts by length), moving parts with their hinge, and an inside when it can open.

| Part | Bodies |
| --- | --- |
| **g** closed | box plain / ribbed / with side door · refrigerated with unit over the cab · curtain side, also open · furniture and high-volume box, also over the cab · beverage body · livestock · doors, roller door, tail lift down, up, folded under |
| **h** open and tipping | flat bed · drop side with stakes · tipper to the rear: square, half round, insulated · three-way tipper · hook lift with open and closed containers · skip loader with skips · container carrier 20 ft and swap bodies on their legs · timber with stakes · beaver tail with ramps for machines · steel and pipe carrier |
| **i** special | tank for fuel, milk, water, silo · concrete mixer (the drum turns), concrete pump folded · refuse collector · vacuum and sewer truck · road sweeper · road works with arrow board and crash cushion · gritter with plough · recovery truck, car transporter · cherry picker · workshop and service truck · **cable-drum carrier** and mobile winch, for his own trade |

- A body that carries something gives its floor's height, size and strongest places as data: the user's own machine can be set on it, as on 0836d1's trailers. Loads that suit it (pallets, pipes, sand, containers, drums) as a choice, also empty.
- Bodies of one part share a file of tools (`bodies/_closed.py`, `_open.py`, `_special.py`). Pictures: every body once on the truck that suits it, one of them at three lengths, everything that opens open.

## Report 0883g – closed bodies (25 Dec 2026)

**What there is now.** Six closed bodies, each in its own file and found by itself: box (smooth, posts, ribbed; two doors or a roller door; side door), refrigerated (unit over the cab or under the
floor), curtain side (straps, smooth, over drop sides), furniture box (with or without the part over the cab), beverage body (wall that swings up, or shutters), livestock (1 – 3 decks, ramp). Two tail
lifts: one closes against the doors, one folds away under the floor; put away, level with the floor or on the ground. Doors, curtains, walls and ramps open; inside empty or loaded. The owner's OK on all
of them: 25 Dec, page `tasks/0883_page/g/` (47 pictures). Movable doors, the opening roof, the car box and the race team are 0893.

**For h and i** (`tasks/0883/TRUCK-API.md`, `tasks/layout/0883g.md`): shared tools in `bodies/_closed.py`; a body may give its `floor`, its strongest places (`bearing`, read by `Layout.floors()`), a `check` of its
own in words, `usual` that follows its own choices; a hinge along the vehicle (`"x"`).

**Shared files changed:** `kit.py`, `parts.py`, `truck_frame.py`, `truck_space.py`, `modular.py`, `blender/vehicles.py` (the "x" hinge in the scene), `bodies/plain.py` (its plain box out; flat bed and tipper stay for h),
`chassis/at_rear.py` (its plain tail lift out). A fault found when merging 0883a: a new truck of another cab kept the length and height of the first design's body in its text; mended in `modular.with_design`, with a test.
An older test was widened on purpose: a rear door may now also lie folded right round against the side, not only stand behind the truck.

**Tests and runs.** 44 new tests (`tests/test_truck_closed.py`: every look and level within its limit of triangles, doors, lifts, what goes with what). One `[full run]`, green at the first try (51824420950: 179 jobs, 26.5 min), on
0883a's finished branch and `main`. The lane run before it was red (0883a's branch was not finished then); one more was cancelled by a newer push. No subagents; no independent test was made.

**Open.**
- Sizes come from search extracts of makers' sheets and sale listings, the sheets themselves were not opened; hinges, ribs and all weights are estimates (`tasks/0883/REF-bodies-closed.md` marks each).
- A roller door is open or closed, nothing between. No animals in the livestock body. Three decks at 2.90 m on the test truck pass 4.00 m, 2.85 m fits.
- The app does not draw Close-up yet (0885): those pictures came from a separate script. No button, guide text, tour stop or PC-check line yet: they come with the page (0836g, 0883m).

**Model:** Opus · Medium, right for this one.

# 0883j – Cranes on the truck

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec 2026)
**Area:** `core/vehicles/cranes/`; reads 0807d's shapes (KB-20 – 200), changes nothing in `lifting_library.py`

A loader crane behind the cab, in the middle or at the rear, in five sizes, folded for the road, over the bed, or at work; extensions 2 – 8; jib; remote control or high seat; hook, grab, pallet fork, clamshell, winch. Outriggers in, out, down on plates. Crane tractor with fifth wheel; flat bed with crane; tipper with crane. The size decides the room behind the cab, the axles and the frame (a's rules), from makers' sheets with links.
**One crane, two uses:** for a street the plain posed one; **"Make it a working crane"** hands over to the app's own KB crane with joints, chart and checks at the same place, so lifting plans stay with the one that has a chart. Say plainly on the page which one it is.

## Report 0883j (25 Dec 2026)

**What there is now.** One module "Loader crane" (`core/vehicles/cranes/`) in five sizes (6, 10, 18, 32, 70 tm), behind the cab, in the middle or at the rear, on a flat bed, a tipper or a
tractor. Folded, over the bed or at work: at work the user says how far, how high and to which side the hook is, and booms, cylinders, links and legs follow. 2 – 8 extensions, a jib, remote
control, levers or a high seat; hook, rope winch, grab, clamshell, pallet fork. The size decides room, weight, height and axles (large 3, very large 4). Sizes and sources:
`tasks/0883/REF-cranes.md`; pictures: `tasks/0883_page/j/`; notes for other tasks: `tasks/layout/0883j.md`.

**Owner:** first page "decent, but the folded hook can go through the crane arm". He was right: 0 mm in every size, also the rope winch's hook, a tool's motor and its hoses.

**The mend.** On the road the hook lies back along the free side of the boom over a peg with a clip (as on a maker's sheet photo), a winch's hook beside its drum, a tool's motor in two arms
with a strap. The shackle goes round the fork instead of into it; tool hoses go round the boom's end, with a jib inside it; a winch leaves the jib its room; at work the last boom goes up at
most 45° with a hook, 42° with a winch, 30° with a tool. `tests/crane_free.py` measures on the drawn shapes: at least 20 mm from every boom, hose and rod for every size, number of extensions,
tool, place and pose, and for the folded jib; it also proves that it sees a hook put into the boom. Rooms without a jib did not change; with one they need 4 – 12 cm more.

**"Make it a working crane"** (`fresing.vehicle_working_crane`) puts the app's own KB truck at the same place, turned the same way, with joints, chart and checks; camera, sky and render
settings stay. KB-20 stands in for the three smaller sizes, KB-50 and KB-100 for the large ones. It is another truck to look at, its weight and legs belong to its chart; the message says so.
**It has no button on a page yet: that comes with 0836g / 0883m.**

**Changed in files of others:** `truck_frame.py` + `truck_space.py` (a crane hears where it stands: `crane_at`), `bodies/fifth_wheel.py` (feet under the hose board), `blender/lifting.py`
(`set_up=False` = the scene keeps its camera and sky; the default is as before), `tests/test_truck_frame.py`, `TRUCK-API.md`; the plain first crane is gone.

**Measured** (web machine, 4 cores): Close-up at most 60,000 triangles, Normal 9,000 (the frame's limits). A crane with much on it leaves out its smallest things by itself: thinned afterwards, its round
plates looked like domes (seen in the pictures, now a test). 45 crane tests, ~6 min on two cores.

**Not done / to know:** behind the cab the crane turns at most 105° to each side; our cranes are up to 19 cm deeper than the sheets, because the column leans past the cab; the forces are not worked
out, the plain crane is for looks. Cabs, beds and wheels on the pictures are 0883a's simple ones. More sizes, small ones for vans: 0897a. No PC-check line, tour stop, guide text or function entry:
nothing of it can be clicked yet (0883m adds them with the page).

**Runs:** two full runs: 51826458641 replaced while it still waited for machines (the thinned round plates), 51828127161 green at the first try.
**Model:** Opus · High was right (linkage, clearances). No subagents; the second AI looks after the merge.

# 0883k – Paint schemes

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note
**Area:** `core/vehicles/paint.py`, the paint group in `blender/vehicles.py` (agree with a: after its part is pushed)

Colours apart for cab, lower cab and bumper, frame, wheels, body, body's edges, tarpaulin, crane. Schemes that run on from the cab over body and trailer: plain · two-tone with a line · broad and fine stripes · swoosh and diagonal · fading · large lettering and number · old style with lines and shaded letters (type 6) · contractor · municipal orange with red-white · rescue and utility · heavy haulage · rental white · **the user's company** (brand kit, logo in several places and sizes). Metallic, matt, pearl. Reflecting contour tape by the rules, warning boards, company name and telephone number as invented text. Primer and unpainted for a new body. Each part's wear: washed, dusty, muddy from the site, salted in winter, faded and rusty for old ones.
**Vans too (0887):** the same schemes on closed vans, minibuses and van bodies, with places for lettering on doors, sides and rear. No real company's livery. Weights by type of use, so a street does not look like a paint box. Pictures: one truck in all schemes, twelve different trucks.

## Report 0883k (25 Dec 2026)

**The owner's OK** on 50 pictures (25 Dec). Round two is 0901a.

**What there is now.** 21 schemes, the user's own company among them. A pattern is drawn in metres from the front of the truck, so it runs on over the body, and with `paint.on_trailer` over the
trailer. Cab, lower cab, frame, wheels, body, edges, tarpaulin and crane take a colour each; gloss, metallic, pearl, matt, primer, bare metal; washed, dusty, muddy, salted, faded and rusty, with a
share per part. 28 invented companies with a line, fleet numbers; the place, size and ink of the letters are worked out from the finished shape (`lettering.free`, `lay`), so new cabs and bodies need
nothing for it. The logo of the user's brand kit goes on side, cab and rear, in several sizes; no logo in the kit: its name. Contour tape on box bodies and the long box, curtain and refrigerated
semi-trailers (`contour.py`, which also says what is wrong with a layout). `paint.USES` = how often each scheme comes, by use: an estimate, not a count. No buttons (0836g, 0883m).
How to use it: `tasks/0883/PAINT-API.md`. Pictures: `tasks/0883_page/k/`, made by `tools/paint_sheet.py`.

**Measured** (web machine, 4 cores, Blender as a Python module): another scheme on a truck that stands there 0.01 s (no new shape, material or picture); all names together one picture of 0.8 MB.

**Tested.** `tests/test_vehicle_paint.py` (28 tests): what Blender draws is the formula in Python, scheme by scheme; the pattern meets at the coupling; letters lie in their place and can be read on
every scheme; a vehicle from before keeps its look; no use is a paint box; tape by the rule. With 0883a's and 0836d1's tests all green.
**GitHub:** one `[full run]`, 51824219672: green, 14.4 min, 179 jobs.

**What went wrong on the way.** The container started again while the page's pictures were rendering: all 50 were lost and made once more. In the merge with 0883a's end one place was settled by hand:
the logo (its places from here, "no logo where a door stands open" from there).

**Open.** (1) UN R48 itself could not be read from here; the tape follows the British government's guide to it ([edition 7](https://assets.publishing.service.gov.uk/media/688206659fab8e2e86160fc0/conspicuity-marking-requirements-goods-vehicle.pdf)). (2) A web search for 15 of the 28 names found no real company; the other 13 were not searched. (3) Far away (from ~120 m) frame, wheels and
edges have no colour of their own. (4) The bodies of g, h, i land without contour tape of their own unless they call `contour.side`: 0901a. (5) No independent tester (the brief asks for none).

**Model and effort:** Opus · Medium, right. One subagent, to read rules on the web.

# 0883l – The randomizer

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for a's note; lands after g and h
**Area:** new `core/vehicles/truck_uses.py`, `spec.random_spec`

Random starts from **what the truck is for**, not from single choices. A use is a row: types and ages, cab sizes, axles, bodies or trailers with their lengths, things, paint, dirt, load, lamps, how often it is seen and where.

- About 25 uses: international curtain side, refrigerated, parcel, supermarket in town, furniture, container to the port, builder's merchant with crane, sand and asphalt, concrete, refuse, fuel, milk, timber, cars, machines on a low loader, wind turbine parts, heavy haulage 8×4, cable drums, road works, gritting, recovery, municipal, driving school, showman, a restored old one.
- **Vans come later as rows of this table (0887h):** let a use name any kind, not only trucks.
- **Places** hold uses: motorway, town, industrial estate, port, quay, building site, wind farm site, farm road. A port road gets container tractors, a site gets tippers and mixers.
- Hold anything, let the rest fall: "only type 4", "with a crane", "our colours", "three axles or more", "length up to 9 m". **Lock** single choices and shuffle on. A seed gives the same truck again, also in a later version (tables carry a version, as 0860a's).
- Neighbours differ: no two equal trucks within ten, but a fleet on wish ("five of ours, all different set-ups").

**Prove it:** 10,000 random trucks over all uses: every one passes a's checks; a table of how often each module came; 60 pictures on one sheet, looked at one by one, and the odd ones named and mended. An independent subagent looks at the sheet for trucks that nobody would build.

## Report 0883l (25 Dec 2026)

Branch `claude/laughing-wozniak-b39u8v`, with `main` and the finished branches of 0883a, g and h merged in. **The owner's OK on the line-up: 25 Dec** (`tasks/0883_page/l/index.html`; round two: 0901b).
Built: `core/vehicles/truck_uses.py`, note `tasks/0883/USES.md`, `tools/truck_line_up.py`, `tests/test_truck_uses.py`. Nothing the owner can click yet (0883m), so no tour stop, PC-check line or guide.

- **30 uses, 24 drawn.** With g's and h's bodies: rigid curtain side, refrigerated, swap body, beverage, furniture, 20 ft container, steel with posts, drop sides, three-way and insulated tipper, skip loader, hook lift, timber, livestock, beaver tail;
  drinks, farm animals and skips are new uses. Off until 0894: concrete, refuse, milk, cars, gritting, recovery.
- **10,000 random trucks: 0 break a rule** (13 s for 5,000, 4 processes, web machine). Each of the 46 ways to build one was thrown 40 times: none fell back on another.
- **Looked at:** 60 pictures before the owner's page (an independent subagent: 5 wrong, about 14 doubtful of 57, mended in the table), and 60 of the uses that changed with the new bodies, by me only.
- **Mended on the way in others' files:** `random_spec` crashed (a name used twice); g's and h's `Body.floor` meant two things → `floor(v)`, else `floor_at`; `with_design` kept a body's choices on a truck without that body;
  a swap body's legs stood in the traction batteries. **Whoever of g and h lands second gets the same five conflicts** (`bodies/plain.py`, `chassis/at_rear.py`, `kit.py`, `parts.py`, `truck_frame.py`): commit `e91d92456` has them settled.
- **Open:** an 8 x 4 with a fifth wheel for heavy haulage (0883e, 0896); trailers behind a drawbar are not drawn in random trucks yet, only the coupling (0884). The scene does not place a truck's `trailer` by itself yet (0836g, 0884m).
- **GitHub:** one `[full run]`, green at the first try (51825533200 on `dc945a754`: `main`, 0883a, g and h merged in; 32 min, 179 jobs). **Queues when 0883g and 0883h are on `main`.**
- Model and effort: Opus, Medium: right.

# 0883m – The truck page: put it together, save it as mine

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (28 Dec 2026)
**Area:** `blender/ui_truck_page.py`, `ops_truck_page.py`, `core/locations.py` (one new kind), tour, PC check, guide

1. **Page:** large live picture on one side; on the other the groups Type · Cab · Axles and length · On the frame · Body or trailer · Crane · Things · Wheels · Paint · Condition. Choices as pictures, sizes as sliders with metres. What does not fit is grey with its sentence.
2. **Random** for everything or for one group, a lock on each row, Back through the last ten. "What is it for?" and "Where?" from l.
3. **Save as mine…**: a name, a picture made by itself, a place (Mine / Department / Company, as every library of the app). The own ones stand first on the page and in the Assets window, can be placed, changed, saved over, copied, renamed, deleted, sent as one file (`.frvehicle`) and used by Random ("only mine", "half mine"). A file from a newer app says so. **Works for every type of vehicle,** not only trucks.
4. A placed truck: Change… opens the page with its choices; save it from there. Several selected: change one group for all.
5. One undo per step; Client view: look only. A choice shows within 0.5 s, a new body within 2 s (measured on the web machine; what the owner sees on his PC he tells us).
6. **Set by dragging** (owner, 25 Dec): a flat side view of the truck on the page; doors, windows, hatches, boxes and lamps are dragged along it, `+` on an empty stretch adds one, a number beside it for the exact place (`tasks/0893/PLACES-API.md`, point 3). Everything has a standard; what is rarely set stands under "More".
7. Starter set: twelve ready trucks, two of each type, chosen from the line-up he approves.

**Lead, 28 Dec – what is there now:** 0836g made the vehicle window (`tasks/0836/PAGE.md`: "Groups of trucks (0883m)", "Save as mine…"): **this task goes on in it, no second page.** 0883k's paint schemes have no button yet: they and the **own logo** come in here, for trucks, trailers and vans ("configurable" is his word in
three of seven answers of 28 Dec, `tasks/answers/2026-12-28.md`). Point 6 (dragging doors) waits until 0893a is on `main`; leave its place and name it. Beside you 0927 works on how a placed thing hangs on the mouse and whether the window stays open: `ops_vehicles.py`'s placing is his.

## Report 0883m (28 Dec 2026)

Branch `claude/charming-faraday-z0h9m0`. The vehicle window of 0836g is the page (no second one); `tasks/0836/PAGE.md` and `tasks/layout/0883m.md` say how it is built.

![The page: every body on this truck](img/0883m_bodies.jpg)
![Paint: this truck in every scheme](img/0883m_paint.jpg)
![Grilles close up](img/0883m_grilles.jpg)
![Mine](img/0883m_mine.jpg)
![Assets window, tab Vehicles](img/0883m_assets.jpg)

- **Page.** Large picture left, the groups of choices right, for vans, trucks and trailers. The button of a choice shows **every option as a picture** below the vehicle: a grille, a lamp, a rim close by,
  a body or an axle on the whole truck. What does not fit is grey with its sentence.
- **Random** for everything or one group, a lock per row and per group, Back through ten steps, What is it for?, Where?.
- **Paint** (0883k's 21 schemes), RAL colours, invented company names, the **own logo** (a brand kit's, or a picture file) on sides, cab or rear with its size, a colour per part, shine, condition.
- **Save as mine…** into Mine / Department / Company; own ones first on the page (**Mine**) and in the Assets window's new tab **Vehicles**; place, change, save over, copy, rename, delete, show the file, bring one in, "only mine" and
  "half mine" for Random. Damaged files, files of another sort and files of a newer app each say so. Every type of vehicle.
- **Change…** on a placed one opens its choices; with several selected **Give** gives them one group or everything.
- **Twelve ready trucks**, two per type, from the line-up he approved (without their trailers: 0884m; "Builder's" lost its beacons, its cab has no place for them now).

**Measured** (web machine, 4 cores, in the real app, while other tests ran): a choice shows after 0.2 – 0.4 s (coarse), sharp after 0.7 – 0.8 s; another colour 0.15 s; a new body 0.3 – 1.0 s, sharp after 0.7 – 1.5 s. **Not within that:** a cab no vehicle on this PC had yet takes about 9 s once
(kept on the disk, the placed vehicle uses the same one). The small pictures of options take 0.3 – 1.8 s each, once per PC. **Vans are slower:** a van's body is made whole for each
choice of its shape, about 13 s once per PC (paint, wheels: at once); three helper programs work on the pictures beside it. Trucks are put together from pieces, vans not yet (0887).

**Not in it, on purpose:** **Set by dragging** has a greyed line where it goes. 0893a is merged in: its doors and windows are set on the page with buttons and numbers (Body > Doors and windows > Add…). The flat drawing on which the mouse drags them (point 6 of the brief; `tasks/0893/PLACES-API.md`, "For the page") is not built and no task has it yet: **a follow-up for the lead**. Lamps on / off and shine are buttons without a picture; springs look the same in theirs (hidden behind the wheels). "Many at once" does not take own vehicles yet.
"Send" is Show its file: the app mails nothing. The line "Blendkit Get…" stands in the Vehicles tab too, as it does in Parts; it brings no vehicles.

**Found by looking at my own screenshots:** the first pictures of grilles, lamps, rims and treads all looked alike (drawn small, and with the light shape). Now with a test.

**Tests:** `tests/test_vehicle_own.py` (21), `tools/ui_test_truck_page.py` (23 checks), the page's older real-app test 21 of 21, PC-check line `scene.vehicles_own`, tour stop `vehicle_own`. No subagent. For the second AI: `core/vehicles/own.py`
(what a file may hold) and `picture.changed`. **GitHub:** six `[full run]`s; the last, 52444540006 (`082434037b`), is green: 16 min, 185 jobs. The first (52389227031) was red: the guide's search did not find "save my own truck" (fixed with a row in `docs/SEARCH-WORDS.md`), and PC check piece 1 went over its 10 minutes on a slow machine – Learning hub 3 of 6 took 463 s against 314 s in another run, every project about 1.5× slower, none of them this task's; left as it is, so it can come back. The second (52396142643) is green: 57 min, 185 jobs. 0893a landed first and clashed: merged, third run (52412272964) red on `main`'s old bus note and on this task's PC-check line, which failed a slow machine for being slow (12.9 s for a grille); it fails only on a hang (90 s) now, the times stay as numbers. One push (`dbf2a72a`) got no run. Fourth (52423092207) red: the PC check's dump was not written again after that change (mine). Fifth (52433387402): two pieces stopped at 15 minutes (GitHub hung fetching the repository; `test_lifting_mixed_0926` alone took 343 s), re-run, green.
**Merged with 0894b (0.2.711):** its ready paints (as pictures of the vehicle), the colours of drum, hopper and tail, the typed name and the places for a logo (drum, water tank, mud flaps) were written for the page this one replaces; they are on this page now, and the page's pictures show them, a logo laid round the drum too (`picture._spots`, tested in `test_vehicle_own.py`). `page.logo_at()` reads, `page.logo_on(where)` switches. Function number 1476: 0894b landed first with 1475. Queued with `--as-merged`: `fields.json` lost the key `fr_v_c` and the file `ui_vehicles.py` on purpose – names of the old page's fields on the screen (kind `derived`, never saved); the same colours are drawn by `ui_truck_page.py` as `fr_v_` + key. **For 0905b (trains):** it clashes in `vehicles.py`, `page.py` and `paint.py`; tried together before 0894b landed, its tests and this task's passed: `SCHEME_WORDS` needs `halves` (three colours) and `works` (one), and `colours_at` needs its wider side `n["f"][2]`. **Model and effort:** Opus, Medium: right.

## At the end

0836h (line-up, guide, lesson) takes trucks in: "Build your own truck" as a lesson, and a quay and a building site filled by l.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0883b, c, d and 0903b (`cab_kit.as_module`, which thins by itself):** end with the kit's last step, or the corners of doors, steps and lamps keep dark flecks (up to 80°): `from .kit import lit`, then `with at_level("light" if v.level in ("light", "distant") else "near"): parts = lit(c.parts)` and return `Model(parts, …)`; no work on `V` / `N` after it. Tried: 1,688 → 588 places on the two cabs.
- Left on the cabs after that: RIM (8°), MIRROR (12°), BUMPER CORNER (28°), CAB DOOR (7°), SUN VISOR (10°), LOWER LIP (27°), MIRROR FOOT (10°), CAB (6°).
- **0883e:** left are the rims and rails, just over the limit (6 – 9°). **0883i:** CRATE STRAP (9°), CAPSTAN (6°), RIM (8°), ARROW LAMP (7°).
