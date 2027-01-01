# 0897 – Truck cranes from very small to very large, that lift (0897a, b)

**Started by:** owner, 25 Dec 2026, his answer to 0883j's page · **Goes on from:** 0883j, which first mends the hook and then lands
**Order:** **a, b** when 0883j is green, side by side
**Not:** a lifting plan: that stays with the app's own crane and its chart ("Make it a working crane", 0883j, 0836g)

## What the owner said

> "Loader cranes on the truck: looks decent, but when folded in, the hook can clip through the crane arm. There should be more sizes and configurations, for example for a smaller work van with a flatbed that also has a little crane. […] A crane add-on for a truck lifting up an item, etc."

(Spelling put right by the lead.) **The hook** is 0883j's own to mend before it queues: in every size, number of extensions, tool, place and pose the hook (block, shackle, swivel, latch) lies free of every boom, hose and rod by at least 20 mm, held where the real one is stowed; a test measures it on the drawn shapes. The jib folded beside the boom likewise.

---

# 0897a – More sizes and kinds, down to the van

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for 0883j's green run
**Starts from:** `claude/keen-thompson-2v8wno`; for vans `claude/quirky-euler-9v0vp1` (0887a, `tasks/0887/VAN-API.md`) · **Area:** `core/vehicles/cranes/`, one new file per kind; a crane module for vans; sizes added to `tasks/0883/REF-cranes.md`

1. **More sizes of the knuckle crane:** between and beyond today's five (6, 10, 18, 32, 70 tm): 1, 2, 4, 14, 25, 45, 100, 150 tm, each from a maker's sheet: room, weight, booms, legs, axles it needs.
2. **Small ones for vans and pickups** on an open bed or a chassis van: folding crane of 1 – 4 tm behind the cab or at a rear corner · **little column crane with a hand or electric winch** (150 – 1,000 kg) on a corner of the bed · one beside the door inside a closed van. One leg or none. What it does to the van's bed and weight, said in a sentence.
3. **Other kinds:** timber crane folded in a Z with its high seat and grab, behind the cab or at the rear · stiff telescopic boom behind the cab · brick crane on rails along the bed · crane that is taken off at the rear.
4. **Settings:** extensions, by hand or hydraulic; jib; second pair of legs in front or at the rear, legs that swing up or not; remote, stand, seat, cabin; hoses inside or outside; tool: also brick clamp, pipe grab, basket, magnet, auger. Each with a standard.
5. All folded, over the bed and at work, by one solver (`_numbers.py`), and **the test for "nothing goes through anything" over all of them**, 3,000 at random, folded and at work.

**Page for his OK:** vans and pickups with their cranes first; every kind folded and at work; close at the stowed hook; one truck with five sizes; the grey picture; all options (0893 rule 3).

# 0897b – It lifts something

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start from `main` (0883j and 0847g are in) · **Area:** new `core/loader_crane_move.py`, `blender/loader_crane.py`, a step in 6 Animation by 0884j's list if it is there, tour, PC check, guide

1. **Click the truck → "Lift something…" → click the thing → click where it goes** (ground, bed, another truck, a floor of a building, a height). That is all.
2. The rest by itself: legs out and down · boom unfolds the way real ones do · hook over the thing, slings on by the app's lifting gear (chains, straps, fork, grab as fits) · up, round, over what stands in between, down, off · folded again. Boom, cylinders, hoses and hook hang right at every picture; the load swings a little.
3. **It says what cannot be:** too far, too heavy for a crane of this class at that reach (class numbers from the sheet; an estimate, no lifting plan, said once), something in the way.
4. Made of ordinary steps that can be changed; order, height, speed, side it goes round. Several things one after another: unload a bed.
5. The same for a crane on the user's own truck model once its joints are set: named as a later part if it does not fit here.

**Independent tester (yes, a solver):** 1,000 random things and places: no part through another, the hook always over the load, limits kept, each refusal a sentence. **Clip for his OK:** a small van's crane sets a machine down; a large one unloads pallets over a wall.

## Report 0897a (25 Dec 2026)

**What there is now**
- **Loader crane in ten sizes** on trucks: 6, 10, 14, 18, 25, 32, 45, 70, 100, 150 tm. 1, 2 and 4 tm are on the vans; 4 tm on a truck is left out.
- **Vans on a chassis:** folding crane 1, 2, 4 tm behind the cab or on a rear corner, one leg, two or none · column crane 150 – 1,000 kg on any corner of a flat bed, winch by hand or electric. **Closed vans:** the same little crane beside the rear or the
  sliding doors. The app says what it costs: "The crane takes 0.65 m of the bed and 285 kg of the load: the bed is 3.20 m and 1.17 t are left to carry".
- **Four other kinds:** timber crane in a Z with high seat and grab · stiff telescopic boom · brick crane on rails along the bed · crane taken off at the rear (its frame stays).
- **More settings,** each with a standard: extensions pulled out by hand, hoses along or inside the booms, a second pair of legs (rear end or bumper), legs that swing up or not, high stand, cabin; brick clamp, timber and pipe grab, auger, basket, magnet.
- Page: `tasks/0897_page/index.html` (vans first, five sizes on one truck, every kind folded and at work, the stowed hook, grey, all options).

**Nothing goes through anything.** On the drawn shapes, triangle against triangle: 3,006 cranes at random (all eight kinds, folded, over the bed, at work): 0. The crane against its whole vehicle: 180 trucks and 90 vans at random: 0. What was found and
mended on the way: a high seat turning into the cab, legs in a mudguard, front legs through the number plate, oil tanks in a tyre, the stiff boom's cylinder in the bed's front wall. The stowed hook keeps 0883j's 20 mm in all ten sizes.

**Sizes** from a maker's sheets (`tasks/0883/REF-cranes.md`). **Estimates, no sheet read:** column cranes, the crane on rails, stiff booms of 10 and 13 tm, the weight of the crane that is taken off. The 25 tm and larger reach 1 – 6 m less than the longest ones in
the sheets, so that nothing folded is wider than the truck.

**To know**
- **0883j's five sizes look a little different:** linkage and booms were made slimmer and longer along the truck, so that the large ones fold within 2.55 m.
- 150 tm needs five axles and goes at the rear; behind a building-site cab the front axles would carry too much, and the app says so. The 12 tm timber crane can lie over the bed on most trucks, not on
  the high building-site one, the 17 tm one hardly anywhere: over 4.00 m high, and the app says so.
- **Pickups are not there yet** (0836e2). **The crane inside a van cannot be shown at work yet:** today's plain vans have no doors that open (0887b – d); for the page the doors were left out of the picture.
- Only the loader crane has a working crane of the app behind it; the others answer "this kind of crane is only for the picture, there is no working one yet".
- Not looked at: a crane against a tail lift, a drawbar or a bull bar beside it.
- No PC-check line, tour stop, guide text or function entry: nothing of it can be clicked yet (0883m, 0887h add them with their pages).

**Changed in files of others:** 0883j's `cranes/` (its area) · `truck_frame.py`, `truck_space.py`, `bodies/plain.py` (rails, a crane over a wheel stands on beams, legs at the rear take frame) · 0887a's `van_frame.py`, `van_space.py`, `van_bodies/plain.py` (a group
"Crane": more than a new file) · `blender/vehicle_crane.py` · both notes. Notes for other tasks: `tasks/layout/0897a.md`.

**Tests:** new `test_cranes_through.py`, `_kinds.py`, `test_cranes_on_vehicles.py`; `test_truck_cranes.py` cut in three. About 2 minutes for the new ones on 4 cores.
**Environment:** the owner allowed `www.maxilift.it` and `www.kennis.nl` for this task. Neither helped (a parked address; a certificate of another name): **both can be taken off the list again.**
**Runs:** one `[full run]`, 51848478500: green. One of its jobs hung while it fetched the code from GitHub, before any test; only that job was run again. Runs while building were lane runs, the last of them replaced by the full run.
**Model:** Opus · High was right (linkages in eight kinds, clearances on drawn shapes). No subagent did part of the work; the second AI looks after the merge.
**State:** not in the merge train yet: it stands on 0883a, 0883j and 0887a, which are not on `main`. When they are: merge `main` into this branch, see what the tests say, then `--queue --task 0897a`. The owner's OK on the page is asked.
