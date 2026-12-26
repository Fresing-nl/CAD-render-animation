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

# 0898d – The vehicles at work

**Who:** worker · **Model:** Opus · effort Medium · **Status:** later – after b, c, 0884j, and the vehicles each move needs; the lead sharpens it then
Rows in 0884j's and 0891i's lists of ready moves: tip and drive on · side and three-way tipper · hook lift and skip loader with the load in it · **concrete:** mixer into the pump, pump over a wall · excavator and loader fill a row of dumpers · suction excavator, sewer truck · gritter spreads, plough pushes snow · water truck keeps the dust down · tank truck fills through its hose · refuse truck tips its bins · **fire engine:** arrives, shutters open, hoses out, monitor on.

# 0898e – Other machines

Later (lead): dredger, conveyor belts, crusher, silo; a trencher's soil into barges or trucks.

## Report 0898b (25 Dec 2026)

**Built:** 4 Motion > **Carries material**. Click a bed, bucket, hopper, drum or tank; the room found in it is drawn green, with the flap that shuts
it; **Use it** takes it. Then one of 13 materials and how full. It lies there, rides along and runs out by itself when the part tips, its
flap opens or its drum turns; it falls into the next part that carries, or heaps up on the live ground, the terrain, the seabed or a floor.
**Digs**: a bucket takes its load from the live ground. Steps **Fill** and **Empty** in 6 Animation. By hand while a joint is dragged; in a film worked
out in a timer with its progress, after that any picture at once. Saved are only the choices. Notes: `tasks/0898/CARRIED-APP-API.md`,
`tasks/layout/0898b.md`. Test model: `test_earthworks.step` (invented excavator, dumper, mixer, formwork); tour set "carried" (2 stops), PC check
`motion.carried`, Heavy `heavy.carried`, guide section, 2 pictures.

**Measured (4-core web machine, no graphics card):**

| What | Is |
| --- | --- |
| The example film: 401 pictures, 5 containers and a live ground | worked out in about 10 s |
| A drag step of a full bed that tips | 20 ms |
| A picture while playing, the busiest 60 pictures (all five at work) | 47 ms, 2 – 3 ms without the material |
| Material lost over the film | 0 (below 1e-5 m3) |
| The project | 0.6 MB |

On the owner's graphics card: not measured.

**Independent tester** (one subagent, did not write the code; 36 tests, now `tests/test_carried_app_breaks.py`): 12 faults. The worst: a bed clicked or
worked out again while its tailgate stood open had "no inside" (a film saved half-way came back empty) – the new real-app test found the same;
adding a part beside a live ground stopped with an error; one part that could not be used stopped the whole ground; what was tipped by hand came
back; a drum took the joint that turns the truck. All mended or said in words. One of its tests was changed: it wanted another material to leave an
emptied bed empty; on purpose it fills the bed again.

**Changed in 0861b's live ground:** a film begins at picture 1 also when Start is moved. Until now a render of pictures 50 to 80 began with ground that
was not dug yet. 0861b's test `test_other_frames_or_speed_after_build` asked for the old way and now asks for the new one.

**Known limits:** no dust (0861c is not on `main`; its looks and 0862c's come in when they land) · concrete that falls on the live ground becomes its soil ·
a chute must be marked by its maker, a user's own is not known · Empty on a drum lets it sink away: turn the drum to pour (the step says so) · a lid
no joint moves is opened by Empty, whatever "How much" says · when the floor is moved or the live ground goes on, what lies in the parts stays, the
heaps beside them are gone · a grab of two moving shells on a user's model, real CAD shapes and a very big model (25,000 parts) are untried.

**Runs on GitHub:** the first `[full run]` was red in 4 of its pieces, 3 causes: a bucket set to Digs took nothing when Live ground had been
switched off before (a real fault, mended: ticking Digs switches an empty Live ground on), and two tests with fixed lists that did not know the new
steps and the new list. The second `[full run]` was red in 3 pieces, all
there in the first run too (I had cut its list off after 40 lines and missed them): a row of the Carries material list did not show its part in the
view as every other list does (mended), a tour title longer than 32 characters, and dumps / lists that did not know them. So a third: green (run
51869335467, commit 509a5e09e). Lesson: read a
red run's list to its verdict, and run `test_part_rows`, `test_find_in`, `test_tour`, `test_screen_step` whole when a task adds a list, a stop or a step.

**Clip for his OK:** https://claude.ai/artifact/GKiSZYhAghMExf5DUDGNaj (private page).

**Model:** Opus · High, right for this (geometry, live updates, undo).

