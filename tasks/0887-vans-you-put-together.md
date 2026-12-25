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

# 0887b, part 2 – Mend the large van, land it, then the small one (same session, branch `claude/cool-gauss-s9znki`)

1. **Door handles, made again,** all three places (front door, sliding door, rear). Now: a flat bar lying across an oval black hole, wider than the hole, so it looks like a letter-box flap. After the real one: bowl and grip of one width, the grip hinged at one end and rounded towards the hand, following the door's bend, room for the fingers behind it, a lock beside or in it, the bowl's edge folded into the sheet. Measured on a photo; a close picture beside it.
2. **Number plate at the rear:** a black shape runs slantwise through the grey recess, above and below the plate. The recess (`PLATE BOWL`, 30 mm) seems to cut through something dark behind the door's sheet: find the cause, do not paint it over. The recess even, the plate flat on its holder, its lamp above it throwing light on it. Check **every other recess** for the same (rail, tail lamps, fuel flap, handles).
3. **Over the wheel arches,** front and rear: now a thin flat bow laid on the sheet, the rear one squeezed, ending in a point. After the real one: a flare that grows out of the side, widest over the wheel, runs out softly to the door and the sill, with an even edge round the wheel. Compare by outline from the side and by a cut through it at three places.
4. **Edges and rough places, all six sizes, Close-up and Normal.** Find them all: grey and with a striped sky, all round from 1.5 m, list, mend, same pictures again. The lead sees: two bright splinters above the rear wheel arch; small dents along the fold between the two side panels, and at the panels' lower corners; a nick where the front arch meets the dark strip; hairlines at the ends of the dark strip. Straight things straight, round ones in one even curve.
5. **Traffic, new limit 9,000 triangles for the van itself,** nowhere more than 10 mm off Normal's outline; **Traffic, further away: 1,000,** at most 27 mm off (table in 0885). Pictures from 25, 60, 70 and 150 m, before and after.
6. **Into the frame:** merge 0887a's branch (`claude/quirky-euler-9v0vp1`); the van as `MODULE = Van(…)` by `VAN-API.md`. `VAN-WAY.md` gets what was learned.
7. **Land the large van alone:** `[full run]` green → report, page brought up to date, queue when 0887a is on `main`. **No second OK needed;** what he still finds goes into 0903c. **Then** the small city van in a new session ("continue task 0887b from its branch, part 3"), with 0903a's slots, handles and arches as mended here; it stops for his OK.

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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start (his OK on b, 25 Dec; a's note) · **Starts from:** `main`, then merge `claude/quirky-euler-9v0vp1` (0887a) and `claude/cool-gauss-s9znki` (b's large van); queues when 0887b's large van is on `main`
**Area:** `core/vehicles/van_people/`

The people versions of Volkswagen first (Caddy, Caravelle, Multivan, California, Grand California, Crafter minibus). Windows all round as real panes in their frames (fixed, sliding, tinted), by the glass rules of b, for each length. Minibus with 8 and with up to 22 seats · hotel or airport shuttle with luggage rack · taxi · crew van (two rows, load behind a bulkhead) · wheelchair van with ramp or lift · school bus of van size · ambulance and rescue van with a raised roof and blue lights (0836a's lamps, off unless asked) · camper, plain and with a raised roof, awning and side windows. Seats in rows by the length, belts, headrests, grab handles, floor, lit inside at dusk; step that comes out, sliding door, electric or by hand. People in it: the app's own persons (0155) as a choice, driver alone, half full, full.

# 0887h – Random by use, on the page

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for 0883l and 0883m, and two of e – g
**Area:** rows for vans in 0883l's use table, the van groups on 0883m's page, starter set, tour, PC check, guide

Uses as rows (each trade of f, parcel, food, rental, building firm, port, wind farm crew, road works, minibus, taxi, camper, a private old one): types and ages, lengths and heights, body, things, paint, dirt, load, how often and where. Places of 0883l get their vans: town, port, building site, wind farm, farm road. Own set-ups are saved by 0883m as for trucks. Twelve ready vans. **Prove it** as 0883l: 5,000 random ones pass a's checks; 48 pictures on one sheet, looked at one by one.
