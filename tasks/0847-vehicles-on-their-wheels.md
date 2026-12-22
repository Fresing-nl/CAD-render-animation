# 0847 – Vehicles on their wheels (0847a – f)

**Started by:** owner, 22 Dec 2026 (0598 picks: all ★, V0 – V10; the line is in 0846)
**Beside it:** **0846** = the path and driving · **0836** = what vehicles look like. This task: wheels, steering, springs, ground.

| Part | Study's | Title | Starts |
| --- | --- | --- | --- |
| **a** | V1 | Set up a vehicle: wheels, steering, suspension | **now** |
| **b** | V7 | Presets, and the vehicles the app brings | after a |
| **c** | V5 | Ground and ride: wheels on any surface | after a, 0846c |
| **d** | V6 | On the terrain and along a road; bumps, potholes, ruts | after c, 0800, 0629d |
| **e** | V9 | Tyres that squash; motion blur with one tick | after c |
| **f** | V10 | Trailer, tracked machines, the crane driving onto site | after b, c, 0846b |

**Read first:** `tasks/0598-study-vehicles-round-2.md` (report) · `tasks/0598/DRIVE-API.md` section 18 · the prototype files named per part in `tasks/0598/proto/`.

## Rules for every part

1. Worked out at Build and keyed; no Python while playing or rendering, no live physics.
2. **Names:** `vehicle_rig`, not `vehicles` (0836 has those).
3. A vehicle from 0836's library is ready to drive with **no set-up**: its text says where wheels, axles, steering and coupling are. 0847a writes that note; 0836b follows it.
4. Only the vehicle's own parts are read and written, also in a model of 25,000 parts.
5. Invented vehicles only; real sizes from published data with links, no make.
6. One green `[full run]`, `changes/<part>.md`, report, queued. Parts with pictures: the owner's OK first.

---

# 0847a – Set up a vehicle (V1)

**Who:** worker · **Model:** Opus · effort High (mechanisms) · **Status:** running (22 Dec) · **Branch:** the session's
**Area:** new `core/vehicle_rig.py`, `blender/vehicle_rig.py`, `ops_vehicle_rig.py`, `ui_vehicle_rig.py`; one more flow in `blender/ui_setup.py`; additive: `props.py`, functions, places, tour, PC check, guide
**Not:** paths and driving (0846) · uneven ground (c) · how vehicles look (0836) · `core/linkages.py` stays as it is

1. **Set up a vehicle…** in the Set-up window, like the mill's, one step at a time: the body → the wheels → which axles steer → suspension → Check.
2. **Wheels are proposed:** round parts of about one size that stand on the ground, left and right pairs, twin wheels. He ticks or clicks the others. Any number of axles.
3. **Suspension:** None · Up and down (simple) · From the model: double wishbone, strut, trailing arm, rigid axle – through the app's mechanism solver (`proto/kin.py`). A kind that does not fit the clicked parts says why.
4. The steering wheel turns with the front wheels, by a ratio. Joints are made with the app's own functions, so everything that knows joints (poses, lead motions, clash check, 3D page, model update) knows these.
5. **Try it:** two sliders, Forward and Steer, and one for each wheel up / down. Wheels roll without sliding on flat ground; "moved by …" is shown.
6. A model update keeps the set-up; a wheel that is gone is named. Copying the machine copies it.
7. `tasks/0847/RIG-API.md` early on `main` (`[skip ci]`): what 0836b writes for a library vehicle, what 0846c's hook and c get.
8. Test vehicles: the study's invented Test car and Test truck (`proto/make_vehicles.py`), brought into the app's test models. They are plain on purpose.
9. A subagent tries to break it: three wheels, a wheel made of twenty parts, a wheel turned by a joint of the user's own, wheels not on the ground, a mirrored model.

**Design (worker, 22 Dec).** One text per vehicle (`RIG-API.md`) → `core/vehicle_rig.plan` → ordinary joints; what follows (tie rods,
arms, steering wheel, rack) follows **by table**, so nothing runs while playing. The arms go
through the app's own mechanism solver (`core/linkages.py`, unchanged) as in `proto/kin.py`. `core/vehicle_find.py` reads the shapes; part
names only help (the steering wheel needs its name or a click). Driving by hand moves the vehicle's top and its roll joints.

**Done when:** car and truck set up in the real app with clicks, under 2 minutes each · suspension tables equal the study's (14 / 288 / 6 ms, same angles) · tests, tour stop, green run.

---

# 0847b – Presets, and the vehicles the app brings (V7)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0847a · **Area:** new `core/vehicle_presets.py`; `core/locations.py` (one more kind, at the end), `lifting_model/classes.py` (steering data; after 0848)

1. Save a set-up with its springs and speeds; Mine / Department / Company; in a `.frsetup`. "Use on this model" matches by names and sizes and asks where it is not sure.
2. The test car and truck in the list; the vehicles of 0836 when they are there.
3. **The all-terrain cranes AT-40 – 500:** wheelbase, steered axles and crab steering, from published cranes of the class with links. Legs in, boom down on its rest = "Ready for the road", one click.

---

# 0847c – Ground and ride (V5)

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0847a, 0846c · **Area:** new `core/vehicle_ground.py`, `core/vehicle_ride.py`, `blender/vehicle_ride.py`

1. **What the wheels feel:** fine tiles under the way (6.4 m at 5 cm), filled once at Build from any mesh: a deck, a ramp, an imported ground.
2. **The ride:** the body rides on a plane through its wheels' ground, springs and dampers take the rest (`proto/ride_terrain.py`). Nose down when braking, leaning in bends.
3. Three settings: Load, Soft – Firm, Lean. The truck leaned too much in the study: put right with a stabiliser number in its preset.
4. Never trembles standing still, also on a slope. A crest taken fast: the study leaves this out; say what it costs to add.
5. The owner's source (formulas may be used, texts and pictures not): vehicle-fundamentals.prototypeeverything.com – springs and dampers, load per wheel, slow speed.
6. Wheels against the ground: 5 – 95 % within 15 mm, worst 70 mm, as the study; 1 km in 11 s or less.
7. **A clip for the owner's OK:** the car over a ramp and a rough deck, the truck braking.

---

# 0847d – On the terrain and along a road (V6)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0847c, 0800, 0629d · **Area:** new `blender/vehicle_terrain.py`; `core/terrain.py` (new stamps only), the picker's props (additive)

1. Heights, slope and kind of ground from the terrain; mud is rougher than asphalt; grip slows bends. Fine ground under a drive is **drawn** too, so no wheel floats or sinks in the picture.
2. **Drive along this road:** right click on a road → a path in its lane, on the side its country drives on; it follows when the road changes. Crossings and roundabouts: which way, by a click.
3. **Bumps, both ways** (his pick): speed bumps and kerbs as props that wheels feel; potholes and ruts as brush strokes with their real depth in mm.
4. Water on a ford: the wheels go through it, the depth is said; splashes are not here.
5. Pictures and a clip for the owner's OK: road with a hump, muddy track with ruts, potholed yard.

---

# 0847e – Tyres that squash, motion blur (V9)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0847c · **Area:** new `blender/vehicle_tyres.py`, the Drive step's box

1. A flat where the tyre stands and a bulge above it, by the load the ride gives per frame. Prototype "FR soft ground": branch `task/0300-study-soft-parts` (0.15 – 0.20 ms a tyre). Tyre pressure: Hard · Normal · Soft.
2. Twin wheels, tracks left alone, a tyre made of several parts. Clash check and 3D page say what they do with it.
3. **"Motion blur for this drive"**, one tick, off, with the reason beside it: at 25 pictures a second a five-spoke rim seems to turn backwards from 20 km/h. It says what it costs, measured.

---

# 0847f – Trailer, tracked machines, the crane driving onto site (V10)

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0847b, 0847c, 0846b · **Area:** new `core/vehicle_combos.py`, `blender/vehicle_combos.py`

1. **Trailer:** coupled with a click, comes along by itself, its hoses follow. Reversing that folds too far says so.
2. **Tracked:** the app's tracks run by the way each side travels; it turns on the spot.
3. **The crane drives in:** drive, stop, legs out, boom up, as one ready animation made of ordinary steps that can be changed.
4. The forklift when 0836f has one.
5. A clip of the crane for the owner's OK.
