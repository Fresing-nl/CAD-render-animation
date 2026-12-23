# The real Dutch coast as one ground – how to use `core/place_nl.py` (task 0873b)

For 0863b (fetching), 0863c (Make a real place) and 0863f. No Blender, no network, NumPy only.

## In short

```python
from fresing_render.core import geotiff as G, place_nl as N

p = N.plan(lat, lon, 1000)                    # CoastError in words outside the Netherlands or for a square too large
show(p.words())                               # "To fetch: at most 4.4 MB of land heights and 0.4 MB of sea bed (…)"

land = G.Heights(p.area)                      # after the user's yes
for url in p.land_addresses():                # one GeoTIFF per box, each fetched whole
    data = bytes_of(url)
    ask = p.land(len(data)); ask.feed(0, data); land.add(ask.raster())

bed, ask = G.Heights(p.area), p.bed()         # parts of ONE file: ranges of N.BED_SOURCE.address
while todo := ask.needs():                    # about ten short rounds, one after the other
    for start, length in todo:
        ask.feed(start, bytes_of(N.BED_SOURCE.address, start, length))
bed.add(ask.raster())

place = N.make(map_data, p, land, bed, "mean")        # -> real_place.Place; place.coast = the joined ground
```

- **Water:** `"mean"`, `"low"`, `"high"` or metres above NAP. The defaults are the averages of the nearest of 33 gauges
  (`N.tide_at(lat, lon)`, `N.TIDES`); a tide of your own: `N.Tide(name, mean, low, high, source)`. Never today's water: the
  facts say so. A lake behind a dam has no tide: let the user type its level there (the nearest gauge would be wrong).
- **`detail=0.2`** adds made-up ripples of up to 0.2 m to the sea bed. Off unless asked; then the facts say "made up".
- **`N.join(area, land, bed, water, tide)`** is the ground alone, without a map. `land` / `bed` may be `Heights`, `Ground`, an array
  with nan, or None (one source out of reach: the notes say what is missing).
- To show: `place.coast.words()` ("This ground: 61 % land heights, 32 % sea bed. 7 % had no height in either: filled in."),
  `place.coast.notes`, `place.facts` with piece `"coast"` (each with where it comes from and when it was measured), `place.credit`.
- Every refusal is `N.CoastError` or `G.HeightFileError`; the text can be shown as it is. `make` also raises `PlaceError`.

## For whoever draws it (0863c)

- **`place.coast.sea` says where the sea is.** A flat sea at `place.sea` over the whole square would also flood a polder
  behind the dunes: cut the water to that mask (rows from the south, the terrain's own points).
- Heights in `coast.z`, `coast.level` are metres above NAP; the terrain's are less `place.zero`, as always in 0863a.
- `coast.kind`: 1 land · 2 sea bed · 3 sea bed moved to meet the land · 4 filled between the two · 5 a gap in the land.

## What it does where the two meet

- Measured land is never changed. The bed is moved up or down to meet it, less and less over 80 m.
- Between them, with a height in neither: straight on from one to the other, marked as filled.
- Quays, breakwaters and dams stay upright: high land beside deep water, or a narrow dam. A muddy bank is no wall.
- Flat land heights between the tides over a deep bed saw the water: they are left out and said.
- Gaps under houses are filled from their own rim, not from the coarse sheet (which covers beach and dunes too).
- Land measured lower than low tide lies dry behind a dyke: no sea there.
- **A port basin without soundings** has no height in either file. The ground there is filled; where the map says water, the
  place digs it to the map's class depth, as in 0863a. Without a map (`join` alone) such a basin stays dry.

## The servers (tried on 23 Dec 2026 from the web machine; nothing of it is in the repository)

| | Land | Sea bed |
| --- | --- | --- |
| Address | `service.pdok.nl` (WCS 1.0.0, `dtm_05m`) | `downloads.rijkswaterstaatdata.nl` (one file, 102 MB, gives parts) |
| Asked for 1 km at 1 m | 0.04 to 1.9 MB in one answer | 0.13 to 0.17 MB in about eleven parts |
| Licence | CC0 1.0 (said by the service itself) | CC0 1.0 (data.overheid.nl, dataset 61446; the file's own notes: "no limits") |
| Measured | AHN4: 2020 to 2022 | the last sounding of each spot, up to 2025 |

- `needs()` of the sea bed: the directory lies at the end of the file, so the small rounds follow one another. Do not guess them.
- The land service gives at most about 2,000 points a side; `plan` cuts the square into boxes.
- AHN5 and AHN6 exist, but not from this service. JarKus (profiles) is not used: the sea-bed file already covers the beach.
- Hosts a user's PC must reach: the two above. Add them to `docs/COMPANY-USE.md` with the fetching (0863b).

## Measured (web machine, 4 cores)

| | join | whole place |
| --- | --- | --- |
| 1 x 1 km, a point every 1 m | 0.9 to 1.7 s | about 2.5 s |
| 1 x 1 km, a point every 0.5 m | about 4.5 s | about 9 s |

The Dutch grid against the published control points: 2 to 17 cm out (the official correction grid is left out: it would
be megabytes for 10 cm on average, 21 cm at most along the coast); there and back under 1 mm.
