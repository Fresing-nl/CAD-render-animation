# 0863 – A real place from map data (0863a – h)

**From:** study 0636 (`tasks/0636-study-real-place.md`, section 9: R1 – R11). R1 (0801) and R3 (0802) are merged. **The owner picked it on 23 Dec 2026, all ★.**

**What the ★ choices mean:** the whole world first, then the Netherlands in detail · close by the app's own grounds, the satellite photo only on the far land · paste a link · the real sun now, weather later · a warning from 4 km², never a block · it asks the first time before anything is sent · map files beside the project, and in a library when wanted · credits added by the app (with the address openstreetmap.org/copyright) · no "update from the map" in the first version.

**Every part:** read the study's report first, then the code of its prototype (never merge its branch; take what is good, write it clean) · take only what is on `main` · new saved fields recorded in `fields.json`; `props.py` only gets additions · a part the owner can see brings its guide text, tooltip, tour stop, PC-check line and function entry · nothing in the app yet = no version, `--queue --no-version`, and a hand-over note `tasks/0863/…-API.md` for the next part · one green `[full run]`, report, queued for the merge train.

**One file reaches the network** (`blender/place_fetch.py`, part b); a test proves that no other new file does. A square shows where a project is: nothing is sent before the user presses the button.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** (R2) | From map to pieces | Opus · High | **now** |
| **b** (R4) | Fetching | Opus · High | a |
| **c** (R5) | "Real place" in the Outdoor tab | Opus · High | a, b, 0629d |
| **d** (R6) | The far land | Opus · High | c, 0819 |
| **e** (R7) | The real sun for a place and a date | Opus · Medium | **now** |
| **f** (R8) | The Netherlands in detail | Opus · High | c |
| **g** (R9) | The map page in the browser | Sonnet · Medium | after the new website is decided |
| **h** (R10) | Real weather for a day | Opus · Medium | b |

Parts without a section below are briefed by the lead when they can start; the study's build table holds until then.

---

# 0863a – From map to pieces

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/eloquent-feynman-ppkhlj`
**Area:** new `core/mapdata.py`, new `core/place.py`, made-up sample answers in `tests/data/place/`, tests, `tasks/0863/PLACE-DATA.md`. **Not:** `blender/`, the network

Read first: `tasks/0801/PLACE-API.md`, `tasks/0802/HEIGHT-API.md`, and what the Outdoor tab saves for terrain, paint, plants, roads, water, buildings and yards.
1. Reads a map answer (Overpass JSON) and an `.osm` file: streets, water, land use, buildings, quays, railways, fences, trees. Broken, cut-off or huge files: said in words, never a crash.
2. **Class tables with where each number comes from:** road widths, water depths, ground per land use, heights and roofs of buildings. Tagged values win; a guess is marked as a guess.
3. Clean pieces: streets joined at crossings (also three and five arms, bridges, tunnels), water as closed areas with islands, buildings simplified to square corners, everything cut at the square's edge.
4. The heights carry it: roads run smooth over the ground, water lies level or falls along the river, buildings stand on a pad.
5. The result is **exactly the Outdoor tab's own data**, so everything can be changed by hand afterwards; no second format.
6. 1 km² of town within 10 s, 25 km² of countryside within 60 s on the web machine; counts and a warning before it gets heavy.

**Sample data is invented.** The data of a real place never goes into the repository.
**An independent tester** writes ten nasty map files.
**Done when:** a drawn sheet of six invented places (village, port, industrial area, river bend, coast, farmland) for the owner to see.

**Report** (23 Dec 2026, Opus · High: right – new geometry, and the tester found much; web machine, 4 cores)

- **What there is now:** a map file or a map service's answer becomes a terrain with streets, water, buildings and plants,
  in the Outdoor tab's own data. Nothing in the app uses it yet. The next parts call `mapdata.read` and
  `real_place.make`: `tasks/0863/PLACE-DATA.md`. The six invented places on one sheet: `tasks/0863/places.jpg`.
- **New:** `core/mapdata.py`, `core/real_place.py`, `real_tables.py`, `real_shapes.py`, `real_roads.py`, `real_water.py`,
  `real_houses.py`; `tools/make_test_places.py`; six invented answers in `tests/data/place/`; `tests/map_faults.py`,
  `tests/test_map_to_pieces.py`, `tests/test_nasty_maps.py`. **The brief's name `core/place.py` was taken** (2 Structure >
  Place), so the module is `real_place.py`.
- **Files outside the area** (`core/terrain.py`, `roads.py`, `water.py`, `scatter.py`, `workshop_site.py`; speed only): a
  terrain with 300 buildings took 61 s to open, now 1.7 s. Three places opened with `main`'s code and with this: ground,
  paint and plants the same bit for bit.
- **Independent tester** (a Claude subagent that did not write the code; ten nasty maps, 110 tests): 56 of its 110 tests
  failed at first, 21 kinds of fault (streets left unjoined, a crash on short stubs, lakes that ran out over sloping land,
  wide rivers dropped without a word, names that clash, holes in the heights, the date line …). All 110 pass; no test was
  made easier. Beyond it: 35 dense invented street nets: one place not joined, and the notes say where.
- **Measured:** 1 km² of town (1,150 buildings) 8.2 s best of three, 8.6 – 12.6 s from run to run as the machine's speed
  swings (goal 10); 25 km² of countryside 31 s + 5 s to write its text (goal 60). 120 streets at one crossing 95 → 10 s.
- **Where the numbers come from:** checked in public texts: German lane widths (RAL, 3.50 m), Dutch residential streets
  (CROW, 4.5 – 6.2 m), the waterway classes (CEMT). The other class values are the usual ones from memory, **not checked**
  – `real_tables.py` says which; each is marked as a guess in the place.
- **Not tried:** a real place's data (none in the repository; part b fetches it). First thing to do in 0863b / c.
- **Left open:** bridges and tunnels are given as lines, not drawn; railways without rails; fences counted only;
  `building:part` not read; streets that cross at a very sharp angle lie on each other (said in the notes); a 25 km² terrain
  adds 19.5 MB to a project.
- **Seen, not from this task:** `tests/test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` fails on this
  web machine (`undo_core`), on `main`'s code too; GitHub skips it.
- **Runs:** one lane run and two full runs (51319632665, 51324223832; 16 min each), all green. The second was needed: 0629d
  (crossings and roundabouts) landed meanwhile and changed the same place in `core/terrain.py`. Checked and kept as a test:
  a terrain with a crossing or a roundabout opens to the same ground tile by tile as in one pass.
- **For the lead:** 0629d's crossings are now on `main`; this part joins streets with the road tool's side-road joins and
  lists the crossings in `Place.crossings`. Turning that list into 0629d's own crossings and roundabouts is a small step
  for 0863c.

---

# 0863e – The real sun for a place and a date

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `blender/place_sun.py`, one row in Background & surroundings, `props.py` (adds), tests, guide. The sums are there: `core/geo.py`, `core/sun.py`

Tick **Real sun for this place**: paste a map link or type coordinates, a date and a clock time → the sun's height, side, colour and strength. A north arrow in the 3D view that can be turned. Summer time by itself. The sun below the horizon: dusk, then night, said in words. The time can run along a film (from 14:00 to 18:00). Off = today's sun, also in older projects. Nothing reaches the network.
