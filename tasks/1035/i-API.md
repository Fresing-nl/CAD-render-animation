# 1035i · Waters that look different – how to use it

Nothing changes in a project until a water is picked. The app may **guess** a water; a guess says so in its words. No button, no
network. Files: `core/water_kinds.py` (the rules and the physics, no Blender), `core/water_field.py` (a water that changes over its
length and width), `blender/water_look.py` (how it is drawn). Sources and sizes: [REF-i.md](REF-i.md).

```python
from fresing_render.core import water_kinds as K
what = K.what_of(tags)                                   # the map's tags -> "canal", "ditch", "river", "lake", "sea" …
p = K.guess(what, country="NL", lat=52.1, lon=4.6, height=-2, slope=0, ground="peat", month=7,
            area=0, width=6, glacier=False, trees=True, flood=False)          # a Pick, marked as a guess
K.words(p)                                               # the sentence for the screen: name, clarity, what lies on it, why
p = K.pick("PEAT", clear=1.2, cover=K.Cover(leaves=0.3)) # the user's own; clear = metres typed (0 = the water's own)
r = K.pick("SPRING", stops=((0.5, "RIVER", 1.4), (1.0, "FLOOD", 0)))          # a river that changes along its way
maker_water.move(scene, body_id, look=p.text())          # a pond, lake or river (undo step: the caller's); look="" = as it was
water_look.set_sea(scene, p); world.apply(scene, scene.fresing)     # the sea and the quay's water; None = as it was
```

## In

| What | Unit, limits |
| --- | --- |
| `kind` | one of 19 names (`K.KINDS`), stored by name; new ones only at the end |
| `clear` | m a white disc can be seen, 0 = the kind's own, held to 0.03 … 80 |
| `Cover` foam, duckweed, leaves, pollen, oil, scum (algae that float up), ice | 0 … 1 each; ice up to 0.5 thin and dark, 1 thick and white |
| `stops` | (share of the river's length 0 … 1, kind, clarity or 0) |
| `guess`: lat, lon, height, slope, ground, month, area, width, temperature | degrees, m over the sea, fall per metre, words of the map, 1 … 12, m², m, °C of that month |
| bad values | `K.PickError` in plain words; a text of a newer version reads as "as it always was" |

**Order:** the map's tags (`salt=yes`, `tidal=yes` …) before the rule, the user's pick before both: only write a guess on a body whose
`look` is empty or whose pick has `guess` set.

## Out

* `Pick.optics()`: own colour with no bed in sight, what a metre takes on the way down and up (1/m per colour), clarity (m), how far a
  diver sees (m). `K.seen(optics, bed_colour, depth)` = the colour from above; `K.BEDS` = wet beds. `K.many(values)` for a map's points.
* `K.plume(X, Y, mouth, toward, width)` 0 … 1 = how much of a river is in the sea at a place, m; mix with `K.blend`, never by volume
  (a brown river then ends in a line). Rivers with a pick that run into a lake or a sea with a pick are mixed **by themselves**.
* `K.shelter(ground, water, step, wind_deg)` 0 … 1 = the wind that reaches the water. `water_field.layout(…, stands=heights)` takes the
  heights (m, on the terrain's grid) of woods and houses too.
* Kept in the project: the text on the water's stamp (`look`), for the sea `scene["fr_sea_water"]`. Everything else is worked out again.

## What it does with others' work

Moving water (0862): its mud and foam lie over the picked water. Falls, wakes and the sea's waves stay as they are. A picked water has
no dark wet rim on its bank (the rim drew as a white line); a water that was not picked keeps it.

## For z

* Call `what_of` + `guess` per water body and write the text with the body, before the first drawing. Pass `month` of the place, the
  ground of 1035g, `glacier=True` where a mapped glacier drains into it.
* Give a river the stops where 1035h finds a joining stream or a lake: one stop at the joint, one some tens of metres on.
* After rivers into the sea change, call `set_sea` again: the brown fan is worked out there.
* (The page shows a river into a lake for that reason; the brown fan in the sea works, `set_sea` draws it.)
* A river may only end in a lake or a pond, not in the sea: its bank goes round its end and draws a sand bar across the mouth. Give the
  river's end the sea's level the way `into` does for a lake (`River.meets`, core/water.py), then the two waters touch.
* Pass the heights of trees and houses as `stands`; without them only the ground gives shelter.
* The bed is what lies under it: put sand, gravel or mud there (`BEDS` names) and shallow water takes the right colour.
* From under the surface (a camera in the water) only the sea and the quay have the app's under-water view; a lake or a river has none.
* A sea cut open for the under-water picture keeps the picked colours, not the fan of a river.
* EEVEE draws depth and colour, without the bent look through waves and without the sun's net on the bed. Its material must stay
  `BLENDED`: dithered, the bed loses the water's colour.
