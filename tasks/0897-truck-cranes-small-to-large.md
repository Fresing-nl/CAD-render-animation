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

## Design of 0897b (28 Dec)

**The crane is cut into its real pieces, a solver without Blender says where each is at every frame, Build writes the keys.** No joints in the project's list for it: a truck crane would bring
about 30 of them, and nobody asks to set them by hand. (Point 5, the user's own truck model with joints, is a part of its own.)

- `core/vehicles/cranes/moving.py` (+ `moving_legs.py`) – the drawn crane of 0883j, sorted into bodies (legs, column, main boom, cylinders and rods, links, outer boom, every extension, shackle, hook), each in
  its own axes, and its hoses as lines held by them; `poses(crane, State)` = where each stands. Nothing is drawn a second time. The truck's choice "Stands" gets **"Folded, ready to lift something"** = only what does
  not move is drawn with the truck. It always works with its hook, whatever tool the truck was drawn with.
- `core/loader_crane_move.py` – the solver. Axes `C`: x ahead, y left, z up from the frame's top, 0 on the slewing axis. In: `Heights` (what stands round, seen from above; `own` = the truck's own name), `Thing` (its box,
  how it is turned, its weight), `Place`, `Way` (speed, least height, side, swing), the crane's `State` now. Out: `Motion` (state, the thing's move, the ring, at every frame; `marks`) or `No`, a sentence.
  `setup`, `lift` (a folded crane sets itself up first), `fold`. The hook's way is laid first (up, round, over, down) over the heights; the booms follow it exactly (the main boom's angle is chosen along the whole
  way, the other angle and the length follow from it); then the speeds.
- `core/loader_crane_gear.py` – chains, straps, pallet fork, drawn at nine heights of the ring (shape keys in between).
- `blender/loader_crane.py` – the crane's objects, the map of heights, the steps' state from one to the next, keys; `blender/loader_crane_gear.py` – the slings in the film; `blender/steps/truck_crane.py` – the step
  kind, number 21, with three jobs: **Set up the crane**, **Lift …** (one per thing), **Fold the crane**; `blender/ops_loader_crane.py` – "Lift something…"; `blender/ui_loader_crane.py`.
- Gear: the slings lie on the thing for the whole film; the hook fetches the ring, the slings come tight, afterwards they stay on it. The pallet fork stands in the pallet with its eye up and is fetched the same way.
- Loads swing with `core/swing.py`. Weight limits: the class (tonne-metres) divided by the reach, less with a long boom.


## Report of 0897b (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 28 Dec 2026, branch `claude/bold-johnson-5qlsxu`. **Model · effort:** Opus · High, right for this (a solver, a new step kind, slings).

**What changed**
- 4 Motion > Truck crane > **Lift something…**: click the thing, click where it goes. The crane sets itself up, unfolds, fetches the slings, lifts up and over what stands in between, sets down and folds again. More clicks = more
  things, one after another. A thing may go on the ground, a bed, another truck, a floor, on another thing.
- One step per thing in 6 Animation (order, place, turn, height, speed, side, slings, weight, swing), one for folding; "Set up the crane" can be a step of its own.
- Chains, straps and a pallet fork, picked by the thing's name and size or by hand. The load swings a little (Calm, Lively, off).
- It says why something cannot be: too far, too near, too high, too heavy that far out (an estimate from the crane's class, said at the click and in the step), nothing free there, something over the thing, something in the way (by name),
  no room for a leg, not over the cab, stands there already.
- Works for the app's own trucks with a crane, all five sizes, behind the cab and at the rear. Test tour set, PC-check line, function entry, guide page with picture, 2 questions, search words.

**Tested and measured** (web machine, 4 cores, no graphics card)
- The independent tester's 1,000 random places (all five sizes, behind the cab and at the rear, 0.4 to 4 times the speed) on the final program: **951 lifts, 698 times folding, 107 set-ups, no fault**: no part through another (measured on the
  shapes), the hook over the load, every limit kept, set down where asked, no jump. 757 refusals, each a sentence without a contradiction. The first version had about 20 % with a fault. After 3 of the ~700 rows of lifts Fold is refused because of
  what stands there (named).
- The tour's two scenes: set down within 0 mm, always in the hook, the pallets 35 cm over the wall at the least, nothing passes through anything; PC-check line OK (23 s); Stop puts everything back.
- Real app `tools/ui_test_truck_crane.py`: 14 of 14 (the clicks, a refusal, undo).
- GitHub: two lane runs while building (a tour title one letter too long, a list to be written again, the guide's contents list) and two full runs. The first full run was red: 0856a had just landed and wants every step to say how long it gets on the
  time line (put right, with a test); two real-app jobs hung on GitHub's side. The second, 52357146132, is **green**; one Windows piece was run again alone (Edge gave no answer in 45 s in `web3d.sail`, nothing of this task).

**Subagents:** one, "independent crane solver tester" (did not write the code): random things and places, its own geometry checks, `tests/test_loader_crane_break.py`. It found: the hook grazing the boom's end when unfolding and at steep angles,
memory running out for a lift to the same place, jumps at the start of a way and when folding, jerks at the way's corners, two sentences that contradicted themselves, a lively swing into a truck's side. In its last round: Fold refused after a lift
close to the crane, the lifting cylinder through the oil tank, a wrong distance in "Too far", the asked height not named, a thin fence without a name. All fixed but the very large crane's drawing (below); none of the author's tests had shown them.

**Open points / follow-up tasks**
- **Point 5 is not in** (a crane on the user's own truck model with joints): a task of its own.
- **A grab and forks other than the pallet fork are not in**; the crane always works with its hook, whatever tool the truck was drawn with.
- The clip's first scene is a small truck with the smallest crane: the van cranes are 0897a, not on `main` yet. 0897a changes `cranes/_shape.py` and `_numbers.py`: whoever lands second must see that every size it adds has a row in
  `cranes/moving.py` `CLEAR` (`tests/test_loader_crane_move.py` measures it) and still cuts into its pieces.
- **The very large crane's cylinders cross each other** (0883j's drawing; not mine): its main boom is as short as the large one's while everything on it is 1.36 times as thick, so the knuckle's cylinder starts behind the
  lifting cylinder's head and the rod goes 87 mm through it at work. Hidden under the boom, seen from close below. A longer main boom or two side cylinders would cure it: a small task. Folded, the knuckle's cylinder of m, l and xl also stands a
  little inside the column. The test `test_at_work_the_crane_does_not_go_through_itself[xl]` waits for it (strict xfail).
- Changed for this task in 0883j's drawing: the **oil tank is lower** (xs to l), the lifting cylinder swept 6 to 94 mm through it over the bed.
- With a hook on it the outer boom goes no steeper than 21 – 35 degrees above level (the hook would touch the boom's end): a crane lifts a little less high than its bare boom reaches.
- **The guide's contents list for 4 Motion is nearly full**: 1,009 of 1,032 px with this page (chapter rows made lower for it): one more section fits, then a chapter has to be shortened.
