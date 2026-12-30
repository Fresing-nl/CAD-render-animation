# What big ships do (0890f) – how it is built, and what the other ship tasks have to know

**Design.** One step kind `SHIP` in 6 Animation (`blender/steps/ship.py`); its field `ship_does` says what: `SINK` (how deep, trim, heel), `IN` / `OUT`
(the load is towed in / away), `PART` (a ramp, crane, hatches, legs … to a share of its way), `JACK` (on her legs), `REACH` / `LET_GO` (the gangway). The big buttons of
4 Motion > Big ships add rows of these steps; each can be changed, moved or deleted afterwards. Nothing moves by itself: `ship_moves.bake` works all of it out
at Build, `after_clear` puts everything back at Stop.

| File | What |
| --- | --- |
| `core/ship_moves.py` | every sum, no Blender: `limits`, `poses`, `carry` (does the load float, stand or ride), `water` (the sheet on the deck), `jack`, `reach` (gangway), `works` (which parts belong together), `plan` (side, way round her house, tugs' places: the first one nothing touches), `to_bed` (a dredge pipe's head on the seabed) |
| `blender/ship_moves.py` | her item in `scene.fresing.big_ships`, bake, what goes along on her, waves |
| `blender/ship_ways.py` | the ready moves: `float_on`, `float_off`, `roll_on`, `legs_down`, `gangway_out`, `cranes_up`, `hatches_open`, `pipe_out`, `put`, `remove` |
| `blender/ship_water.py` | timber, tow lines, the film of water and what runs over her side |
| `blender/ship_moves_settings.py`, `ops_ship_moves.py`, `ui_ship_moves.py`, `ship_example.py` | fields, buttons, panel, the made-up example |

**A ship's own parts are found by name** (`works(moves)`): `ramp_*`, `side_ramp`, `leg*`, `gangway*`, `hatch_<number>_*`, cranes (slew + boom), `pipe*`. A new design
that names its moving parts so gets the moves for nothing. For 0890d: the covers in `cargo_hatches.py` have to be called `hatch_<k>_…` for "Hatches open".
For 0890e2: a suction pipe whose moving parts start with `pipe` gets "Pipe over the side".

**The water on her deck** is not a simulation. The sea is the project's own (Outdoors > Sea); `ship_flood.py` (round 2) lets it in over her edges as a front, keeps it under her plates before that and out of her hull, and moves it round her. When the deck comes up
a thin sheet stands on it and falls as over a weir, a skirt of falling water hangs along her side, and her steel is dark and shining up to where the sea
has been and dries slowly. Cost: 2 meshes with fewer than 20,000 faces and 2 materials; no cache, nothing to bake but keys.

**It is a picture, not a stability calculation** (said once on the page): how deep she may go comes from her drawn shape, not from tanks or weights.
