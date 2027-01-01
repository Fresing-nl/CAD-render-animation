# 1035n · A landmark from a small recipe

Use `from fresing_render.core import landmarks as lm`. No Blender or network. A plain day view with no show, lettering or logos.

* `lm.CATALOGUE[key]` gives the name, country, Wikidata id and one line to show the film maker. No rights gate.
* `lm.build(key, detail="normal", at=(0,0,0), turn=0, scale=1, opening=0, seed=1, edits={})`. Detail is near, normal or far. East, north, up in metres. Origin at the centre, ground or water. Local x follows a bridge or the long façade. Turn in radians anticlockwise from east. Positive uniform scale. Opening in percent, 0 to 100. Rebuild from the closed position every time.
* Output `.parts` maps lasting local names to the 1035e mesh arrays (co, loops, counts, smooth, mat, at, low). Material numbers index `.materials`. Also `.triangles`, `.notice`, `.ends` for the way builder. Save part edits by name (move in local metres, delete, material) and pass them back every time.
* `lm.from_map(thing, local, ...)` takes a projected map feature or a map Thing with a local projection. Use the matched result in place of its plain body. Preserve lower roads and water. Keep the existing drawing if no match. A real feature's id scopes its edits. No real locations in the recipes.

The picker in Real place and Outdoor belongs to the world join. See the [report](../1043/n/REPORT.md) for the hand-off and limits.
