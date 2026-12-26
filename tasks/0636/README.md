# Study 0636 – prototype: a real place from map data

Findings and numbers: the report in `tasks/0636-study-real-place.md`. The owner's pick page: `tasks/0636_page/`.
Licences, each marked "read" or "snippet": `LICENCES.md`.

**No map data is in this folder** – only the scripts that fetch it. Pictures on the pick page carry their credits.

| File | What |
| --- | --- |
| `geo.py` | the local map projection (metres round a centre), tile numbers, reading a pasted link or typed coordinates |
| `sun.py` | the sun's place for a spot, date and time – standard library only, no network |
| `weather_map.py` | a weather service's numbers → the app's weather and sea settings (a proposal, not tried live) |
| `fetch_proto.py` | **all network code**: the three places, map data (Overture's copy of OpenStreetMap), height tiles, Copernicus heights, land cover |
| `s2.py` | a free satellite photo window (Sentinel-2) |
| `data_in.py` | the fetched map files → shapes in the scene's metres |
| `place.py` | the converter: heights, water levels, paint, roads, buildings, plants → one hand-over file |
| `scene_real.py` | builds the Blender scene from the hand-over with the Outdoor prototype of study 0571 (`tasks/0571/outdoor_proto/`) and renders |
| `map_draw.py` | draws the fetched map as a picture (the "real map" beside the renders) |
| `map_size.py` | bytes of the map content of a square, as JSON |
| `measure.sh`, `peak.py` | the size table: 0.25 … 100 km², times and memory |
| `page_pics.py` | the pick page's pictures |
| `test_geo.py`, `test_sun.py`, `test_place.py`, `test_weather_map.py` | 176 tests |

## Running it

Two Pythons: one with `pyarrow shapely scipy rasterio pyproj pvlib astropy pillow matplotlib pytest` (here `PY`), and
the repository's own with Blender as a module (`~/venv/bin/python`). The app itself would need none of the first
list – see the report, section 9.

```bash
PY -m pytest -q test_geo.py test_sun.py test_place.py test_weather_map.py     # 176 tests, ~30 s
PY fetch_proto.py <cache folder>                       # once: the three places (needs Amazon's public file stores)
PY place.py lake <cache> 500 1 t15 lake.pkl            # 1 km x 1 km on a 1 m grid, heights from zoom-15 tiles
~/venv/bin/python scene_real.py lake.pkl <out> --shots cam,top --samples 64 --sun 50.0,232.7 --save
PY map_draw.py lake <cache> 500 <out>/map_lake_1km.png
bash measure.sh lake <cache> <out> PY ~/venv/bin/python
```

Hosts this needs: `overturemaps-us-west-2.s3.amazonaws.com`, `s3.amazonaws.com` (elevation-tiles-prod),
`copernicus-dem-30m.s3.amazonaws.com`, `esa-worldcover.s3.eu-central-1.amazonaws.com`,
`sentinel-cogs.s3.us-west-2.amazonaws.com`.
