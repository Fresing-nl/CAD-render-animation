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
