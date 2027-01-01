# 1035n · A landmark from a small recipe

Use `from fresing_render.core import landmarks as lm`. No Blender or network. A plain day view with no show, lettering or logos.

* `lm.CATALOGUE[key]` gives the name, country, Wikidata id and one line to show the film maker. No rights gate.
* `lm.build(key, detail="normal", at=(0,0,0), turn=0, scale=1, opening=0, seed=1, edits={})`. Detail is near, normal or far. East, north, up in metres. Origin at the centre, ground or water. Local x follows a bridge or the long façade. Turn in radians anticlockwise from east. Positive uniform scale. Opening in percent, 0 to 100. Rebuild from the closed position every time.
* Output `.parts` maps lasting local names to the 1035e mesh arrays (co, loops, counts, smooth, mat, at, low). Material numbers index `.materials`. Also `.triangles`, `.notice`, `.ends` for the way builder. Save part edits by name (move in local metres, delete, material) and pass them back every time.
* `lm.from_map(thing, local, ...)` takes a projected map feature or a map Thing with a local projection. Use the matched result in place of its plain body. Preserve lower roads and water. Keep the existing drawing if no match. A real feature's id scopes its edits. No real locations in the recipes.

The picker in Real place and Outdoor belongs to the world join. See the [report](../1043/n/REPORT.md) for the hand-off and limits.

## Joining a map

Pass `country` as a two-letter code, `level` in metres and the fitted `outline` in local xy. A bridge takes two road heights in `levels`. A known `bridge:wikidata` or `wikidata` wins. Without an identifier we require an exact catalogue name or listed alias and the country. No search by shape.

Building height sets the scale when available. Otherwise the long side of the footprint sets it. We accept scale 0.1 to 3 and a footprint between 0.55 and 1.8 times the expected length at that scale. A numeric direction is clockwise from north. A complete bridge must be within 15% of published length, with at most a third of its width sideways deviation and 5% grade between fitted ends. Split or bent lines can fall back to the ordinary crossing. Read `.guesses` for assumptions.

For `from_map`, key `edits` by feature id. A value can supply `landmark`, `at`, `turn`, `scale`, `opening`, `seed` and `parts`. A deleted or unmatched feature returns no landmark. Pass the inner `parts` dictionary directly as `build(..., edits=...)` for a free placement. The map limits above apply to recognition. A free placement accepts any finite positive scale.

## Shared construction

| Group | Reusable pieces |
|---|---|
| Structure | Chamfered block, beam, tapered tower, turned drum, column, arch, truss |
| Finish | Dome or sphere, rail, spire, framed opening, repeated bay, bolt |
| Spans | Loft through sections, swept cable, hanger, saddle, clamp, hinged or fixed deck, approach spans |

See [pieces](../../fresing_render/core/landmarks/pieces.py) and [bridges](../../fresing_render/core/landmarks/bridges.py), including the bridge and rail helpers they reuse. The recipes set out individual courses, broken arcades and curved lattice legs from those pieces.
