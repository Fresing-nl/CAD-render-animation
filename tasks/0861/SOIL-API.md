# SOIL-API – the live ground, no Blender

Task 0861a, 23 Dec 2026; **slots: task 0869a**, 23 Dec 2026. For **0861b** (in the app), **0861c** (look), **0861f** (quick drawing),
0862 (water) and **0869b** (the look into the ground).
`fresing_render/core/soil.py`: NumPy only, no Blender, no graphics card, no helper program, nothing stored.
**It looks right; it is no calculation of trench depth, forces or stability** – say so in the guide and the panel.

## In ten lines

```python
from fresing_render.core import soil

shapes = [(verts, tris, press), …]                                  # m, the part's own axes, a scale worked in
cell  = soil.cell_for([(v, press) for v, t, press in shapes])       # 2.5, 5, 10 or 25 cm
ground = soil.Field("Dry sand", base=height, cell=cell, hard=None, z0=z0, falls=0.0, falls_time=60.0)
tools = [soil.Tool(v, t, press=press, takes=0.0, cell=cell, name=ob.name) for v, t, press in shapes]
film  = soil.Film(soil.Sim(ground, tools), path, fps=25)            # path[k] = [matrix or None, one per tool]
there = film.work(k, budget=0.015)                                  # False = not there yet: call again
S, L  = ground.read(i0, j0, nx, ny)                                 # heights and loose soil, rows = y
crumbs = film.sim.crumbs()                                          # (n, 4): x, y, z, radius
```

Without a film: `sim.step([M, …], dt)` moves every tool to its place and returns the tiles that changed.

## Units, axes, tiles

- Metres, seconds, world x / y, z up. **Every height in and out of `Field` / `crumbs()` is a world height less `z0`**
  (32-bit numbers stay exact on a mountain); the tools' matrices, `base` and `hard` are plain world numbers.
- Cell (i, j) covers i·cell … (i + 1)·cell; its middle is at ((i + 0.5) cell, (j + 0.5) cell). The terrain's 0.5 m is
  always a whole number of cells. **One cell size per `Field`**; `cell_for` takes the finest tool (~20 cells over a
  share, 16 over a wheel), coarser when the biggest would cover over 400,000 cells.
- `field.tiles[(tx, ty)] = (S, L, D, top)`: `TILE` = 40 cells square. Only tiles where soil moved are there; everywhere
  else the ground is `field.undug(tx, ty)`. **The arrays are never changed in place**: `is` says whether a tile changed,
  so draw only the tiles whose tuple is another one than last time (what `step` returns, or compare after `work`).
- `S` = the soil's height. The tool is not in it: under a tool S is the tool's underside (every tool of the `Sim` counts for all of them;
  soil runs over a low one and lies on it). `L` = how much of the top is
  loose (dug, fallen, heaped) → 0861c's look: loose soil lighter, rougher. `D` belongs to "falls in again".

## Tools

- `Tool(verts, tris, press, takes, cell, name)`. Open, thin and tiny meshes work; normals do not matter much (a point
  lies 0.1 mm inside its face). An empty mesh, a face
  without its corners or broken points raise `ValueError` with a sentence for the user. Its origin may lie anywhere.
- A `Sim` keeps where its tools stand to itself: the same `Tool` may go into two of them. `sim.tools` = its copies.
- **Matrices without a scale**: work the scale into `verts` (a scale in the matrix is not noticed, the cut gets holes). None (or a broken matrix) = the tool is away (hidden, faded).
- `press=True`: wheels, tracks, skids: part of what is under them is packed instead of pushed aside.
- `takes` 0 … 1: the share of the soil in its way that is gone (dredge head, suction pipe). At 1 soil runs in to it in
  a funnel, also when the head is wholly under the ground. `sim.taken` = m³ taken, as firm soil.
- A tool that goes farther than 1.5 m (or its own size, if larger) in one picture has **jumped**: it is lowered into the
  ground where it arrives, nothing between is cut. Slower, the whole way is cut, however few pictures there are (up to
  24 hops of 3 cells a picture). A part that turns goes round its axis between two pictures, up to half a turn.
- A tool that goes under the ground (its top lower than 12 cm over the undug ground, with soil above it) loosens what is
  above it instead of digging a trench to the sky.
- Hollow parts (a channel, a bucket): soil runs into them and lies inside, but a height map has one height per place – it
  is not lifted along. That is 0861e.

## A deep, narrow slot (task 0869a)

```python
slot = soil.Slot(width=None, shuts=None, within=6.0, hold=0.0, up=0.10, heaps="both", across=soil.across(places))
cell = soil.cell_for([(verts, False, slot), (track_verts, True)])   # 6 cells over the slot's width, whatever else there is
tool = soil.Tool(verts, tris, cell=cell, slot=slot)                 # goes into the same Sim as the other tools
```

A part with a `Slot` digs with its **side view** (its rim seen along `across`) over the slot's whole width, and the walls it
leaves **stand upright**, however deep, in every soil. Made for 0.3 – 3 m wide and up to 10 m deep; nothing refuses more.

| Setting | Here | Words |
| --- | --- | --- |
| Holds the walls (digs a slot) | `Tool(slot=Slot(…))` | the digging part only: chain and boom, or a box. `press` and `takes` do not count for it |
| Slot width | `width` m | None = the part's own width |
| Falls shut within | `within` m | metres the part goes on, **not seconds**: a machine that stands, or lifts the boom on the spot, leaves the slot as it is. Going back counts too |
| Stays open behind it for | `hold` m | a cable guide or box behind the boom; its length goes here |
| How much falls shut | `shuts` 0 … 1 | 1 = shut, a shallow dip and loose soil; 0 = stays open; None = as the soil does (clay 0, the others 1) |
| Soil that comes up | `up` 0 … 1 | default 10 %, like a chain trencher in sand. What a slot that stays open has no room for comes up as well: share up = 1 − shuts · (1 − up) |
| Where it goes | `heaps` | `"both"`, `"left"`, `"right"` (as the part goes, when `across` is from `soil.across`), `"away"` (counts in `sim.taken`) |
| – | `across` | the sideways direction in the part's own axes. `soil.across(places of one film)` finds it: call it at every Build |

- **The dip** is what came up, less the extra room of the loose soil: 0.4 m on 8 m of dry sand at 10 %. At 40 % it is 2 – 3 m deep
  and slides to the soil's slope: a wide hollow. That is right, the soil is gone.
- **Part out of the ground** (pulled up, hidden, jumped away): what it left falls shut at 0.5 m/s of its metres, also while
  the part digs somewhere else. (`within` + `hold` of a million metres never end: refuse such numbers in the panel.)
- **Nearly shut** (what would stay open is less than the slot's width and a fifth of its depth) counts as shut: it falls in.
- A part with **legs apart** (a boom and a heel) digs only where its legs are; thinner than a cell counts as one cell.
- **A blade that pushes soil into an open slot fills it**: what came in from outside runs level in it. A heap higher than 0.1 m
  right at the edge runs in by itself, so where two open slots cross, each one's heaps spill into the other.
- `Slot(…)` refuses what is not a number, and a negative `within` or `hold`, in words (`ValueError`).
- **Depth** is the part's own: lower the boom's joint and the slot gets deeper. Nothing to set.
- **A cable guide in the slot is no tool**: ticked as an ordinary tool it would shovel the soil out. Give its length to `hold`,
  or give it a `Slot` of its own.
- A leaning machine makes the slot wider (walls are upright, the boom is not).
- Crossing its own slot, two machines behind each other, a bend, a hill: work. Heaps leave 0.3 m beside the slot and never lie in a
  slot that stands open or in another part; with no room at all the soil stays in the slot.
- "Falls in again" (`Field.falls`) does not touch walls that stand.

**Drawing the walls.** Between the last cell inside and the first one outside the ground drops by the whole depth in one
cell, and in a bend it would follow the cells' corners. `field.walls(i0, j0, nx, ny)` = `(dx, dy)` in metres (or None): move the
drawn point of each cell by that, and every wall is straight and upright. 0861b: two more numbers per cell, 0 nearly everywhere.
`tasks/0861/make_sheet.py` does it.

**What a height map cannot tell** – `field.profile(x, y)` at any world places (arrays; nearest cell), for 0869b:

| `Profile` | |
| --- | --- |
| `top`, `loose`, `undug` | the soil now, how much of it is loose, the ground at the start |
| `bottom` | how deep a slot ever went there, also when it is shut; NaN = none |
| `firm` | undisturbed soil from here down; between `firm` and `top` it is disturbed |
| `slot`, `open` | a slot was dug here; its walls still stand |
| `wall` | m to the slot's wall within 1.5 cells of it, + inside, − outside: the wall to the centimetre between two cells |

Cost, one picture (4-core web machine, scaled): 8 m deep and 1 m wide in dry sand 4 – 6 ms, with two crawlers 7 – 10, clay 6 – 9; 0.3 m wide and 10 m
deep 7 – 10, in clay 15 – 20 (the dearest). **200 m of slot**: 7 – 13 ms from the first metre to the last; the ground 5 MB, kept states up to 150 MB.

**What 0861b needs to offer it:** a tick "Holds the walls (digs a slot)" under "Moves the ground" · the seven settings above
(simple: how much falls shut, within, soil that comes up, where to; more: width, stays open behind it) · `soil.across` from
the film's places · the slot in `cell_for` · `walls` in its drawing. All are choices of the part; the slots themselves are
worked out again like the rest of the ground.

## The film

- **Same input, same film, to the last bit**: no clock, no random numbers. `work(k)` gives picture k whether it was
  played, jumped to or gone back to. States are kept every 5 pictures (`every`), tiles shared between them; past
  `limit_mb` (150 since 0869a, 600 before) every second one goes. A jump back costs at most a few steps, a jump ahead the pictures between.
- `work(k, budget)` does at least one picture a call and stops when the budget is spent. Do it in a timer, with the
  picture number in the panel ("The sand is worked out: picture 120 of 400").
- `change(path)` after a Build: keeps everything before the first changed picture, returns its number. An empty path =
  the ground as it was at the start.
- A changed soil, cell, `falls`, shape or terrain = a new `Field` + `Sim` + `Film`.
- **Nothing here belongs in the project**: it is worked out again from the choices (soil, parts that move the ground,
  takes away, falls in again, hard ground). A saved .blend or a queue job works it out again from picture 0; what that
  costs is under "Cost".

## What the user sets

| Setting | Here | Words |
| --- | --- | --- |
| Soil | `Field(soil)`: a name of `soil.SOILS`, numbered as 0795: 0 Dry sand · 1 Wet sand · 2 Clay · 3 Gravel · 4 Mud | – |
| Falls in again | `falls` 0 … 1, `falls_time` s | 0 = stays open; 1 = flat again (to a few cm) about when the time is over, at the same pace all along; what a dredge took does not come back |
| Hard ground below | `hard`: a height or a function (x, y) | never cut; higher than the ground = that place is not soil; not a number = none there |
| Takes soil away | `Tool.takes` | – |

Slopes (degrees): dry sand 33, wet sand 38, gravel 38, clay 45, mud 6. Wet sand stands upright to about 0.45 m, clay to
1.6 m, then the wall breaks along a line that is not straight. **The terrain itself never
slides by itself**: a cliff or a hill steeper than its soil's slope stands until a tool digs it; what is dug there runs down
the hill for as long as the hill is that steep (over a minute, and that costs time). Loose soil takes 0 – 25 % more room.

## Crumbs

`sim.crumbs()`: at most about 6,000, 4 s each: in the air for a moment, then they lie on the ground and shrink away.
Worked out from when each came off, so a jump shows the same ones. z is less `z0`. `Sim(…, crumbs=False)`: none.

## Cost (4-core web machine, processor time, 23 Dec 2026)

"Scaled" = on the yardstick of `tests/steady.py`, so a slow moment of the machine does not count. One picture at 25 a second:

| What | ms a picture |
| --- | --- |
| Trencher (V share 0.8 m deep + two skids, 2.5 cm cells, 0.75 m/s), any of the five soils, trench 5 m long | 16 – 20 |
| The same at 45° | 21 – 22 |
| 12 m of trench behind it | 17 |
| 1 m/s · 2 m/s · 5 m/s | 17 · 29 · 47 (over 25: more ground a picture) |
| Share alone, 5 cm cells, 3 m/s, **1 km** of trench | 10 at the start, 5 – 10 at the end; the ground 13 MB |

The prototype of study 0795 took 30 – 58 ms. A film of 30 s (750 pictures) is worked out in 15 – 20 s. The first picture
that puts a tool into the ground, a jump, and an auger with many faces cost 40 – 200 ms. Pure clock time on the web machine
swings by 2 x.

Nothing runs while nothing moves. No helper processes or threads: threads made it slower (small arrays).

## For 0862 (water)

Order each picture: parts → ground → water. The water reads the ground with `read` / `at`. Wet tracks are 0861c's look;
to turn dry sand into wet sand for the slopes needs a kind per cell: not here (open point).

## Seen and left (for 0861c / f)

Heaps are a little eight-sided (5 – 8 %); fine ribs across the bottom of a trench in wet sand and clay; mud keeps 6 – 7° of
slope and creeps for 12 – 15 s; a thin layer of loose soil (0.15 of a cell) stays where it lies.

## Left out on purpose

One soil per field · no layers of different soil over each other (only hard ground below) · soil carried in a bucket or on
a blade is 0861e · a height map has no overhangs: under a tunnel the ground rises, it is not hollow · a slot's walls are upright, never leaning · the ground does not
hold a tool up.
