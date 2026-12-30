# The yard: what takes a boat or ship out of the water and back – how to use it (task 0900a)

For 0900b (launched and hauled out), 0889e, 0890f and whoever puts a hull on something. Code: `core/shipyard/` (no Blender but `mathutils`; import `bpy` first in a
test), drawn by `blender/shipyard.py`. Sizes of real ones: `tasks/0900/REF-yard.md`. No button and nothing saved in a project yet: that is 0900b's.

```python
from fresing_render.core import shipyard as Y
boat = Y.Boat(points, triangles, z=0.0)                 # any closed or open hull; z = her waterline. Or weight=…; wide=… when tubes or fenders are not in the hull
boat = Y.Boat.numbers(80, 14, 4.5, 2600)                # no hull yet: length, width, draught, t
Y.fitting(boat)                                         # the kinds she goes on, best size first;  Y.why_not("airbags", boat) -> a sentence or ""
m = Y.make("ship_lift", boat, pairs=9)                  # level="light" for far away; ground="off" when the scene has its own quay
m.values({"platform": -5})                              # every number, clamped;  m.controls = {id: Control(title, lo, hi, rest, unit, speed)}
M, floats = m.boat_at({"platform": -5})                 # where she is then (4 x 4 on her own coordinates), does she swim?
m.afloat()                                              # {"platform": -8.6}: the number that has her swim; {} = never on this one
```

**Coordinates:** metres, degrees, tonnes. z = 0 is the yard's ground (jetty, quay), the water stands at `m.water` = −`quay`; the water lies towards −x and her bow points to +x.
Two kinds of exceptions, both lie along x: the jetty kinds and the yard crane have their quay at −y; `ways_side` drops her towards +y.

## Kinds (a file in `core/shipyard/` with a line `KINDS =` is found by itself)

| id | what | numbers that move it | choices |
| --- | --- | --- | --- |
| `pile_lift` | cradle on cables between 4 – 8 piles | `cradle` | `piles mat clear jetty` |
| `floating_lift` | two tanks that sink | `lift` | `jetty` |
| `post_lift` | arms on one post, swings her in | `arms swing` | `jetty` |
| `davits` | two small arms, slings | `hooks` (`swing`) | `way arm jetty` |
| `yard_crane` | column crane, spreader, slings | `hook swing trolley` | `colour` |
| `boat_forklift` | forklift that reaches below the quay, rack of 3 – 5 levels | `forks drive turn ahead` | `levels bays` |
| `stands` | keel blocks, stands with pads, a cradle; bilge blocks under a ship | – | `sides high` |
| `boat_ramp` | concrete slope, cradle, winch | `cradle` | `run` (rails / tyres) `slope` (°) |
| `slipway` | cradles on rails, winch house, side berths | `cradle` | `slope` (1 in …) `berths load` |
| `ship_lift` | platform between two rows of hoists, rails ashore | `platform cradle` (`aside`, from 0 up) | `pairs field` (berths ashore: 0 / 2 / 4) |
| `floating_dock` | floor, side walls, pumps, cranes | `sink`, `crane`, `crane top`, `crane hook` (`crane 2 …`) | `crane` |
| `dry_dock` | basin, gate, blocks, cranes, pump house | `gate water`, `crane …` | `gate` (floating / flap / leaves) `walls crane` |
| `ways_end` | greased ways lengthwise, chains that slow her | `launch` | `slope poppet blocks` |
| `ways_side` | greased ways sideways, the last metres tip | `launch` | `slope ways` (tilting / fixed) |
| `airbags` | rubber bags on a beach, holding winch | `launch` | `slope` (°) `bag` |
| `loadout` | skid tracks over the quay onto a barge | `barge skid` | `pull` (strands / skids) |
| `building_dock` | the dry dock under a portal crane with two trolleys, pieces of ship beside it | `gate water`, `portal crane …` | as `dry_dock`, and its own |
| `side_slip` | many cradles side by side, a slope and a level, winches | `cradle` | `slope rails` |
| `spmt` | transporters from a hall onto a pontoon or a floating dock | `drive back pontoon` | `onto hall` |
| `rail_bogies` | bogies with jacks on rails, the same way | `drive back pontoon` | `onto hall` |

All take `quay` (ground above the water; None = worked out) and `ground` (`on` / `off`). `speed` of a control = metres (degrees, 1) a second as real ones go.

## The model

- `pieces` {id: [Part]}: shapes drawn once; `places` [(id, node, 4 x 4)]: where they stand. `motions` = what moves by which number; `pose(values)` → {node: 4 x 4}. Names are nodes
  as in the table (`cradle`, `platform`, `gate`, `gate leaf 1`, `winch`, `hoist 3p`, `bag 4`, `barge`, `skids`, `slides` …).
- `ropes` + `rope_ends(values)`: straight from a to b; a drum turns by itself with its number.
- `rest.on` = the node she stands on. `boat_at` is a picture's rule (she comes level as the water takes her), **no launching calculation**: 0900b does the running, tipping, wave.
- `Motion.share` = (another number, ((value, share), …)): how much of the motion counts then (a barge's shoes take part of its height only while she stands on it). `table` = how far at which value.
- **Water comes:** `cleared(values)` -> ({people}, {places}) that are away by then; loose things are what was put down inside `detail.clutter` / `workplace` (decorator `loose`, `Model.gear`). `Yard.pose` hides them.
- `holds` = the points she rests on. `boat_at` turns her about the last of them that touches, then lifts her: nothing goes through her.
- `Rope(long=…)` = a slack hose or cable of that length; `b.rope` goes through the bench's frame, `b.move`'s `at` / `axis` do **not**.
- `level(values)` = the water round her: the sea's, in the dry dock the number `water`; `inside` = the nodes that stand in the dock's own water. `sea` = outline of the water and what it leaves out.
- `grown` {node: height}: up to where weed grows. `berths` = 4 x 4 for other boats (rack, side berths). `facts` = what was worked out (hoists, blocks, pressure, water depth); `notes` = sentences for the user.
- `people` [(pose, 4 x 4, node, outfit, look)] and `rides` (vehicles of `core/vehicles` by their choices): the scene's `Yard` makes them, "light" has none.
- What floats carries what `facts` says besides its own weight (`own_weight`) at the height it is shown (0976/i; a test measures the tanks as drawn).
- **What holds her** is in `carry.py`: `keel_blocks bilge_blocks stands bunks slings cradle_posts pad_post` take a boat, her place and a floor height – 0889e's slings and 0890f's blocks can use them on
  a `kit.Bench`. `under.Boat`: `.keel` (one, two of a catamaran, a yacht's fin), `.flat(x)`, `.pad(x, side)`, `.girth(x, top)`, `.low(x, y)`.

## In the scene

`Yard(scene, model, at=(x, y, z), sea=True)`: an empty, one object per place, shared meshes. `.pose(values)` sets parts, ropes and water; `.carry(ob, …)` hangs the boat on it; `.remove()`.
Materials read the water's height round their part (`fr_yard_water`, `fr_yard_grown` on each object): dark and murky below, a wet band above. Pictures: `tools/shipyard_sheet.py`.

## A new kind

One file, `def make(b: Bench, boat, s)`, `KINDS = (Kind(id, title, "small" | "ship", make, fields, most t, longest m, about, quay),)`. On the bench: `b.add(parts, node=)`, `b.piece(key, make)` +
`b.put(key, at, turn, node)`, `b.control(…)`, `b.move(node, control, how, axis, at, per, on, table)`, `b.rope(…)`, `b.rest = Rest(at, pitch, node, water)`, `with b.tilted(M)` for a slope. An id never changes.
