# 0802 – Real place, part 2: reading height and land-cover files

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** `claude/sleepy-keller-o6lrr9`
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

- [x] tests write their own small files, and compare with files written by rasterio on the worker's machine (stored small, invented heights: no map data in the repository)
- [x] damaged and cut-off files: a plain refusal, no crash, no endless loop, no huge memory from a false size
- [x] real files of at least two sources tried; when the network refuses a host, the report names it
- [x] time and memory for a 1 km and a 10 km square named with the machine
- [x] a new test file fits the job limit (0778 raises it to 157; never raise it yourself)
- [x] full run green, report, queue for the merge train with `--no-version`

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026, Opus · Medium. Branch `claude/sleepy-keller-o6lrr9`.

**What changed:** new `core/geotiff.py` (standard library + NumPy), `tests/test_geotiff.py` (104 tests, ~7 s), 26 small
files in `tests/data/geotiff/` (~0.4 MB, invented heights, written by rasterio with `tools/make_test_geotiff.py`), the
hand-over note `tasks/0802/HEIGHT-API.md`, one entry in `CLAUDE.md` section 3. Nothing visible, no version.

- The reader says which bytes it needs, the caller brings them; a file on disk goes the same way. Usually two rounds:
  the directory, then the tiles.
- The area and the wanted spacing are in metres; the smaller copy inside the file is chosen from them. From metres to
  the file's own coordinates is the caller's function (0801's projection fits as it is).
- Several files join without a seam; holes are filled from the ground round them and counted.

**Tested and measured** (web machine, 4 cores, Xeon 2.3 GHz):

- 20 rasterio files (every packing, byte order and number kind of the brief, two with smaller copies): the same numbers
  as rasterio reads, bit for bit. Also in Blender 5.2.3's own Python.
- **Real files, three sources:** Copernicus 30 m (Lake District; four files meeting at 53° N 6° E, fetched with range
  requests: 7.2 MB, no step where they meet), WorldCover 2021 (three files), PNG height tiles (68). For the Lake
  District the numbers equal rasterio's / Pillow's exactly, the place too. Copernicus and the height tiles agree to 0.3 m in the middle value
  (they differ point by point: one has roofs and trees in it).
- About 70,000 damaged copies tried by hand, ~1,000 in the tests: always an answer or a plain refusal; none took more than
  1.6 s.
- Time without the network, and memory on top of NumPy: Copernicus **1 km 0.5 s / 166 MB, 10 km 0.4 s / 169 MB**; WorldCover
  0.2 s / 94 MB and 0.4 s / 96 MB; height tiles 0.6 s and 3.7 s (64 tiles). A 0.5 m file with 4 million points for
  1 km: 0.8 s (deflate) to 7.2 s (LZW, strips), at most 307 MB. The table is in `HEIGHT-API.md`.
- GitHub: one `[full run]`, green the first time (run 50936596240, 13.1 min, 161 jobs).

**Open points / follow-up tasks:**

- **Dutch AHN not tried:** this session's network refused `service.pdok.nl` and `ns_hwh.fundaments.nl`. A file made like an AHN
  sheet (10,000 x 12,500 points, Dutch grid, LZW and deflate) stands in for it; how the real files are packed is not
  checked. First step of R8.
- A flipped bit inside an LZW or unpacked tile cannot be seen (those files carry no checksum); deflate and PNG are checked.
- Sea levels differ between sources (EGM2008, NAP); nothing turns one into the other. Colour photos are refused (one
  value per point only).
- No subagent; the independent look is the second AI's review after the merge. Model and effort were right.
