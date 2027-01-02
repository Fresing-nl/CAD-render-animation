# 1052 – His evening of 2 January: the map in the app, the graphics card, the menus (lead, 2 Jan 2027, 21:00)

**His words:** "I should be able to open the map in Fresing Render and select the area I want in self drawn lines, square or circle, and select area and sizes, with no need of selecting coordinates first. Should still work with coordinates though. And a search menu to search for a place." · "Some menu cleanup. Surroundings maker can be on the top bar next to the AI in this project button. Units and Look and Keys don't need to be there, they are in the settings menu. And look for how to sort the Help and Fresing dropdown menus." · "CPU keeps on going 100%, also when not moving around." · "Barely using any GPU, and full CPU, when I move the camera around 1–30 % in this one with a generated map 1×1 km, and full CPU with all plain models and a lot of RAM." He also laid 108 copies of a simple car along a line. The place: a small town on the south coast of Norway.

**Who:** second AI, one new chat a part, side by side · **Model:** GPT-6.3 Astra, effort at the part · rules: `tasks/SECOND-AI.md`, and "Rules for all" in `tasks/1050-the-week-to-9-january.md` (1 to 6) hold here too · do not queue, do not merge into `main` · end with "READY FOR THE LEAD: <number>"
**Starts from:** `main` when 1041f is on it, else **`origin/task/1041f-world-3`** (the new world, with 0.2.759 in it). `main` once more at the end.

| Part | What | Effort | Branch | End |
| --- | --- | --- | --- | --- |
| **1052a** | The map in the app: search, draw the area | High | `task/1052a-map-in-the-app` | full run |
| **1052b** | Make a place in any shape | High | `task/1052b-any-shape` | full run |
| **1052c** | The graphics card always, a PC at rest, less memory | High | `task/1052c-card-and-rest` | full run |
| **1052d** | The Fresing and Help menus sorted | Medium | `task/1052d-menus` | full run |
| **1052e** | A steep town by the sea: what gives it away | High | `task/1052e-steep-town` | pictures for his OK |
| **1052f** | Everything open before a model is there | Medium | `task/1052f-open-before-a-model` | full run |
| **1052g** | The map always comes, also when the server is busy | High | `task/1052g-the-map-always-comes` | full run |

**One owner a file.** 1052a: a new map view, `ui_real_place.py`, `ops_real_place.py`, `place_fetch.py` (search and map pictures), new `core/place_shape.py`. 1052b: `make_place.py` and what it calls in `core/`, `place_far.py`; it reads `core/place_shape.py` and does not change it. 1052c: `ui_header.py`, `render.py`, `quiet.py` (the shading row only), `backups.py` if it must. 1052d: `ui_topbar.py`, `quiet.py` (`_help` only) and the modules that hang a line on the Help menu.

## The shape, fixed here for 1052a and 1052b

`core/place_shape.py` (no Blender): `Shape(kind, points, radius)`; `kind` = `SQUARE` | `CIRCLE` | `LINES`; `points` = corners in metres east and north of the place's centre, anticlockwise, closed by itself; `radius` for the circle. `box()` = the square that is fetched, as today. `inside(x, y)` for arrays, `cut_line(points)`, `area_m2()`, `fault()` = a sentence or "" (lines that cross, under three corners, under 50 m across, over today's largest square). Saved with the project as the user's choice in one field, `place_shape`, JSON; empty = the square of today, so that an older project is the same. **1052a writes the file in its first hour and pushes it; 1052b starts with a copy of exactly this text and takes 1052a's file at the end.**

## 1052a – The map in the app

**Goal:** he opens Real place, sees a map, types "Kristiansand" or moves about, draws round what he wants and presses Get the map. No browser, no coordinates. A pasted link or coordinates still work as today.

1. **Map in the view.** A button "Open the map" in step 1, and the page opens with it when there is no place yet. Wheel = closer, drag = move, double click = go there. Names of towns and streets readable. The last view is remembered on this PC, not in the project.
2. **Search.** One field above the map: a town, street, postcode or a place's name; up to eight answers with country and kind; click = the map goes there. It asks when Enter is pressed, **never at each letter**.
3. **Draw the area.** Four tools beside the map: **Square** (drag), **Circle** (drag from the middle), **Corner by corner** (click, Enter or the first point closes), **By hand** (hold and draw; made into at most 60 corners). Move the whole, move a corner, add one on a side, take one away. Width, depth or radius can be typed. Beside it, live: size in metres, area in km² or hectares, the expected time and megabytes (`place_store.expect`), in red what is too large. Esc and Ctrl+Z do what one expects.
4. **Which servers.** This is the part to think about first, before code; write it in `REF.md` with date and source.
   - Map pictures: OpenStreetMap's own servers are for light use, ask for a name in the request, for credit on the map, for a cache, and do not allow an app to lean on them heavily or to store areas (https://operations.osmfoundation.org/policies/tiles/). Search: their limit counts for **all users of an app together** (https://operations.osmfoundation.org/policies/nominatim/). Read both, and at least three other sources that need no key and allow an app like ours, also vector maps that the app draws itself. Choose one of each, say why, and name a second for when the first fails.
   - **Nothing that costs money or needs an account.** If there is no source that allows it: stop, push, "WAITING FOR YOU:" with the choices.
   - The address is a setting a company can change or switch off, as with the other servers of Real place (`place_store.Policy`). **The first time, the app says what is sent to whom and asks**, as step 2 does today; the yes for the map is its own. `docs/COMPANY-USE.md` gets its rows. Credit stands on the map.
   - Without a network, or with the map switched off: one plain line, and paste and coordinates as today.
5. **Quiet and quick.** Pictures are fetched beside the work; the view never waits. At most 200 MB kept on the PC, the oldest go. Say when a picture is missing.

**Done when:** the four ways to draw, search, a typed size, paste and coordinates work in the real app (a test with a made-up map server, no real network in tests) · a picture for each in PROGRESS.md · someone who did not build it finds a town, draws round the harbour and gets the map in under two minutes, from the screen alone · guide, tooltips, tour stop, PC check, function entry, search question.

## 1052b – Make a place in any shape

**Goal:** the place ends where he drew. Inside everything as today; outside nothing but the far land.

1. Fetch stays the box round the shape. Ground, paint, grass, plants, water, streets, rails, fences, lamps, cars and houses stop at the line. A house belongs to the place when its middle is inside, and then it is whole, with its garden cut at the line. Streets and rivers run to the line and go on in the far land as they do at the square's edge.
2. **The seam:** no gap, no step and no double ground along a slanted or round edge, near and from 200 m up. Without far land the edge is a clean cut, as with the square.
3. Less inside = quicker: a circle costs about its share of the square in time and memory. Measure square, circle and a long narrow shape along a river.
4. The choices of an earlier Make, hand edits and the AI's cards stay when the shape is changed and Make is pressed again; what is now outside goes only after the question that is there already.
5. Everything that asks "is this on the place" (putting the machine down, driving, plants, sea, the web page, the lifting plan's ground) asks the shape and not the square. Find them all, list them.

**Done when:** four shapes (square as today to the last point, circle, seven corners with one inward, drawn by hand with 60) on flat land, on a slope and on a shore, each with its picture of the edge · the square's result has not changed (meshes compared) · undo, saving, opening, an older project · someone who did not build it looks for gaps.

## 1052c – The graphics card always, a PC at rest, less memory

**What the lead read in the code (not tried on a PC with a card):** the app's own **Live preview** button sets the graphics card, 64 samples and noise removal (`ui_header.apply_preview`). **Blender's own row of spheres at the top of the view (`quiet.py`, `row.prop(shading, "type")`) sets nothing.** Who clicks the last sphere gets what a new project has: **the processor, 1,024 samples, no noise removal.** That fits his pictures: grainy, processor 99 %, card 1 to 2 %, for minutes without moving. First prove it in the real app, then mend it. If it is not that, find what it is.

1. **One way in.** However the view becomes a rendered one (sphere, Z menu, key, a saved project, a new window, a workspace, the Client view), it has the settings of Live preview. A new, opened or imported project has the card set from the start, as Settings > General > Graphics says. Reading the devices must not make the start slower; measure it. An older project gets it on opening, without an undo step and without "unsaved".
2. **He sees what draws.** Where Live preview stands: "RTX 3090 · 40 of 64", then "done". On the processor although there is a card: say so, and a button that puts it right. What to do when the card's memory is full (Cycles falls back or stops): one plain line.
3. **At rest means at rest.** When the picture is done and nobody touches the PC, the app does nothing. Count for 60 s each: redraws, scene updates, restarts of the preview, and our timers that fire (266 places start one). In: an empty project · the test crane · a 1 km² place · the place with 100 copies of a machine · the same with the Surroundings maker open, with sea and with wind. **Aim: no scene update, no restart, under 2 % of one core.** What moves by itself on purpose (waves while the animation plays) only while it plays.
4. **Solid view and turning.** The same places in the plain view: what does one turn of the view cost, and what of it is ours (handlers, draw functions) and what Blender's? Mend ours.
5. **Memory.** His app stood at 18.8 to 20 GB with one square of 1 km² and 108 cars, and then stayed there. Make the same: where is it (objects, meshes, pictures, what Cycles builds, undo steps, our caches)? A table in MB. Then the five largest: share what is the same, drop what nobody sees, hold caches to a limit, free what is done. **Aim: the same picture with half.** Undo: what one step costs on such a place.
   **His next number, the same evening: one long-distance truck put in at full detail took the app from 20 to 26 GB.** Look at this one first: the truck alone in an empty project and then in the place, each level of detail, in MB (meshes, pictures, the preview's own copy, what Undo keeps), also for the 22 t excavator. Aim: under 500 MB for one truck at full detail, and the second one of the same kind nearly free. Say at the detail's choice what it costs when it is a lot.
6. **A check he can run.** In PC check (Full): "The view at rest and in motion": makes a place, turns the view, waits, and writes processor, card, memory of both and samples a second into the report, with the sentence what is good. That is how we get numbers from his RTX 3090.

**Done when:** the cause is shown by a test that failed before · tables before and after, machine named, no claim about his PC · the PC check line · someone who did not build it tries every way into the rendered view.

## 1052d – The Fresing and Help menus sorted

**One rule:** nothing stands in both menus. **Fresing = work with it and set it up. Help = learn, news, something is wrong.** His list: Surroundings maker to the top bar; Units, Look and Keys out, they are in Settings (check that each can be reached there, and by Search).

- **Top bar:** Help · Fresing · Lead motions · Measure · **Surroundings** · AI in this project. On a narrow window the buttons show their icon only, and nothing is pushed out (try 1280, 1920 and 2560 wide, and large text).
- **Fresing:** Search… | Exploded views… · Screens… · Use the new Fresing looks… | Make demo project… · Restore a backup… | Show ▸ (the Fresing panel, Blender's editors, all of Blender) | Settings… · Set up again… · My usage… | Unlock…
- **Help:** User guide · Open the Learning hub · Learn… · My learning list… | What's new · Check for updates | Something is wrong ▸ (Test the app – OK / Problem…, PC check…, Self-test, Last picture for support…, Open the app folder) | Welcome screen… · About Fresing Render… | Blender ▸
- The line that shows how far the hub is being made keeps its place and its Cancel. No row comes and goes; what cannot be used is grey. The same in Full access, and what the Client view may use stays as it is.
- Every text that says where something is follows: guide, tooltips, lessons, tour stops, PC check, welcome, notices, search answers ("Help > PC check"). Find them by a search for the old paths and say how many.
- Two people who did not build it get ten jobs ("find the PC check", "units to inches", "a backup of yesterday") with the old menus and the new: clicks and wrong tries, side by side.

**Done when:** both menus as above or with a reason why not, pictures old and new · the ten jobs · tests that no line stands twice and no old path is left.

## 1052e – A steep town by the sea: what gives it away

His pictures, in words, since they are not for the public repository: a town of wooden houses on a hilly coast, 1 × 1 km, from 300 m up and from a street corner. What the lead sees in them: **(1)** houses without windows or doors, blocks of flats as bare boxes (the new world should have cured this: check) · **(2)** bushes are six-sided balls as large as a car, also right in front of the camera · **(3)** some trees are smooth eggs on a stick among real ones · **(4)** on a slope each house stands on a steep green pedestal like a cake · **(5)** brown, torn strips along the verges, and pale patches of pavement in the asphalt at the corner · **(6)** the street corner is a sharp point of pavement, kerbs end in the air · **(7)** the sea ends in steps of 100 m with a sand edge, and the lakes of the far land lie as pale sheets beside the dark blue of the square · **(8)** the far towns are speckled stains.

1. Make an invented map like it (own shapes, no real place): steep, wooden houses, a bay, two lakes, a main road with side roads, flats, a shop. Keep it as a public test map.
2. Twelve pictures of it on the new world: what of the eight is left? Photos of small towns on the Norwegian south coast beside them, and drawings for how a house, a garden wall, a cut in the rock and a road edge meet a slope there.
3. Mend in the order of what shows most. **(4) is the most work:** a house on a slope has a high foundation on the low side, a wall, steps, rock that shows, a drive that climbs; the ground stays nature's. **(7):** the shore follows the map's line, also in the far land, and water has one colour and one light at the edge of the square.
4. Near the camera no bush or tree in its far shape, whatever the quality.
5. Time and memory of Make and of one picture: at most a tenth more than before.

**Done when:** twelve pictures before and after at the same places · judged twice beside photos by somebody who did not build it, as in 1050a · the page for his OK (`tasks/OWNER-PAGES.md`).

## 1052f – Everything open before a model is there

**His words, 2 January, 22:30, with a picture of the empty project:** "Now I'm not able to do almost anything before importing a model. What if I want to set up a scene before importing a large model, or just test something. I don't like the full block any more." He sees 1 Import and 8 Lifting plan, tabs 2 to 7 grey, "Import a model first".

**Where it is:** `blender/surroundings_first.py` (`SECTION_NEEDS`, `EMPTY_TABS`, `tabs_hint`; 0746 opened it half: only after a workshop or ground was made) and about 50 `poll` functions that ask for `model_count` or a machine.

1. **No tab and no section is hidden or grey because there is no model.** All eight are there from the start, in the order of today. The line "Import a model first" goes.
2. **What works without a model works:** the whole of 5 Scene & Render (background, sea, sky, light, weather, time of day, ground, real place, camera and saved cameras, size, quality, folder), 3 Looks (make and change a look, set the default looks, choose a set of looks for what comes), 7 the queue, Live preview, a picture of the scene as it is, settings of 6 Animation and camera moves, 8 with the built-in cranes and a test load, props, people, vehicles, the makers.
3. **What really needs a part** (a joint, a weld, an exploded view) shows its place with one line and a button that helps: "Joints move parts. **Import…** · **Put in something to test with**". Only that button is grey, never the section. Go through every `poll` that asks for a model: a table with *needs it / does not / can do with a stand-in*; the second kind opened, and tried in an empty project (many were never run there: look for errors, empty boxes, a camera at nothing).
4. **Put in something to test with:** one small menu in 1 Import: box, cylinder, plate with holes, the test crane, the test car, a truck, a person. In the project in under two seconds, ordinary parts like any other, **one click takes them out again**, and they are not counted as "the machine".
5. **Set the scene first, the big model later.** What he set stays when the model comes: background, light, looks, cameras, size, steps. After the import one question only when it matters: "Put the model where the test box stood?" and "Look at the model, or keep this camera?" A model of 100 m on a scene set up at 1 m, and the other way round: say it in one line, with a button that fits the scene.
   **A scene can be kept as a start:** "Save this as my start scene…", and New project offers it. (Look first what Saved scenes and My set-up do already; no second thing beside them.)
6. The first time somebody opens the app, one friendly line says where to begin; it is no gate and can be put away.

**Done when:** in an empty project every tab opens and every section can be used or says what it needs, tried by someone who did not build it, for half an hour, in the real app, without one error · he sets sea, evening light, camera and looks, then imports the big test machine: nothing of it is lost · undo, save and open of a project without a model · guide, lessons, tour and tests that tell of the old block follow.

## 1052g – The map always comes, also when the server is busy

**His words, 2 January, 22:00, with two pictures:** "Are there more reliable ways of getting it downloaded? Maybe make a task for this." A square of 2 × 2 km in Zeeland: three tries, then "The map server (overpass.private.coffee) is too busy right now". While it waited, the whole page was grey.

**Why:** the app has one source for streets, water and houses. Free servers of this kind have been overloaded for most of 2026 (https://community.openstreetmap.org/t/overpass-api-performance-issues/140598); a second one of the same kind is not a cure. The heights and the land cover come from large public file stores and did not fail.

**Border with 1052a (running):** 1052a has the map pictures and the search in `place_fetch.py`; this part has only the source of the square's map (`key == "map"`) and lives in new modules (`core/map_region.py`, `core/map_pbf.py`, `blender/place_sources.py`) with one call in `place_fetch.py`. No other change there.

1. **First read and compare, in `REF.md` with date and link,** terms (an app that others use and pay for), what it lacks against today's answer, size, speed, how old, how long it has been there:
   - **A region's file, kept on the PC:** Geofabrik's free extracts by country or province (https://download.geofabrik.de, list as `index-v1.json`). Once fetched, every square in it is cut out on the PC, without a server. Their rules for apps that fetch by themselves.
   - **Overture Maps** on public file stores (Amazon, Azure): only the needed part of large files is read (https://docs.overturemaps.org/getting-data/cloud-sources/). 0636 tried it: `tasks/0636/fetch_proto.py`. What is missing there (piers, trees, fences, turn lanes, kinds of crossings) and the licence of each part.
   - Layercake or other OpenStreetMap files that can be read in part · OpenStreetMap's own export (limits, and whether an app may call it) · other servers of today's kind, free and paid (price only, buy nothing) · a small server of our own (cost a month, no order).
2. **Proposed way, change it with a reason:** ask in this order, and go on by itself: **(a)** a square or a region that is on the PC already · **(b)** the server of today, at most 20 s · **(c)** the part-of-a-file source, with one line that says what is less detailed · and beside it always the offer **"Get Zeeland once (… MB). Then every place in it works at once, also without internet."** Nothing large is fetched without his yes; size, free space on the disk, age and a Delete button in Settings > Files. Newer one: offered, never forced.
3. **The region's file** is read by our own reader or a library whose licence allows it (rule 6 of the rulebook). One pass writes a small index by place; after that a square of 1 km² in under 5 s. A whole country (Norway 1.3 GB): say how long the pass takes, do it beside the work, with a bar and Cancel, under 2 GB of memory. The result has the same things as today's answer: compare five squares object by object, above all relations (water with islands), the square's edge and the Dutch roofs.
4. **While it waits nothing else is grey:** he can change the other steps, or go on working. "Busy" counts down honestly and says what comes next. A large square is asked in parts, and what came stays when one part fails.
5. **Kept answers:** a square inside one that was fetched before asks nobody. At most 2 GB, oldest first; the kept map of a saved project never goes.
6. The first yes names each new server, as today. A company's own address keeps working. `docs/COMPANY-USE.md`, credits and licence lines follow.
7. **From files…** also takes a `.pbf`, and has three steps with a picture of how to get a file by hand.

**Done when:** with the map server switched off, refusing (429, 504), slow and answering half: each time a place is made, or one sentence says why not (made-up servers, no real network in tests) · one real try of each source on the worker's machine, with its time · five squares compared · someone who did not build it gets a map with the server off · guide, PC check, tour, search question. Something costs money or needs an account: "WAITING FOR YOU:" with the price.

---

# 1053 – Two joined branches (lead, 2 Jan 2027, 21:00)

**Why:** thirteen finished tasks are read and good; each alone would cost a train, and they meet in the same lists. A red test that was red on the start branch before is named in their reports: see first whether 1041f's round 3 or 0.2.759 has mended it.
**Who:** second AI, a new chat each · GPT-6.3 Astra · High · both at once; no file is theirs together but the lists that `merge_train.py --settle` writes.
**How:** start from **`origin/task/1041f-world-3`** (or `main` when 1041f is on it); merge the branches in the order given, `python3 tools/merge_train.py --settle` at each merge that Git stops; keep both sides' entries; after each merge the tests of what it touched. A real fault where two parts meet: mend it, with a test, and say so. Nothing new, nothing prettier. One push with `[full run]`, no `[skip ci]`; red because of the join: mend all, push once more. In the report: what was mended, and the exact `--also` list with every number that rides along. `tests/test_slots_shapes.py` gets 5,200 in `tools/ci_times.json` (1053a): it ran out of its 20 minutes on a slow machine.

| Part | Joins, in this order | Branch |
| --- | --- | --- |
| **1053a** the map | 1050a `task/1050a-twelve-places` · 1021f `task/1021f-tools-it-missed` · 1046e `task/1046e-check-this-front` · 1050b `task/1050b-town-stays-quick` · 1050e `task/1050e-measured` (look first whether it says READY; else leave it out) | `task/1053a-map-joined` |
| **1053b** film, trucks, boats | 1040f `task/1040f-colleagues-notes` · 1040g `task/1040g-ai-looks-at-film` · 1050d `task/1050d-animators-day` · 1048a `task/1048a-far-level` · 1048b `task/1048b-hook-by-rope` · 1042c `task/1042c-boats-joined` · 1050z `task/1050z-libraries` | `task/1053b-film-joined` |

**Done when:** every task of the row is in, its tests pass, the full run is green · Done rows with version "train" and `changes/` files of every task · "READY FOR THE LEAD: 1053a" (b).
