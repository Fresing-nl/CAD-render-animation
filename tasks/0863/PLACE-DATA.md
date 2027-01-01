# From the map to the pieces – what the next parts call (task 0863a)

No Blender, no network. Nothing in the app uses it yet. x = east, y = north, metres from the picked point; z = 0 is the
ground at the picked point (`place.zero` = its height above the sea).

```python
from fresing_render.core import mapdata, real_place, geotiff

s, w, n, e = real_place.box_of(lat, lon, 1000, 1000)      # ask the map service for this box (part b); w > e at the date line
real_place.size_words(1000, 1000)                         # ("none" | "note" | "warning", one line) before anything is asked
rect = real_place.rect_of(1000, 1000)                     # the ground the terrain really covers (whole tiles)
m = mapdata.read(answer_bytes)                            # or a path, or several of either; MapError = one plain sentence
pl = real_place.make(m, lat, lon, 1000, 1000, ground=heights, cover=cover, surface_model=True)
pl.to_data()                                              # {"terrain", "scatter", "workshop"}: the Outdoor tab's own texts
```

## `mapdata.read(*sources)` → `MapData`

- Overpass JSON (`out body; >; out skel qt;` or `out geom;`), Overpass XML, `.osm`, each also packed with gzip. Several
  answers of one square are put together, a thing in two of them counts once.
- `things` (`Thing`: `id` "way 12", `kind`, `what`, `tags`, a line `points` lat / lon or an area `rings` + `open`),
  `notes` (what was missing, in words), `incomplete` (the service stopped early), `date`, `counts()`, `bounds()`.
- Refused with `MapError`: an empty file, a web page, a zip, another format, over 300 MB unpacked, over 8 million points, an XML
  file with entities of its own, a cut-off JSON answer (ask again). A cut-off XML / `.osm` file is read as far as it goes and
  `notes` says so.
- Ask for these keys: `highway railway waterway water natural landuse leisure amenity aeroway man_made building barrier
  place=square|island`, ways and relations, plus nodes `natural=tree` and the railway's points (`mapdata.RAIL_POINTS`, task 0906a).

## `real_place.make(…)` → `Place`

| Field | What |
| --- | --- |
| `terrain` | a `terrain.Terrain`: ground in `base`, paint, and as stamps the roads (`roads.Road`), lakes and rivers (`water.Lake` / `River`), building pads (`workshop_site.BuildingStamp`) |
| `scatter` | plants: broadleaf woods, conifers, single trees, bushes, grass (up to 1 km², `grass=` decides) |
| `workshop` | all buildings, one or more rooms each, `room.level` = their floor |
| `sea` | the sea's level (z) when there is sea: **a level, not a stamp** – part c sets the surroundings' sea to it |
| `crossings` | where roads meet: place, the road that runs through, the arms with their way out, roundabouts |
| `bridges`, `tunnels` | **not drawn yet**: line, width, deck height at both ends, what it crosses. The roads end at the bridge's ends, at the deck's height |
| `left_out` | words → [count, metres]: what the map has and the place does not |
| `facts`, `guesses`, `facts_of(piece)` | where every number comes from: `map`, `lanes`, `floors`, `guess`; `words` can be shown as they are |
| `water_areas` | lake id (or "sea") → m² in the map |
| `counts`, `warnings`, `notes`, `seconds` | for the result line |
| `credit`, `credit_link` | **must** be shown with every picture and film: "© OpenStreetMap contributors", openstreetmap.org/copyright |

- `ground`: heights above the sea at the terrain's points (`geotiff.Ground` or rows x columns); None = level. `surface_model=True`
  for heights that hold roofs and tree tops (they are taken off under buildings and woods). Holes (no number, or outside
  -500 … 9,000 m) are filled from their rim and `notes` says so.
- `cover`: the 10 m land-cover codes at the same points; it fills in only where the map says nothing.
- Refused with `PlaceError`: under 50 m, over 12 km a side, a wrong detail, arrays of another shape. Size alone never blocks:
  a warning from 4 km². Over 4 km² the ground has a point every 2 m, else every metre.
- The same map gives the same place, number for number.

## Good to know

- A guess stays a guess: under 10 % of the roads have a width in the map, about a quarter of the buildings a height
  (study 0636). `real_tables.py` holds every class with the
  guideline it follows; its first lines say which figures were found in public texts and which are the usual values, not checked.
- Where two streets cross at too sharp an angle, or too near another crossing, for the road tool to join them, they lie on
  each other; `notes` says how many places and where the first one is. In 35 dense invented nets: one place.
- A lake is lowered until the ground holds it (`facts` says how much); one cut in two by a street becomes two lakes.
- `building:part` is not read. A road on a slope as steep as a cliff digs as deep as it needs to stay drivable.
- Footpaths, cycle paths, driveways and car-park aisles are **painted** on the ground, not roads of their own.
- A road runs over a brook or a river up to 20 m wide as it is; wider, or over a road or railway, it needs a bridge.
- Railways: the gravel bed is painted, no rails; with `make(rails=True)` real tracks: `Place.rails` (task 0906a, `tasks/0906/REAL-RAILS.md`). Fences and walls are counted in `left_out`.
- A river that is an area in the map is level water; one that falls more than 3 m inside the square becomes a river
  along its middle line, without islands. Ditches are cut into the ground without water.
- A single tree stands on the plants' own grid: up to a few metres beside its place in the map.
- Buildings have no windows or doors yet; a courtyard is a room with an open roof.
- `core/place.py` was taken (2 Structure > Place): the module is called `real_place.py`, its parts `real_*.py`.
- Samples: `tools/make_test_places.py` (six invented places in the open Atlantic, 44 N 30 W); `--sheet <file.png>` draws them
  (`places.jpg` here). What must hold for any place: `tests/map_faults.py`; nasty maps: `tests/test_nasty_maps.py`.

## Measured (web machine, 4 cores, 23 Dec 2026, invented squares)

| Square | What | Time |
| --- | --- | --- |
| Town, 1 km² | 1,150 buildings, 71 roads (15.2 km) | 8.2 s, best of three (8.6 – 12.6 s from run to run; goal 10) |
| Countryside, 25 km² | 950 buildings, 94 roads (88.6 km), 30,800 trees | 31 s (goal 60) + 5 s to write its text |

The countryside's terrain text is 19.5 MB in the project.

## A measured sea bed (task 0873b)

`make(..., coast=co)` in place of `ground=`: one ground joined from land heights and soundings (`core/place_nl.py`,
`tasks/0873/COAST-NL.md`). The sea then stands at the chosen level and its bed keeps the measured heights; the classes'
depths count only where nothing was measured. `Place.coast` is that ground; without `coast` nothing changes.
