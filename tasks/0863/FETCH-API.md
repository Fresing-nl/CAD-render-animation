# Fetching a real place – what the page calls (task 0863b)

Nothing in the app calls it yet. `blender/place_fetch.py` (F) is the only file that reaches the network; `core/place_store.py`
(P) is everything else: the table, the square, the folder. All calls from the main thread.

```python
from fresing_render.blender import place_fetch as F
from fresing_render.core import place_store as P

sq = P.Square.of(lat, lon, 1000, 1000)          # PlaceStoreError = one sentence (50 m to 12 km a side)
q = F.question(sq)                              # before anything is sent, at every draw (cheap)
q["expect"].words, q["expect"].level            # the size line; "warning" from 4 km², never a block
q["off"]                                        # a sentence: the company's set-up or Blender's switch says no ("" = fine)
q["ask"], q["rows"], q["never"]                 # show the table: title, sends, to, host, why; then a button "Yes, fetch it":
F.agree()                                       # kept for this user, with the servers it was given for
job = F.start(scene, sq, on_done=made)          # F.Refused = one sentence. Works without a yes when the square is there already
job.state, job.words, job.share, job.error, job.note   # draw them; "running" "done" "failed" "cancelled"
F.cancel()                                      # at any moment
def made(job): place = job.kept.make()          # real_place.Place (part a) – then put it into the Outdoor tab + an undo step
```

| Call | What |
| --- | --- |
| `F.start(scene, sq, want=P.KEYS, again=False, on_done=None)` | `want`: "map" (always), "heights", "cover". Only what is missing is asked; `again=True` = what `want` names anew, the rest stays |
| `F.job()`, `F.busy()` | the last job, is one running (one at a time; a second is refused) |
| `F.from_files(scene, sq, map_path, heights=[…], cover=[…], metres=False, surface=True, on_done=None)` | "From files…", a job like a fetch that asks nothing: `.osm` / saved answer + GeoTIFFs in degrees (EPSG 4326) or web metres (3857). Works when the set-up says off. A failed job with `job.ask_metres`: ask "are these metres?", then `metres=True`. `surface=False` for a ground model ("DTM") without roofs and trees |
| `F.kept(scene)` | the scene's place read from its folder, None = it has none, `Refused` = the folder is missing or damaged |
| `F.folder(scene)`, `F.missing_words(scene)` | the folder ("" = none), the line for a project that came without it, whose place is damaged or still lies in the temp folder |
| `F.credits(scene)` | the lines a picture, film or page must carry |
| `F.save_to_library(scene)` | a copy in the first folder "Places" of Settings > Locations; such a folder is found by `start` too |
| `F.take_back()` | forget the yes (a button for Settings) |
| `F.agreed()` | what was said yes to |

## `Kept`

`map` (`MapData`), `heights`, `cover` (arrays with the terrain's shape, None = not fetched), `surface`, `notes` (sentences: open
sea taken as level 0, holes), `square`, `credits()`, `make(**more)` = `real_place.make` with all of it. **`make` takes 1 to
some 20 s: run it in steps or a thread of the page's own** (it touches no Blender data).

## The folder `<project>_place/`

`place.json` (replaced last, in one go: until then the place of before is whole), `CREDITS.txt`, `map-<checksum>.json.gz` as it
came, `heights-N52E004-<checksum>.zip` / `cover-N51E003-<checksum>.zip` = the parts of the big files that were fetched. No paths, no user, no address of a
company's server in it. An unsaved project: the temp folder until the first save. Save As: a copy goes along (a backup or a
queue job takes none). Two scenes with two squares: `_place`, `_place_2`. Another square
for the same scene goes into a free folder too; the old one goes at the next save (Ctrl+Z and "close without saving" keep it). The scene keeps only `fr_real_place` (the square + the
folder's name). The travel check names the folder for a project copy and the credit for a page.

## The map server

`overpass.private.coffee` (Private.coffee, Graz): its terms (read 23 Dec 2026) allow any project, commercial use too, **not military
ones**. **Never `overpass-api.de` as the default**: its operator keeps it for OpenStreetMap's own community and says no to commercial
apps. The server is one line in `P.SOURCES`; a company names its own in the set-up file (`real_place_servers`).

## For the next parts

- **0863c:** draw `online.draw` where `q["off"]` is Blender's switch. The job writes nothing into the project but
  `fr_real_place`; your button's undo step comes in `on_done`. Opening another project ends a job.
- **0863d / f / h (another server):** one row in `P.SOURCES` (+ the row in docs/COMPANY-USE.md), a function beside `F._parts`
  that asks through `F._asked`. A new row asks every user for a new yes by itself. The app's older versions pass over a source
  they do not know.
- **Tests:** `tests/place_server.py` plays the servers, also badly; no test may reach the network.
