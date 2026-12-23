# 0836 – Vehicles: lamps that work, many set-ups, placed and changed with a click (0836a – h)

**Started by:** owner, 22 Dec 2026 (his words are at the top of the addition in `tasks/0826-vehicles-that-look-real.md`)
**Order:** **a** now · then the owner's picks on 0826's page · **b** · **c, d, e, f** side by side (one owner per file) · **g** beside them once b's note is on `main` · **h** last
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
4. **Three levels** in one model, limits of 0826 (≤ 60,000 / 6,000 / 300 triangles).
5. Wheels, axles, steering, doors, tail lift, crane, tipping body and landing legs are parts of their own with their hinge where it really is, so they can be posed now and driven later.
6. **Pictures for the owner's OK before queueing:** each set-up by day at 5 m, one line-up, one at dusk with the lamps on.
7. One green `[full run]`, `changes/<part>.md`, report, queued.

---

# 0836a – Lamps that work (vehicles, ships, machines)

**Who:** worker · **Model:** Opus · effort High (light, render time, both engines) · **Status:** running (22 Dec) · **Branch:** `claude/gifted-thompson-9ph15u`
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
- [ ] every kind has colour, beam, arc and state, each with its source; tests
- [ ] an older project and today's Work lights are unchanged
- [ ] times table; one green `[full run]`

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

# 0836c – Trucks: one cab family, many set-ups

**Who:** worker · **Model:** Opus · effort High · **Status:** waits: 0836b · **Area:** new `core/vehicles/trucks.py`, `truck_bodies.py`

- **Cabs:** distribution (narrow, low), day, sleeper, high-roof sleeper, building-site (higher, steel bumper), crew cab.
- **Chassis:** 4×2, 6×2 with lifting axle, 6×4, 8×4; side guards, tanks, spare wheel, mudguards.
- **Bodies:** tractor · box with tail lift · curtain side · refrigerated · flat bed and drop side · tipper · hook lift with container · loader crane behind the cab or at the rear (shapes of 0807d) · tank · concrete mixer · container carrier · breakdown truck · road-works truck with arrow board.
- Extras: roof bar with lamps, beacon, sun visor, air deflector, tool boxes.

# 0836d – Trailers for trucks and cars

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits: 0836b · **Area:** new `core/vehicles/trailers.py`

- **Semi-trailers:** curtain side, box, refrigerated, flat bed, container (20 / 40 / 45 ft), tipper, tank, low loader with ramps, extendable for long parts, modular with many axles for heavy loads (the owner's work: put the user's machine on it).
- **Drawbar trailers:** two- and three-axle, curtain side, tipper, flat.
- **Behind cars and vans:** small open box, twin-axle flat bed, closed box, car transporter, small excavator trailer, boat trailer, cable-drum trailer.
- Landing legs down when parked alone; hoses between truck and trailer hang and turn with it. **Put a machine on it:** the bed's height and place are known, so the user's model can be set on it.

# 0836e – Vans, pickups, SUVs, cars

**Who:** worker · **Model:** Opus · effort High (curved bodies) · **Status:** waits: 0836b · **Area:** new `core/vehicles/cars.py`, `vans.py`

Vans in two lengths and two heights, closed, with windows, crew, chassis with box / tipper / flat bed; workshop fit-out behind open doors, roof rack, ladder. Pickup, crew-cab pickup. SUV small and large. Small car, hatchback, estate, saloon, electric without a grille. Seats and wheel seen through the glass.

# 0836f – Machines on wheels

**Who:** worker · **Model:** Opus · effort High · **Status:** waits: 0836b and 0826's ranked list · **Area:** new `core/vehicles/site.py`

By the list's order for port, factory and building site; the first likely: forklift (small, large), telehandler, reach stacker, terminal tractor, wheel loader, excavator on tracks and on wheels, dumper, self-propelled modular transporter, aerial platform. The lead splits it in two once the list is there.

# 0836g – In the app: choose, random, change

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits: 0836b's note on `main`; merges after 0836c · **Area:** new `blender/ops_vehicles.py`, `ui_vehicles.py`; the picker's list (`ops_asset_picker.py`, additive), 0815's "Things around", functions, tour, PC check, guide

1. **Placing:** Add vehicle opens a page with pictures by kind; pick one, set its choices with a live picture, or press **Random**; then click where it goes. It stands on the ground, leaning with the slope (0797).
2. **Changing later:** select it → **Change…** opens the same page with its choices. Place, direction and lamps' state stay. **Another at random** changes it in place. Locks hold what must stay ("keep the colour"). Several selected at once: change them all, or each its own.
3. **Many at once:** along a road by lane and density, in parking bays, as a queue at a gate, on a quay. A number and a seed; **Shuffle** for others; each one can still be picked, changed or deleted. Trucks on the truck lane, parked ones with lamps off, driving ones on.
4. Vehicles of older projects and the simple ones of 0815 can be changed to new ones, never by themselves.
5. 500 vehicles: placing, shuffling and opening the project, with times; also in a model of 25,000 parts.
6. Every step one undo. Client view: look only.

# 0836h – Line-up, guide, lessons

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** waits: 0836c – g · **Area:** tour set "vehicles", guide section, search words, list pictures, a lesson "A quay with traffic"
