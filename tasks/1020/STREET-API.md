# Along the street · 1020b

`fresing_render/core/place_street.py` plans ordinary pieces in metres. It does not draw, save a project or fetch a map. Call it after the roads, crossings, garden paths and rail crossings have their final positions. The Real place maker calls it when Street things is on.

```python
from fresing_render.core import place_street

result = place_street.build(pl, source=answers, seed=7, country="NL",
                            hour=14, amount="Usual", edits=changes,
                            swept=[route], waters=ready.water["water"])
for piece in result["pieces"]:
    print(piece["id"], piece["kind"], piece["place"])
```

Only `pl`, a `real_place.Place`, is required. `place_street.plan(pl, m, **options)` returns just the pieces, like 1020c. Use `build` for the reasons a mapped item or edit was left out and the list of requests.

## What to pass

- `source` is the same map used to make the place. Supply original JSON or XML bytes, a path or a list of these to include tagged nodes. The existing map reader handles compressed files, shared nodes and coordinates. A parsed `mapdata.MapData` still supplies road classes and tags, drives, paths, trees, fences, railways and land use. It has already discarded street furniture, entrances, dropped kerbs and stop nodes. The 0863c online query does not request all these nodes. The planner can only honour those supplied. With a bare Place it uses the fitted road kinds and geometry, workshop, ground, water, scatter and available 1015a stamps and strips.
- `seed` defaults to 0. Each road and family draws separately. `amount` is Few, Usual (default) or Many. It varies optional furniture and parking occupancy. It leaves light spacing, safety margins, signs and mapped nodes alone. To turn the feature off, skip the call.
- `hour` is local time in [0, 24), default 12. Fractional hours work. `quarter` is the fallback district, one of residential, commercial, centre, industrial or station. A mapped district wins. Otherwise service roads default to industrial and the rest to residential. Weekday shares come from 1020p's estimates. Class distances, sight lengths and other densities in `place_street_rules.json` and the planner are scenery guesses, not road design standards.
- `country` is an optional two-letter code. The road's country is used when blank. 1020d's `place_region.for_country` supplies driving side and give-way pattern when installed. Otherwise the road's own side or a small fallback table applies. Explicit driving-side and one-way tags take priority.
- `swept` takes any number of 0884b `drive_swept.Swept` results in the same local frame. Both body and wheel envelopes count, including turns, reverse legs and overhangs beyond the ends. `keep_clear` takes extra exclusion polygons as lists of (x, y) points. Both default to empty. `waters` takes a ready `water.Water` to avoid repeating the water calculation.

## What comes back

The four lists or tables are plain JSON data. `pieces` is the only drawable list. Each dictionary has an `id`, `road`, `kind`, `place` [east, north, base height], `turn` in radians anticlockwise from east, `size` [local length, width, height], `why` and `source`. A mapped item is `sure` about its presence. Missing dimensions and the side of a centreline control can still be inferred. A generated item is a `guess`, including a parked car in a mapped bay. A lamp sits at its pole, a tree at the trunk and a vehicle at its footprint centre. Signs face oncoming traffic. The lamp arm and vehicle nose point along local +x. Use the road profile under a vehicle or paint on a slope.

| Kind | Existing piece or recipe |
| --- | --- |
| lamp | `car_park_shapes._lamp` with the stated height and one direction |
| give, stop | `road_look.Things` pole and plate with the matching `_signs` layers |
| give_line, stop_line | Road approach marks in `road_look`, with `pattern` for the row or solid line |
| bay | Parallel parking outline using `car_parks` paint, independent of the vehicle |
| car, van | `car_park_cars.shape(model, near)` and the supplied sRGB `colour` from its palette |
| skip | `street_skip`, centred with the feet on the ground |
| tree | `plant_shapes.tree` with `variant` as seed and the given height. Size reserves crown room |
| bin | `collection_bin`, using the regional profile |
| cabinet | `electric_cabinet` with its service side towards the pavement |
| bollard | The short steel post of `road_look` on its own |

`left` gives the ID and reason for a mapped or edited piece that cannot stand safely. Blocked guesses are simply skipped. `wanted` lists the kinds a planner can request with their estimated size and use. Each entry in `requests` keeps the location, source and text, plus an `ask` for [the street shelf](../1028/a-THINGS.md). An unsupported speed has `ask=None` so another number never replaces it. A request still needs a safe location and heading before drawing. Use the actual model outline as well as the planned size for clearance, including after edits.

| Wanted | Size in metres | Use |
| --- | --- | --- |
| speed, parking, name | 0.10 × 0.65 × 2.8, 0.10 × 0.60 × 2.6, 0.10 × 1.20 × 2.6 | Speed limits, ordinary parking and invented street names |
| cycle_stand, bicycle | 2 × 1.8 × 0.85, 1.8 × 0.6 × 1.15 | Parking bicycles at shops and stops |
| bench | 1.8 × 0.65 × 0.9 | Outdoor seating |
| stop_flag, shelter | 0.4 × 0.15 × 2.7, 3.6 × 1.6 × 2.5 | Mark a stop and shelter passengers |
| guard, poster | 1.1 × 1.1 × 1.6, 1.2 × 0.18 × 2.2 | Protect young trees and display posters |
| drain, manhole | 0.5 × 0.3 × 0.02, 0.65 × 0.65 × 0.02 | Flush road grates and inspection covers |

## Rebuilding and clearance

Keep the user's edits by piece ID. A value of `None` deletes a piece. A full replacement dictionary keeps a move or change even if the rules no longer suggest that piece. A partial dictionary changes only named fields while the original is proposed. For a permanent move, keep the full piece. The caller retains the edit if a new obstruction prevents placement. The planner does not change the supplied dictionaries or the saved Place. Generated IDs use the fitted road name and the slot before filtering. A changed map that renames or splits a road can change those IDs. Map points use their own node numbers.

The planner reserves obstacles first, then edits, mapped pieces, approach controls, lights and optional pieces. Existing fitted junctions own their controls. Unfitted side arms get give-way signs and markings, or stop controls in the US. Crossing approaches, swept paths, dropped kerbs, gates and doors are checked against footprints. An 0863a house with no door gets a guessed front path. A tagged stop reserves 17 m of kerb even while the shelter is missing. A carriageway must leave room for traffic after parking. No inferred parking on a cycle lane, motorway, track or ramp. A grid narrows collision checks to nearby polygons. The checks are deliberately conservative around concave obstacles and wet ground.

Run `python -m pytest -q tests/test_place_street.py tests/test_nasty_maps.py` from the repository root.
