# 0898 – Vehicles that really dig, take, carry, empty and spray (0898a – e)

**Started by:** owner, 25 Dec 2026 · **Order:** **a, c** now, side by side · **b** on a's note, 0861b on `main` · **d** after b, c and the vehicles · **e** last
**Not:** ground that is cut by tools (0861) · water that flows round things (0862) · single grains (0861d)

## What the owner said

> "The vehicles that dig or transport material like dirt, sand or water should be able to actually dig, receive and empty that material. Like a fire truck spraying water."

(Spelling put right by the lead.)

**Looks right, is no calculation** of weight, forces or flow; said once in the guide. Every part: new saved fields in `fields.json`, `props.py` only by additions, the same film from the same input, also when one jumps into the middle.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | Material in a bed, bucket or drum, as numbers. No Blender | Opus · High | **now** | sheet |
| **b** | In the app: fill, carry, empty; also in the user's own machine | Opus · High | a's note, 0861b on `main` | **clip** |
| **c** | Jets and sprays of water | Opus · High | **now** | **clip** |
| **d** | The vehicles at work: ready moves | Opus · Medium | b, c, 0884j and the vehicles | clip |
| **e** | The app's other machines: dredger, belt, suction | – | later, after d | – |

---

# 0898a – Material in a bed, bucket or drum, as numbers

**Who:** worker · **Model:** Opus · effort High · **Status:** done (25 Dec 2026, on the train) · **Starts from:** `main`
**Area:** new `core/carried.py`, tests, **`tasks/0898/MATERIAL-API.md` early on `main`** (`[skip ci]`: 0893c, 0894, 0891f, h write their insides by it). Reads `core/soil.py` and `tasks/0861/SOIL-API.md`, changes nothing there (0861b, c are in work); what it needs from it is written in the report

1. **A container is a shape:** the inside of a tipper, skip, bucket, hopper, drum or tank, from the app's own bodies as numbers or found from any closed or open mesh (the user's own). How much goes in, level and heaped.
2. **What lies in it:** the five soils of 0861 and rubble, gravel, grain, wood chips, snow, rubbish, asphalt, **fresh concrete** (runs), **water** (level). Each its slope, how much looser it gets, how it breaks off. A surface as a grid of heights that is laid by itself: heaped where it was poured, sliding to its slope, never through the walls.
3. **In:** poured at a point at so many m³ a second (a bucket load, a belt, a hose), or put in full, half, a quarter.
4. **Carried:** it shakes down a little, leans in a bend, water swings and stays level; spills over the edge when it stands too high.
5. **Out:** the body tips, a flap opens, the drum turns back, the bottom opens: it starts to slide at its angle, runs as a stream (width, thickness, speed, way through the air) and lands: as a heap on the live ground of 0861 when it is on, else as a heap of its own on any floor, or in the next container. Leftovers stick by kind.
6. **A bucket takes from the ground** what its way cuts and the ground is missing exactly that: excavator, wheel loader, clamshell. This takes the bucket over from **0861e**, at the live level.
7. **The amount stays the same to 0.5 %** over bucket, truck, stream and heap. At most 5 ms a picture for a truck being filled, on the web machine.

**Independent tester (yes, a solver):** upside down, shaken, a container without a floor, a stream that misses, ten trucks, a jump into the middle; the amount every time.
**Done when:** the tests · a sheet of pictures from the numbers for the owner (a truck filled by five buckets, driven, tipped) · the note.

## Report 0898a (25 Dec 2026)

**Built:** `core/carried.py` (the solver), `core/carried_shape.py` (the inside of any mesh), `core/carried_marks.py` (how a vehicle names
its bed or bucket: one text), the note `tasks/0898/MATERIAL-API.md`, the picture sheet `tasks/0898/sheet.jpg` (made by `make_sheet.py`),
166 tests. No Blender, nothing in the app yet: no version. `core/soil.py` is unchanged. What is where: `tasks/layout/0898a.md`.

**Measured on the web machine (4 cores):**

| What | Asked | Is |
| --- | --- | --- |
| The amount over bucket, truck, stream and heap (the sheet's five buckets, 5 m3 firm = 5.9 m3 loose) | 0.5 % | below 0.00001 % |
| A truck being filled by a belt, all 13 kinds, 0.3 – 1 m3/s | at most 5 ms a picture | 1.6 – 4.3 ms (single pictures up to 9) |
| A truck being filled by three bucket loads | at most 5 ms | 2.4 – 3.1 ms on average; the picture in which a bucket turns over 12 – 24 |
| The live ground while a bucket digs (`soil.py`'s own) | – | comes on top, 2 – 30 ms |
| A tank, a bed and a trough drawn in 180 poses each | – | all found, within 4 % |

**Independent tester** (one subagent, two rounds, wrote its tests from the brief): 19 faults in the first round, 7 in the second. All
mended but the ring-shaped tank (below); its 78 tests are in `tests/test_carried_breaks.py`. The worst: a container on its head kept everything
for good; what was thrown passed through walls and roofs, later only through moving ones; two lids on one column gave out more than was in
it; a tumbling round tank leaked; one deep cut put 3.5 times too much in a bucket; a leaning drawing was not found. The tester did not see
the mending of the second round again; its tests and my own cover it.

**Known limits** (note, section 5): one material per container · on the live ground everything becomes that ground's soil · a ring-shaped tank
is refused · sand leaves a tank through a hatch in its roof only when it is turned well over · in the sheet the tipped heap shows fine ripples
where the truck creeps on.

**Wanted from `soil.py`** (0861's lane, nothing changed there): a public call to pour at many points (`carried.Ground` does it itself now by
subclassing `Sim`) · how much each tool took (today worked out from the difference) · more than one soil per ground.

**For 0898b:** start from the note, section 4 (what to draw). Its time per picture is on top of 0861b's.

**Runs on GitHub:** 3 – one early (a test of my own that was too strict), the first full run red (the mark `fr_holds` was not in
`tests/data/compat/fields.json`: my miss; a runner also hung before its tests), the second full run green after re-running one job (the real-app
test `lessons`, "side panel closed: Show me still does the step", which was green in the run before; the app does not load these files yet). **Model · effort:** Opus · High, right: a solver, and the tester's second round still found a fault that mattered.


# 0898b – In the app: fill, carry, empty

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for a's note and 0861b on `main` · **Area:** new `blender/carried.py`, `ops_carried.py`, `ui_carried.py`; `props.py` adds; small hooks in `handlers.py`; tour, PC check, guide

1. **Click the bed or bucket → "Carries material":** kind and how full. The app's own vehicles know their inside; on the user's own model it is found from the part, and shown before it is taken.
2. It lies there and moves with the part, live while a joint is dragged; it runs out by itself when the part tips or opens. In a film worked out in a timer with its progress, as 0861b.
3. **Steps** Fill and Empty for the time line; a bucket set to "Digs" fills itself where the ground is live.
4. The look by 0861c's materials, crumbs and dust; concrete wet and shining; water by 0862c's.
5. Several containers in one film; saved are only the choices.

**Independent tester (yes). Clip for his OK:** an excavator or loader digs, fills a dumper, which drives and tips; beside it a mixer that pours.

# 0898c – Jets and sprays of water

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Starts from:** `main`; reads, does not merge: 0850a's drops (`claude/elegant-hypatia-8rd6o6`, `core/falls.py`, `blender/maker_falls_look.py`) and 0862c's spray (`claude/peaceful-keller-y7jjsh`)
**Area:** new `core/jets.py`, `blender/jets.py`, `ops_jets.py`, `ui_jets.py`, tests, **`tasks/0898/JET-API.md` early on `main`** (`[skip ci]`: how a vehicle names a nozzle), tour, PC check, guide

1. **A nozzle** is a place and a direction on any part: how much a minute, pressure, opening. **Kinds:** fire monitor (to 80 m) and hand hose · full jet, cone, mist and water curtain · spray bar of a water truck · high-pressure lance · sweeper's and dust-binding mist · cooling and washing · a broken pipe · foam from a fire engine.
2. **It flies as water does:** whole near the nozzle, then ropes, then drops and mist; air holds it back, wind carries it off; the arc follows when the monitor swings, and older water flies on where it was sent. Reach checked against a published table of a fire monitor, with its link.
3. **Where it lands** it splashes, runs off, makes the surface wet and dark (the app's own wet look from the weather), and can pool. It is stopped by parts and vehicles, not through them.
4. **Three clicks:** pick the part, "Sprays water", choose the kind. Handle in the view for the direction. Steps on, off, swing on the time line; on and off with a run-up and a dribble.
5. **It must look real by day against the light, and at night with blue lights.** Real photographs beside it; three rounds. At most 10 ms a picture in the view for one large jet, on the web machine; same film every time, no simulation to be stored.
6. A vehicle's own nozzles come by themselves (0894d, e). Until then try it on 0883i's water truck gun from its branch, not merged.

**Independent tester (yes):** jumps in the time line, a moving truck, a jet at the camera, ten jets, saved and opened. **Clip for his OK ("WAITING FOR YOU:"):** a monitor that swings over a container, a spray bar behind a truck, mist, one at night.

## Report 0898c (25 Dec 2026; Opus · High)

**What is there:** 5 Scene & Render > **Sprays water** (also right-click a part): eleven kinds of jet on any part, a dot in the view that
is dragged to where the water lands, the step **Spray water** (on, off, swing), wet ground, pools, foam, water that runs down walls.
A vehicle names its nozzles with one text (`tasks/0898/JET-API.md`).

**How it works:** each picture is a formula of the time – nothing is simulated or stored but where the nozzle stood and where the water
came down (example: 4 nozzles, 12.5 s, project 0.8 – 0.9 MB).

**Measured** (4-core web machine, no graphics card, Blender as a module; other work ran beside some of it):
- One large jet that stands still: 10 – 11 ms a picture for the whole frame change, 7.3 – 7.9 ms of it the water. **A swinging monitor: 11 –
  12 ms** (the independent tester), so just over the 10 ms asked. Four nozzles: 27 – 34 ms.
- Build of the example (313 pictures, 4 nozzles): 1.6 s.
- Jump = play, Build again, and saved + opened in another program: the same to the bit.
- Reach against published monitors and hand nozzles: within 15 % (`tests/test_jets.py`, with the links). The figures were read in search
  results' summaries, not in the makers' documents themselves.

**0883i's water truck, from its branch, not merged:** its gun is found by itself and the water leaves at its thin end (0.3 s to add); its
tank and wheels stop water. Found on it and put right: the app's vehicles are drawn as copies of shared shapes, and water went through them.

**Independent tester (a subagent that did not write the code):** 33 tests of its own (`tests/test_jets_independent.py`) and 17 points. Put
right, each with a test (`tests/test_jets_faults.py`): no water under a roof · a copied scene, or a second one, took the other's nozzle ·
a part that grows from nothing stopped the Build · water from high up, or past the edge of a small floor, ended in the air · 180° ·
drops behind walls · hidden parts · a new nozzle took over an old one's steps · a renamed joint lost its wet side · wet ground gone after
opening. **Left open:** a thing that crosses the jet in less than about 1/8 s is not seen (at 60 m/s); a few drops inside a moving
container (53 of 369,837); more than about 16 bar throws a monitor no farther, a little less far.

**Not done or not known:** no real photographs beside it (the photo sites are blocked here), so "real" is judged by eye alone · nothing
tried on a graphics card or in EEVEE · water that lands on the sea leaves no rings · the 3D page leaves jets out and says so.

RUNS_LINE

# 0898d – The vehicles at work

**Who:** worker · **Model:** Opus · effort Medium · **Status:** later – after b, c, 0884j, and the vehicles each move needs; the lead sharpens it then
Rows in 0884j's and 0891i's lists of ready moves: tip and drive on · side and three-way tipper · hook lift and skip loader with the load in it · **concrete:** mixer into the pump, pump over a wall · excavator and loader fill a row of dumpers · suction excavator, sewer truck · gritter spreads, plough pushes snow · water truck keeps the dust down · tank truck fills through its hose · refuse truck tips its bins · **fire engine:** arrives, shutters open, hoses out, monitor on.

# 0898e – Other machines

Later (lead): dredger, conveyor belts, crusher, silo; a trencher's soil into barges or trucks.
