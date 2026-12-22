# 0820 – More kinds of halls, and many of them on one site without slowing down (0820a – 0820d)

**Started by:** lead, 22 Dec 2026 (owner, on 0624d's pictures: "More types for additional variability? and is it well optimized?")
**Order:** 0624d merged → **0820a** ∥ **0820b** → **0820c** → **0820d**. One owner per file.

## Goal

Ten halls on an estate look like ten different halls, inside and outside, and a site full of them still turns and renders quickly. The same buildings later stand on the outlines of a real map (study 0636).

## Today

- **Roofs:** flat, pitched, mono-pitch, saw-tooth, none. **Roof steel:** none, rafters, one kind of truss. **Mezzanine:** one kind, straight stairs. **Columns:** along the walls or in a grid. **Doors:** five kinds.
- **Looks** (`core/workshop_looks.py`): sandwich panel, trapezoidal and corrugated sheet, brick, concrete panels, block, boards; three ages. A new hall always starts with the same white panel and white lining, and that is why 0624d's pictures look alike.
- **Is it well optimized? For one hall, yes** (4-core test machine): the example's roof, steel, mezzanine and markings are about 3,000 triangles; a change of the mezzanine takes 0.008 s, and 0.17 s in a project of 25,000 objects.
- **Not known:** many halls on one site; how much of the render time inside a hall comes from the hall itself (0624d: about 6.5 minutes for one 1600 x 900 picture without a graphics card, 1.5 minutes outside); any time on a graphics card.

## Rules for every part

1. Invented, never a copy of a maker's system. Sizes and shapes from how such halls are really built, with sources.
2. An older workshop builds exactly as before (parts, triangles, places).
3. New choices are lists, not new sliders; the Simple page gets at most one row more.
4. Every new shape costs about what its neighbour costs today. Give triangles and build time per kind.

---

# 0820a – New shapes: roofs, steel, stairs, fronts (no button)

**Who:** worker · **Model:** Opus · effort High · **Status:** open – waits: 0624d merged · **Area:** `core/workshop.py`, `core/workshop_steel.py`, `core/workshop_mezz.py`, tests

1. **Roofs:** round (barrel), hipped, a raised strip with windows along the ridge, butterfly, pitched with two different slopes; several spans side by side with valley gutters.
2. **Roof steel:** three more trusses (N, W and curved), beams with holes, timber arches, concrete beams. 0623's cranes still find the room under it (`workshop_steel.ceiling`).
3. **Mezzanine:** stairs with a quarter turn, a spiral stair, a cage ladder; grating or concrete deck; walkways along a wall; glass or mesh railing.
4. **Outside:** canopy over a door, loading dock with leveller, band of windows, glass front, outside stairs, a low annex, gutters and downpipes per roof.
5. Walls, doors, roof lights, lamps, cranes and buildings on terrain (0630) work with every new roof. A refusal is a sentence.

**Done when:** [ ] each kind closed (no slit of light), 300 random halls without an error or a hole · [ ] an independent subagent tried extreme sizes and turned rooms · [ ] a picture per kind, inside and outside, owner's OK · [ ] costs in a table · [ ] the usual end, no version

# 0820b – New looks, and sets that belong together

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0624d merged; beside 0820a · **Area:** `core/workshop_looks.py`, `blender/maker_looks*.py`, tests

1. **More surfaces:** standing-seam and tiled roofs, green roof, solar panels, perforated and coloured panels, plaster, old painted brick, timber cladding, exposed concrete; floors: worn, stained, patched, tiles, wood blocks; walls inside: bare steel frame with cladding, painted lower half, whitewashed brick.
2. **Sets:** old brick works, 1970s concrete, modern logistics hall, shipyard hall, farm shed, clean assembly hall, timber hall. One click sets walls, roof, floor, steel colour, lamps, doors and age together.
3. **Shuffle:** another colour, age and front within the set, from a number, so the same hall comes back every time.
4. Cost per look at most 1.3 x the plain panel (0621's limit).

**Done when:** [ ] a picture per set, inside and outside, owner's OK · [ ] costs in a table · [ ] the usual end

# 0820c – Many buildings: measure, then make it quick

**Who:** worker · **Model:** Opus · effort High (performance work) · **Status:** open – waits: 0820a, 0820b · **Area:** `blender/maker_workshop.py`, `blender/maker_site.py`, new `core/workshop_far.py`

1. **Measure first**, before anything is changed: 1, 20 and 200 buildings (a real estate of 1 km² had 178, study 0636) on a terrain with the Heavy machine: build, one change, turning the view, memory, project size, one render. Then the inside of one hall: what do lamps, glass, roof steel, looks and light bounces each cost?
2. **Repair the largest costs**, in that order. Likely ones, to prove or drop: a light outside version for buildings nobody stands in; shared looks and shared doors and windows; roof steel and lamps left out where no camera can see in; closed halls without light inside; only the building that changed is made again.
3. **Lights inside:** compare lamps as today with light panels and with Cycles' own light choice. Same brightness, less noise.
4. A Heavy line for the owner's PC, as nothing here is measured on a graphics card.

**Done when:** [ ] the table before and after, machine named · [ ] **aims:** 200 buildings turn at most 1.2 x slower than the machine alone; one change under 0.2 s; an inside picture at least 1.5 x faster with the same brightness, or a sentence why not · [ ] pictures before beside after: no difference to see at the switch · [ ] the usual end

# 0820d – In the app: kinds, sets, Shuffle

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – waits: 0820a – c · **Area:** `ui_maker_workshop.py`, `ui_maker_mezz.py`, `maker_simple.py`, the building list in `ops_maker_site.py`, functions, tour, PC check, guide

The new kinds in the lists that exist, a **Set** list with small pictures and **Shuffle** on both pages, and in the Outdoor tab "Add building" with the sets. Tour stops, PC-check lines, guide with pictures.

---

## Design – 0820a (what 0820b – d can call)

Everything is a **choice in the workshop's settings**; a missing one means "as before". No button yet (0820d).

| What | Setting | Values |
| --- | --- | --- |
| Roof | `Room.roof` | + `barrel`, `hipped`, `monitor` (windows along the ridge), `butterfly`, `uneven` (two slopes) |
| Where the ridge of `uneven` lies | `Room.ridge_at` (+ `saw_flip`) | `third`, `quarter` |
| Roofs side by side | `Room.spans` | 1 – 12, for pitched, barrel, hipped, monitor, uneven (`workshop_roofs.SPANNED`) |
| Gutters and downpipes | `Room.gutters` | `standard`, `none`, `round`, `hoppers` |
| Beams under the roof | `Room.steel` | + `truss_n`, `truss_w`, `truss_curved`, `cellular`, `timber`, `concrete` |
| Mezzanine | `deck_kind` · `rail_kind` · `support` | `plate` `grating` `concrete` · `tubes` `glass` `mesh` · `columns` `wall` |
| Its stair | `kind` · `side` | `straight` `quarter` `spiral` `ladder` · `left` `right` |
| Outside a door (`Opening.more`) | `canopy` · `dock` · `steps` | `none` `flat` `glass` · `none` `ramp` `yard` · `none` `front` `left` `right` |
| A window (`Opening.more`) | `style` | `window`, `band`, `front` |

- **Files:** `core/workshop_roofs.py` (the roof's cross-section `Profile`, its faces, gutters), `workshop_steel.py`,
  `workshop_mezz.py`, `core/workshop_outside.py` (parts `canopy` / `dock` / `steps <opening id>`), hooks in
  `workshop.py` (`ADDONS`, `changes`) and `workshop_site.py` (a dock lowers the ground before it).
- **Helpers for 0820d's buttons:** `workshop_mezz.walkway(ws, room, side, stair=)`, `workshop_outside.along(ws, wall,
  "band" | "front")`, `workshop_outside.add_annex(ws, wall, depth, height)`.
- **New surface kinds:** `timber`, `concrete`, `rubber`, each with a first look in `workshop_looks.py` (0820b may better them).
- **Height under the roof:** `workshop_steel.ceiling(ws, room, x, y)` and `lowest(...)` answer for every new kind; cranes and lamps
  read them.
- To take a canopy, dock or steps away, store `"none"` (do not drop the key): the change then also names the gutters.
- A dock's sunk ramp shows only where the building stands on a terrain (the ground is lowered by the building's stamp).

## Report – 0820a (each part adds its own section below)

_Not started._
