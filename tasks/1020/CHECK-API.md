# Looking over a made place (1020a)

Use the same local metres as [Real place](../0863/PLACE-DATA.md). East is +x, north is +y and up is +z. The caller owns the place and any extra pieces. The check reads them and makes no edit.

```python
from fresing_render.core import world_check as wc

findings = wc.check(ready, seed=17)  # real_place.Place or place_fit.Ready
report = wc.inspect(ready, seed=17, limits={"edge": 55, "bare": 800})
for f in report.findings:
    print(f.severity, f.code, f.piece, f.other, f.what, f.point, f.eye, f.direction, f.mend)
for s in report.samples:
    print(s.piece, s.eye, s.direction, s.seen, s.street, s.expected, s.source)
```

In Blender use `from fresing_render.blender import world_check` and call `world_check.check(scene)` or `world_check.inspect(scene)` on the main thread. They read the live Outdoor terrain, sea, Workshop and plant layers. A missing terrain raises ValueError. Imported CAD assemblies play no part. The check neither selects an object nor moves a camera.

A finding has one rule code, a sentence, a point, a severity (`wrong`, `generated`, `empty`), a suggested eye and unit look direction, a piece name, a proposed remedy and, where useful, a second name. Use `dataclasses.asdict(report)` for JSON. Treat the suggested views as starting positions. This is a geometric check and cannot tell how the light or a particular material looks in a render.

## Extra pieces and lasting names

```python
extras = wc.planned(street_plan["pieces"], ready.place.terrain)
extras += wc.planned(land_plan["pieces"], ready.place.terrain)
extras.append(wc.Piece("wire/12", "wire", line=((-30, 0, 9), (0, 0, 5), (30, 0, 9))))
report = wc.inspect(ready, pieces=extras)
```

`planned` accepts the solid rows of 1020b and c. Give it only the rows actually present after edits. It takes the supplied id, turn in radians, size in metres and place in xyz (xy uses terrain height). A fence is split at its gates. Paint, scatter instructions, markings, ditches, car park areas and requests for missing assets are not solids. Check the resulting ground and plants once made.

For tests or future makers, pass `pieces=` an iterable of `Piece` records. With no place the ground is level at zero. Use distinct lasting names. The default solid is an upright cylinder with `at=(x,y,z)` at its foot, `radius` and `height`. For an extruded outline pass the world xy corners in order, without repeating the first, plus any `holes` as rings. Keep the centre at the foot in `at` too. A building without a roof profile uses its height. A tree's radius is its trunk. A road has a centre `line` of xyz points and full carriageway `width`. A wire uses xyz points along the actual sag. Give a door or gate the outward `turn` from +x. Water, surface and wood use outlines. Water and paving take their level from `at`. Use `model`, `colour`, `roof` for identity of appearance. Put rule codes in `allow` for intended repeats, a style that specifies identical roofs, or an object meant to stand in water.

`pieces_of(ready)` gives the named maker pieces. Roads and rooms use a digest of their plan coordinates rounded to millimetres. This survives renumbering, reload and deleting a neighbour. A changed footprint gets a new name. Trees and bushes use the layer and planted xy. Only coincident copies need a suffix. Junction fittings are grouped by their foot so the many parts of a lamp count once. These local keys can be matched by geometry to 1021's edit layer. A painted patch is located by its ground kind and witness point, a wood by a tree in it.

## Rules and limits

`limits` overrides individual keys in `DEFAULTS` for one call. Values must be finite and non-negative. Unknown keys raise ValueError. The defaults favour clear examples and the checker reports a given fault on a given pair once.

| Code | Default | Evidence |
| --- | ---: | --- |
| street | 0.15 m | Foot or outline vertex inside the driving lanes by this much, near the road level |
| water | 0.15 m | Foot below the sea, a wet lake or river cell, or supplied water |
| overlap | 0.08 m | Penetration of solid cores in plan and height. Scrub can grow under a tree |
| floating, buried | 0.25 m each | Centre and corners all off the ground in the same direction |
| door, gate | 1.2 m, 3 m | A solid, water or abrupt ground change blocks the outward approach |
| dead_end | 0.8 m | Road continues straight into a wall within this distance of its end, without a wide entrance |
| step | 0.12 m | Height difference at a shared end or side-road join, or rise beyond a 25% grade plus this allowance |
| roof | 0.1 m | Trunk reaches above the roof at the tree point. Uses the Workshop roof profile |
| wire | 0.1 m | A point inside the building between floor and roof, clear of each by this margin |
| coplanar | 0.001 m | Overlapping face interiors on the same plane within this tolerance. A `surface` can also give xyz corners for a sloped or vertical face |
| pose | 45 m | Same model, colour, height, radius, width and turn within 0.01 radians, with no wall between at eye level |
| colour, roof_row | 6 each | Consecutive same-kind pieces of one finish or roof in a row |
| spacing | 6 | Row of equal intervals within 1% or 5 cm. Rows follow either local axis, within 1.5 m, gaps up to 26 m |
| square | 10 | At least this many buildings, all following one grid within 0.025 radians |
| edge | 40 m | Longest uninterrupted straight stretch on either street side, within 0.6 m of a straight line, 8 m verge |
| bare | 600 m² | Empty horizontal surface, or a full clear square on uniform dry asphalt or concrete |
| wood | 20 trees | Wood with no bushes or young trees at its rim |
| empty | 0.25 | Below this fraction of the comparison count at all three distances. One example per road |

### What the street samples mean

A private generator seeded by `seed` picks one point in each of 100 equal lengths of the road network sorted by lasting name. The sample list is empty when there is no usable road length. Each eye stands 1.65 m above the road, facing along it. `seen` gives three cumulative counts by kind in every direction, within 10, 50 and 200 m in plan. A sight line aims at one point per solid, at eye height or 80% of its height if lower. It checks intervening building and wall faces and samples ground height 16 times. Foliage, window openings and individual mesh details are outside this estimate.

`street` counts only visible trees, lamp and sign posts, furniture and bikes in a strip extending 8 m past each carriageway edge, along the local tangent. `expected` scales the lower end of [1020p's guessed ranges](https://github.com/Fresing-nl/CAD-render-animation/blob/12efe6261d15c49c5ad376b2a14f862ef6d43f8d/tasks/1020/REF-judged.md) by the diameter of each circle divided by 100 m. Both street sides count together. A residential street gives 11 items per 100 m, works access 3 and a country lane 0. See `RATES` for the other classes. A service drive needs hard paving under more than three quarters of its length to use the works rate. A zero lower bound permits an empty rural verge. Pass `rates={"street": 8}` to replace a comparison in items per 100 m. Each sample records `1020p guess` or `supplied`. The real length visible around bends and at ends may be shorter. Use these as prompts to look at the view.

### Scope and repeatable checks

The checks use fitted centre lines, footprints, heights, surface polygons, painted ground and planted points. Supply any wires and extra objects as pieces. A door or gate test checks local access, without searching for a complete walking route. A narrow collision between samples, a crown grazing a roof, a concealed part of a building or a thin empty patch can escape detection. The list is meant for inspection, never for removing an object automatically.

From the repository root with the test venv, run `python -m pytest -q tests/test_world_check.py tests/test_world_check_scene.py tests/test_nasty_maps.py`. For the individual list in the report run `python tests/world_check_places.py`. It builds the six invented 0863a places with 0863c, seed 0, and prints each finding as JSON. Run `python tests/world_check_places.py --town` in a fresh Python process to measure two complete checks of the 1 km² town in Blender beside 25,000 linked mesh objects. Scene construction is outside the timer.
