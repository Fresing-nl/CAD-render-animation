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

`pieces_of(ready)` gives the named maker pieces. Roads and rooms use a digest of their plan coordinates rounded to millimetres. This survives renumbering, reload and deleting a neighbour. A changed footprint gets a new name. Trees and bushes use the layer and planted xy. These local keys can be matched by geometry to 1021's edit layer. A painted patch is located by its ground kind and witness point, a wood by a tree in it.
