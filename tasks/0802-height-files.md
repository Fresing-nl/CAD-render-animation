# 0802 – Real place, part 2: reading height and land-cover files

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** `task/0802-height-files`
**Started by:** lead, 22 Dec 2026 (study 0636, build task R3)
**Area:** new `core/geotiff.py`, its tests, `tasks/0802/HEIGHT-API.md`. No Blender, nothing visible.
**Not:** the download itself (R4: this task only says which bytes it needs) · place and projection (0801) · satellite photos beyond what the same reader gives for free · the terrain (0627's `core/terrain.py`: call it in a test, do not change it).

## Goal

The app reads the heights of a real piece of land from the free height files, without a new library, and only the part it needs from a file that can be gigabytes big.

## Background

- Read sections 1, 3 and 9 of `tasks/0636-study-real-place.md`. Sources: worldwide height tiles (PNG), Copernicus 30 m, WorldCover land cover, later the Dutch AHN at 0.5 m. All but the PNG tiles are "cloud" GeoTIFFs: tiled, compressed, with smaller overviews inside.
- The prototype used rasterio (`tasks/0636/fetch_proto.py`, `place.py`). The app cannot: it brings a large library. A reader for these few kinds is small.

## Do

1. **A plan before the bytes:** given a window in metres and a wanted spacing, the reader says which byte ranges it needs; the caller fetches them. The same code reads a file on disk.
2. Tiled and striped, BigTIFF, the compressions and number kinds the four sources use, "no data", overviews, the position from the file's own tags.
3. PNG height tiles to metres.
4. A file it does not understand is refused in plain words that name what is missing. Never wrong heights.
5. A hand-over to `core/terrain.py`: a window as a height grid, holes filled and counted.

## Done when

- [ ] tests write their own small files, and compare with files written by rasterio on the worker's machine (stored small, invented heights: no map data in the repository)
- [ ] damaged and cut-off files: a plain refusal, no crash, no endless loop, no huge memory from a false size
- [ ] real files of at least two sources tried; when the network refuses a host, the report names it
- [ ] time and memory for a 1 km and a 10 km square named with the machine
- [ ] a new test file fits the job limit (0778 raises it to 157; never raise it yourself)
- [ ] full run green, report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
