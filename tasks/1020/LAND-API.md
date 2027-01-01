# Land in detail (1020c)

The planner reads the same invented or user-supplied map as the maker. It does no drawing, writes no project data and needs no Blender or network. The place still carries its map credit. Keep showing that credit.

```python
from fresing_render.core import mapdata, real_place, place_land

m = mapdata.read(answer_bytes)
pl = real_place.make(m, lat, lon, 1000)
result = place_land.build(pl, source=m, country="NL", month=6, seed=1)
pieces = result["pieces"]
```

`place_land.plan(pl, m, **options)` returns just the list. Both calls take the parsed map or the original input to `mapdata.read`, including a list of parts. Reuse the parsed map when possible. 0863c's `Place` alone no longer has the parcels. Pass `waters=` the maker's water calculation if available to exclude the actual flood as well as mapped water. Plan after the roads, crossings and other stamps have been fitted.

## Pieces and edits

Everything returned is JSON data. Each piece has a lasting `id`, a `kind` the app can draw, a `role` such as `tramline`, a `place` [east, north, height] in local metres, a `turn` in radians anticlockwise from east, `size` [length along that direction, width across, height or cut depth] in metres, `why` and `source`. Height is the terrain height at the anchor. Ground paint, planting, lines and fences follow the ground along their length. Zero height on a scatter mask leaves the height to the plant.

`sure` means the map gives this use. The precise pattern, season, spacing and tree choices are guesses. `crop_source`, `stage_source`, `direction_source` and `surface_source` distinguish measured or tagged details from defaults. All details of an inferred parcel are `guess`. The rules file records the assumed seasons and sizes. Pass the two-letter country from the maker. The planner uses 1020d's `for_country` profile when installed, otherwise the code directly, then the plain crop list. Month is 1–12, June by default. Southern latitudes shift the calendar six months. A crop or produce tag takes precedence over the country list. A numeric direction is a compass bearing in degrees.

Keep the user's edits by id outside the planner. For example, to move one piece and delete another, pass the same dictionary each time.

```python
edits = {first["id"]: {"place": [12, 31]}, second["id"]: None}
again = place_land.plan(pl, m, edits=edits)
```

A two-coordinate move follows the ground. Three coordinates keep the chosen height. A patch overrides only the named settings. Keep a complete edited record to retain it even when its original parcel vanishes. The caller owns undo, saving and conflict checks for deliberate moves. The planner neither clips nor moves the user's edits. Reuse the same local terrain grid for patch edits.

## Drawing contract

| Kind | How to use it |
| --- | --- |
| `paint` | Apply `shares` by `terrain.KINDS` name in list order. A base with `replace_scatter` clears the maker's coarse vegetation over its mask before the detailed pieces go down. Retain the map's single trees. |
| `scatter` | Use `plant_sets.plants()[plant]` in the patch or row at the suggested `spacing`. For a tree row, place centres down its middle. The plant's own variants supply variation. |
| `plant` | One tree with a plant id, variant and height. |
| `fence` | `area_pieces.Fence(**place_land.fence_settings(piece))`. The gate lives on its fence. The first gate number in the record is a fraction of its length. The helper converts it to metres. |
| `ditch` | A dry terrain cut along the centre line, as in `real_water._ditch`. Width and depth come from `size`. Preserve the uncut base for regeneration. |
| `mark` | `workshop_marks.Mark(place_land.mark_settings(piece))` gives the existing white lines in local metres. The stored points are fractions of the court dimensions. |
| `car_park` | `car_parks.plan(place_land.parking_settings(piece))` supplies the bays, lanes, paint and planted islands as one editable yard. The spec carries its world transform. |

A record with `runs` has a non-rectangular footprint. Each run is [row, first column, stop before this column] on the terrain, counting from the south-west corner. `place_land.mask(pl.terrain, piece)` gives its Boolean grid, including after a move, rotation or resize relative to `frame`. For strips and beds without runs, use the oriented rectangle centred on `place`. Keep sub-grid widths such as the two wheel tracks separate until painting.

## Limits and wanted pieces

The terrain grid sets the precision of free ground. Smaller mapped parcels take precedence over larger ones. The planner leaves holes, buildings, water and mapped ways clear. It infers a patch only across a 12–100 m gap between two distinct, compatible neighbours, at least 250 m². An isolated blank stays blank. A field uses a turning strip and paired tracks. A meadow gets a gate where a straight fence run fits. Wood rides and clearings need room. Parking uses a clear rectangle up to 150 × 100 m. Underground and multi-storey lots stay out. Court layouts cover football, basketball and tennis. Other named sports retain their ground.

`result["wanted"]` lists the kinds a planner can request with an estimated size and use. `requests` links the relevant entries to planned pieces by id. Do not draw requests. These include the drinking trough, bench, swing, goals, basketball hoops, tennis net and grave markers. Crops use existing ground paints, vineyards use rows of low shrubs. Each request carries an `ask` for [the land shelf](../1028/b-THINGS.md). It keeps the crop and stage. Unsupported crops have `ask=None` and retain their ground paint. The default table includes barley, oats, rice and soy among the crops with no model.

Use the **Land in detail** tick to include this plan in the maker, retain edits on remaking, and check the result in the app. No panel or saved setting is introduced by this core step.
