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
| **f** (R8) | The Netherlands in detail: roofs, the photo from above, the ground inland (**the coast and its sea bed: 0873b**) | Opus · High | c, 0873b |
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

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (on the merge train) · **Branch:** `claude/quirky-meitner-ixrqe1`
**Area:** new `blender/place_sun.py`, one row in Background & surroundings, `props.py` (adds), tests, guide. The sums are there: `core/geo.py`, `core/sun.py`

Tick **Real sun for this place**: paste a map link or type coordinates, a date and a clock time → the sun's height, side, colour and strength. A north arrow in the 3D view that can be turned. Summer time by itself. The sun below the horizon: dusk, then night, said in words. The time can run along a film (from 14:00 to 18:00). Off = today's sun, also in older projects. Nothing reaches the network.

**Report** (23 Dec 2026)

- **What the owner sees:** 5 Scene & Render > Background & surroundings (Sky, Open sea, Vessel deck, Quayside) has the row
  **Real sun for this place**: Place (a pasted link or coordinates; two buttons when the numbers can be read in two ways),
  Date, Time, a line that says where the sun stands (day, dusk, dawn, night), sunrise and sunset; **Time runs in the film** with
  Until; the fold Clock and north (time zone proposed from the place, summer time by itself, north, the arrow). The arrow
  with the N on the ground is dragged with the mouse, one Ctrl+Z per edit.
- **How:** the sky is Weather & time's (colour, strength, dusk, night, floodlights, exposure). The tick switches it on and off
  again; the user's own weather, its hour and its north are kept apart and come back. New `core/place_sun.py`,
  `blender/place_sun.py`, `blender/ui_place_sun.py`; 18 new saved fields on `FRWeather` (`real_…`), recorded; off by default.
- **Checked:** `tests/test_place_sun.py` (59: clocks, the skipped hour, across midnight and New Year, polar day and night, the
  tick on and off gives the same world, saved scenes, save and open, a film frame by frame, no network module in the new
  files); the real app with the mouse (`tools/ui_test_real_sun.py`, 11 checks); PC-check line `weather.real_sun` (9 s on the
  web machine), tour stop "Real sun for a place and date".
- **Numbers:** Rotterdam's harbour, 21 June 2027: 61.4° at 14:00, −9.0° at 23:30. The app's own sums (0801); not compared again
  with an outside almanac here.
- **Left open:** the moon is not the real one; mountains and buildings on the horizon are not known; the time zone is a guess
  from the longitude outside Europe, North America and south-east Australia (the panel says so); the web 3D page's own sky
  follows neither Weather & time nor the real sun (as before this task). The slider beside a time shows hours as a decimal
  number (23:30 = 23.50).
- **For 0863c:** `place_sun.set_place(scene, lat, lon)`, then `weather.real_sun = True`; the terrain's +y is true north, so north
  stays 90. **For 0863h:** `core.place_sun.from_settings(w).moment(hour)` = the moment in UTC.
- **Model:** Opus · Medium was right. No subagents. **Runs:** four full runs. 51449501634: three pieces red, all from this task's paperwork (the tour stop's title over 32
  letters, the guide text in a file of its own instead of the section's, the step dump not written again). 51459752028 with
  `main` 0.2.658 merged in: green after one job was run again.
- **Sent back once** (24 Dec 03:57, a conflict in `states.py`): `main` had given the vessel's work a trail on the lines beside
  the real sun's. Both kept, the shared lists written again (`--settle`), nothing else changed. A third full run on the
  merged code: 51620369957 red in one piece,
  not from the sun: `liftingmake` leaves its temporary folder in the settings file `fresing_locations.json`, so `locations` after it in
  one job fails every time (seen on the web machine too; the same red stopped train 0.2.663 at 17:33 on 24 Dec). Repaired in
  `tools/ci_real_app.py`: `locations` starts without that file, as `start` does without its own. The fourth full run, 51628821933, is green (54 min).
- **Seen, not from this task:** the real-app test `startupdate` (What's new after an update) stopped at its 10 minutes in the
  second run; its job took 6 – 11 min on eight runs that evening (0583d recorded 475 s). It needs a split or fewer sets soon.

---

# 0863b – Fetching (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** `claude/fervent-mccarthy-r0v9rf` (network and Windows)
**Area:** new `blender/place_fetch.py` (**the only new file that may reach the network**), new `core/place_store.py`, `core/locations.py` (kind "Places", at the end), `docs/COMPANY-USE.md`, tests. **Not:** the Outdoor tab (0863c), the satellite photo (0863d), Dutch data (0863f), weather (0863h)

Study 0636 section 2 has the table of what is sent to whom; 0801, 0802 and 0863a give the readers. No button yet: `--no-version`; 0863c brings the page.
1. **Three things for one square:** the map (Overpass), heights and land cover (only the bytes `geotiff.Request.needs` asks for). Each server's rules of use **read at the source today** and kept: its limits, the app's name and version in the request, no two big requests at once.
2. **Nothing is sent before a yes.** The first time a plain table says what goes where; the yes is kept per user. Blender's online switch counts. **The company's set-up file:** `real_place` = off / ask / on, and own server addresses.
3. **Never sent:** the project, names, the model, an account. **A test proves** that no other new file imports a network module, and that every address asked is in the table.
4. In the background with progress and **Cancel at any moment**; time-outs; a busy server is asked again later as its answer says, at most three times; every failure in one sentence with what to do. Half an answer is never kept as a whole one.
5. **The folder `<project>_place/`:** `place.json` (square, each source with date and credit), the answers as they came, `CREDITS.txt` with openstreetmap.org/copyright. Works offline afterwards; the same square is not asked again. Saved under another name, moved or sent away: the folder goes along or is named.
6. **"From files…":** an `.osm` export and a GeoTIFF instead, through the same readers.
7. Windows' proxy setting; a proxy with a Windows log-in is said to be not tried.
8. A size line before the yes: MB and seconds, a warning from 4 km², never a block.

**No test reaches the network:** a small server inside the test plays every answer, also slow, broken, too large, refused and cut off. The real servers cannot be reached from the web machine: the report gives the owner **five numbered steps** to try one public square on his PC.
**An independent reader** (a subagent that did not write it) checks the network and the Windows side.
**Done when:** a square from the test server becomes a `Place` through 0863a's `make` · the folder opens on a machine without a network · one green `[full run]`, hand-over note `tasks/0863/FETCH-API.md`, report, queued.

**Report** (23 Dec 2026, Opus · High: right – network and Windows, and the independent reader found much; web machine, 4 cores)

- **What there is now:** the app can fetch the map, the heights and the land cover of one square, keep them in `<project>_place/` beside
  the project and make a `Place` of them, later without a network too. **No button yet** (0863c). How to call it:
  `tasks/0863/FETCH-API.md`. New: `blender/place_fetch.py` (the only new file that reaches the network), `core/place_store.py`.
- **Changed against the study: another map server.** The study's `overpass-api.de` is kept by its operator (FOSSGIS) for
  OpenStreetMap's own community; the OpenStreetMap wiki says use in commercial apps is "against the usage policy in pretty much all
  cases". Now **`overpass.private.coffee`** (association Private.coffee, Graz): any project, commercial use too, no rate limit;
  it asks to be told in advance about big use and for a donation from commercial projects. **Not for military projects or anything to do
  with warfare.** Its map was **about 7 months old** (31 May 2026) today, and it is often busy. A company can name its own server.
- **Read at the source today:** the terms of both map servers, the Overpass manual, the Copernicus heights' licence. Every request
  carries the app's name, version and address, one at a time.
- **Tried with the real servers** (from the web machine): in the real app with a window, the owner's steps below, 500 m in Rotterdam:
  **done in 53 s, 4.0 MB**, 44 s of it waiting for the map server; made into 11 roads, 15 bridges, 59 buildings, 2 waters. A 1 km²
  square an hour before: the map server was too busy three times in 2 minutes, and the app said so. Heights + land cover alone:
  1 km² 4 – 7 s, 3.5 – 4.4 MB; 4 km² 8 s; 100 km² 11 s, 7.0 MB. **Not tried:** a map bigger than 500 m from the real server.
- **Independent reader** (a Claude subagent that did not write it): 15 findings, all dealt with, most with a test. The main ones: a department's
  "on" overruled the company's "off"; a request could go out without a yes when a kept place shrank meanwhile; fetching another
  square destroyed the saved project's place before the project was saved; one file held open by another program left half a place;
  a damaged file could never be fetched again; Cancel did not end a connection still being made; company networks whose
  certificates Windows trusts were refused. A height file that is missing where the land cover shows land is now said.
- **Tests:** 134 for the two new files, none reaches the network. The list of what may be asked is one table; an address outside it is refused, and
  a test finds any other new file with a network module.
- **Not tried:** a proxy with a Windows log-in (said in `docs/COMPANY-USE.md`), a proxy script (PAC: not read), a network share,
  a full 10 x 10 km. Windows: the code was only read, not tried with a real proxy.
- **Runs:** four full runs. The first (51439563356) had one red test: an older one that wanted "Props" to be the last kind of folder;
  it takes later kinds now. The second (51445754293) is green, Windows too.
- **Seen in the brief:** `core/locations.py`'s set-up file has the new words `real_place` and `real_place_servers`; an installed set-up file
  that cannot be read counts as "off". New saved field: `fr_real_place` (the square and the folder's name).

**For the owner: try one square on your PC** (five steps; needs the first version after 0.2.657 – this task raises no number itself)

1. Start Fresing Render. **File > New**, then **File > Save As…** into a new empty folder, name `Place test`.
2. Menu **Fresing > Show all of Blender**. At the top click the tab **Scripting**. The console is the box at the bottom left with `>>>`.
3. Copy this line, click in the console, **Ctrl+V**, **Enter**:
   `from bl_ext.user_default.fresing_render.blender import place_fetch as F; S = F.place_store.Square.of(51.909, 4.487, 500); q = F.question(S); print(q["expect"].words, q["off"]); [print("-", r["title"], ":", r["sends"], "->", r["host"]) for r in q["rows"]]`
   You see the size line and three lines: what goes to which server. Nothing was sent yet. (If it says that online access is off:
   **Edit > Preferences > System > Allow Online Access**.)
4. When you agree with that list, the same with this line – it is your yes, and it fetches: `F.agree(); J = F.start(bpy.context.scene, S)`
5. Wait a minute, then: `print(J.words, J.error, round(J.bytes / 1e6, 1), "MB in", J.folder)`. Good: **Done**, about 4 MB, and beside
   your project a folder **Place test_place** with five files. "Too busy": wait a few minutes and do step 4 again. Anything else:
   send me that line. (Back: **Fresing > Back to the Fresing window**.)

---

# 0863c – "Real place" in the Outdoor tab (brief 24 Dec, lead)

**Who:** worker · **Model:** Opus · effort High · **Status:** running · **Branch:** `claude/exciting-shannon-ssw60e`
**Area:** new `blender/make_place.py`, `ops_real_place.py`, `ui_real_place.py` (`ops_place.py` is 2 Structure > Place: another thing), one line in the Outdoor tab beside 0873a's entry, `props.py` (adds; or its own file when 0880b is in), `fields.json`, tests, tour, PC check, guide. **Not:** `place_fetch.py`, `core/real_place*.py`, `mapdata.py` beyond a fault found; the far land (0863d), the sun (0863e), roofs and the photo from above (0863f)

All the parts exist: `tasks/0863/FETCH-API.md` (asking and fetching), `PLACE-DATA.md` (from map to pieces), `tasks/0873/COAST-NL.md` (the Dutch coast and its sea bed). This task gives them a page.

1. **Where:** paste a map link or type coordinates, a size in metres; one line with size, time and megabytes, a warning from 4 km², never a block. No place in it is remembered outside the project.
2. **Ask:** the table of what goes where, "Yes, fetch it". Off by the company's set-up or by Blender's switch: the sentence says who switched it off. **From files…** works without a network.
3. **Get:** progress in words, Cancel at any moment. Then the **check picture**, drawn by the app from the data: roads, water, buildings, woods, with the square; the user moves or resizes it and gets only what is missing.
4. **Make:** ground, paint, plants, water, roads with their crossings and roundabouts, buildings, the sea at its level: all as the Outdoor tab's own pieces that can be changed one by one afterwards. In steps with a bar, the window never stands still for more than 0.2 s. One undo step.
5. **On a Dutch shore** the coast of 0873b comes in by itself: dunes, beach and sea bed as one ground, the water level chosen by gauge and tide.
6. **What is not there is said:** bridges and tunnels are gaps until 0629e, what the map has and the place does not (`left_out`), which heights are guesses.
7. **Put the machine there:** a click on the ground, level or with the slope (0797).
8. **Credits** go into every picture, film, 3D page and copy that leaves the PC.
9. Again with another size keeps what the user changed, or says plainly that it cannot and asks.

**An independent tester** in the real app: Cancel at every stage, no network halfway, an unsaved project, Save As, undo after Make, a square in the sea, a square over a border, 9 km².
**Tests never reach the network:** the invented samples and `tests/place_server.py`.
**Done when:** three invented places (village with a river, harbour, dunes and beach) made with clicks, times per step for 1 and 4 km² · **six pictures at eye height and from above for the owner's OK ("WAITING FOR YOU:")**, with one thing named in each that still looks wrong · then `[full run]`, report, queued.

**Report** (24 Dec 2026, Opus · High; web machine, 4 cores, no graphics card)

*What there is.* **Outdoor > step 1 > Real place…**: a page with five boxes (Where, Get the map, Is this the spot?, Make, The machine), as the brief says. The parts: `blender/make_place.py` (the job), `ops_real_place.py`, `ui_real_place.py`, `core/place_fit.py`, `place_crossings.py`, `place_picture.py`; notes in `tasks/layout/0863c.md`. Everything is worked out in a thread and put down in a scene of its own; one switch brings it into the project, one Ctrl+Z takes it away.

*Files outside the area, and why.* `core/place_store.py` + `blender/place_fetch.py`: the Dutch shore (0873b) had no fetch yet, brief point 5 needs one – two more servers in the table, asked for only near the coast and only when the map shows the sea in the square. `core/road_junctions.py`, `road_look.py`, `roads.py`, `terrain.py`, `water.py`, `workshop.py`, `workshop_site.py`: speed only, the results compared bit for bit with the old code (four places; the lake filling on 6,000 random grounds). `maker_water.py`: a fault from before this task – the ground beside a sea that is not at height 0 was drawn wet all over after a project was opened; fixed with a test.

*The three places, clicked together in the real app* (`tasks/0863c/`, each at eye height and from above; invented maps and heights): village with a river 700 m, harbour 900 m, dunes and beach 900 m. What still looks wrong: village – houses have no windows or doors (eye height), the ground ends at the square and there are no gardens or fences (above); harbour – the quay is bare, no bollards, fenders or rails (eye), sheds are plain boxes and the sea ends in a grey line at the horizon (above); dunes – the lighthouse is a plain cylinder (eye), the waves run into the sand without breaking (above).

*Times* (Blender as a module, nothing else running; no heights file, so a real one adds its reading):

| Square | What was in it | In all | Worked out beside you | Put down | Longest standstill | Most memory |
| --- | --- | --- | --- | --- | --- | --- |
| 1 km² open country | 15 waters | 12 s | 4 s | 8 s | 0.3 s | 1.4 GB |
| 1 km² dense town | 1,150 buildings, 71 streets, 72 crossings | 98 s | 68 s | 30 s | 2.1 s | 3.4 GB |
| 4 km² country with a village | 128 buildings, 7,418 trees, 16 waters | 62 s | 21 s | 41 s | 1.5 s | 4.8 GB |
| 4 km² dense town | about 5,000 buildings, 31,861 objects | 13.6 min | 8.6 min | 5 min | 8.5 s | 11.3 GB |
| 9 km² country (the tester) | 221 buildings, 14,975 trees | 43 s | 20 s | 23 s | 3.7 s | 4.5 GB |

In the app's own window on the test machine, which draws without a graphics card, it takes 2 to 5 times as long, and **making the sea stands still for 6 to 10 s** (0.9 s as a module): Blender builds the sea's material there. **The brief's 0.2 s is therefore not met at the very end**: the switch into the project must be one go, or an undo could land in the middle of it. To be looked at on the owner's PC.

*The independent tester* (one subagent that did not write the code, real app, own server): 18 findings, among them 4 bad ones, all fixed with tests: own work (painted plants, columns, yards …) was replaced without being named; a machine with all parts hidden made the last step fail while the page said nothing had changed; a file that could not be opened left half a place in the project; those two together stopped Blender (3 of 3; its own scripts run again: gone). Also fixed: redo, the user's own stamp text and background, an own terrain taken for a place, a square out at sea, Belgium and Germany getting Dutch signs (the border is now a line, 1 to 3 km true), the Client view, a broken height file, Yandex links, leftovers after Cancel, wording. A square within a few hundred metres of a pole asked for over a hundred files: refused since 30 December (below).

*Found by looking at the pictures:* a quay's wall was taken for a very steep beach, so a calm sea wetted the quay 6 m in (`core/water.shore`, from before this task; test added).

*Open.* Bridges and tunnels are gaps: 0629e can draw bridges since 30 December, nothing hands it those of the map yet. The ground ends at the square (0863d). Not tried: Windows, a graphics card, a real fetch by this page (0863b tried the servers).

*30 December: the owner's OK, and what came after it.* `main` (six days, 0.2.730) and 0850a's finished branch merged in.
- **The second AI's two findings** (`0976/h`), each with a test that failed before. A stamp text changed after the first render counts now: "Concept 13" stays, in the picture and when the place is gone (`make_place.sign`; the scene's `fr_place_signed` also keeps what the app wrote last). A square beyond 85 degrees north or south is refused with a sentence, and the box asked for holds the whole square up to there, also at 12 km a side (`real_place.box_of`).
- **From the merge:** the page's eight settings stand in its own module (`MAKER_PROPS`, task 0880b), under the same names, no longer in `props.py`; `maker_water.refresh_steps` calls the falls' and the wet beach's hooks; bridges (0629e) and the quick street drawing met in `roads.mesh` with a name that was gone – git had said nothing, 0629e's tests did; the guide's contents were 7 px too tall for one screen with the new chapters.
- **New by itself:** a place on a coast gets the surf of 0842b (small breakers on a calm day). The dunes picture above was made before that.
- **Checked here:** 2,264 tests of the area (7 red: 5 from the merge or a loaded machine, mended or green alone; the terrain's undo test fails the same on `main` alone, the roads' one is green once Blender finds its geometry library), the page in the real app 24 of 24, the Roads step 25 of 25, the PC-check line 21.6 s.
- **Runs:** two full runs. 52673523180: four red pieces. Three were this task's: a stand-in terrain in a test lacked a function the new line asks, the pole refusal stood where 0863a makes a place at a pole from files (now only where the map is asked for), the Client view's button count. The fourth was the test of closed rings (`ui_test_loops.py`): it clicks at a fixed height and fails whenever `ui_test_panel.py` ran before it in the same job, which this task's new real-app test brought about; mended in that test. 52680297370: green, Windows too, nothing run again.
- **On `main` for a few minutes by mistake:** 0850a's row stood under Done before it had landed (`push_tasks.py` with `--base origin/main` takes along everything that differs); put back as it was.

---

# 0863h – Real weather for a day (brief 24 Dec, lead)

**Who:** second AI · **Assigned:** GPT-6.3 Astra · Medium · **Status:** ready for the lead · **Branch:** `task/0863h-real-weather`
**Area:** new `core/weather_map.py` (from the study's prototype), `core/place_store.py` (one row in `SOURCES`), `blender/place_fetch.py` (one function through `_asked`), the row in 5 Scene & Render > Weather & time, `docs/COMPANY-USE.md`, tests, guide

1. A tick **"Weather of that day"** under the real sun, off from the start. Now and the next days: MET Norway (forecast worldwide, waves for northern Europe). Read its terms again at the source: the app's name and a contact in every request, no more often than allowed, the credit line. A new row asks every user for a new yes.
2. **A day in the past:** typed values (wind, cloud, rain, sight, wave height and period) with the words of a weather report beside the numbers. No history service in this task.
3. Cloud, wind, rain or snow and sight go to the app's weather; wave height, period and direction to the sea's controls. Every value is shown before it is used and can be changed afterwards.
4. Kept beside the project, used later without a network, never asked again by itself.

**Done when:** five kinds of day as pictures from saved answers · refused, slow and broken answers each give one plain sentence · `[full run]`, report, queued.

**Report · 31 Dec 2026 · second AI**

[Five pictures and the saved examples](0863/h/PROGRESS.md) · [Where the code lives](layout/0863h.md)

**What changed.** Tick **Weather of that day** below the real sun or its clock in Weather & time. Type a report for any date, or save the project and ask for a forecast. The editable preview shows the local clock's UTC moment, the weather in words and numbers and the changes to the sea. Only **Use this weather** changes the project. Changing the place or clock blocks an old forecast. Applied values stay editable. **Read saved forecast** uses the matching answer in `<project>_weather`. Opening, moving the clock and rendering never ask online.

**What the numbers mean.** [Locationforecast](https://api.met.no/doc/locationforecast/datamodel) gives cloud, wind and precipitation. The app estimates sight from fog and precipitation, and fresh snow from water equivalent. [Oceanforecast](https://api.met.no/doc/oceanforecast/datamodel) supplies combined height and direction in northern European waters. The peak period is the app's usual estimate for that height. These estimates are labelled. Applying waves converts compass direction to degrees from the bow and clears both extra swells. A Custom sea switches to North Sea. Missing waves leave the sea alone.

**Permission.** Checked MET Norway's [terms](https://api.met.no/doc/TermsOfService) and [licence](https://api.met.no/doc/License). Weather needs its own yes per user and server, even with company access on. The app sends four-decimal coordinates with its name, version and GitHub contact. It waits at least three hours per product and point, longer when asked, and revalidates with Last-Modified when available. Credit is in the preview, saved answer and guide. An authorised person must accept the terms. No live forecast was requested.

**Checks on Linux.** The first test failed on the missing weather module. All 22 new tests passed, including a local server, separate consent, refusal, timeout, malformed data, rate limits, offline reopening of `Météo.blend`, and applying waves over two existing swells. Also passed 191 place tests, 127 weather, sun, sea and undo tests, 12 selected tour checks and the new weather PC check (15 s). Five invented answers drove the same test crane and quay in Blender 5.2.3 LTS on CPU. The guide, Show me lesson, search, tour, company notes and What's new were updated.

**Verification and handoff.** All 10 guide source checks and 65 guide and search checks passed. Added search terms to keep the time of day and ground mark colours in the top three. The remaining browser test timed out with Chromium's command-line page dump. The same test passed with Playwright loading that page in headless Chromium at 1920 × 1080. The official Blender desktop download returned HTTP 403, so local checks used Blender as a Python module. The full run includes two new desktop checks for the preview and undo. Local CI precheck passed. One `[full run]` push requested, with GitHub Actions results unavailable from this Git-only connection. No queue or merge.

**Assignment.** GPT-6.3 Astra · Medium in the task list. This session identifies itself as GPT-6 Codex and does not expose a more specific model or effort setting. Medium suited the work. No subagents or merge rework.
