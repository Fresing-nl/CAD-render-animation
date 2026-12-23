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

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/eloquent-feynman-ppkhlj`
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

---

# 0863e – The real sun for a place and a date

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `blender/place_sun.py`, one row in Background & surroundings, `props.py` (adds), tests, guide. The sums are there: `core/geo.py`, `core/sun.py`

Tick **Real sun for this place**: paste a map link or type coordinates, a date and a clock time → the sun's height, side, colour and strength. A north arrow in the 3D view that can be turned. Summer time by itself. The sun below the horizon: dusk, then night, said in words. The time can run along a film (from 14:00 to 18:00). Off = today's sun, also in older projects. Nothing reaches the network.
