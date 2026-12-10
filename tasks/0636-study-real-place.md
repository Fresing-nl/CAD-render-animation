# 0636 – Study: a real place from map data – pick an area, the app makes its terrain, roads, water, docks, trees and buildings, and you edit it (findings + prototype + pick page)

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

**Chat / date:**

**In short:**

**Open points:**
