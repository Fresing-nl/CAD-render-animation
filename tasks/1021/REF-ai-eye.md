# 1021p · What the eye can change

**First finding.** Give the eye the wall as well as the house. On 0863c, a missing window can be the starting state of the generator. A blank side gives no evidence that the actual building has no windows. Ask for the visible face and an opening on that wall. Leave its other sides alone.

Detached `claude/exciting-shannon-ssw60e` at `f3de48ce5`. In `core/real_houses.py` lines 343–392 the builder transfers nodes, walls and rooms. It uses eaves and pitch, with no row of storeys or openings. In `core/workshop.py` lines 214–275 the wall owns the outside look, the room owns the roof and the opening addresses a wall in metres from its **a** end. The test village alone returned 620 facts from `tools/make_test_places.make_place`. Send the few visible IDs and their facts with each picture. A request for another floor needs a height assumption and a separate decision on windows. Never turn a count of rows into a measured height.

## What came out of the generator

I ran `tools.make_test_places.build(name).data()` through `make_place` for all six, with the supplied ground. These are counts from the returned Place, before cropping or editing.

|Place|Side requested, m|Buildings / rooms|Openings|Guesses / facts|Trees / bushes|Roads|
|---|---:|---:|---:|---:|---:|---:|
|Village|700|301 / 301|0|469 / 620|784 / 5806|13|
|Port|900|18 / 18|0|29 / 40|0 / 0|6|
|Industrial|900|13 / 13|0|29 / 37|186 / 329|11|
|River|900|191 / 195|0|293 / 397|1747 / 3309|8|
|Coast|900|41 / 41|0|71 / 93|932 / 1832|4|
|Farmland|1000|6 / 6|0|23 / 25|440 / 867|7|

River alone disproves “one room = one building”. Include the parent, room and face together. Keep the ID of the map feature where available. Room numbers below are local to these fixtures.

**What the pictures test.** I photographed selected rows in a local offscreen VTK viewer on Linux. I used the actual corners, levels, terrain heights, road lines and widths, `workshop.parts` geometry and `workshop_looks.Context.face` colours. The visible test buildings use full detail. 0863c uses `detail="simple"` in `core/place_fit.py:228` (holes only, see `workshop.py:3111`). Request full detail on the target for a comparison. The preview simplifies ground, roads, lighting and glass, omits the surrounding scatter and distant scenery and has no shader textures. It tests legibility and local composition, not the finished Cycles image or the entire map. The untouched houses really did look like closed sheds. At port scale the pale loading doors nearly disappeared in the pale walls.
