# 0636 – Study: a real place from map data – pick an area, the app makes its terrain, roads, water, docks, trees and buildings, and you edit it (findings + prototype + pick page)

**PICKED by the owner, 23 Dec 2026: all ★ → 0863.**

**Who:** worker · **Status:** open – can start · **Branch:** the web session's branch
**Started by:** lead, 10 Dec 2026 (owner's wishes 22:16 + his note on the 0571 picks, 22:22) · **Model:** Opus · effort High
**Area:** findings only: this file's report, `tasks/0636/` (prototype scripts, tests, pictures, small samples), a pick
page `tasks/0636_page/`. Every push `[skip ci]`, touching only these and this TASKS.md row. **No change to
`fresing_render/`.**
**Not:** building it; the generator of invented workshops and areas (study **0635**, beside you – agree in both reports
where a generated area and a real one meet); streaming a whole planet; **any place connected to the owner** – not his
home or town (House Planner is private, CLAUDE.md 6), not his employer's or a client's site; committing map data whose
licence does not allow a public repository (keep numbers and small pictures with their credits instead).

## The owner's words (10 Dec 2026)

> "Maybe we later could add something like beamng.earth, to generate a real area from external data: the user selects
> an area, then it gets generated, roads get placed, also water and docks, trees, bushes, buildings and more
> (real-world sun, dates and weather if the user selects that). And a warning if a user tries to generate too large of
> an area, but not blocking them. And allowing the user to edit the map: adding workshops, buildings, docks, allowing
> them to paint and replace materials."

His note on the picks: "study a real place from map data (warning for a large area, never blocking, editable after)".
Also his: "the outdoors should be very realistic." All his wishes of that evening are at the top of
`tasks/0571-study-surroundings-maker-round-2.md`.

## What exists

- Study 0571 (picked 10 Dec 22:22) and 0311's outdoor prototype (`tasks/0571/outdoor_proto/`: terrain grid, 8 paint
  layers, scatter with culling, roads with cut / fill, flood-filled water, buildings) – the builds 0627–0634 make it
  the Outdoor tab; buildings are 0618's workshop shell. **"Editable after" means: a real place must end up as the
  Outdoor tab's own terrain, roads, water, plants and buildings** – not a foreign mesh. Prove or correct that.
- The sea (0401–0405: `core/sea.Spec`), weather and time of day (0109), the sun; asset libraries with the travel check
  (0506–0512); `docs/COMPANY-USE.md` (its table of everything that reaches the network); `core/units.py`.
- The lead looked the owner's example up (10 Dec): BeamNG.Earth is a mod that keeps loading the planet round the car
  from real height data and satellite photos; other tools for that game make a map once from OpenStreetMap + height
  data. The owner's wish is the second kind: **pick an area, generate once, then edit.** Ideas only – no code or data
  of theirs unless its licence fits (check at the source).

## Do

1. **Data sources and their licences, read at the source** (dated; a snippet marked as a snippet): roads, water,
   land use, buildings and their heights, docks / quays, trees (OpenStreetMap and what is built on it; open building
   sets; national open data where a country has better – name a few countries incl. the Netherlands), height data
   (global and national), ground photos from above (which may be shown in a render a company sells – this is the hard
   one), land cover, the sea bed near a coast. Per source: licence, the credit it demands and **where that credit must
   show** (in the app? on a render? on a 3D page?), whether its data may sit in a project that travels to a client,
   resolution, the address the app would call, rate limits, cost. A table: **may ship / user's own download / no**.
2. **What leaves the PC** – the area's corners go to a server: what a company's IT reader must know
   (`docs/COMPANY-USE.md`), off by default?, a company switch in the `.frsetup`, a proxy; **works offline afterwards**
   (the fetched data kept with the project or in a library folder, the travel check lists it).
3. **From data to the Outdoor tab:** height → terrain tiles (resolution vs area), roads → the road tool's lines with
   widths by class, water → the water tool (sea level: the app's sea), land use → paint layers, trees and bushes →
   scatter areas (not single trees unless mapped), buildings → 0618's shell from a footprint + height (roof guessed:
   say how), docks and quays, bridges and tunnels (say what is left out). **How real it looks** with app-made
   grounds vs photo grounds (0632) vs a photo from above draped on – pictures, honestly judged.
4. **Size:** build time, triangles, memory, project size at about 0.25, 1, 4, 25 and 100 km² (measured where possible
   on the web machine, the rest worked out – say which); what the detail does with distance from the model; the far
   surroundings (a horizon ring, haze); number precision far from the origin. **The warning's numbers**: where to warn
   ("This area will take about … and … GB") – **never a block** (owner).
5. **Real sun, date and weather** (only if the user ticks it): the sun's place from the latitude, longitude, date and
   time (worked out on the PC, no network – check against a public almanac), true north in the scene; weather from a
   public archive or forecast for that date → the app's weather settings (0109) and the sea's state near a coast
   (0402's types); licences as in 1.
6. **Picking the area:** a map in the app (what can draw one – a web view? a picture of tiles? typed coordinates or a
   pasted link from a maps site as the plain first step), a rectangle with its size shown, a search for a place name
   (another service that gets a query – say so in 2).
7. **Editing after** (owner): adding workshops, buildings and docks, painting, replacing materials – on 3's result;
   "Update from the map" later without losing the edits: possible or not?
8. **Prototype** in `tasks/0636/`: three public, well-known places of different kinds (a port quay, an industrial
   estate, a country road with water – none connected to the owner) fetched once (if this session's network refuses a
   host, **say so plainly**, mark what could not be read, and name the hosts the owner would have to allow or the file
   he could download in his browser), turned into the outdoor prototype's terrain, roads, water, scatter and building
   shells; pictures from the scene camera and from above beside the real map; times and sizes. Tests for the maths
   (map projection to metres, the sun's place).
9. **Build tasks** – a table with model · effort, files (new files; the network code in one place), waits (0627–0634,
   0618, 0625). **A pick page** `tasks/0636_page/index.html`: pictures, the licence table in plain words, the size
   table with the warning, an explanation per choice, **radios with ★ on your recommendation and a Copy bar**
   (`0636 pick: …`), fixed light colours, checked headless at 1280 and 390 px.

## Done when

- [ ] the source and licence table read at the source (or marked), with where each credit must show
- [ ] what leaves the PC, offline use, the company switch
- [ ] data → the Outdoor tab's own pieces; size table and the warning's numbers; sun, date, weather
- [ ] the prototype with pictures beside the real map, measured times, tests
- [ ] the build-task table; the pick page with radios + Copy bar; report "In short" + "Open points"
- [ ] TASKS.md: this row "done – findings (pick page `tasks/0636_page/`)"; pushed to `main` (`tasks/`-only,
      `[skip ci]`)

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 10 Dec 2026 (branch `claude/determined-knuth-dugjz0`; findings only – no change
to `fresing_render/`). Pick page: `tasks/0636_page/index.html`. Prototype, tests and licence list: `tasks/0636/`.
Measured on the web machine (4 cores, 16 GB, no graphics card, Blender 5.2.3, Cycles on the processor); nothing was
measured on the owner's PC.

**In short:**

- **It works from free data.** Three public places (a port quay in Hamburg, an industrial estate in Manchester, a
  lake with a country road in the Lake District), 1 km × 1 km each on a 1 m grid: **converted in 3–6 s, built as a
  scene in 6 s**, saved project 50–59 MB. The shapes match the satellite photo of the same square.
- **Everything ends as the Outdoor tab's own pieces** – terrain, paint layers, scatter areas, road lines, water bodies
  (each with its own level), buildings – so it is edited afterwards like an invented site. Nothing new is stored but
  two notes per piece ("came from the map", "changed by the user").
- **How real, honestly:** countryside good; a built-up site is a clean site model (guessed fronts and roofs); a
  container terminal is **empty** – no map has containers, cranes, ships or cars (study 0635's generator and the
  owner's models fill that). Scanned photo grounds (0632) were not rendered here.
- **Licences:** OpenStreetMap, worldwide height tiles, Copernicus heights, WorldCover land cover and the Sentinel-2
  satellite photo **may ship and may be in a sold render**, each with a credit line. The Netherlands is the best case
  (AHN 0.5 m, 3DBAG roofs, PDOK 25 cm photo: CC0 / CC BY 4.0). **Google, Bing, Esri, Mapbox pictures: no.** The free
  weather service with past days (Open-Meteo) is non-commercial only.
- **One real licence question:** a *project* (not a render) that travels to a client carries OpenStreetMap's geometry;
  by the cautious reading the map-made ground stays under the ODbL with its credit. The travel check can add that.
- **What leaves the PC:** nothing until "Get this place"; then the square's corners go to the map and file servers.
  Off by default, company switch `off / ask / on` in `.frsetup`, "From files…" for PCs without internet; kept beside
  the project, so it works offline afterwards.
- **Size:** the ground is always about a million points (0.5 m … 10 m apart), so build time and project size hardly
  grow with the area; what grows is the map content, the buildings and above all **the trees**. Warning from 4 km²,
  never a block (numbers in section 4).
- **Real sun:** worked out on the PC, standard library only, within 0.0015° of the full NREL method. Weather: mapped
  to the app's weather and sea settings on paper, **not tried live**.
- **11 build tasks (R1–R11)**; R1 (the maths) and R3 (a small height-file reader) can start now.
- **This session's network refused nearly every publisher's site** – what that left unread or untested is under Open
  points, with the hosts to allow.

### 1 · Data sources and what each may be used for

Read on 10 Dec 2026. **This session's network refused nearly every publisher's own site** (list under Open points), so
each row says how it was read: **read** = the text itself (the publisher's copy on GitHub or its public file store),
**snippet** = a web-search result only (a pointer – the build task reads the credit line at its source before it
ships), **not found**. Every address, credit line and mark: `tasks/0636/LICENCES.md`.

**May ship** = the app may fetch it by itself and the result may be in a sold render. **User's own download** = fine
to use, but the user gets the file (or the app only on his click, with his company's rights). **No** = not for us.

| What | Source | Verdict | Licence · credit · sold render | Detail | Read how |
| --- | --- | --- | --- | --- | --- |
| Roads, water, land use, buildings (+ height, floors, roof where mapped), piers, quays, tanks, single trees | **OpenStreetMap** (Overpass server; the prototype read the same content as Overture Maps files) | **may ship** | ODbL · "© OpenStreetMap contributors" · **yes** (a picture or video is a "Produced Work": any licence, credit needed) | as mapped: metres | read (OSM's copyright page text, Overture's attribution page; the Foundation's guidelines: snippets) |
| Heights, whole world | **Terrain tiles** (Mapzen / Tilezen on Amazon): England 2 m, Norway / Austria 10 m, USA 3–10 m, **Netherlands and Germany only 30 m**; frozen since 2017 | **may ship** | each source's open licence · a credit line per source · yes | 2–30 m | read |
| Heights, whole world | **Copernicus GLO-30** (a surface model: roofs and tree tops are in it) | **may ship** | Copernicus DEM licence · "© DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the European Union and ESA; all rights reserved" · yes | 30 m | read (readme); notice text: snippet |
| Heights, the Netherlands | **AHN** (PDOK) | **may ship** – the best case there is | CC0 · no credit needed · yes | **0.5 m**, ground and surface | snippet |
| Heights, other countries | England EA lidar 1–2 m (OGL v3, "© Environment Agency copyright and/or database right [year]"); Germany per state (NRW, Berlin: no conditions; Hamburg, Bayern: credit); Norway 1 m (CC BY 4.0, "© Kartverket"); France IGN (Licence Ouverte 2.0); Switzerland ("© swisstopo"); Denmark; USA 3DEP (public domain) | **may ship, one reader per country** – build per need | all allow commercial use and sold renders | 0.4–1 m | snippets (OGL, dl-de, Etalab texts: read) |
| Building heights and roof shapes, the Netherlands | **3DBAG** (TU Delft) | **may ship** | CC BY 4.0 · "© 3DBAG by tudelft3d and 3DGI" · yes | every building, roof shape | read |
| Land cover | **ESA WorldCover 2021** | **may ship** | CC BY 4.0 · "© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium" · yes | 10 m | read |
| Sea bed | **EMODnet** (Europe, ~115 m), **GEBCO** (world, ~450 m) | may ship (credit) – coarse: only the far sea floor | "free with acknowledgement" / public domain | 115–450 m | snippet + read |
| **Photo from above** | **Sentinel-2** (EU satellites, every few days) | **may ship – and may be in a sold render** | free, full, open · "Contains modified Copernicus Sentinel data [year]" | **10 m per pixel** | snippet (legal notice); three scenes read |
| Photo from above, the Netherlands | **PDOK Luchtfoto** | **may ship** (check the year's record) | CC BY 4.0 on the 2018 / 2022 / 2024 / 2026 records (2017, 2020: unclear) · yes | **25 cm** (8 cm too) | snippet |
| Photo from above, other countries | France BD ORTHO 20 cm, Switzerland SWISSIMAGE 10 cm, USA NAIP 0.3–1 m, Hamburg DOP20, Denmark | **user's own download** first (one reader each, later) | open, commercial use allowed | 10 cm–1 m | snippets |
| Photo from above | **Google Maps / Earth, Bing** | **no** | their terms forbid a product or promotional video made from the pictures; the credit must stay on screen | – | snippet |
| Photo from above | **Esri World Imagery**, **Mapbox Satellite**, EOX cloudless 2018 and later | **no** without a paid licence / written permission | – | – | snippet |
| Weather and waves | **Open-Meteo** | **user's own / paid**: the free server is non-commercial only | data CC BY 4.0 | – | read |
| Weather and waves | **MET Norway** | may ship (forecast, no history) | NLOD / CC BY 4.0 · "Data from MET Norway" | – | read |
| Place search | OpenStreetMap **Nominatim** | may ship, gently: 1 search a second, only on the user's click | ODbL | – | snippet |

**Where the credits show.** (1) **In the app**: a "Credits" line in the Real place step that lists the lines of the
sources actually used for this place. (2) **With the project**: `CREDITS.txt` in the place's folder, kept up by the
app, listed by the travel check. (3) **With a published render or video**: the credit lines belong in the caption,
the video's end card or its description – the app offers them as text to copy, and as an optional small line on the
end card (brand kits, task 0018). OpenStreetMap's guidance (snippet) puts a credit *on* a picture only when the map
itself is the picture; for a scene where the map is the backdrop, credits "where a viewer would look for them"
(end credits, description) are the stated way. **No ruling exists for 3D scenes** – this is the cautious reading.

**The one real licence question – a project that travels to a client (share-alike).** A render or video is free to
sell. But the *project file* holds OpenStreetMap's geometry in another form (roads, footprints). OpenStreetMap's
licence says a changed copy of its database, given to others, must be offered under the same licence. Inside the
company: no duty. Sent to a client: by the community's reading the map-made pieces stay under the ODbL – which
costs nothing and hides nothing of the machine (the machine, the looks, the animation are not map data), but the
credits file and a line "the map-made ground of this scene is © OpenStreetMap contributors, ODbL" must go along.
The travel check can do exactly that. Terrain tiles, AHN, WorldCover, Sentinel-2 have no such clause.

**Servers and their limits (free ones are shared, not ours):** Overpass about 10,000 requests / 1 GB a day per user,
"much less for apps with many users" – one request per "Get this place" is polite; no key, no cost. The Amazon file
stores have no stated limit, no key, no cost. Nominatim 1 search a second. A company with many users can run its own
Overpass server and name it in the set-up file.

### 2 · What leaves the PC, and working without the network afterwards

**Nothing happens until the user presses "Get this place".** Then – and only then – the app asks:

| # | What is sent | To whom | Why |
| --- | --- | --- | --- |
| 1 | the corners of the picked rectangle (4 numbers) and the app's name + version | the map server (OpenStreetMap's Overpass server `overpass-api.de`, run by FOSSGIS e.V., Germany – or the company's own) | roads, water, land use, buildings, piers, trees |
| 2 | which height tiles (a tile is ~1.2 km at the finest level: it tells the area) | Amazon's public file store (`s3.amazonaws.com`: the terrain tiles; `copernicus-dem-30m`) | heights |
| 3 | which window of a 3° land-cover file | Amazon (`esa-worldcover`, Frankfurt) | what grows where |
| 4 | which window of a 100 km satellite picture (only with "photo for the far land") | Amazon (`sentinel-cogs`, Oregon) | the far land's photo |
| 5 | the typed place name (only when the user searches by name) | a search service (OpenStreetMap's Nominatim: at most 1 search a second, only when the user presses Search) | name → coordinates |
| 6 | the place (rounded to 4 decimals) and the date (only with "real weather") | a weather service | cloud, wind, waves |

Never sent: the project, the model, file names, the user's name, an account or a key. **But the area itself is the
message**: every server above learns which square was asked for, from the company's network address. For a client's
site that must stay secret the answers are: ask for a much larger square (the app cuts it down on the PC), use the
company's own map server, or the file way below. The sun's place is worked out on the PC – no request at all.

- **Off by default: yes.** No start-up traffic, no background refresh. The first time, the button shows the table
  above in short ("asks these servers for this square – OK?") and remembers the yes per user.
  It obeys Blender's own online switch (`bpy.app.online_access`), as the update check does.
- **The company's switch** in the set-up file (`.frsetup`, task 0272), new key `real_place`: `"off"` (the buttons are
  not there), `"ask"` (default) or `"on"`; and `real_place_servers` to name the company's own map / tile addresses.
  `docs/COMPANY-USE.md` gets rows 1–6 with file and line (CLAUDE.md 6) – all network code sits in ONE file, so the
  page's "searched the code for urllib …" stays a one-line check.
- **A proxy:** Python's own `urllib` takes Windows' proxy setting by itself (the update check already works that
  way). A proxy that wants a Windows log-in (NTLM / Kerberos) does not work with it – **not tested here**. For that
  case and for PCs with no internet: **"From files…"** – the user downloads the files in a browser and points the
  app at them (an OpenStreetMap export `.osm` of the square from openstreetmap.org → Export; a height file GeoTIFF).
  The same reader, no network code.
- **Works offline afterwards:** what was fetched is kept as it came, beside the project in `<project>_place/`
  (like the coolant's `<project>_liquid/`): `place.json` (the square, each source with its date / version and its
  credit line), `map.json.gz`, `heights.npz`, `cover.npz`, optionally `photo.jpg`, and **`CREDITS.txt`**. The made
  ground, roads and buildings are ordinary Outdoor pieces inside the project. The travel check ("the project goes to a
  client") lists the folder and says what its credits ask. A library folder kind **"Places"** (task 0272's Locations)
  lets a company keep one fetched place for everybody – then nobody else's PC asks a server at all.
- **Size of what is kept** (1 km²): map 0.03–0.06 MB (the content as gzipped JSON – a stand-in, section 4), heights
  0.2–0.3 MB, land cover < 0.1 MB, photo 0.3 MB.

### 3 · From map data to the Outdoor tab's own pieces

| The map gives | It becomes | How (prototype `tasks/0636/place.py`) | Left out / not good yet |
| --- | --- | --- | --- |
| **Heights** (a picture of heights, 2–30 m per pixel) | the **terrain** – one grid of about a million points whatever the area (0.5 m … 10 m apart), the Outdoor tab's own height field | resampled to the grid; z = 0 is the ground at the centre | a *surface* model (Copernicus) carries roofs and tree tops: measured **+9.1 m in the woods** at the lake, RMS 7.1 m against the ground model; roofs are taken out under every footprint (`bare_earth`, test: within 0.25 m), woods are not – so a ground model is used wherever one exists |
| **Water shapes** (sea, river, canal, dock, lake, pond – areas; streams, ditches – lines) | **water-tool bodies**, each with **its own level** read from the heights inside it (Derwentwater: 75 m above the sea ✓), a bed that deepens from the shore (steep at quays), the land beside kept above the water | areas filled on the grid; connected water = one body | 0571's water tool has **one level per scene** – real places need one per body (3 places: 1–2 bodies per km²); a **stream that runs downhill** needs a "follows the ground" kind (drawn here as a thin strip); a long river needs a level per reach; the **sea** = the app's own sea (0402) at the body's level – not tried here |
| **Land cover** (10 m: trees, shrubs, grass, crops, built-up, bare, wetland) + **land use** + natural shapes (wood, scrub, sand, rock, wetland) | **paint layers** (grass, gravel, sand, asphalt, concrete, rock, mud) with soft borders | classes → layers; works yards and piers → concrete (0571's asphalt is fresh black: wrong for a yard); slopes steeper than 38° → rock (the crags at the lake come from this rule, not from the map) | 8 layers are few: no ploughed field, no paving, no heather / bracken, no forest floor; garden-by-garden detail is not in any free data |
| **Woods, scrub, single mapped trees** | **scatter areas** (trees, bushes, rocks, grass – densities per grid point) and single trees as placed plants | wood → trees at full density, scrub → bushes, land-cover "trees" outside mapped woods at 0.8; nothing grows on roads, in water, on buildings | the kind of tree (leaf / needle) is in OpenStreetMap (`leaf_type`) but not in the copy read here: mixed; height of the wood unknown. Hamburg has 46,774 single trees mapped in 100 km² – a city's street trees come for free |
| **Roads** (centre lines with a class; a width for < 10 % of them) | **road-tool lines** with a width by class (motorway 11 m … service road 4 m, footpath 1.8 m; the map's own width wins), the ground cut and filled to the road's smooth profile, the strip painted | one pass for all roads (nearest road point per grid point; wide roads win where they meet): 0.5–1.2 s per km² | **junctions**: strips simply overlap (centre lines cross each other) – the road tool needs a junction piece; **bridges**: the deck is drawn as the road between its ends, no piers, nothing under it; **tunnels: left out**; footpaths and tracks are painted, not built; railways: a gravel strip, no rails; no kerbs, signs, lamps |
| **Buildings** (footprints; height for 30–70 %, floors for 3–67 %, roof shape for 0–48 %) | **buildings** of the Outdoor tab: footprint + height + roof, each on a flat floor cut into the ground; the mass as plain shells, any one can become a full workshop (0618) | height: the map's → floors × 3 m → a guess by kind and size; roof: the map's → guessed (big or industrial: flat; small and nearly a rectangle ≤ 14 m wide: a ridge along its length) – every number remembers where it came from | windows and doors are a guess everywhere (a pattern); L- and T-shaped gabled roofs get one ridge; machine-drawn footprints (Microsoft: 5–34 % of the buildings) are rough; inner yards are filled |
| **Piers, quays** (areas) | raised to the land's level with concrete paint; the step to the water is the quay wall | part of the terrain | a wall made of 1 m grid steps looks rough from near: needs a real **quay-edge piece** (wall, fenders, bollards, ladders) – that is where study 0635's quay kind and 0641's dock meet this one |
| **Storage tanks, silos** | plain cylinders (props) | radius from the outline, height from the map or guessed | – |
| Fences, walls, hedges (168 in the estate's km²), power lines, street lamps, signs | – | counted only | a "scatter along a line" tool would do fences and lamps |
| **Not in any map:** containers, cranes, ships, cars, people, stock in a yard | – | – | the user's own models (Add model from project, 0625), props, and **0635's generator filling a yard** |

### 4 · Size – measured, and the warning's numbers

**The ground is one grid of about a million points whatever the area** (1001 × 1001), so a larger square is coarser,
not heavier. Two places, five sizes each (`measure.sh`; web machine, 4 cores, 16 GB; the picture is a 700 px view from
above at 12 samples, plants on, grass off). **Everything in this table is measured**, except where it says otherwise.

| Area | A ground point every | Map content to fetch¹ (built-up / country) | Converting | Scene build | Buildings (built-up) | Single trees (country) | Triangles drawn (built-up / country) | Memory at most² (built-up / country) | Saved project |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.25 km² | 0.5 m | 13 kB / 6 kB | 4.0 s / 3.3 s | 5.2 s | 38 | 12,056 | 2.9 M / 9.2 M | 1.6 / 1.7 GB | 49 / 61 MB |
| **1 km²** | **1 m** | 59 kB / 26 kB | 4.0 s / 3.1 s | 5.2–5.4 s | 178 | 57,784 | 3.3 M / 19.8 M | 1.6 / 1.8 GB | 50 / 59 MB |
| 4 km² | 2 m | 0.26 MB / 0.06 MB | 6.7 s / 6.1 s | 5.5–5.7 s | 784 | 300,815 | 9.5 M / 54.8 M | 1.7 / 2.2 GB | 58 / 59 MB |
| 25 km² | 5 m | 3.2 MB / 0.4 MB | 17–22 s / 4.5 s | 9.6 s / 5.7 s | 17,190 | 2,201,523 | 112 M / 362 M | 2.3 / **5.4 GB** | 81 / 56 MB |
| 100 km² | 10 m | 12.2 MB / 3.2 MB | 57–60 s / 23 s | 18.3 s / – | 75,871 | – | 683 M / – | 4.6 GB / **did not fit: stopped by the machine at 14 GB** | 128 MB / – |

¹ The map content of the square written as JSON and gzipped (`map_size.py`) – a stand-in for the Overpass answer,
which could not be fetched here. Heights add 0.2–0.9 MB (4–9 tiles, a coarser tile level for a larger square), land
cover < 0.1 MB per km², the satellite photo 0.3 MB per 100 km².
² The whole program while building and rendering. Of it the renderer itself: 380–660 MB up to 25 km² built-up,
1.4 GB at 100 km²; 1.7 GB at 25 km² of woods.

**What the table says:**

- **Fetching is small and converting is quick at every size** – a minute for a 100 km² city.
- **Build time and project size hardly move** up to 4 km²; from 25 km² the buildings count (17,190 → 75,871 as one
  mesh: 8 s of the 18 s build at 100 km²).
- **The limit is single trees.** Each million costs about 1.7 GB (measured at 4 and 25 km²); 100 km² of Lake District
  would be 8–9 million (worked out) and did not fit in 16 GB. The fix belongs to the far-land task (R6): beyond about
  1 km from the camera a wood is one canopy surface, not trees – then no square has more than a few hundred thousand.
- **The real cost of a large square is detail:** at 5 m a 6 m road is one point wide, at 10 m a quay edge is a ramp.
  For "a machine on a site" the right size is **0.25–1 km²**; the land beyond it comes from the far ring anyway.

**Detail with distance, and the far surroundings.** The prototype draws: the square itself on its grid; a ring to
5 km on a 20 m grid (heights from a coarser tile level); a ring to 30 km on a 150 m grid – coloured by land-cover
class or by the free satellite photo, fading into the sky's haze with distance (full haze at 22 km); 0.4–0.5 s to
build, 0.7–0.9 MB to fetch. Rings join the finer ground at its own edge heights (no gap, no step). Near plants are
full plants, far ones light ones (0571's two levels). Missing: roads and buildings in the ring (simple boxes within
2–3 km would do), far woods as a canopy, the sea in the ring as the app's own sea.

**Number precision far from the origin.** The scene's origin is the square's centre – the machine stands there – and
z = 0 is the ground at the centre (the lake's ground is 121 m above the sea; that number is kept, not used as a
coordinate). Blender's 32-bit numbers then step by 0.5 mm at 5 km and 2 mm at 30 km: nothing for a far ring, and
0.03 mm inside a 1 km square. The map projection is exact to under 1 mm inside 10 km (against pyproj: 0.0023 mm in
the tests); "north" at 5 km east of the centre is off true north by 0.06°. **Never place a scene at map coordinates**
(hundreds of km from an origin: 3–6 cm steps).

**The warning – never a block.** Shown under the size line before "Get", with the square's own numbers (the app knows
the land-cover share of woods and the building count as soon as the data is fetched):

| Square | Message |
| --- | --- |
| up to 1 km² | none – "1.0 km × 1.0 km · a ground point every 1 m · about 10 s" |
| over 1 km², under 4 km² | a grey note: "a ground point every 1.5 m – roads and edges a little softer" |
| **from 4 km²** | **warning:** "4.0 km² – the ground gets a point every 2 m; roads and quay edges look soft from near. A smaller square is sharper, and the far land is drawn to the horizon anyway. Make it anyway?" |
| from 25 km² | the same, plus: "about 17,000 buildings / about 2.2 million trees – expect about 5 GB of memory and long renders" (the square's own counts) |
| trees × 1.7 GB above the PC's free memory | plus: "this will probably not fit in this PC's memory – far woods will be drawn as a canopy" (once R6 exists; before it: "… may stop the app – save first") |

All five rows still have the button **Make it anyway**.

### 5 · Real sun, date and weather – only when ticked

- **Sun (ticked: "Real sun for this place")** – date, time and time zone typed; the sun's direction and height are
  worked out **on the PC, no network** (`tasks/0636/sun.py`, standard library only). Checked against the full NREL
  method (pvlib) at 2,000 random moments 1950–2100: at most 0.0015° off; 6 µs a call. The scene's +y is true north at
  the origin (the projection is centred there: off by 0.06° five km east of it – nothing).
- **Weather (ticked: "Weather of that day")** – cloud, wind, rain / snow, visibility → the app's weather (0109);
  wave height, period and direction → the sea's controls (0402) – the mapping is `tasks/0636/weather_map.py`.
  **Not tried live: every weather host was refused by this session's network.**
  - *Open-Meteo* (past since 1940, forecast, waves; no key): its free server is **for non-commercial use only** –
    a company must buy its plan (price not found today) or use another source.
  - *MET Norway* `api.met.no` (forecast worldwide, ocean forecast for northern Europe; licence allows commercial
    use; wants the app's name and a contact in each request): **forecast and now, no history**.
  - *History* for any day: ERA5 from the EU's climate store (CC BY, needs a free account and a key; ~31 km grid) –
    heavier to build.
  - **Recommendation:** first build = the sun only (no network, no licence). Weather as a later, separate tick with
    MET Norway for "now / the next days", and typed values for a day in the past.

### 6 · Picking the area

| Way | What it needs | Verdict |
| --- | --- | --- |
| **Typed coordinates or a pasted map link** + a size ("1000 m × 1000 m") | nothing: read on the PC. The prototype reads OpenStreetMap, Google Maps, Bing and `geo:` links, "53.5373, 9.9180", "53.5373 N 9.9180 E", degrees-minutes-seconds (tests in `test_geo.py`) | **first step ★** |
| **Check picture drawn by the app itself**: after "Get", the fetched map is drawn in the window (as the maps on the pick page – they are drawn from the data, not tiles); the user nudges or resizes the rectangle and presses Make | nothing extra – it is the data the app fetched anyway | **first step ★** |
| **A map page in the browser** on the Fresing site: pan, zoom, drag a rectangle, its size shown, a Copy bar ("place: 53.5373, 9.9180, 1000 × 1000 m") to paste in the app; a search box | a static page (MapLibre + OpenFreeMap's free tiles, credit on the map); the browser talks to the tile and search servers, not the app | **second step** – cheap, and the nicest way to pick |
| A real map inside the app's window | Blender has no web view; drawing map tiles ourselves means a tile server: OpenStreetMap's own forbids app-style bulk use, others want a key or money | no (later, if ever) |

The rectangle always shows its size ("1.0 km × 1.0 km = 1.0 km²") and, from the size table, what to expect
("about 1 minute, 9 MB") – and from 4 km² the warning. It never blocks.

### 7 · Editing afterwards, and "Update from the map"

After the conversion **nothing of the map is left but Outdoor pieces**: the ground is the terrain (sculpt, smooth,
flatten), the surfaces are paint layers (paint and replace materials), woods are scatter areas (erase, add, other
plants), every road is a road-tool line (move its points, change its width), every water body a water-tool body
(level, outline), every building a building with its footprint, height and roof – and **"Make it a workshop"** turns
one into a full workshop (0618: its footprint becomes the floor plan, doors and a crane can be added). New halls,
docks and workshops are added exactly as on an invented site. Each piece keeps two small notes: *came from the map
(its id there)* and *changed by the user: yes / no*.

**"Update from the map" – possible, in two halves:**

- **Things** (buildings, roads, water outlines, tanks): yes. Untouched things follow the map; things the user changed
  or added stay as they are; the result is a list before anything changes ("12 new buildings, 3 gone, 2 you changed –
  kept"). Map ids are not for ever (a road gets split, a building redrawn), so a thing is matched by its id first,
  then by overlap.
- **The ground** (heights, paint, plants): only if the Outdoor tab keeps the user's strokes apart from the ground they
  were made on. Whether it does is decided in the terrain build (0627) – **a question for that brief**. If it stores
  only the finished ground, an update would wipe sculpting and paint in the updated square; then the honest offer is
  "update the things only".
- **Recommendation:** the first build has no update: fetch once, edit for ever; "Get it again" makes a second place
  to compare. The update of things comes as its own task once 0627–0634 have fixed how pieces are stored. Maps of
  built-up places change slowly; the owner's use (a site for a render) rarely needs it.

### 8 · The prototype (`tasks/0636/`, how to run it: its `README.md`)

Three public, well-known places of different kinds, each fetched once, 1 km × 1 km on a 1 m grid (1001 × 1001 points):

| Place | Map content in the km² | Converted in | Found |
| --- | --- | --- | --- |
| **Port quay** – Burchardkai container terminal, Hamburg (Germany) | 218 things, 931 points | 6.3 s (2.5 s of it taking roofs out of the heights) | 18 buildings (height from the map 8, from floors 8, guessed 2; roof guessed 18), 121 road pieces, 4 tunnels (left out), water 258,642 m² at 5.5 m below the quay + a second basin |
| **Industrial estate** – Trafford Park, Manchester (England) | 856 things, 5,007 points | 4.0 s | 178 buildings (height from the map 122, floors 4, guessed 52; roof from the map 7), 328 road pieces, 1 pond, 168 fences (counted only) |
| **Country road with water** – Borrowdale road at Derwentwater (England) | 279 things, 2,936 points | 3.1 s | 22 buildings (height from the map 9, floors 2, guessed 11), 37 road pieces, 13 streams, 1 bridge, the lake 285,077 m² found at 75 m above the sea (map: 75 m ✓), ground up to 219 m above the lake |

- **Scene build** (Blender 5.2.3 as a module, the Outdoor prototype of study 0571 unchanged): 5.6–5.9 s (terrain 1.5–1.6,
  plants 3.2–3.6, far land 0.4–0.5, roads + buildings + water < 0.5). Hand-over file between converter and scene 68 MB
  (a prototype convenience); saved project **50–59 MB** (compressed; the million-point ground with its paint and plant
  layers is nearly all of it).
- **Pictures** (web machine, 4 cores, Cycles on the processor, 1280 × 720, 64 samples): scene camera 139 s (lake),
  143 s (estate), 182 s (quay); from above 78–131 s. Render memory 396–495 MB, the whole program at most 2.0–3.3 GB.
  The sun stands where it really stood on 21 June 2026 at 15:30 local time (height 50.0–51.5°, direction 231–235°).
- **Do the shapes match?** Yes – beside the satellite photo of the same square (pick page, section 1) the quay edge,
  the estate's roads and building outlines and the lake's shore lie where they should.
- **Does it look real?** Judged honestly:
  - **Lake – good.** Water, wooded fell with crags, a far fell. With the satellite photo on the far land the distance
    gets its real colours. The photo draped over *everything* (10 m per pixel) turns the near ground into green smears.
  - **Estate – a clean site model.** Right masses in the right places; bluish-pale, guessed window pattern only on small
    buildings and offices, plain yards, no cars, fences, signs or lamps. Good as the backdrop behind a machine, not as
    the subject of a picture.
  - **Quay – empty.** A paved plain with lanes and the river: the map has no containers, cranes or ships. The quay wall
    made of 1 m grid steps is rough from near. The pale look of both paved places is the prototype's plain concrete
    paint – 0571's asphalt is fresh black, far too dark for a yard; neither is a worn yard surface.
  - **Not rendered:** scanned photo grounds (0632) – no texture files in this session; nothing on your graphics card.
- **Height sources compared** over the same km² (Copernicus surface model minus the terrain tiles): quay +1.7 m mean
  (RMS 2.4), estate +1.3 m (RMS 2.5), lake **+3.1 m mean, +9.1 m in the woods** (RMS 7.1) – a surface model is unusable
  under trees and needs the roofs taken out (done: `bare_earth`).
- **Free satellite photo** (Sentinel-2, read as windows straight from the public file store, no library beyond a GeoTIFF
  reader): scenes of 12 June, 12 July and 16 May 2025, cloud-free over the squares.
- **Tests: 176 pass** (`test_geo.py`, `test_sun.py`, `test_place.py`, `test_weather_map.py`, ~30 s): the projection
  against pyproj (≤ 0.0023 mm, north offset within 1.6e-7°), tile numbers, 40-odd ways to write a place; the sun against
  the full NREL method through pvlib (2,000 random moments 1950–2100, all latitudes: at most 0.0015° in height and
  direction; rise / noon / set within 0.6 s up to 60° latitude), against astropy (≤ 0.0012°) and the published NREL worked
  example (within 0.003°); polygon fill against shapely, the smallest rectangle, height and roof rules, gable roofs,
  roofs out of a surface model, road resampling; the weather mapping's rules.
- **Independent tests found real faults.** The tests of `geo.py` were written by a helper that had not written it: 6
  faults (coordinates with N / E letters, decimal minutes, a link's marker against its view centre, minutes ≥ 60 taken,
  two at the date line) – all fixed. My own test found road resampling cutting corners – fixed.
- **Not as the app would do it:** the map came from Overture Maps' monthly files (OpenStreetMap's content, read with
  pyarrow, a 40 MB library), because OpenStreetMap's own server was refused here. The app's way – one Overpass request,
  a JSON answer, no library – is **untested**. shapely, scipy and rasterio are prototype conveniences too; R2 and R3
  replace them with small own code (the polygon fill already is NumPy only).

### 9 · Build tasks (after the owner's picks)

All new files; **every network call in ONE file** (`blender/place_fetch.py`) so `docs/COMPANY-USE.md` can name it and
a test can prove that no other new file imports a network library. Waits name the Surroundings maker tasks whose
saved form a piece is written into.

| # | Task | Model · effort | Files (new unless said) | Waits for |
| --- | --- | --- | --- | --- |
| **R1** | **The maths, no Blender, no network:** the local map projection, tile numbers, the link / coordinate reader, the sun's place, true north – from this prototype, with its tests | Opus · Medium | `core/geo.py`, `core/sun.py`, tests | nothing – **can start now** |
| **R2** | **Map → pieces, no Blender, no network:** reads an Overpass answer (JSON) and an `.osm` export into lines and outlines; the class tables (road widths, water depths, paint by land use, building height / roof rules, each number with "came from"); the polygon fill; gives the Outdoor tab's own description of a site | Opus · High | `core/mapdata.py`, `core/place.py`, made-up sample answers in `tests/data/place/` | 0627 (terrain form), 0629 (roads), 0630 (buildings), 0631 (water) – the reader half can start now |
| **R3** | **A small reader for height and cover files** (cloud GeoTIFF: one window by range requests or from a file; PNG height tiles) – no new library | Opus · High | `core/geotiff.py`, tests against files made at test time | nothing |
| **R4** | **Fetching – the only network code:** Overpass, height tiles, land cover; the user's yes, the company switch, own server addresses, Windows proxy, time-outs, Cancel, the place folder with `CREDITS.txt`, "From files…"; `COMPANY-USE.md` rows; **independent review** (network + Windows) | Opus · High | `blender/place_fetch.py`, `core/place_store.py`, `docs/COMPANY-USE.md` (edit), `core/locations.py` (kind "Places": a small edit) | R1–R3 |
| **R5** | **"Real place" in the Outdoor tab:** paste a link / type coordinates + size, the size line and the warning, Get (progress, Cancel), the check picture, Make → terrain, paint, plants, water, roads, buildings; credits line; travel-check entry; guide, tour stop, PC-check line (on the made-up sample – no network in tests) | Opus · High | `blender/make_place.py`, `ops_place.py`, `ui_place.py`; the maker window (0619) gets one step | R2, R4, 0619, 0627–0631 |
| **R6** | **The far land:** the horizon ring from coarse heights (to 30 km), coloured by land cover or the free satellite photo, haze with distance; far woods | Opus · High | `blender/place_far.py` | R5, 0633 (realistic outdoors) |
| **R7** | **Real sun for a place and date** in Scene & Render (tick + date, time, time zone; north arrow) | Opus · Medium | `blender/place_sun.py`; `ui.py` gets one row (shared file – Scene & Render lane) | R1 |
| **R8** | **The Netherlands in detail:** AHN 0.5 m heights, 3DBAG roof shapes and heights, PDOK aerial photo 25 cm for the ground near the camera (CC0 / CC BY 4.0 – credit lines read at the source first) | Opus · High | `core/place_nl.py`; `place_fetch.py` (edit) | R3–R5 |
| **R9** | **The map page in the browser** (pan, zoom, rectangle, Copy bar, search) on the Fresing site | Sonnet · Medium | `site/place/index.html` | R1 (the app reads what the page copies) |
| **R10** | **Real weather for a day** (tick; MET Norway forecast / typed values → the app's weather and sea) | Opus · Medium | `core/weather_map.py` (from the prototype), `place_fetch.py` (edit) | R4, the owner's pick |
| **R11** | **"Update from the map"** for things (buildings, roads, water) with the list of what changes | Opus · High | `core/place_update.py` | R5 in use; 0627's answer on how strokes are stored |

**Where study 0635's generated areas meet a real place** (0635 has no report yet – this is this study's side):
(1) both write **the same description** of a site – the Outdoor tab's pieces; a real place is "a site whose settings
came from a map" and a generated one "a site whose settings came from a seed"; no second format. (2) A generated
workshop or yard **replaces one map building or one land-use area**: its footprint and floor level come from the map
piece ("Make it a workshop", "Fill this yard"), the rest from the generator's rules. (3) What the map never has –
container stacks, parked cars, stock, cranes, a quay's fenders and bollards – is the generator's job: the empty
terminal in this study's quay picture is the proof. (4) A generated outdoor area can stand **inside** a real place
(the user's new hall on a real estate) – it must take its ground level from the terrain at its spot and cut its own
flat floor, as map buildings do here (`cut_fill` per building).

**Checked against 0635's prototype on its branch (10 Dec 22:03):** it describes a generated area as an ordered
list of the Outdoor tab's strokes + the buildings in it + a few placed things – the same end form as a real place
here – and names the same three pieces the terrain prototype lacks: a **filled outline** (a yard), a **pad per
building at its own height**, a **quay edge**. R2 should write exactly that list, so "a real place" and "a generated
area" differ only in who wrote it.

**Open points:**

1. **Hosts this session's network refused** (proxy answer 403; nothing was retried or worked around). Reachable were
   only Amazon's public file stores, GitHub and PyPI. To read and try these for real, the environment "CAD-render-animation"
   (claude.ai/code → the environment → Network access → allowed hosts) would need:
   `overpass-api.de` (the map server – **the app's own way of fetching is untested**), `www.openstreetmap.org`,
   `osmfoundation.org`, `opendatacommons.org` (licence texts and credit guidance), `nominatim.openstreetmap.org`
   (place search), `service.pdok.nl` / `api.pdok.nl`, `www.ahn.nl`, `3dbag.nl` / `data.3dbag.nl` (the Dutch data –
   **nothing Dutch was fetched**), `api.met.no`, `api.open-meteo.com` / `archive-api.open-meteo.com` /
   `marine-api.open-meteo.com` (**no weather was fetched**; the field names in `weather_map.py` are from memory),
   `ssd.jpl.nasa.gov` (a public almanac – the sun was checked against pvlib, astropy and NREL's published example
   instead). Also refused, less important: `emodnet.ec.europa.eu`, `gebco.net`, `dataspace.copernicus.eu`,
   `esa-worldcover.org`, `usgs.gov`, national mapping agencies, `geofabrik.de`, `komoot.io`, `esri.com`, `mapbox.com`.
   Without a second pass, R4 and R8 do that reading and trying as their first step.
2. **Licence facts that are search-result snippets, not read at the source** (each marked in `LICENCES.md`): the
   OpenStreetMap Foundation's attribution guidance, AHN's CC0, PDOK aerial photo's licence per year (2017 and 2020
   unclear), the Copernicus notice wording, Sentinel-2's legal notice, the national height sets, Google / Bing / Esri /
   Mapbox terms, Nominatim's and Overpass's usage limits. Not found at all: PDOK's fair-use numbers, Open-Meteo's
   price, Geofabrik's terms.
3. **OpenStreetMap share-alike for a project that travels to a client:** no ruling of the Foundation on 3D scene
   geometry was found; the cautious reading (the map-made pieces stay ODbL, credits go along) is in section 1. The
   owner may want it checked by someone who knows licences (pick page Q4).
4. **Not rendered / not measured:** scanned photo grounds (0632); anything on a graphics card; the sea (0402) as a
   place's water; a proxy that wants a Windows log-in; the 100 km² wooded square (section 4).
5. **What the Outdoor prototype lacks for real places** (for the briefs of 0627–0631): a water level per body and a
   stream that follows the ground; a road junction piece; a filled outline (a yard), a flat pad per building at its own
   height and a quay edge – the same three study 0635 found; more than 8 paint layers (worn yard concrete, paving,
   ploughed field, forest floor, heather); "scatter along a line" for fences and lamps; far woods that are not single
   trees. And one question for 0627: are the user's strokes kept apart from the ground they were made on (decides
   whether "Update from the map" can ever cover the ground).
6. **Small faults found, not fixed:** the 0571 prototype's sky glow sits mirrored east–west against its sun lamp
   (`scene.setup_render`; this study hands it the right lamp direction); its asphalt is fresh black. `geo.py`'s
   inverse series stops one term early (0.72 mm at 52° N; a round trip still closes within 1 mm). The app's own sun
   formula (weather, 0109) sits up to 1.34° from `sun.py` (median 0.35°) – R7 should use the new one for both.
7. **Study 0635** had no report on `main` when this was written; its prototype on its branch describes a generated
   area as the Outdoor tab's own list of strokes + buildings + placed things – the same end form as here (section 9).
8. **Subagents:** six small web-reading helpers (could open almost nothing – same network); one search helper for the
   licences (46 searches → `LICENCES.md` part 2); one helper that wrote `sun.py`, `weather_map.py` and – without
   having seen its inside – the tests of `geo.py`, which found 6 faults (fixed by me). No subagent committed or pushed.
9. **Runs:** none – every push is `tasks/`-only with `[skip ci]`.
