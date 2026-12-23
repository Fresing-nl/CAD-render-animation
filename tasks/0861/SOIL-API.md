# SOIL-API – the live ground, no Blender

Task 0861a, 23 Dec 2026. For **0861b** (in the app), **0861c** (look), **0861f** (quick drawing) and 0862 (water).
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
- `S` = the soil's height. The tool is not in it: under a tool S is the tool's underside. `L` = how much of the top is
  loose (dug, fallen, heaped) → 0861c's look: loose soil lighter, rougher. `D` belongs to "falls in again".

## Tools

- `Tool(verts, tris, press, takes, cell, name)`. Open, thin and tiny meshes work; normals do not matter much (a point
  lies 0.1 mm inside its face). An empty mesh or broken points raise `ValueError` with a sentence for the user.
- **Matrices without a scale**: work the scale into `verts`. None (or a broken matrix) = the tool is away (hidden, faded).
- `press=True`: wheels, tracks, skids: part of what is under them is packed instead of pushed aside.
- `takes` 0 … 1: the share of the soil in its way that is gone (dredge head, suction pipe). At 1 soil runs in to it in
  a funnel. `sim.taken` = m³ taken, as firm soil.
- A tool that goes farther than 1.5 m (or its own size, if larger) in one picture has **jumped**: it is lowered into the
  ground where it arrives, nothing between is cut. Slower, the whole way is cut, however few pictures there are (up to
  24 hops of 3 cells a picture).
- A tool that goes under the ground (its top lower than 12 cm over the undug ground, with soil above it) loosens what is
  above it instead of digging a trench to the sky.

## The film

- **Same input, same film, to the last bit**: no clock, no random numbers. `work(k)` gives picture k whether it was
  played, jumped to or gone back to. States are kept every 5 pictures (`every`), tiles shared between them; past
  `limit_mb` (600) every second one goes. A jump back costs at most a few steps, a jump ahead the pictures between.
- `work(k, budget)` does at least one picture a call and stops when the budget is spent. Do it in a timer, with the
  picture number in the panel ("The sand is worked out: picture 120 of 400").
- `change(path)` after a Build: keeps everything before the first changed picture, returns its number.
- A changed soil, cell, `falls`, shape or terrain = a new `Field` + `Sim` + `Film`.
- **Nothing here belongs in the project**: it is worked out again from the choices (soil, parts that move the ground,
  takes away, falls in again, hard ground). A saved .blend or a queue job works it out again from picture 0; what that
  costs is under "Cost".

## What the user sets

| Setting | Here | Words |
| --- | --- | --- |
| Soil | `Field(soil)`: a name of `soil.SOILS`, numbered as 0795: 0 Dry sand · 1 Wet sand · 2 Clay · 3 Gravel · 4 Mud | – |
| Falls in again | `falls` 0 … 1, `falls_time` s | 0 = stays open; 1 = flat again when the time is over, at the same pace all along |
| Hard ground below | `hard`: a height or a function (x, y) | never cut; higher than the ground = that place is not soil |
| Takes soil away | `Tool.takes` | – |

Slopes (degrees): dry sand 33, wet sand 38, gravel 38, clay 45, mud 6. Wet sand stands upright to about 0.45 m, clay to
1.6 m, then the wall breaks along a line that is not straight. Loose soil takes 0 – 25 % more room.

## Crumbs

`sim.crumbs()`: at most about 6,000, 4 s each: in the air for a moment, then they lie on the ground and shrink away.
Worked out from when each came off, so a jump shows the same ones. z is less `z0`. `Sim(…, crumbs=False)`: none.

## Cost (4-core web machine, processor time, 23 Dec 2026)

@@COST@@

Nothing runs while nothing moves. No helper processes or threads: threads made it slower (small arrays).

## For 0862 (water)

Order each picture: parts → ground → water. The water reads the ground with `read` / `at`. Wet tracks are 0861c's look;
to turn dry sand into wet sand for the slopes needs a kind per cell: not here (open point).

## Left out on purpose

One soil per field · no layers of different soil over each other (only hard ground below) · soil carried in a bucket or on
a blade is 0861e · a height map has no overhangs: under a tunnel the ground rises, it is not hollow · the ground does not
hold a tool up.
