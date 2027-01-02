# Ready moves – what other tasks need to know (0884j)

**A new body, chassis or van gets its moves by itself** when its moving parts are nodes with a `Door` (`mesh.doors[node]`) whose name is in `core/vehicle_moves.TABLE`
(a regular expression on the node's name). A name that is not there still gets a move, with the node's own name as its title. To add a kind: one `Known(...)` row
(id, title, names, which order, stops), nothing else.

- Two nodes that open together carry the same id and differ in `_l` / `_r` or a number; `lap` says how much one waits for the other (0 = together).
- One move must stand open before another can go: a line in `FIRST`, e.g. `("rear_doors", "tail_lift"): 35.0`.
- A ram: `core/vehicles/rams.draw(s, foot, head, hinge, deg)`. Its stages are nodes `ram`, `ram_1` … that follow the tipping node by a table.

**In Blender** (`blender/vehicle_moves.py`):

| Call | Gives |
| --- | --- |
| `can(ob)` | the moves a vehicle has, without making anything |
| `make(scene, ob)` | its joints and lead motions → its rig; again = made again, sliders kept |
| `moves_of(scene, rig)` / `move(scene, rig, id)` | `[(id, lead motion)]` / one of them |
| `step(scene, lm, to, start, seconds)` | a Lead motion step from where the slider then is |
| `in_the_way(scene, rig, lm, to, frm)` | the first thing it meets where the vehicle stands (`Meets.words`), or None |
| `in_the_film(scene, anim)` | the same for every ready move of a built film |

**A ready sequence** = a `Sequence` row in the core + a function in `vehicle_scenes._MAKE` that calls `_Film.to` (a move), `.on` (drives on), `.back`, `.path`. When it fails
half-way, its steps and paths are taken out again.

**A path can say more** (`vehicle_scenes.say(scene, item, …)`): `onto` = the trailer this machine drives up on, `carries` = `[[thing, trailer], …]` goes along with the trailer,
`neck` = the truck drives with the neck alone.

**For a street (0888f, 0891i):** a sequence touches only the vehicle it is called for and its truck; give each vehicle its own call.
