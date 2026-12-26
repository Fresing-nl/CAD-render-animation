# 0900 – Boat lifts, slipways, docks and launching (0900a, b)

**Started by:** owner, 25 Dec 2026: "And boat lifts, and ship launch and such." (Spelling put right by the lead.)
**Order:** **a** now · **b** after a, 0889e, 0892g (or 0890a for big ships)
**Not:** the boat lift on wheels with slings: **0889e** · the slipway trailer and yard trailer: 0884h · a ship sinking to take a load: 0890f

# 0900a – What takes a boat or ship out of the water and back

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Starts from:** `main`
**Area:** new `core/shipyard/` (one file per kind, found by itself), tests, `tasks/0900/REF-yard.md`, **`tasks/0900/YARD-API.md`** (early on `main`, `[skip ci]`), `tasks/0900_page/a/`. Shapes by `core/vehicles/kit.py` as on `main`; `core/ground_pieces.py` (quay, surface) is read, not changed

1. **Look first:** real ones with sizes, what they carry, how fast they move, water depth; numbers marked opened / from a search / estimate; links only.
2. **Small boats:** jetty lift with a cradle on four piles · floating lift · lift on one post · davits, fixed and swinging · yard crane with a spreader · forklift for boats with its rack of three to five levels · concrete slipway with rails or without, with cradle and winch · keel blocks, stands with pads.
3. **Ships:** slipway with cradles on rails, winch house and side berths · **ship lift:** a platform between two rows of winches, with rails to the yard · floating dock that sinks, with its side walls, crane and pumps · dry dock with its gate (floating, hinged), keel blocks, side cranes, steps, pump house · launching ways lengthwise and **sideways** with sliding blocks · **rubber rollers (airbags)** on a beach · skids and strand jacks onto a barge.
4. **From numbers:** length, width, draught and weight of the ship give the size, number of winches, blocks and cradles. **It fits any hull:** blocks and pads are set under the app's boats (0892, 0837c1), its big ships or **the user's own hull** by finding keel, bilge and flat bottom.
5. **Moves by numbers and names:** platform, gate, winches with their ropes, cradles, water level in the dock, sinking.
6. Wet and grown under the waterline, worn rails, tyres and fenders. Depth rule of 0885; ≤ 80,000 Close-up for a part that is shown close, long things repeat shared pieces.

**Page for his OK ("WAITING FOR YOU:"):** each kind with a hull on it, empty, and in the water where there is one; three sizes of the slipway and the ship lift; the grey picture; all options; a person for scale. After his OK: `[full run]`, `--queue --no-version`.

# 0900b – Launched and hauled out

**Who:** worker · **Model:** Opus · effort High · **Status:** waits for his OK on a; 0892g or 0890a on `main`; 0889e for its lift · **Area:** new `core/launch.py`, `blender/launch.py`, steps in 6 Animation by 0884j's list, entries where outdoor pieces are placed, tour, PC check, guide

1. **"Launch…" on any hull:** choose the way (those that fit first), the place at the shore or quay is found, and the whole of it is made as ordinary steps that can be changed: from the hall over the rails, down, **until she floats by herself** (`core/floaters.py`, 0840b), lines, tug. **"Haul out…"** the other way round, water running off her.
2. **Lengthwise and sideways launches as they are:** she starts slowly, gains speed, the stern lifts or the side drops, she dives, throws up a wave and spray (0838, 0862, 0898c as far as they are there), rolls and comes to rest on chains.
3. Dock: gate, water in, she lifts off the blocks, gate open, out.
4. People, flags, a bottle: small extras.

It is a picture, not a launching calculation: said once. **Independent tester (yes). Clip for his OK:** a work boat down a slipway, a ship launched sideways, a yacht on the ship lift.
