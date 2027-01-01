# 0836 – Vehicles: lamps that work, many set-ups, placed and changed with a click (0836a – h)

**Started by:** owner, 22 Dec 2026 (his words are at the top of the addition in `tasks/0826-vehicles-that-look-real.md`)
**Order:** **a** done · **b**, the frame · then one task per type, c1 – f4, first **c1 and e1** (table under "How it goes on") · **g** beside them once b is on `main` · **h** last
**Not:** driving, steering, paths (0598's picks) · the lifting cranes (0807) · parts to resize (0827: wheels come from one place, agree in b)

## Goal

A road, quay, yard or building site fills with European vehicles that look real by day and by night. No two need to be the same, and each can be changed after it stands there.

## What the owner asked for, and where it is

| Wish | Part |
| --- | --- |
| Headlights, extra lights and worklights that work | a |
| Typical European cabs in many set-ups: tractor, box, curtain side, tipper, loader crane … | b, c |
| Trailers for trucks and for cars | d |
| Vans, SUVs, cars | e |
| Machines on wheels (forklift, telehandler, reach stacker …), by 0826's list | f |
| Colours, paint schemes | b (how), c – f (sets) |
| Random, choose when placing, change afterwards | g |

## Rules for every part

1. **From real ones.** The way of `tasks/0826/REFERENCES.md`: links, measured sizes, outline within 2 % / 30 mm. Sizes and layout come from real vehicles; badge, name, grille pattern and lamp signature do not. No reference picture in a repository.
2. **Where it runs:** where 0826 found that pictures can be seen. The lead writes the place in the start sentence.
3. **Legal sizes** hold for road vehicles (Directive 96/53/EC, Annex I; read again at the source): single vehicle 12.00 m · with semi-trailer 16.50 m · truck and trailer 18.75 m · width 2.55 m, refrigerated 2.60 m · height 4.00 m · king pin to the trailer's rear 12.00 m. A wide or long load gets its marks and beacons.
4. **Four levels since 25 Dec** (owner: "simple and detailed versions"): Close-up, Normal (≤ 60,000), Traffic (≤ 6,000), Far (≤ 300): the table in `tasks/0885-simple-and-detailed-vehicles.md`. Vans, cars and machines get Close-up in their round 2.
5. Wheels, axles, steering, doors, tail lift, crane, tipping body and landing legs are parts of their own with their hinge where it really is, so they can be posed now and driven later.
6. **Pictures for the owner's OK before queueing:** each set-up by day at 5 m, one line-up, one at dusk with the lamps on.
7. One green `[full run]`, `changes/<part>.md`, report, queued.
8. **Depth** (owner, 25 Dec): built from pieces in front of and behind each other, by the rule in `tasks/0885-simple-and-detailed-vehicles.md`. Vans, forklifts, cars and machines get it in round 2, one design first for his OK, then the rest.

---

# 0836a – Lamps that work (vehicles, ships, machines)

**Who:** worker · **Model:** Opus · effort High (light, render time, both engines) · **Status:** done (23 Dec) · **Branch:** `claude/gifted-thompson-9ph15u`
**Area:** new `core/lamps.py`, new `blender/lamps.py`, tests, one tour stop, `tasks/0836/LAMPS-API.md`
**Not:** `weather_sky.py` and today's Work lights (they stay as they are; use their way where it fits) · any vehicle or ship shape · `props.py` beyond additions at the end

**Goal:** a lamp is one thing: glass, reflector, glow and real light, with a kind that knows its colour, beam and when it is on. Vehicles (0836), ships (0837) and the crane trucks use the same one.

1. **Kinds.** Road, from UN Regulation 48 (colours and places read at the source, with links): dipped and main beam, daytime, front position, indicators and hazard, stop, tail, rear fog, reversing, number plate, side markers, end-outline markers, work light, beacon, cab light. Reflectors and the reflecting contour tape shine only when a light hits them. Sea, from COLREG rules 21 – 27: masthead, side lights, stern light, towing, all-round red / white / green; with the arcs they are seen over, so a side light vanishes when you look from the other side. Deck floodlight, search light, lit windows.
2. **Look:** lens and reflector that read as glass by day, switched off. On: bright lamp, glow that never burns out to a white square, a beam on the ground in the right shape (dipped beam with its cut-off), a visible cone only in mist or rain.
3. **States for a whole vehicle:** Off · Auto (on from dusk, as the floodlights) · Parked · Driving · Braking · Turning left / right · Hazard · Working (work lights and beacon). A single lamp can be set by hand on top.
4. **Blinking and turning** (indicator 1 – 2 times a second, beacon) without Python while playing: plain drivers or keys, right at any frame and in the render queue.
5. **Cost.** Real light only for lamps that are on, near the camera and matter; the rest glow. Find the limit by measuring: 1, 10 and 100 vehicles with lamps on, Cycles and EEVEE, time and noise against the same scene without. One setting: Few · Normal · All.
6. **The 3D page:** lamps glow there, no real light.
7. `LAMPS-API.md` early on `main` (`[skip ci]`): how a model names its lamp faces, the kinds, the states, one example. 0826 is running and waits for it.
8. A test bench of plain boxes with every kind, pictures by day, dusk, night and rain. **The owner's OK before queueing.**

**Done when:**
- [x] every kind has colour, beam, arc and state, each with its source; tests
- [x] an older project and today's Work lights are unchanged
- [x] times table; one green `[full run]`

## Report – 0836a (22 Dec 2026)

**What is there.** `core/lamps.py` (34 kinds, states, flashing, which lamps get real light, places, ready shapes),
`blender/lamps.py` (materials, glow, beams in the air, real lights), `blender/lamps_bench.py` (truck, trailer, van and
ship of plain boxes), the setting **5 Scene & Render > Weather & time > Vehicle lamps that light the ground** (Few ·
Normal · All; the row shows only when a project has such lamps), the 3D page's lamps, tour stop "Vehicle lamps at
night", PC check line `scene.vehicle_lamps`, guide section, `tasks/0836/LAMPS-API.md`.

**Read at the source:** UN R48 (EU Official Journal, 2019), UN R65 (text of 1986), COLREG (text of 1972); links in
LAMPS-API.md. Later amendments of R65 and of COLREG's Annex I were not read. Reading them changed: the towing light's
"yellow" (it is amber), the dipped beam's edge (1.0 – 1.5 % down), the way a beacon turns (clockwise from above).

**Times** on the 4-core web machine, no graphics card; on the owner's PC not measured. Best of 3, 480 x 270; noise = RMS
between two seeds, picture 0 … 1, without denoising.

| Cycles, 16 samples | without | Few | Normal | All |
| --- | --- | --- | --- | --- |
| night, 1 vehicle | 1.71 s · 0.014 | 2.08 s · 0.015 (6 lights) | 1.95 s · 0.018 (18) | 2.19 s · 0.018 (27) |
| night, 10 | 1.93 s · 0.014 | 2.40 s · 0.017 (35) | 2.20 s · 0.025 (125) | 2.55 s · 0.045 (195) |
| night, 100 | 2.18 s · 0.014 | 2.67 s · 0.018 (350) | 3.07 s · 0.033 (1,250) | 6.63 s · 0.074 (1,950) |
| mist, 10 | 2.27 s · 0.002 | 4.75 s · 0.007 (35) | 4.87 s · 0.011 (125) | 5.43 s · 0.030 (195) |

Changing the frame with 100 vehicles: Few 25 ms, Normal 72 ms, All 135 ms.

| EEVEE, software drawing, 160 x 90, 1 sample | without | Normal |
| --- | --- | --- |
| night, 1 vehicle | 3.9 s | 6.6 s |
| night, 10 | 5.1 s | 9.7 s (125 lights) |
| night, 100 | 6.5 s | 34.3 s (1,250 lights) |

So: Normal is right up to about 10 vehicles, Few for a full road or yard; in mist the beams cost about as much as the
rest of the picture.

**Learned:** Cycles' light tree takes a flat spot (scaled) for a round cone and puts lights close together in one group
with the strength of the strongest and the width of the widest. A weak wide light beside a strong narrow one drew
nearly all samples where neither shines, and other lamps came out as grain with a hairline after denoising. Lights at
one place get about the same width. Without the light tree every picture had twice the noise.

**Known limits.** EEVEE does not keep the beams in front of far foggy hills (Cycles does). Road beams in mist take z = 0
of the lamp's mesh as the road. A camera cut by a timeline marker reaches the lamps' distance one frame later.

**Pictures:** approved by the owner on 23 Dec 2026: `tasks/img/0836a_lamps.jpg` (day, dusk, night, work, reflectors, rain, mist, ship from the left / right / behind / in mist; plain boxes).

**Runs:** lane run 51196325082 red (the tour stop stood after another chapter's stops: order 1810 → 285), lane run 51279421492 after merging main green (36 jobs, 13.4 min). Full run 51302187230 on b593f194 (main merged once more) green at the first try, 23 Dec: 179 jobs, 25.6 min. So three runs: one red for the stop's place, one after the merge, the one full run.

**Model:** Opus · High, right for this task (light and render time took most of the work).
**Model / effort:** Opus · High – right: light, two engines, exact flashing without scripts.

---

**0826's picks (owner, 23 Dec 2026, all ★):** our own shapes, made in code from one smooth body · port and factory first: tractor, van, trailers (flat, container, low loader), forklift, reach stacker, self-propelled trailer, terminal tractor, trucks with a box or a crane, telehandler, heavy forklift, pickup, cars · set-ups for heavy and long loads first: flat bed, low loader, container trailer, loader crane, curtain side, box with tail lift · paint as seen on the road, plus one scheme with the company's colour and logo · Choose or Random, changed later with Change… · one vehicle page, opened from Add prop, Things around, the roads and the Assets window · good from about 5 metres; near, light and far. Prototype: branch `claude/jolly-rubin-2yy3wf`, `tasks/0826/proto/`; what is not good enough yet stands in 0826's report ("Not yet": the tractor's roof edge and nose, the van's bumper). Each task starts with its reference sheet (`tasks/0826/FROM-PICTURES.md`). **0836f is split:** f1 port (forklift 3 t and 16 t, reach stacker, terminal tractor), f2 site (self-propelled trailer, telehandler, aerial platform, wheel loader, excavator).

# 0836b – The vehicle kit: one vehicle from its choices

**Who:** worker · **Model:** Opus · effort High · **Status:** running (23 Dec) · **Branch:** `claude/gracious-archimedes-jgjw35`; **lands after 0836a**, whose names for lamps are fixed (`tasks/0836/LAMPS-API.md`)
**Area:** new `core/vehicles/` (`__init__.py`, `kit.py`, `spec.py`, `paint.py`), new `blender/vehicles.py`, tests, `tasks/0836/VEHICLE-API.md`

1. **A vehicle is one small text of choices** (kind, cab, axles, body, trailer, load, paint, dirt, lamps, doors, number), saved in the project; the shapes are made from it and shared between equal vehicles. An older vehicle keeps its shape when a kind is improved.
2. **What fits together** is known: a tipper has no tail lift, a crane sits behind the cab or at the rear, the trailer fits the coupling, legal sizes hold. A choice that does not fit is not offered.
3. **Paint schemes:** one colour · two colours with a line · cab in one, body in another · stripes · company scheme from the brand kit (colour + logo) · contractor yellow / orange with hatched rear · plain white. RAL colours. Weighted by what is seen on the road, so random does not make a rainbow. Dirt 0 – 1, stronger low down and at the rear.
4. **Random from a number (seed):** same seed, same vehicle. Ranges can be held: "trucks only", "white vans", "these three colours".
5. Invented number plates in a plain European form, never a real one.
6. **The van and the tractor of 0826** are the first two in it.

## Report – 0836b (23 Dec 2026)

**What is there.** `core/vehicles/` (the text of choices, what fits, legal sizes, random, paint, plates, the shape tools, a large van and a truck) and
`blender/vehicles.py` (put down, change, remove, lamps, levels, logo, ready to drive). How to use it and add kinds: `tasks/0836/VEHICLE-API.md`.
The van: doors closed / driver's door / open at the back, pallets, light bar. The truck: tractor or box, day / distribution / sleeper / high-roof cab, light bar,
driver's door. Pictures: `tasks/img/0836b_day.jpg`, `0836b_lineup.jpg` (kinds held, the rest drawn by number), `0836b_dusk.jpg`, `0836b_company.jpg` (a made-up company).

**0826's "not yet" points.** Against the measured outline: the van's nose and bumper within 40 mm (two slots, under the grille and in the lip, are 72 and
96 mm deep), its roof within 32 mm; the tractor's front, roof and back wall within 24 mm, on the two steep roof corners 60 mm in height (under 30 mm square to the roof).
The study's front doors swung into the cab: turned round, with a test.

**Measured (web machine, 4 cores, no graphics card).**

| | Van | Tractor | Box truck |
| --- | --- | --- | --- |
| Triangles near / light / far | 59,331 / 5,871 / 268 | 59,201 / 5,783 / 290 | 58,940 / 5,808 / 290 |
| Made the first time | 5.5 s | 4.4 s | 4.8 s |

| Vehicles drawn by number | Shapes | Put down (shapes made or read) | A frame | Project file | More memory |
| --- | --- | --- | --- | --- | --- |
| 1 | 1 | 1.5 s | < 0.1 ms | 2.8 MB | 404 MB (Blender's render included) |
| 50 | 9 | 16 s | 0.2 ms | 19 MB | 634 MB |
| 200 | 14 | 25 s | 0.8 ms | 30 MB | 745 MB |

**Changed in 0836a's files:** `Lamp.ahead` (new last field) and its use in `blender/lamps.py` `_light`: a pair of headlamps shines as one light between them, and
that stood inside a curved nose, so the road stayed dark.

**Not here:** a button, tour stop, PC-check line and guide (0836g), the 3D page (0836h; "2 vehicles" stands under what is left out).
**Open:** how often a colour is seen: only the white and silver vans have a count behind them (Britain, 2012), the rest is an estimate. The plate form is unlike every ordinary
series on the page read; Germany, Austria and Switzerland were not described there.
**Model:** Opus · High, right for it (shapes, shading, sharing). **Subagents:** one, to read a web page; no independent tester (the second AI reviews after the merge).

**Added after the owner's answer (24 Dec).** "The principle is OK": the van and the truck are drafts now and are made again (c1, e1).
- **`design` is a choice of every kind.** `core/vehicles/designs/<id>.py` = one design per file, found by itself, the file's name is its id. A design makes the shape and says
  which of its kind's choices it is made with (`only`), its own rules, version, weight, a colour that suits it. No list that two tasks edit.
- **Choosing:** `V.designs_of(kind)` = what a page shows, `V.options(sp, "design")` = what fits the other choices, `V.change(sp, design=…)` = another design in its place, the rest gives way.
  Random draws one, or holds one, several, or how often each. A design this app does not know (a newer app's) stays as it is and is named.
- **Drafts:** `van_draft`, `truck_draft` with `offered=False`: never shown, never at random, made when asked for by id.
- **Choice sheet:** `tools/vehicle_sheet.py <kind>` – every design, three cameras, one light, grey and one colour, the page with ticks, remarks and a Copy bar (tried in a
  browser). 11 s a picture on the web machine, six pictures a design: about 7 minutes for six designs.
- `VEHICLE-API.md` section 6 = how to add a design; module notes in `tasks/layout/0836b.md`.
- For 0836g: the drafts are all there is until c1 or e1 lands, so Random says "No vehicle fits what is held" unless a draft is held by its id.

**GitHub runs:** one lane run (two red pieces: my test file left the app switched on, mended; the test tour over its 10 minutes on a slow machine, known), a second lane run (only the test tour, over its time again),
and one full run (51621980046: green at the first try, 58 minutes, most of it waiting for free machines).
**Queued with `--as-merged`,** because the check named two files of my merge of `main`; nothing is lost. `tests/data/steps_0585g/dump.json.gz` is `main`'s own, byte for byte: this
branch never changed it, its older copy came from `main` 0.2.651 through 0836a's branch; written again from the merged code it comes out the same (420 records, 0 different).
`tests/data/compat/fields.json`: `fr_wake_map` names one file more than on `main` (`pccheck/lines/scene.py`, which does use it), found by `compat_fields.py --record`.
 Model: Opus · High; one subagent read web pages, nothing else.

---

# How it goes on (owner, 23 Dec 2026, on 0836b's pictures)

**"The principle is OK, but I want different tasks to create the different vehicles, and from that I get multiple of each type of vehicle to choose from which one to add to the project. And get the looks I want. So also a task to redo these ones, and multiple tasks to make more options to choose from."**

So: **0836b is the frame and goes in; its van and its truck are drafts and are made again (e1, c1).** Every type has a task of its own, and every task gives **several clearly different designs** of its type, not one design in several colours.

**Design** = the whole look of one vehicle: proportions, face, roof line, windows, lamps, wheels, details. Cab length, body, paint, doors and dirt are choices *within* a design.

## The way of every task c1 – f4: two rounds

1. **Round 1, the choice sheet (early, within the first third of the work).** Six designs, or as many as the table says, far enough made to judge the look: right proportions, face, windows, lamps, wheels; bodies and insides may still be plain. Each one from the same three cameras (front corner at eye height, side, rear corner), in the same light, all in one mid-grey and beside it in a colour that fits. One page `tasks/0836_page/<part>/index.html` with numbers, a tick per design, a line for remarks and a Copy bar. Then stop: **"WAITING FOR YOU:"**. He may take any number, ask for a mix ("the face of 2 on 5") or say what is missing.
2. **Round 2, finished.** The designs he took, with all their set-ups, near / light / far, lamps, moving parts. Pictures again for his OK, then `[full run]`, report, queued. What he did not take does not go into the app.

**What makes designs different:** another age (today's · ten years old · an old working one), another class (light · heavy), another purpose (long distance · town · building site), another shape (short bonnet, round, square), not another colour. Put side by side in grey, everyone must see at once that they are different vehicles.

**What he saw in the drafts (lead's reading of the pictures; mend it in c1 and e1):** all trucks have the same face with one very large grille of plain slats, wide flat surfaces and hardly any joints, steps or mirrors with depth; the glass is nearly black by day; the red and the orange truck differ from the blue one in paint only. The van's face is small and flat against its body.

The house rules above stay: sizes from real ones, our own design, no make's badge, name, grille pattern or lamp signature.

| Part | Type | Designs in round 1 | Model · effort | Waits for |
| --- | --- | --- | --- | --- |
| **c1** | **Truck cabs and tractors, made again** | 6 | Opus · High | 0836b |
| **c2** | Truck bodies (box, curtain, flat bed, tipper, tank, mixer, hook lift, loader crane …) | 2 – 3 per body | Opus · High | c1 (chassis) |
| **d1** | Semi-trailers: curtain, box, container, flat bed, tipper, tank, low loader, extendable, heavy modular | 2 per kind | Opus · Medium | 0836b |
| **d2** | Drawbar trailers and trailers behind cars and vans | 2 per kind | Opus · Medium | d1 (same file) |
| **e1** | **Vans, made again** (small, medium, large; closed, windows, crew, chassis with a body) | 6 | Opus · High | 0836b |
| **e2** | Pickups and SUVs | 4 pickups, 4 SUVs | Opus · High | e1 (body tools) |
| **e3** | Cars (small, hatchback, estate, saloon, electric) | 8 | Opus · High | e1 |
| **f1** | Forklifts and telehandlers | 4 forklifts from 2 to 16 t, 3 telehandlers | Opus · Medium | 0836b |
| **f2** | Port machines: reach stacker, terminal tractor, empty-container handler | 2 – 3 each | Opus · Medium | f1 |
| **f3** | Building site: wheel loader, excavator on tracks and on wheels, dumper, aerial platform | 2 – 3 each | Opus · High | f1 |
| **f4** | replaced by **0889** (25 Dec): `tasks/0889-heavy-transporters-you-put-together.md` | – | – | – |

**First: c1 and e1,** the two he saw. One owner per file; parts of the same table row's file wait for each other.

---

# 0836b – addition before it lands (23 Dec, lead)

The principle has his OK. Before the merge, a small change so that the tasks above can run side by side:
1. **`design` is a choice of every kind.** Each design is a file of its own in `core/vehicles/designs/`, found by itself, with an id that never changes, a title and the kind it belongs to. No list two tasks would both edit.
2. The page (0836g), Random and `options` know designs: hold one, hold several, weight each.
3. **The van and the truck of today become drafts:** `offered=False`, so never shown and never at random; asked for by id they still work (tests, 0847).
4. A tool that makes the choice sheet of one kind: every design, three cameras, same light, grey and one colour, as pictures plus the page with the Copy bar.
5. `VEHICLE-API.md`, section 6 says how to add a design.

Then merge `main`, `[full run]`, report, queue. No new pictures for his OK.

---

# 0836c1 – Truck cabs and tractors, made again

> **Closed with round 1 (owner, 25 Dec 2026):** the six types are right, the looks and the windscreens are not, and trucks must be put together freely. **It goes on as `tasks/0883-trucks-you-put-together.md`**, which starts from this task's branch `claude/brave-fermi-bcgoau`. Its session has nothing more to do.

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0836b · **Area:** `core/vehicles/designs/truck_*.py`, `trucks.py`

Six designs, for example: long distance of today with a rounded nose · long distance of ten years ago, squarer · distribution truck, low and narrow with large side windows · building-site truck, high, steel bumper, small lamps behind grids · electric truck with a closed face · an old working truck. Per design the cabs that fit it (day, sleeper, high roof, crew). Chassis 4×2, 6×2 with lifting axle, 6×4, 8×4; side guards, tanks, spare wheel, mudguards. Extras: roof bar with lamps, beacon, sun visor, air deflector, tool boxes.
**Close by it must hold at 5 m:** door joints, steps, handles, wipers, mirrors with arms, lamps with depth, a cab one can look into by day.

# 0836c2 – Truck bodies

> **Replaced by 0883g, h, i (bodies) and 0883j (cranes)**, 25 Dec 2026.

**Who:** worker · **Model:** Opus · effort High · **Status:** open – after 0836c1 · **Area:** new `core/vehicles/truck_bodies.py`

Box with tail lift · curtain side · refrigerated · flat bed and drop side · tipper · hook lift with container · loader crane behind the cab or at the rear (shapes of 0807d) · tank · concrete mixer · container carrier · breakdown truck · road-works truck with arrow board. Two or three designs of each; every body fits every cab design it is allowed on.

# 0836d1 – Semi-trailers

> **His picks, 25 Dec 2026: all twenty.** He also wants more kinds, free sizes, steering, moves, a randomizer and own set-ups: that is `tasks/0884-trailers-you-put-together.md`, not this task.
> **Round 2 is therefore short:** the twenty go in as they are (`offered=True`), moving parts named with their hinge, tests, `changes/0836d1.md`, `[full run]`, report, queue. **Soon: 0883a and 0884a build on it.** Not here any more: hoses, "Put a machine on it", moves in the app, close-up pictures, tour stop, guide (0884c, d, j, k, m). No new pictures for his OK.

**Who:** worker · **Model:** Opus · effort Medium · **Status:** running (25 Dec) · **Branch:** `claude/dreamy-pasteur-ejw2ug` · **Area:** new `core/vehicles/trailers.py`

Curtain side, box, refrigerated, flat bed, container (20 / 40 / 45 ft), tipper, tank, low loader with ramps, extendable for long parts, modular with many axles for heavy loads. Landing legs down when parked alone; hoses between truck and trailer hang and turn with it. **Put a machine on it:** the bed's height and place are known, so the user's model can be set on it.

# 0836d2 – Drawbar trailers, and trailers behind cars and vans

> **Replaced by 0884i**, 25 Dec 2026.

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – after 0836d1 · **Area:** `core/vehicles/trailers_small.py`

Two- and three-axle, curtain side, tipper, flat. Small open box, twin-axle flat bed, closed box, car transporter, small excavator trailer, boat trailer, cable-drum trailer.

# 0836e1 – Vans, made again

**Closed with round 1 (owner, 25 Dec 2026):** the types stay, looks, glass and depth do not → `tasks/0887-vans-you-put-together.md`, whose b starts from `claude/happy-planck-gw3q4g`.

**Who:** worker · **Model:** Opus · effort High (curved bodies) · **Status:** round 1 done (24 Dec), waits for the owner's picks · **Branch:** `claude/happy-planck-gw3q4g` · **Area:** `core/vehicles/designs/van_*.py`, `vans.py`

Six designs over three sizes: small city van · medium van, low · large van with a high roof, today's · the same class ten years older and squarer · electric van with a closed face · an old working van. Two lengths and two heights where they exist; closed, with windows, crew, chassis with box / tipper / flat bed. Workshop fit-out behind open doors, roof rack, ladder. Seats and wheel seen through the glass.

## Report 0836e1 – round 1 (24 Dec 2026): six designs, waiting for the owner's picks

**Choice sheet:** `tasks/0836_page/e1/index.html` (6 designs x 6 pictures, same cameras and light, grey and in a colour).
**Made:** 1 `van_city` · 2 `van_medium` · 3 `van_large` · 4 `van_large_old` · 5 `van_electric` · 6 `van_old`, on one shared file
`core/vehicles/van_body.py` (notes: `tasks/layout/0836e1.md`). Each has its own body lines, face, lamps, rear, mirrors and wheels.
**Sizes:** within 1.3 % of the real class in length, 0.02 m in height; sources and what was estimated: `tasks/0836/REFERENCES-VANS.md`.
**Mended from the drafts:** faces with depth (lamps behind clear covers that wrap round the corner, grilles with real bars), joints and
steps, mirrors with a cap and a foot, handles in pockets, glass clearer and the cab inside lighter (changes the drafts' glass too:
materials version 2).
**Rules:** 60,000 / 6,000 / 300 triangles and the lamps' legal places are checked by `test_vehicles_core.py` for all six (31 passed);
`test_vehicles.py` + `test_vehicle_sheet.py` 16 passed. The old van has no daytime lamps: it is older than that rule.
**Not yet (round 2, picked designs only):** opening doors, other lengths and heights, windows / crew / chassis bodies, fit-out, roof
rack, ladder; a look at the light and far shapes, at dusk and beside a person; PC check, tour, guide pictures; `changes/0836e1.md`; the `[full run]`.
To check then: the real side views of 4, 5 and 6 (kia.com and carsized.com: allowed in the environment since 25 Dec, not yet read).

**Runs:** one full run started by accident (no test named the new files) and stopped by the next push; lane run 51689011273 green. Opus · High, no
subagents: right for the bodies.

**To go on:** the owner's line "0836e1 pick: …" in this session, or "… and continue task 0836e1 from its branch" with that line.

# 0836e2 – Pickups and SUVs · 0836e3 – Cars

**Who:** worker each · **Model:** Opus · effort High · **Status:** his OK on 0887b is there (25 Dec); start after 0887b part 2's green run (from its branch) and 0903a's note, slots from the start; 0887b's glass table, `VAN-WAY.md` and pieces-not-skin hold here too, lengths and set-ups as 0887a · **Area:** e2 `designs/pickup_*.py`, `suv_*.py`, `pickups.py` · e3 `designs/car_*.py`, `cars.py`

e2: single and crew cab, work and leisure, bed open, covered or with a tool box; SUV small and large. e3: small car, hatchback, estate, saloon, small electric, large electric without a grille, taxi set-up, an older one.

# 0836f1 – Forklifts, telehandlers · f2 – Port machines · f3 – Building site · f4 – Heavy transport

> **Closed on 25 Dec 2026 with round 1 of f1.** The owner wants all seven types and more, with the same treatment as trucks, trailers and vans. It goes on as **`tasks/0891-machines-you-put-together.md`**, whose a and b start from `claude/confident-fermi-7seozl`. f1's session has nothing more to do; f2 and f3 are 0891e – g, f4 is 0889.

**Who:** worker each · **Model and waits:** the table above · **Area:** one file each: `forklifts.py`, `port.py`, `site.py`, `spmt.py`

Everything that moves is a part with its hinge where it really is: mast, forks, boom, bucket, spreader, steering axle, each bogie. Working lamps and beacon. f4: 4, 6, 8 or more axle lines, coupled lengthwise and side by side, the bed goes up and down; **the user's machine can be put on it.**

## Report 0836f1 – state after round 1 (24 Dec 2026): waits for the owner's picks

**Page:** `tasks/0836_page/f1/index.html` (branch `claude/confident-fermi-7seozl`). Seven shapes, all new, each in grey and in a colour from the same three
places, plus two rows at true size (driving, raised). Each design fills its own pictures, as the largest is three times as long as the smallest;
seen from the left, where a telehandler has its cab.

| No. | Design | Size with forks | Near / light triangles |
| --- | --- | --- | --- |
| 1 | Diesel 3.5 t, closed cab | 4.00 × 1.26 × 2.48 m | 45,364 / 5,954 |
| 2 | Electric 2 t, three wheels, round | 3.08 × 1.15 × 2.20 | 31,302 / 4,682 |
| 3 | Gas 3 t, old, square, bottle on the back | 3.85 × 1.24 × 2.36 | 35,140 / 5,042 |
| 4 | Diesel 16 t, twin tyres, cab high up | 7.94 × 2.54 × 3.55 | 58,836 / 5,881 |
| 5 | Telehandler for the site, 4 t / 17 m, two stabilisers | 7.30 × 2.38 × 2.68 | 46,326 / 5,910 |
| 6 | Telehandler, compact, 2.5 t / 6 m | 5.11 × 1.81 × 2.06 | 35,962 / 5,812 |
| 7 | Telehandler with a turning upper part, 5 t / 25 m, four outriggers | 9.11 × 2.48 × 3.21 | 47,484 / 5,902 |

Far ≤ 300 triangles for all. Made in: `core/vehicles/machines.py` (tools every machine can use: soft bodies, posts, glass, wheels, lugged tyres,
lamps on stalks, forks, cylinders – f2 and f3 start here), `forklifts.py`, `telehandlers.py`, `designs/forklift_*`, `designs/telehandler_*`.
`tools/vehicle_sheet.py` got `--own`, `--left`, `--row` and two kinds on one page.

**Sizes** were read as quoted in search results, not from the data sheets themselves (their sites are closed to the build machine; the owner did not
open them): `tasks/0836/REFERENCES-f1.md`. **Tested:** `tests/test_vehicles_machines.py` (new, 22), `test_vehicle_sheet.py`, `test_vehicles_core.py`,
`test_vehicles.py`, here on the 4-core web machine. No full run yet.

**Round 2, after his picks:** take out what he does not take · hinges for mast tilt and lift, boom, sections, fork head, turning upper part, stabilisers
and outriggers in `bake.pivot` (now it knows doors, wheels and the steering wheel; the parts are already apart) · full reach of the booms ·
working lamps in the scene · pictures again for his OK · `changes/0836f1.md`, `tasks/layout/0836f1.md`, full run, queue.

---

# 0836g – In the app: choose, random, change

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done, pictures approved by the owner (28 Dec), queued for the merge train · **Area:** new `blender/ops_vehicles.py`, `ui_vehicles.py`; the picker's list (`ops_asset_picker.py`, additive), 0815's "Things around", functions, tour, PC check, guide

1. **Placing:** Add vehicle opens a page: first the type (truck, van, trailer, car, machine), then **a picture of every design of that type side by side** (owner, 23 Dec: "multiple of each type of vehicle to choose from which one to add to the project"); pick one, set its choices with a live picture, or press **Random**; then click where it goes. It stands on the ground, leaning with the slope (0797).
2. **Changing later:** select it → **Change…** opens the same page with its choices. Place, direction and lamps' state stay. **Another at random** changes it in place. Locks hold what must stay ("keep the colour"). Several selected at once: change them all, or each its own.
3. **Many at once:** along a road by lane and density, in parking bays, as a queue at a gate, on a quay. A number and a seed; **Shuffle** for others; each one can still be picked, changed or deleted. Trucks on the truck lane, parked ones with lamps off, driving ones on.
4. Vehicles of older projects and the simple ones of 0815 can be changed to new ones, never by themselves.
5. 500 vehicles: placing, shuffling and opening the project, with times; also in a model of 25,000 parts.
6. Every step one undo. Client view: look only.
7. **For 0883m (25 Dec):** the page draws every field by its sort (choice, number, several at once), knows no type by name, and leaves room for groups; 0883m adds the truck groups and "Save as mine…" for every type.

**Report** (28 Dec 2026; pictures in `tasks/0836/g/`, the owner's OK 28 Dec: "Looks good")

**What there is now** – 5 Scene & Render > Vehicles:
- **Add vehicle…** opens a window: the type, a picture of every design of that type, its choices, paint, dirt and lamps, a live picture,
  **Random** with locks. Then a click puts it down: on the ground, leaning with a slope, beside a road on its lane; R turns it. Dragged afterwards like a prop, on its wheels.
- **Change…** (the same window), **Another at random**, **Lamps**, **Remove** – for one or for several at once; place and direction stay.
- **Many at once…**: along a road, queue at a gate, parking bays, on the real quay; number and seed; **Shuffle**. One changed by hand stays as it is at a Shuffle.
- The quay's simple vehicles of 0815 become new ones only by a button. Every step one undo. Client view: look only.
- For 0883m and later types: `tasks/0836/PAGE.md` (the page draws every field by its sort and knows no type by name).

**What can be chosen today:** six trucks (0883c …), three vans (0887b: large, medium, electric) and the twenty semi-trailers. The three vans of the first round (city, large old, old) stay off
until the owner's OK (0887b2 / 0887d); cars and machines appear by themselves when their designs land.

**New since the first report (25 Dec):**
- **The first time a truck's cab or a van's body is used, its shape is worked out**: 10 – 60 s, once per PC. At first the app stood still for 30 – 40 s; now helper programs do it beside the app, the bar at
  the bottom shows how far it is, Esc stops it (`core/vehicles/ahead.py`, `blender/vehicle_ahead.py`).
- **Among many, vehicles share shapes**: a van one of four bodies per design, trucks and trailers one of 120 per wish; paint, dirt and plate are each vehicle's own.
- **With 0884c:** a truck with its trailer hung on is a machine on its axles. A path saw it twice ("Select one machine") – mended, with a test that failed before. Its paint, dirt and lamps can be
  changed, its shape not (said in words); Delete in the view removes it.

**Measured** (4-core web machine, no graphics card; trucks, vans and semi-trailers mixed, their shapes already made on that PC):

| | in an empty scene | beside 25,000 objects |
| --- | --- | --- |
| 500 placed | 20 s | 44 – 49 s |
| 500 shuffled | 14 – 16 s | **57 – 72 s** |
| one put down | 0.8 s | 2.6 s |
| one of the 500 changed | 0.9 s | 2.9 s |
| project saved / opened | 0.8 / 2.3 s | 1.0 / 5.5 s |

Before the shared shapes: 500 placed 64 s, shuffled 120 s (empty scene). The project with 500: 45 MB. The panel draws in 4 ms (8 ms beside 25,000). All 12 van bodies made for the first time: 266 s with three
helpers on a busy machine. On the owner's PC: not measured.

**Tested:** `test_vehicles_many.py`, `test_vehicle_sets.py`, new `test_vehicle_ahead.py`, `test_vehicle_combos.py`, real app `vehiclespage` (21 checks, with mouse and keys) and `trailers` (18), tour stop
"road_vehicles", PC-check line `scene.vehicles`, guide section with two pictures.
**Full run 52353385593 (commit ce7f613b7, with `main` 0.2.702) is green: 176 jobs, 16 min, first attempt.** Four before it on 28 Dec: 52327616822 – one real failure (a path saw the coupled truck twice, mended) and
a browser timeout on Windows (`heavy.web3d_turn`, seen before); 52333245864 replaced by a newer push; 52334032234 – a coupling test ran out of time, as the default van is now the new large one (the test names
its van now); 52342739509 – a slow runner and a hung checkout (green on the re-run), and real-app `cameradoors` red in every attempt. That one fails on `main` 0.2.700 too when it runs after more_rows, lesson,
lessonlay, laywindow and leadstrip: the picture window opens with a tile already chosen. The test now starts at the first tile (Home).

**Changed outside its own files:** a vehicle lamp's light is drawn tiny in the view (no cones over 500 vehicles; the light in a render is the same: at most 5e-6 apart in Cycles, 1.6e-3 in EEVEE);
the ground drag and X know vehicles; `clash_pool.Pool(master_helps=False)`; a cab's near and light shape are kept in two files.

**Left open:** the first time a new van or truck is **driven or coupled** (0884c), the app stands still while its moving parts are made: 40 – 80 s here, once per PC – the helper programs should do that too; Shuffle of 500 beside 25,000 objects takes about a minute; Random on a van needs 10 s and more for each body this PC has not made yet; no entry in the picker (Assets window) – the button is in the side
panel; the bays on the quay are 10 m deep, so there only short vehicles stand; no lesson (0836h).

**For the lead – the owner's wish, 28 Dec, not built:** "when placing from the menu a user should be able to select to keep the menu open that way a user can quickly place multiple vehicle without needing to
reopen the menu constantly, this is also for other menus that a user use to place items from." Suggested as a task of its own, as it touches several windows: a tick "Keep open" on every window things are placed
from (this page, the parts library, the Assets window …), one way of working for all; the choice is remembered; Esc ends the placing, each thing placed is one undo step.

**Sent back by the train (28 Dec 19:42) and mended:** `main` had got the transporters that drive (0889c) and the lift at sea (0858f). The conflicts in `vehicles.py` and `tests/test_tour.py` were two lines at one
place; both stay. The two tasks also met without a conflict: a transporter that drives is a vehicle for the page, so Change… made it one that does not drive, and Remove left its row in the list and its table
behind. Now Change… keeps its bed, wheels and load, another type is refused in words, and Remove takes all of it (`test_vehicle_sets.py::test_a_transporter_that_drives_is_changed_and_removed_as_one`).
**Full run with `main` 0.2.704: 52367618554 (commit 66e868803) is green** after one re-run of its three red jobs: a checkout that hung before any test; `test_library_keep::test_mine_has_the_two_folders`
(red at random in 0883b and 0803b too – worth a look by the lead); real-app `lessoni` 39/40 ("nothing of the lesson or the highlight is left", a fixed 1.5 s wait), 40/40 here on this branch and on `main`,
and opening a project takes the same time on both.

Opus · Medium was right. No subagents; no independent tester: the second AI reviews it after the merge.

# 0836h – Line-up, guide, lessons

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** waits: 0836g and the types so far · **Area:** tour set "vehicles", guide section, search words, list pictures, a lesson "A quay with traffic"
