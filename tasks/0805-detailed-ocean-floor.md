# 0805 – A detailed ocean floor, with a switch

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0805-detailed-ocean-floor`
**Started by:** lead, 22 Dec 2026 (owner: "More detailed ocean floor? a setting to toggle this. stones objects and such.")
**Area:** new `core/ocean_floor.py` (no Blender), new `blender/ocean_floor.py`; in `blender/surroundings.py` only the seabed's functions (`_seabed_material`, `_seabed_mesh`, `_stones_mesh` and where they are called); additive: `props.py`, `ui_sea.py`, functions, tour, PC check, guide.
**Not:** the rest of `blender/surroundings.py`: **0638 runs there** · sand that moves (0795) · water, light and the camera under water (0597 F, 0646) · fish and other life that moves (study 0806) · the terrain's own rocks (0628: use its shapes, do not change them).
**Order:** build everything in the new files first. Put the hook into `surroundings.py` last, on a `main` that has 0638 if it is merged by then.

## Goal

The ocean floor looks like a real one wherever it shows: in the cut-away, and later from a camera under water. One switch turns the detail on or off.

## Background

- **Today** (task 0081): a flat square 2 km wide in one sand look. Ripples lie only in a patch round the cut-away box, in Detailed. 420 low grey stones, all of one kind.
- Study 0676: **the seabed in the cut-away glows, brighter than the sea above it.** That repair belongs to this task (taken out of 0804).
- **The floor can move.** A ship that lays cable stands still in the scene and the seabed slides aft under her (`FR seabed motion`, `seabed_objects()`). Everything on the floor must slide along, and new floor must keep coming in front, without a jump or a visible repeat.
- **The cable lies on this floor** (`seabed_ripples` gives its height). Nothing may stand in the cable's way or stick through it.
- To reuse: 0628's stones and boulders (`core/plant_shapes.py`), its rules for scattering and for leaving out what the camera does not see (`tasks/0628/SCATTER-API.md`), and the ground looks (0627b).

## Do

1. **What a real floor looks like:** North Sea sand, gravel and stones, clay and mud, rock. Sources with links. What must a viewer see to believe it, at 3 m, 20 m and 100 m?
2. **The switch** "Detailed ocean floor" beside Water depth. New projects: on. Projects that exist keep their look (off).
3. **One choice of floor:** Sand · Gravel and stones · Stones and boulders · Mud · Rock. One slider for how much lies on it. No more settings in the first row.
4. **The ground itself:** sand waves of several sizes, patches of coarser ground, small hollows and scour round stones and piles.
5. **What lies on it:** pebbles, shells, stones, boulders half sunk in, seaweed on stones. A tick **"Things people left behind"** (off): an old anchor, a piece of rope or chain, a tyre, a lobster pot. All shapes made by the app; nothing downloaded.
6. **A clear way** for the cable, for piles and for everything of the model that touches the floor. The width follows the cable or part.
7. **No glow:** the floor in the cut-away is never brighter than the water makes believable.
8. **Pictures for the owner's OK before queueing** (`tasks/0805/`, before beside after): each floor in the cut-away with a cable on it, one with a monopile, one close by, and a 4-second clip of a ship laying cable over it.

## Done when

- [ ] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [ ] switch off = the same picture as today except the repaired glow; an older project keeps its look
- [ ] a lay film over 500 m: no jump, no hole, no repeat to be seen, nothing through the cable; the same film twice
- [ ] at most 1.3 x today's render time for the same picture; playing the film not slower than 1.1 x; both measured, machine named
- [ ] soil section, vessel motion, clash check and the 3D page still work (on the page a light version, or left out and said so)
- [ ] new saved fields recorded (CLAUDE.md section 6); tests, PC-check line, tour stop, function entry, guide with pictures; `changes/0805.md`
- [ ] full run green, report, queue for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
