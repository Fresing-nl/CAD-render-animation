# Heights and land cover from files – how to use `core/geotiff.py` (task 0802)

For R4 (fetching), R5 (Make a real place), R6 (far land) and R8 (the Netherlands). No Blender, no network, no library
beyond NumPy. Works the same on a file on disk and on range requests.

## In short

```python
from fresing_render.core import geotiff as G

area = G.Area.of(terrain)                     # or G.Area((x0, y0, x1, y1), step): metres round the place
to_file = G.file_xy(ll, 4326)                 # ll(x, y) -> (latitude, longitude): Local.ll of the place maths (0801)

heights = G.Heights(area)
for url in files:                             # every file that touches the area
    ask = G.Request(area, to_file, 4326, size=length_if_known)
    while todo := ask.needs():                # [(start, length), ...]; usually two rounds
        for start, length in todo:
            ask.feed(start, bytes_of(url, start, length))
    heights.add(ask.raster())
ground = heights.finish()                     # .z (rows from the south), .holes, .count, .share, .words()
zero = G.put_on(terrain, ground)              # terrain.base; z = 0 is the ground at (0, 0); returns metres above sea level
```

- From disk: `heights.add(G.read_file(path, ask))`.
- **Height tiles (PNG):** `tiles = G.web_tiles(area, ll)` → `[(zoom, x, y), ...]`; fetch each whole;
  `heights.add(G.web_raster(tile, data, ll))`.
- **Land cover:** `G.Request(..., cover=True)`, `cover = G.Cover(area)`, `.add(...)`, `kinds, unknown = cover.finish()`.
  Numbers: `G.WORLDCOVER`; 0 = not known (never filled in).
- **A unit that cannot be told** raises `G.HeightUnitUnknown` (a `HeightFileError`; its text is the question). Show it;
  when the user says the file is in metres, make a new `Request(..., metres=True)`. A file that says feet is refused
  and never asked about.
- **Another grid** (Dutch grid 28992 …): pass your own `to_file(x, y) -> (X, Y)` in the file's metres and `crs=28992`.
  The file must say the same number, else it is refused – a height never comes from a wrong place.

## Rules for the caller

- `feed` takes the **whole** answer to one range. Fewer bytes than asked = "the file ends here", so a broken
  connection becomes a refusal: fetch again with a **new** `Request`. The whole file fed at 0 is fine (a server without
  ranges). The ranges of one round may be fetched side by side; call `feed` from one thread.
- `needs()` shows the size of a round before it is fetched: `sum(n for _, n in todo)`. A download limit belongs there.
- `ask.told()`: which smaller copy was taken, its spacing in metres, tiles, bytes.
- A file that does not reach the area asks only for its directory and adds nothing.
- One `Heights` per source: pieces are averaged where they overlap. Filling one source's holes from another is up to
  the caller (`ground.holes`) – mind that **sea levels differ** (Copernicus EGM2008, the Netherlands NAP); nothing here
  turns one into the other.
- Units: metres, x east, y north, rows south → north.

## What it does with the numbers

- Takes the coarsest smaller copy ("overview") whose points are not further apart than the area's.
- A point = the weighted mean of the four file points round it, over file borders too: no seam. Where the file is
  finer than the area, the mean of the point's own square. Land cover: the nearest point.
- **Holes**: the file's no-data value, tiles left out, nan, −9999 said or not, anything outside −12,000 … 9,000 m, points
  outside every file. Filled from the ground round them, counted. Nothing at all here → refused.
- A file that does **not** say which number means "nothing here" is read from its full picture only: its smaller copies
  hold that number averaged into the ground. So a very large area of such a file is refused ("take a smaller area").

## Read, and refused

| | Read | Refused, in words |
| --- | --- | --- |
| File | TIFF, BigTIFF, both byte orders, tiles, strips | cut off, damaged, turned, mirrored |
| Packing | none, deflate, LZW, PackBits, predictors 1–3 | JPEG, Zstandard, LERC, WebP … (named) |
| Numbers | whole 8 / 16 / 32 bits, floats 32 / 64, SCALE / OFFSET | several layers (colour photos), 16-bit floats, separate masks |
| Place | pixel size + tie point, or matrix; corner or middle | none said, another EPSG number, not metres / degrees |
| Heights | metres (said by unit, vertical system or unittype; or a file that says nothing) | feet by any of the three (16 EPSG vertical systems), depths; a system the app does not know is asked about |
| Size | tiles ≤ 256 MB, ≤ 36 million file points, areas ≤ 25 million points | more |

Every refusal is `G.HeightFileError`; its text can be shown as it is.

**What it cannot see:** deflate and PNG carry a checksum, so a flipped bit is found. LZW and unpacked files have none: a
flipped bit inside a tile there can give a wrong height.

## Measured (web machine, 4 cores, Xeon 2.3 GHz; memory = on top of NumPy)

| Source | Square · point every | Read | Time without the network | Memory |
| --- | --- | --- | --- | --- |
| Copernicus 30 m | 1 km · 1 m | 1.0 MB | 0.5 s | 166 MB |
| Copernicus 30 m | 10 km · 10 m | 3.8 MB | 0.4 s | 169 MB |
| WorldCover 10 m | 1 km · 1 m | 0.1 MB | 0.2 s | 94 MB |
| WorldCover 10 m | 10 km · 10 m | 0.3 MB | 0.4 s | 96 MB |
| Height tiles (PNG) | 1 km · 1 m | 0.3 MB (4 tiles) | 0.6 s | – |
| Height tiles (PNG) | 10 km · 10 m | 5.9 MB (64 tiles) | 3.7 s | – |
| Invented 0.5 m file, deflate | 1 km · 0.5 m (4 million points) | 16.5 MB | 0.8 s | 261 MB |
| The same, LZW | 1 km · 0.5 m | 21.6 MB | 3.8 s | 270 MB |
| The same, LZW in strips, no smaller copies | 1 km · 0.5 m | 55.7 MB | 7.2 s | 307 MB |

The invented file (10,000 x 12,500 points, 350–540 MB) stands in for a Dutch AHN sheet, whose server this session could
not reach: **how AHN's real files are packed is not checked** – R8's first step.
