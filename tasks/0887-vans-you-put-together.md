# 0887 – Vans you put together (0887a – i, p)

**Started by:** owner, 25 Dec 2026, his answer to 0836e1's six vans · **Sister of:** `tasks/0883-trucks-you-put-together.md` and `tasks/0884-trailers-you-put-together.md` (same frame, same page, same rules) · **Replaces:** round 2 of 0836e1
**Order:** **a, b** and **p** now, side by side (0883a's note `tasks/0883/TRUCK-API.md` came on `main` on 25 Dec) · **c, d, i** after his OK on b · **e, f, g** when a's note `tasks/0887/VAN-API.md` is on `main` · **h** last
**Not:** pickups, SUVs, cars (0836e2, e3) · full-size buses and coaches, from about 23 seats (0888) · driving (0846, 0847)

## What the owner said

> "The same goes pretty much for these as for the trucks and trailers I said to the previous lead. Closer to the real-life counterparts, more details and such. Configurations, customization. Think of work trucks, transportation, shipping, people transporter and more (also, where it fits, different frame lengths and heights). And also more 3D depth into each vehicle. And take a closer look at the window and windshield shapes."

(Spelling put right by the lead, nothing else. He ticked none and turned none down: the six stay as **types**, as with the trucks.)

| Wish | Part |
| --- | --- |
| Like the real ones, more detail, more depth | b, then c and d |
| Windows and windscreens | b (the way), c, d |
| Lengths, wheelbases, roof heights | a (rules), b – d (shapes) |
| Work vans | e, f |
| Transport and shipping | e, f |
| People transporters | g |
| Which exist, and what is missing | p |
| Paint, random, own set-ups saved | 0883k, 0883l, 0883m take vans along; h |
| Simple and detailed | 0885 |

## His taste (owner, 25 Dec 2026)

**"Volkswagen: Caddy, Transporter, Crafter and ID. Buzz vans. And probably some other types."** (Spelling put right by the lead.) So Volkswagen is the real one to look at first, for every type; another make only for a size or a detail that Volkswagen does not have, or as a second face later. Rule 1 stays: proportions, glass, pillars, doors and build, never the badge, name, grille pattern or lamp signature.

| Type of round 1 | Look at now | In round 1 it was |
| --- | --- | --- |
| 1 small city | **Caddy Cargo**, short and Maxi | Caddy: stays |
| 2 medium | **Transporter 6.1**, short and long; the newest Transporter (shown 2024) beside it: p says how far they differ | Transporter 6.1: stays |
| 3 large | **Crafter** of today | Crafter: stays |
| 4 large, ten years older | **Crafter of the first shape** (about 2006 – 2016) | Fiat Ducato: comes later as a second face |
| 5 electric | **ID. Buzz Cargo**, normal and long | Kia PV5, estimated: replaced |
| 6 old | **LT** | LT 28: stays |
| **7 classic small bus (new)** | **the old Transporter, the "Bulli"** (owner, 25 Dec: yes, as a seventh van) → part **i** | – |

**The other types, by p at the source:** Caddy, Caravelle, Multivan, California, Grand California and Crafter minibus (people, for g) · Transporter with flat bed, single and double cab · Crafter chassis, single and double cab, twin rear wheels (for e) · with four-wheel drive.

## His answer to b's large van (owner, 25 Dec 2026, evening): he likes it

> "I like the overall design. I want more configurability and accessories … And some edges could have some clean-up to look more round / straight; in some places there are some strange bumps, rough places. The door handles need rework. And the section for the licence plate has a strange black colour going through it in the back. And the area over the wheel house could have a little rework on shape."

(Shortened, spelling put right by the lead.) **The look is his OK:** c, d, e, f, g, i, 0836e2, e3 and 0888b are open by it, each with its other waits. To mend: **"0887b, part 2"** below. Other bumpers, lamps, grilles, mirrors, handles, presets, random: **`tasks/0903-change-any-part.md`**. Bull bar, light bars, lights all round: **f**.

## What is wrong today (lead, from the pictures and the code of `claude/happy-planck-gw3q4g`)

**1. The windscreens.** All six are the same drawing: four corners and **one point in the middle of the top and bottom edge**, joined by straight lines (`WS` in every design file, corner radius 0 at that point). So the top edge comes to a point like a roof, plain to see on 1, 2 and 5. A real edge is one even curve. In the front view, metres:

| Van | Height in the middle | Width at the lower / upper corners | Middle of the top edge above its corners |
| --- | --- | --- | --- |
| 1 small city | 0.47 | 1.60 / 1.33 | 47 mm |
| 2 medium | 0.46 | 1.67 / 1.47 | 56 mm |
| 3 large | 0.63 | 1.77 / 1.46 | 40 mm |
| 4 large, older | 0.60 | 1.83 / 1.60 | 35 mm |
| 5 electric | 0.63 | 1.66 / 1.49 | 90 mm |
| 6 old | 0.58 | 1.77 / 1.66 | 35 mm |

`REFERENCES-VANS.md` has only side views, and three of the six were estimated: **no windscreen was ever compared with a real one from the front.**

**2. The panes lie in the skin.** Screen and door glass are cut out of the one body surface (`B.pane`), so glass, pillar, roof and bonnet are level. No pillar as a piece, no rubber, no step to the roof, no cowl with depth under the wipers, no belt line under the side window.
**3. The side windows:** one plain outline with a thin black rim. No door frame, no guide for the sliding pane, no small front window or mirror triangle (only 6 has a quarter window), and on 5 the mirror stands in front of the glass. The lower edge is nearly straight on all; real ones often drop towards the mirror.
**4. The rest:** one smooth skin with thin lines, as the blue truck cab was: doors, bonnet and bumper have no thickness; the bumper of 4 is a block; the lamps of 1 bulge; the sliding-door rail is a black stripe.
**5. One length, one height, one body each.** Nothing can be chosen: `only=` in every design allows closed doors, no load and no extras.

## Rules for every part

1. **All "Rules for every part" of 0883 hold:** like the real one in proportions, screens, pillars, door lines and build; our own badge, name, grille pattern and lamp signature; links but no pictures of a make in the repository or on a page; a module per file; a size is a number with a range and a step, never a stretched mesh; one owner per file.
2. **Depth and the four levels:** `tasks/0885-simple-and-detailed-vehicles.md`. The grey picture beside the real one's outline is on every page he gets.
3. **Glass by the table in b,** for every van and every later size.
4. Real ones to look at first: **Volkswagen**, by the table under "His taste". Mercedes-Benz, Ford, Renault and the Fiat Ducato family only where Volkswagen has no such size or body.
5. Whatever moves in reality is a part with its hinge, its limits and a plain name (0847's rig, 0884j's moves).

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real vans there are: sizes, glass, uses | Opus · Medium | **now** | – |
| **b** | The look, proven on two vans: large and small city | Opus · High | **now** | **pictures** |
| **a** | The frame: a van from modules, and what fits | Opus · High | **now** | – |
| **c** | The look: medium, electric | Opus · High | his OK on b | pictures |
| **d** | The look: large ten years older, old working van | Opus · High | his OK on b | pictures |
| **i** | The look: the classic "Bulli", a seventh type | Opus · High | his OK on b | pictures |
| **e** | Chassis vans and what is built on them | Opus · Medium | a's note, his OK on b; p's table | pictures |
| **f** | Work and delivery: on the roof, inside, behind the doors | Opus · Medium | a's note, his OK on b; p's table | pictures |
| **g** | People: minibus, shuttle, crew, wheelchair, ambulance, camper | Opus · Medium | a's note, his OK on b; p's table | pictures |
| **h** | Random by use, on the page, starter set | Opus · Medium | 0883l, 0883m; two of e – g | line-up |

---

# 0887p – Which real vans there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, 25 Dec 2026 · **Area:** `tasks/0887/REF-vans.md` only (findings, `[skip ci]` pushes to `main`)

1. **Per type (the six) the Volkswagen named under "His taste", then one or two others,** with a link to the maker's sheet: length, wheelbase, overhangs, width, roof height, sill and floor height, door openings, wheels, **and every length × height × wheelbase it is sold in,** as one table with the steps.
2. **Glass, early, because b waits for it: large and small city first.** Windscreen from the front and from the side: width at the lower edge, half way and at the top, height in the middle and at the pillar, rise of the upper and lower edge, corner radius, slope, how far it bends round the corner; width of the pillar; side window: outline, belt line, small front window; rear windows. Say for each number: drawing, photo (how scaled) or estimate.
3. **What is built on and in them:** chassis and platform vans with body sizes; roof racks, fit-outs, cooling, lifts; minibuses by number of seats and rows; wheelchair and rescue vans; campers; walk-in parcel vans; small electric delivery vehicles. What each needs in length, height and wheelbase.
4. **What sets the uses apart on the road:** marks, lights, plates, load limits. Rules (3.5 t, driving licence, seats, speed) read at the source, with the link.
5. **Volkswagen's "other types"** (list under "His taste"): what each is, its years, sizes, and to which of our six types it belongs or whether it needs its own; how the newest Transporter differs from the 6.1; what the old Transporter would need as a seventh type.
6. What is missing in e – g that one sees often in Europe on roads, quays, yards and building sites; what is too rare to make.
**Not:** pictures in the repository, designs, code.

# 0887b – The look, proven on two vans

**Who:** worker · **Model:** Opus · effort High (curved bodies) · **Status:** open – can start · **Starts from:** `main` + 0836e1's finished round 1, `claude/happy-planck-gw3q4g`
**Area:** new `core/vehicles/van_kit.py`, `core/vehicles/vans_new/large.py`, `city.py` (or the place a's note gives), `tasks/0887/VAN-WAY.md`, `tasks/0887_page/b/`. `van_body.py` and the six designs stay as they are, `offered=False`
**Reads, does not change:** `cab_kit.py` on `claude/jolly-lovelace-vwrc7h` (0883b makes the truck cab from pieces at the same time): take over what works, say in the report what could be shared later
**Where it runs:** where pictures can be looked at (as 0836e1)

**Goal:** van **3 (large, high roof)** first, then van **1 (small city)**, that he takes for real ones from 5 metres, glass above all. The large one is the base of most work vans; the small one has most wrong.

1. **Look first, build second,** the way of 0883b points 1 and 6: **van 3 the Crafter of today, van 1 the Caddy Cargo** (his taste), one other make beside each at most, a camera fitted to each photo, ours beside it from the same camera, ten largest differences, mend, at least three rounds, the last by a subagent that did not build it.
2. **The glass is measured, not judged.** Table real / ours / difference, within 30 mm, slope within 2°:

   | Windscreen | Side window |
   | --- | --- |
   | width at the lower edge, half way, at the top | outline by at least 12 points |
   | height in the middle and at the pillar | belt line: height at the front, middle, rear |
   | upper and lower edge as an **even curve**: rise in the middle, no point, no straight halves | front corner: small fixed window or mirror triangle, as the real one |
   | corner radii, each of the four | how far it leans in, and its bend |
   | slope from the side; bend from pillar to pillar | width of the pillars, seen from the front and the side |

   And the outline of roof, bonnet, wheel arches, doors, bumper and lamps from the front, the side and the rear.
3. **A pane is a piece in a frame:** pane with its own bend, black printed border with dots fading inwards, rubber or bonded edge, gap to the pillar; pillar and roof edge stand in front of the glass; at its foot a cowl with depth, grille, wipers that lie on the glass; behind the mirror the sensor box. Door glass in its frame with a guide and a seal along the belt line. Glass clear enough to see seats, wheel and bulkhead by day.
4. **Built from pieces** by 0885's depth rule: bonnet, wings, bumper in its real pieces, grille with a second layer, lamps deep in their housing, doors with frame, seal, hinges and recessed handle, sliding door with its rail as a real channel, rear doors with outer hinges, wheel arch with liner, sill, pressed fields in the side as real steps; below: axles, springs, exhaust or battery box, spare wheel.
5. **Sizes from the shape's own rows of numbers:** the large van in two wheelbases, three lengths and two roof heights; the small one in two lengths. Doors, screen and lamps stay as they are. This proves the way for a.
6. Levels Close-up ≤ 200,000 triangles, Normal ≤ 60,000, Traffic ≤ 6,000, same outline.

**After van 3 stop once: "WAITING FOR YOU:"** page `tasks/0887_page/b/index.html`: before and after, front corner, front, side, rear corner; close at the windscreen, at the door window and at the lamp; the grey picture; the glass table with an outline drawing real / ours; lengths and heights in a row; by day and at dusk; links to the real ones; a tick, a remark, a Copy bar; every list and table as HTML, checked at 390 px. Van 1 goes on the same page after his answer.
**Hand-over for c and d:** `VAN-WAY.md`, one page.

## Report of 0887b, part 1: the large van (25 Dec 2026) – waits for his answer

**There is:** the large van drawn after the Crafter of today, new from the first line (`vans_new/large.py` on `van_kit.py`), in six sizes: 3.64 m and 4.49 m between the axles, 5.99 / 6.84 / 7.39 m long, normal and high roof. Page: `tasks/0887_page/b/index.html`. The way: `VAN-WAY.md`. Van 1 (after the Caddy Cargo) follows after his answer.

**Measured** (`tools/van_measure.py`; the real numbers from the lines of the maker's four-view drawing; table and outlines on the page):
- Windscreen, door window, belt line: all within 30 mm and 2°. Windscreen widths within 7 mm, bend within 5 mm, the door window's whole outline within 11 mm; the largest are the door glass's upper and rear edge 17 mm, the head lamp's outline 21 mm, the width without mirrors 29 mm (one number for the whole width; the half widths at six heights are within 5 mm).
- 0887p's numbers for the same van, read independently, agree within about 15 mm.
- Depth between pieces: 19 steps, all inside their aim (page, last table).
- Triangles: Close-up up to 200,000, Normal up to 60,000, Traffic up to 6,000. Making one takes 40 – 50 s at Close-up and Normal, 4 – 8 s at Traffic (4-core web machine).
- Height: the drawing shows the van fully loaded (2.488 m); ours stands 50 mm higher on its springs. The maker's empty height is 2.59 m, ours 2.53 m.

**Rounds:** two by the builder against photos from a fitted camera; the third by a subagent that did not build it: "from 5 m, no", ten faults, all worked on. Its second look: "from the front corner yes at a glance, no on a steady look; from the side no" – the empty cab, bright wheels, soft upper fold, a step wider than the body, the mirror's lens, the empty outer third of the lamp. All six worked on since; it has not judged the very last pictures.

**Tests:** `tests/test_vans_new.py` (13).

**For later:**
- The large van has a small `Van` type of its own for now. 0887a's frame (`vans_new/<id>.py`, `MODULE = Van(…)`, chassis with wheels and axles drawn apart, its share of the triangles) is not on `main` yet: large and city go into it after his answer.
- To share with 0883b's `cab_kit.py`: clear glass seen from both sides (`pane` in `blender/vehicles.py`; that branch has the same key without the fix), the fold with its hollow (`crease`), flares and fold as one line (`kick`), corners that start at nothing (`Form`), the trim plate behind a lamp's cover (`inset`).
- The six vans of round 1: 0887a's branch moves them to `vans_first/`; not touched here.

**Model · effort:** Opus · High was right (curved bodies, many rounds).

# 0887b, part 2 – Mend the large van, land it, then the small one (same session, branch `claude/cool-gauss-s9znki`)

1. **Door handles, made again,** all three places (front door, sliding door, rear). Now: a flat bar lying across an oval black hole, wider than the hole, so it looks like a letter-box flap. After the real one: bowl and grip of one width, the grip hinged at one end and rounded towards the hand, following the door's bend, room for the fingers behind it, a lock beside or in it, the bowl's edge folded into the sheet. Measured on a photo; a close picture beside it.
2. **Number plate at the rear:** a black shape runs slantwise through the grey recess, above and below the plate. The recess (`PLATE BOWL`, 30 mm) seems to cut through something dark behind the door's sheet: find the cause, do not paint it over. The recess even, the plate flat on its holder, its lamp above it throwing light on it. Check **every other recess** for the same (rail, tail lamps, fuel flap, handles).
3. **Over the wheel arches,** front and rear: now a thin flat bow laid on the sheet, the rear one squeezed, ending in a point. After the real one: a flare that grows out of the side, widest over the wheel, runs out softly to the door and the sill, with an even edge round the wheel. Compare by outline from the side and by a cut through it at three places.
4. **Edges and rough places, all six sizes, Close-up and Normal.** Find them all: grey and with a striped sky, all round from 1.5 m, list, mend, same pictures again. The lead sees: two bright splinters above the rear wheel arch; small dents along the fold between the two side panels, and at the panels' lower corners; a nick where the front arch meets the dark strip; hairlines at the ends of the dark strip. Straight things straight, round ones in one even curve.
5. **Traffic, new limit 9,000 triangles for the van itself,** nowhere more than 10 mm off Normal's outline; **Traffic, further away: 1,000,** at most 27 mm off (table in 0885). Pictures from 25, 60, 70 and 150 m, before and after.
6. **Into the frame:** merge 0887a's branch (`claude/quirky-euler-9v0vp1`); the van as `MODULE = Van(…)` by `VAN-API.md`. `VAN-WAY.md` gets what was learned.
7. **Land the large van alone:** `[full run]` green → report, page brought up to date, queue when 0887a is on `main`. **No second OK needed;** what he still finds goes into 0903c. **Then** the small city van in a new session ("continue task 0887b from its branch, part 3"), with 0903a's slots, handles and arches as mended here; it stops for his OK.

## Report of 0887b, part 2: the large van mended (25 Dec 2026)

Page with before and after: `tasks/0887_page/b/index.html`. The way: `VAN-WAY.md` ("Learned while mending"). Not on this branch: the small city van (part 3, a new session).

1. **Handles, all three places:** bowl and grip of one width (0.25 m; the real grip is 0.26 m), hinged at one end, a lock at the other, room for the fingers, the bowl's edge folded into the door.
2. **Plate:** the cause was the lining behind the sheet (26 and 42 mm in), which ran through every deeper recess. It is now open behind each one; a test looks out of all of them (rail, tail lamps, handles, plate). The plate lies flat, two lamps in the visor above light it. **They shine for real only with "Vehicle lamps" at All** – 0836a leaves small lamps out at Normal, for speed.
3. **Arches:** a flare that grows out of the side: 34 mm out over the wheel, a lip 45 – 50 mm wide, running out to door and sill; checked by cuts at ten places along the van.
4. **Rough places, six sizes, Close-up and Normal, grey and striped sky, all round.** Found and mended: hairlines and splinters (slits a hair wide where cuts missed each other – now sewn shut), dark triangles at folds, light smudges beside the pressed panels, patchy dark strips, a corner missing in the rear windows, a tail lamp's reflector through its cover, a hinge plate through the step. Close-up is clean. Left at Normal, seen only with a mirror for paint: slight waves in the long rear panel.
5. **From far away,** the van without its wheels:

| | triangles | outline against Normal, 99 % of it: front · front corner · rear corner · side |
| --- | --- | --- |
| Traffic | 7,700 – 8,600 (whole van ≤ 10,300 of 12,000) | 9 · 12 · 12 · 72 mm |
| further away | 950 – 1,000 (whole van about 1,300 of 1,500) | 32 · 44 · 28 · 47 mm |

   **Not met everywhere:** Traffic keeps 10 mm but for two corners at 12, and from the side the slits between the bumper's slats, which it fills (the 72 mm). The further shape is 28 – 47 mm off instead of 27: roof bend, bumper, mirrors; from 70 m that is one to two pixels. `distant(v)` is ready and tested; **0885a hooks it into the app** (its fifth level is not on `main` yet).
6. **Frame:** `MODULE` in `vans_new/large.py`, every form, door and wall; limits in `VAN-API.md`.

**Measured again:** all within 30 mm and 2°; windscreen widths within 7 mm, the width without mirrors 16 mm too much (was 29), head lamp outline up to 21 mm. The roof is drawn half loaded: 2.53 m; the maker says 2.59 empty and 2.49 laden.

**Limits changed:** the van itself at Normal may have 48,500 triangles (38,000 in 0887a's note), with what is under it 50,500; it has 49,300 – 49,400. The whole van stays inside 60,000. Traffic follows 0885's table (12,000 instead of 6,000) in the old tests too.

**Tests:** here on the 4-core web machine every van and vehicle test passed. GitHub: one `[full run]` (51857982391). Two of its pieces (39 and 48) hung at GitHub while fetching the code, before any test, and were run again on their own (48 twice); then everything was green. The two red runs before it (51842516066, 51848234656) were lane runs on unfinished code: old limits in tests and note. The test of all recesses found the lining 3 mm into the rear lamp's bowl; mended. No subagent in part 2. Opus · High: right for the shape, more than the pictures and the page needed.

**For others:** `kit.decimate` got `turn`, `smear`, `rim_least` (off by default: nothing else changes) – worth taking for 0883b's cabs. 0885a: use `distant` + `distant_wheels`.

# 0887a – The frame: a van from modules, and what fits

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Starts from:** `main`, then merge `claude/gracious-mccarthy-qlbccp` (0883a) and `claude/happy-planck-gw3q4g` (0836e1); queues when 0883a is on `main`
**Area:** `core/vehicles/vans.py`, new `van_frame.py`, by additions `modular.py` (0884a adds to it at the same time: only at the end, merge its pushes), `truck_*.py` not at all, tests, `tasks/0887/VAN-API.md` (early on `main`)

1. **Modules:** type and age · body (closed, half glazed, glazed all round, crew cab, chassis cab single / crew, platform) · wheelbase and overhang · roof (low, medium, high, extra high) · side doors (none, right, both) · rear (two doors, two with windows, 270°, tailgate) · front- or rear-wheel drive, twin rear wheels, four-wheel drive with a higher body · engine or battery · inside · on the roof · at the rear (step, tow bar, lift) · things. A van's length and height are steps as sold (p), not a free slider; a built-on body's are.
2. **What fits:** which length goes with which height and wheelbase, per type; where the twin wheels are; what a raised roof does to racks and garages; what a tow bar or lift takes at the rear. A choice that does not fit is not offered, with its sentence.
3. Fields, space, shared parts and levels are 0883a's; nothing is written twice. A trailer behind a van comes from 0884i.
4. Older projects with `van_draft` open unchanged.

**Independent tester (yes, saved projects are touched):** 5,000 random vans: none crashes, none has two things in one place, each refusal is a sentence.

## Report 0887a (25 Dec 2026)

**What there is now.** A van is put together from modules: six types (city, medium, large, electric, large ten years older, old) with the lengths, wheelbases and roof heights as sold (`REF-vans.md`), seven builds (closed,
crew, half glazed, glazed all round, chassis cab, chassis with crew cab, platform cab), side and rear doors, drive (also twin tyres, and four-wheel with a higher body), engine or battery, four bodies on a chassis, and
things at the walls, on the floor, on the roof, at the rear. What does not fit is refused with a sentence; when a choice pushes something out, that is said. "Must fit under" (a garage) never gives way. Nothing is on offer yet
(`offered=False`): the shapes are 0836e1's six vans made longer, higher, glazed or cut to a chassis cab, and plain shapes for the rest; b – i draw the real ones. What they need: `tasks/0887/VAN-API.md` (its four examples are
run by a test).

**Files:** `van_frame.py`, `van_space.py`, `van_base/`, `van_bodies/`, `van_fit/`, `van_people/`, `vans_first/` (the six, moved out of `designs/`), all in `core/vehicles/`; `modular.py` and `truck_*.py` are not touched. One line in
0883a's `blender/vehicles.py` (`numbers`): a vehicle with front-wheel drive only stopped with an error there.

**Measured** (4-core web machine): 24 random vans full of things 46,300 – 52,900 triangles Normal, 4,700 – 5,200 Traffic, at most 278 Far (300 allowed). A choice answers in 0.3 thousandths of a second as a rule, at worst 0.8 s
(with three programs at work): one that needs length, roof and drive changed together, or that is refused after trying them.

**The independent tester** (one subagent that had not seen the code; about 85,000 changes, 960 things in 300 vans measured on their drawn shapes, 502 older texts) found 17 faults my 77 tests had not. All are mended and its
checks are `tests/test_van_break.py`:

- a choice made could be gone afterwards (82 of 85,000), and a van became a chassis cab by itself or the other way round, without a word about the shelves;
- a crew van's second row stood through the roof (12 cm) and its wall up to 51 cm away from its place in a long van; the load space had no floor;
- the tank stood in the rear wheel, the exhaust in a twin tyre, the lift in the exhaust, step and tow bar in each other;
- a row of seats was refused where windows and no wall make room; damaged texts stopped the reading; sentences held code words or contradicted themselves ("0.80 m wide, 0.80 m are free").

After it about 25,000 more random clicks: every choice was there or refused, no fault. Older projects' `van_draft` opens, reads and draws as before (checked against the old shapes).

**Open:**

- Weights (empty, with twin tyres, with a battery), the width inside, and how far a body may reach behind the axle are **estimates** (named in the note).
- The first vans' doors do not open (`opens=()`): b – d draw them.
- In the old van with twin tyres the brake drum reaches 7 cm into its own rim, unseen; c – d's wheels replace it.
- For 0883a's frame: in `modular._step` a list that got one more thing keeps every older thing too, so none of them can give way; the van's frame goes round it (`VanFrame._step`).

**Runs:** one full run (51812357825, 180 jobs, 28.8 min): green; one real-app job was stopped at 15 minutes because its machine hung while fetching the code, before any test: that job alone was run again (6.6 min). An
earlier push without `[full run]` also ran full (new modules every vehicle test reads) and was replaced by it.  
**Model:** Opus · High was right: the inside and "what gives way" took the most thought. One subagent, the tester.

# 0887c – The look: medium, electric · 0887d – The look: large ten years older, old working van

**Who:** worker each · **Model:** Opus · effort High · **Status:** his OK on b is there (25 Dec); start after 0887b part 2's green run (from its branch) and 0903a's note `tasks/0903/PARTS-API.md`; slots from the start, at least two choices for bumper, headlamps and grille
**Area:** one file per van; `van_kit.py` only by additions at the end

The way of b, points 1 – 6, with `VAN-WAY.md`, and the real ones of "His taste". Medium (Transporter 6.1): two lengths, low and raised roof. Electric (ID. Buzz Cargo): closed face, short nose, wheels far out, two lengths, one roof height; also in two colours. Ten years older (Crafter of the first shape): squarer, upright, tired paint. Old (LT): flat screen in its rubber, drip rail round the roof, chrome or painted bumpers, seat over the front wheels; also as pick-up and with windows.

## Report 0887c (26 Dec 2026)

**What is there:** two vans drawn anew after the real ones, `vans_new/medium.py` (after the Transporter 6.1: 4.90 and 5.30 m, low, raised and high roof; closed, crew, with windows, chassis, crew cab, platform) and
`vans_new/electric.py` (after the ID. Buzz Cargo: 4.71 and 4.96 m, one roof height, tailgate or two doors, two colours), on `van_kit.py` and what both share, `van_more.py`. Their first simple forms are gone.
Both have places for other parts from the start: bumper, headlamps, grille, fog lamps (medium), mirrors, handles, side step. **Two more bumpers, headlamps and grilles each – 12 parts** (`van_parts/medium_fronts.py`,
`electric_fronts.py`), cut from the van's own sheet so that every joint fits. The page for the owner: https://claude.ai/artifact/Nk4q7WStzTEMzWiunckFaz = `tasks/0887_page/c/index.html` (15 points, 50 pictures, glass tables; checked at 390 px).

**Measured** (`tools/van_measure.py`, read from the makers' dimension drawings): every row of both vans within 30 mm / 2°. Largest: medium's screen pillar 22 mm, its length 22 mm; electric's screen pillar 24 mm, door window 23 mm.

| Triangles, short closed van without wheels | Close-up | Normal | Traffic |
| --- | --- | --- | --- |
| Medium | 120,529 | 46,941 | 7,352 |
| Electric | 116,249 | 45,602 | 5,785 |
| Limit | 145,000 | 48,500 | 9,000 |

The 12 parts: at most 10,140 / 1,760 / 228 (limits 12,000 / 1,800 / 240).

**Looked at:** several rounds of my own; then one subagent per van that had not built it, with the job to find and mend faults (three rounds each). Medium: flares, tailgate, rear bumper, high roof, underfloor, hinges. Electric: rear corners,
arches' liners standing out, rear lamps, tailgate joint, spoiler, belly. After them I found the bars of the bumpers torn at Normal and mended that (`van_parts/_nose.py`).

**Taken word for word from task 0903c's branch** (not on `main` yet): `slots.py`'s small additions, one line of `van_kit.py`, one of `tools/van_sheet.py` and the large van's list of slots – 0887b's redrawing had left the large van without
slots, and 0903a's own tests need them. The two branches clash in one place, `REAL` in `tests/test_slots.py`: whoever merges second keeps both (`"large"` then gets its number of parts).

**Changed for all vans:** a closed wheel is drawn as one disc from far (`van_kit.distant_wheels`); before, the electric van's went over the limit of 1,500.

**Tests:** new `test_vans_medium.py` (21), `test_vans_electric.py` (16); `test_van_frame.py`, `test_van_note.py`, `test_van_pieces.py`, `test_van_break.py`, `test_slots.py`, `test_slots_random.py`, `test_parts_note.py` green on the web machine.
In `test_vehicles_core.py` a van's painted door handles no longer count as its width.

**Runs:** one full run (51900566507, 180 jobs, 12.8 min): green at the first try. Before it: `main` merged in, the vans' tests given their real times (`tools/ci_times.json`: `test_slots.py` 1,040 s instead of 100) and
the pieces 7 minutes long instead of 6.5 (`tools/ci_layout.py`): slots, trucks and vans together had brought the plan to 189 jobs, 178 are allowed; 172 now.

**Left open**
- Rear bumper, rear lamps and plate holder cannot be changed yet on these two (the large van's can).
- The doors do not open.
- Electric: a small dark notch at the pillar cover's upper front corner, seen only very close; from 70 m a few dark splinters by the plate. Medium: two small smudges at the rear side field's top edge, seen only in the striped sky.
- 0903a's plain stand-in parts still show in the lists of the large van until 0903c takes them away.

**A mistake of mine on `main` (26 Dec, 06:19 Amsterdam time):** the push of this task's row (0df121c46) took 10,368 files out of `main`: it was committed with `-a` in a helper folder that held only part of the files.
Put back about a minute later (002b34811): the tree of the commit before it plus the two rows, no history rewritten. No branch had picked it up and the merge train's step ran on the whole tree. Lesson: stage the file by name and look at
the commit before pushing to `main`.

**Model:** Opus · High was right: reading the drawings, the panes and the joints took the most thought. Subagents: two reviewers, one per van.

# 0887i – The look: the classic "Bulli", a seventh type

**Who:** worker · **Model:** Opus · effort High · **Status:** his OK on b is there (25 Dec); starts after 0887b part 2's green run (from its branch) and 0903a's note `tasks/0903/PARTS-API.md`
**Area:** `core/vehicles/vans_new/classic.py` (or the place a's note gives) and its own modules; `van_kit.py` only by additions at the end

The owner wants the old Volkswagen Transporter in. The way of b, points 1 – 6, with `VAN-WAY.md`; sizes and glass first, measured from the maker's sheets and photos of the real one (p's point 5 gives the start; what it does not have is measured here).

1. **Two faces, one type:** the first one with the **screen in two halves** (built until 1967) and the one after it with **one curved screen** (1967 to 1979). The years are from general knowledge: check them. The later, square one only if p finds it is seen more often.
2. **What it is built like, unlike the other six:** engine at the rear with its flap and air slots in the rear corners, no bonnet, the driver over the front wheels, a flat front, narrow wheels far in, drip rail round the roof, screen and windows in thick rubber, round lamps, chrome or painted bumpers, small rear window. If a's frame cannot say "engine at the rear, no bonnet", add it there as one more choice, agreed with a's session or after a is on `main`.
3. **Bodies:** closed van · windows all round, also with the small roof windows · crew with a bed, single and double cab · **camper** with a raised or lifting roof, awning, curtains.
4. **Paint:** two colours with a dividing line, one colour, faded and rusty, restored and shining. **Our own** badge, lamp rings and dividing line, as rule 1 says: no maker's sign on the front.
5. Random gives it seldom (old private one, camper, food van, a show van at an event), never as a parcel or building van of today.

Pictures for his OK: both faces from the front corner, front, side and rear corner, the camper with its roof up, the grey picture, the glass table.

## Report of 0887i (26 Dec 2026)

**The classic van is there, with both its faces.** Page for his OK: https://claude.ai/artifact/5MJ8FmotJiTLfRSUdzDj42 (private to him; the same in `tasks/0887_page/i/index.html`: 37 pictures, tick and remark bar, the glass table). No button in the app yet, as for the other vans (0836g).

- **Faces:** windscreen in two halves (until 1967) and one curved windscreen (1967 – 1979; the years as 0887p checked them, `tasks/0887/REF-vans.md`). The square one is left for later, as asked.
- **Bodies, each with either face:** closed · crew · half and all round windows (the early bus also with eight small roof windows) · pick-up with single and crew cab on a bed of its own (flaps, slats, canvas) · camper: lifting roof down or up, fixed high roof, awning, curtains.
- **Engine at the rear:** a power of its own in 0887a's frame, with the raised floor at the rear, the engine lid, air slots (nine pressed ones, or the later sickle) and no bonnet.
- **Paint:** one colour or two along the dividing line · restored, well kept, faded, rusty. Badge, lamp rings and line are our own.
- **Slots (0903a's way):** bumper, rear bumper, headlamps, badge (or a spare wheel, early face only), mirrors, grille (later face only): ten own parts beside the van's own, two or three choices a place, checked on both faces. The large van's slot list was taken from 0903c.
- **Lamps:** the brake light is a glass of its own beside the tail light (GitHub's run asked for it).
- **Random** gives it seldom (weight .15 against 1 and more for the others), as private van, bus, camper or pick-up; the trades of 0887h decide where it is seen.

**Compared with twelve photos of real ones, from fitted cameras, three rounds:**
1. Stance and outline: nose too upright, roof too flat at the rear, later face 14 cm too short, arches too round, tail lamps too low – mended.
2. Lid without its pressed hollow on the later face, bumper ends too wide, wheel housings one could look through, a box standing in the wheels, tail pipe – mended.
3. **By a subagent that did not draw it:** 20 differences and 10 faults of the drawing. Mended: early bumpers 8 cm too high and too round, headlamps standing on a can, window rubbers twice too thick, lid corners and hollow of the early face, V-line made of straight pieces, belt like a skirt instead of a roll, hub caps too small, short wipers, hinge off its seam, later nose without its ledge, roof edge too wide over the later windscreen, sickle too narrow, fuel flap 13 cm too far forward, tail lamps; a camper cupboard through the roof, a torn tent window, the silencer through the sheet, smears over the door's rubber. Left: door handles without a hollow behind them; the roof's crown looks a little high in two photos and right in a third, and its height is the maker's.

**Measured** (`tools/van_measure_classic.py`; the real numbers are worked out from the photos together, good to 10 – 20 mm):

| | early | later |
| --- | --- | --- |
| largest difference of a pane | 21 mm | 25 mm |
| slope of the windscreen | 0.4° | 1.3° |
| length / width / height against the maker's | −1 / +4 / −13 mm | +2 / +18 / 0 mm |
| triangles of the van: Close-up / Normal / Traffic / further away | 98,000 (roof windows) / 47,400 / 5,600 / 970 | – / 46,700 / 5,100 / 980 |
| whole, the same | 124,000 / 53,700 / 7,300 / 1,300 | – / 53,000 / 6,700 / 1,300 |

Outline from the front and the corners: Traffic within 20 mm, further away within 60 mm (99 % of it). From the side the later levels are up to 115 mm off in the gap over the wheels only. Further away the coarse skin is cut along the dividing line, so a white roof stays white.

**Added to 0887a's frame, for any van** (`tasks/0887/VAN-API.md`, "Added with the classic van"): a type's own words and odds, a dividing line, a bed of its own, other rims, the condition of the paint.

**Tests:** `tests/test_van_classic.py` (glass, sizes, limits of every body with both faces, outline from far away, nothing in the wheels' way, beds, slots, 120 random ones); `tools/van_measure.py` knows its underside.
**Subagents:** one, the third comparison. **Sites that were blocked** (drawings, the maker's press page) were not needed: photos and the maker's published sizes were enough.
**GitHub runs:** three stopped by newer pushes while building; the first full one (51887729319) had 5 tests of the shared van and slot files that did not know this van, and one that is not ours: with every new test file a full run passed the rule's 178 jobs. `TARGET_MIN` 7 as in 0908a (the same lines) and the van tests' real times: 165 jobs. The full run after it: 51896211298, green (one piece, `test_render_server.py::test_both_cards_share_the_film_and_the_faster_does_more`, was red once and green when run again: it watches a fast program every 0.02 s and came too late on that runner; not touched here).
**Model · effort:** Opus · High, right for it: the shape is new geometry throughout.
**Open:** queues when 0883a, 0883e, 0887a, 0903a and 0887b are on `main`. 0903c (`claude/kind-lamport-3tl7ah`) also changes the list `REAL` in `tests/test_slots.py`: keep both names there.

# 0887e – Chassis vans and what is built on them

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, `[full run]` green (25 Dec), queues when 0887a, 0883g and 0883h are on `main` · **Starts from:** `main`, then merge `claude/quirky-euler-9v0vp1` (0887a) and `claude/wonderful-davinci-0nd340` (0883g); queues when both are on `main`
**Area:** `core/vehicles/van_bodies/`; takes over 0883g – i's bodies in van size where they exist, never a second copy

Single and crew cab with an open frame behind it, twin wheels where they belong. **On it:** flat bed with sides · tipper to the rear and three ways · box with rear doors or roller door, with a lift · refrigerated box · low box that starts right behind the cab · **walk-in parcel van** · curtain side · glass carrier with frames at the side · service body with shutters · small crane behind the cab or on a corner of the bed (the cranes come from **0897a**; the owner asked for this one on 25 Dec) · cherry picker · recovery bed with winch · beaver tail for a mini digger · road works with arrow board · small refuse tipper · gritter · market and food van with its flap. Each in its real lengths and heights, with its moving parts.

## Report 0887e (25 Dec 2026)

**What there is now.** Sixteen bodies on the large van's chassis cab, crew cab and platform cab, each in its real lengths and heights: flat bed with sides · tipper to the rear and three ways, on wish with a cage · box with rear doors
or a roller door, side doors, a nose over the cab · refrigerated box · low box with a ramp · walk-in parcel van · curtain side with a sleeping box · glass carrier · service body with shutters · cherry picker · recovery bed with winch ·
beaver tail · road works with an arrow board whose lamps shine · refuse tipper with bin lift · gritter · market and food van. Things that go with them: a tail lift behind the doors, one folded under the body, a snow plough.
**Pictures for the owner's OK: `tasks/0887_page/e/index.html`** (84 pictures; one line to copy). Not on offer yet: the page to choose a van is 0836g / 0883m, so no tour stop, PC-check line or function entry.

**Files:** `core/vehicles/van_bodies/` (one file per body, `_kit.py`), `van_fit/tail_lift.py`, `van_fit/plough.py`; additions in `van_frame.py` / `van_space.py` (a body says when it is at work, how far it sticks out, where a load
stands); `looks.py` three colours. Box, refrigerated box, curtain, tipper, drop sides, beaver tail and tail lift are the **trucks' own drawings** with a width (`bodies/`): one drawing, two sizes. Note: `VAN-API.md`, `tasks/layout/0887e.md`.

**Measured** (4-core web machine): a body has 6,700 – 33,000 triangles Close-up, 2,000 – 8,200 Normal, at most 690 Traffic, 48 Far or fewer. The cherry picker's basket floor stands about 7.6 m up: one works at about 9.5 m (the brief's list
says 10 – 14 m for real ones of 3.5 t).

**Found on the way:**

- 0883g and 0883h both gave the truck's `Body` a field `floor` (a number, a function): together the tail lift stopped with an error. It is one field now. **Whoever of the two lands second meets this**: the solution is on this branch.
- The swap body's legs stood 5 cm in a battery (one truck of 500 at random): 2 cm further out, thinner foot.
- The refrigerated box's side-door step hung in the rear wheel (seen in the pictures), beds narrower than the twin tyres let a folded side run into them: both have a test now.

**Open:**

- **No small crane on a van yet:** the cranes are 0897a's (running). 0897a or a follow-up puts one behind the cab.
- Road works, recovery and refuse are drawn for the van here, not taken from 0883i: the owner wants those looks made again (0894).
- The cabs in the pictures are the frame's simple ones until 0887b lands. Only the large van was drawn in pictures; the medium and old ones take the same bodies, tested at random.
- With all sides down the rear one hangs before the lamps, as on a real one. The glass shows as a dark mirror from behind.
- Weights are estimates.

**Independent check:** no subagent; own tests (`tests/test_van_bodies.py`, every choice at every level) and a look for parts that run into wheels and lamps.
**Runs:** one full run (51844567906, 181 jobs): green. One piece (test suite 70) was stopped at 15 minutes with 80 % passed and no failure, inside a test of the parts library that this task does not touch; that piece alone was run again (7.8 min).
**Model:** Opus · Medium was right.

# 0887f – Work and delivery: on the roof, inside, behind the doors

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (his OK on b, 25 Dec; a's note) · **Starts from:** `main`, then merge `claude/quirky-euler-9v0vp1` (0887a) and `claude/cool-gauss-s9znki` (b's large van, for the pictures; merge its part 2 when it is there); queues when 0887b's large van is on `main`
**Area:** `core/vehicles/van_fit/`

**Owner, 25 Dec: "bull bars, headlights, lights around, able to change many kinds of parts"** – so besides the list below:
- **Front bars:** low tube, tube with lamps, full guard for four-wheel drive; polished, black, body colour; 0, 2 or 4 lamps.
- **Lights all round, each a choice:** roof light bar (round, LED), beacons, long amber bar, flashing lamps in the grille and at the rear, work lamps at the sides, rear and over the side door, marker lamps along the roof, light in the side step, lit load space. They shine (0836a); what R48 does not allow on the road says so.
- Every choice as a picture on the page, plus eight whole vans, by day and at dusk.


- **On the roof:** rack, bars, ladders, pipe tube, walkway, cooling unit, beacons, light bar, aerials, solar panel.
- **Inside, seen through open doors and windows:** bulkhead, wood or plastic lining, lashing rails; **workshop** (shelves, drawers, vice, bench) for electrician, plumber, welder, wind-turbine and cable crews; **parcels** (shelves, roll cages, sacks); pallets, cooled crates, tools, cable reels, gas bottles in their holder; empty, half, full.
- **Outside:** tow bar, rear step, parking sensors, roof ventilator, side bars, window grilles, mud flaps, red-yellow and orange marks for road works, hatched rear, number and warning plates. Company lettering comes from 0883k.
- **A look per trade** as one click, made of the above: parcel service, builder, electrician, plumber, painter, gardener, cleaner, port service, offshore crew van, road works. No real company.

# 0887g – People

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, `[full run]` green (25 Dec), not queued: waits for 0887b's large van on `main` · **Starts from:** `main`, then merge `claude/quirky-euler-9v0vp1` (0887a) and `claude/cool-gauss-s9znki` (b's large van); queues when 0887b's large van is on `main`
**Area:** `core/vehicles/van_people/`

The people versions of Volkswagen first (Caddy, Caravelle, Multivan, California, Grand California, Crafter minibus). Windows all round as real panes in their frames (fixed, sliding, tinted), by the glass rules of b, for each length. Minibus with 8 and with up to 22 seats · hotel or airport shuttle with luggage rack · taxi · crew van (two rows, load behind a bulkhead) · wheelchair van with ramp or lift · school bus of van size · ambulance and rescue van with a raised roof and blue lights (0836a's lamps, off unless asked) · camper, plain and with a raised roof, awning and side windows. Seats in rows by the length, belts, headrests, grab handles, floor, lit inside at dusk; step that comes out, sliding door, electric or by hand. People in it: the app's own persons (0155) as a choice, driver alone, half full, full.

## Report 0887g

**There is:** everything people need in a van, as parts the frame puts together. In the lists of every glazed van: seats, a whole minibus, a driver and passengers, wheelchair place, ramp, lift, stretcher, medical cabinets, blue lights, kitchen, wardrobe, washroom,
bed, table, lifting roof, high roof, awning, entry step, taxi and school signs, suitcases, air conditioning. Sixteen vans put together ready for 0887h. Page: `tasks/0887_page/g/index.html`.

- **Windows:** real panes with print, rubber and inner frame, cut into any van's sheet, shared out by the length; clear, tinted or dark; fixed or sliding. The six first types use them, and they were tried on 0887b's large van.
- **Seats by the length:** passenger seats, without the driver: 8 or 11 in the medium van, 16 / 19 / 22 in the large one's three lengths. Too many people for what it may weigh: it takes twin tyres (or says why not).
- **People:** the app's own persons, nobody / half / full / children; the driver's hands lie on the wheel in every type (measured, under 4 cm).
- **Lamps:** blue lights stay off in every state unless switched on; passengers' lamps are on at dusk while it drives.
- **Triangles** for the parts at Close-up: most under 6,700; a longest minibus half full about 108,000 for the whole van, before 0887b's new shape.

**Not there:** a sliding door that opens is the van type's own (b, c, d); the ramp and the lift at work can be chosen as soon as a type says its rear doors open. Vans are not offered in the app yet, so no tour stop, PC-check line or guide text: they come with 0887h.
**For b:** its large van has no place in the frame yet; the pictures dress it as one for the moment (`tools/van_people_sheet.py`). `van_kit.py` and `large.py` still use the material `trim`; `van_trim` is the darker one meant for vans.
**Found on the way and mended in the frame:** deep things on the left and the right wall could stand inside each other; a van that got windows by itself had no choice of glass. (Adding one more thing beside a grown shelf has to be done one way: said in the note.)
**For the lead:** `tests/test_parts_kinds.py` (0859) now takes about 13 minutes of computing time (5 on 3 cores), `tools/ci_times.json` still says 45 seconds: its piece will be stopped again and again until it is split or its time is recorded.
**To queue, once 0883a, 0887a and 0887b's large van are on `main`:** merge `main`, wait for green, `python3 tools/merge_train.py --queue --task 0887g --no-version` (nothing the user sees yet).
**Changed in others' files:** `van_body.py` (the steering wheel leaned the wrong way), `van_frame.py` / `van_space.py` (seats in front, things at the rear doors, weight of people), `core/lamps.py` (two functions, one kind), `looks.py`.

**Tests:** `tests/test_van_people.py` (39), `tests/test_van_frame.py` takes every new part at every level. No subagent. One `[full run]` (51845129974, green): four of its 173 jobs were stopped at their 15 minutes and run again once; three had hung on GitHub while fetching the code, the fourth is `test_parts_kinds.py` of the parts library.
**Model and effort:** Opus, Medium: right.

# 0887h – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883l and 0883m, and two of e – g
**Area:** rows for vans in 0883l's use table, the van groups on 0883m's page, starter set, tour, PC check, guide

Uses as rows (each trade of f, parcel, food, rental, building firm, port, wind farm crew, road works, minibus, taxi, camper, a private old one): types and ages, lengths and heights, body, things, paint, dirt, load, how often and where. Places of 0883l get their vans: town, port, building site, wind farm, farm road. Own set-ups are saved by 0883m as for trucks. Twelve ready vans. **Prove it** as 0883l: 5,000 random ones pass a's checks; 48 pictures on one sheet, looked at one by one.

## Smooth surfaces: what 0910 found here (26 Dec 2026)

The shared kit is mended on `claude/determined-hypatia-0av7vm` (0910, lands after 0891b): **merge it in when it is on `main`**, change nothing in `kit.py` for it. The whole list: `tasks/0910/FOUND.md` there. `tests/test_smooth_kinds.py` then runs on GitHub: the first design of every kind may be 60 uneven at most.

- **0887b, b2, c, d, i (`van_kit.py`):** the van's own thinning loses the kit's mark, so the shine is never put right. Two changes: what `Stairs.to` gives back keeps `sheet` of the piece it started from (`replace(q, sheet=self.p.sheet)`), and `done` ends in `Model(lit(fewer(out, self.level)), …)` with `from .kit import lit`. Tried on the large van: BODY 523 → 200, ROOF 194 → 140, FRONT DOOR 90 → 76 (1 = just over what one sees). Then lower the van's own line in `tests/test_smooth_kinds.py` (`MOST`, 420 now).
- Left after that comes from thinning the skin itself: dents of 6 – 7° in ROOF and BODY, steps of 8 – 10° at FRONT DOOR and SIDE PANEL.
