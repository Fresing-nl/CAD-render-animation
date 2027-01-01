# 0863f – A real place from map data: the Netherlands in detail

**Who:** worker · **Model:** Opus · effort High · **Status:** done · **Branch:** the session's
**Started by:** lead, 30 Dec 2026, 14:4x · **Area:** `core/place_nl.py` (adds), new `core/place_nl_houses.py`; rows in `core/place_store.py` `SOURCES`, functions in `blender/place_fetch.py` through `_asked`; what `real_place.make` takes in (heights, roofs), `docs/COMPANY-USE.md`, tests, guide. **Not:** beyond the square (0863d), fronts of houses (1015b), bridges, quays and fences (1015a), halls (0820c)

**Starts from 0863c's finished branch** `claude/exciting-shannon-ssw60e` (green, queued): merge it in first when it is not on `main` yet. Queue only when it **is** on `main`.

## Goal

A square in the Netherlands has its true ground (dikes, ditches, mounds), its true roofs, and seen from above it looks like the photo of it.

## Background

Study 0636, section 1 (sources and terms) and 9 (R8). The coast is there: `tasks/0873/COAST-NL.md` fetches land every 0.5 m near the shore and joins it with the sea bed. **Use that way to ask and read, do not write a second one.** 0906c (built, waits for the owner) asks ProRail: its rows in `SOURCES` stay as they are when you meet them.

## Done when

- [ ] **The sources read again at the source, first thing**, and written down: heights 0.5 m (AHN), roofs (3DBAG), the photo from above (PDOK, by year: some years have unclear terms, only a year that may be used in a sold picture). A source that cannot be read or does not allow it: leave it out and say so.
- [ ] **Ground inland** from the 0.5 m heights: dikes with their crest, ditches and mounds stand in the terrain; streets and water still join. Holes under buildings are filled and said.
- [ ] **True roofs:** each building its real roof shape and height, as the app's own building that can be changed; one that cannot be read keeps today's guess. Counted in words: "812 of 1,150 roofs from data".
- [ ] **The photo from above** as a tick, off from the start: on the ground, for a view from above. Near the camera the app's own grounds stay. No houses, cars or shadows of the photo lie on the streets at eye height: say up to what height of the camera it looks good.
- [ ] Every new source is a row in the table of what goes where, with its credit line in every picture, film, 3D page and copy. New rows ask every user for a new yes. Kept beside the project, works without a network, Cancel at any moment.
- [ ] Outside the Netherlands, or on the border, nothing changes and nothing more is asked for.
- [ ] Time, megabytes and memory for 1 and 4 km², town and country; no test reaches the network. The data of a real place never goes into the repository: tests use invented files in the same form.
- [ ] An independent tester with broken, empty and cut-off answers, and with a square half in Belgium.
- [ ] **For the owner's OK** ("WAITING FOR YOU:"): an invented village behind a dike and an invented port, eye height and from above, before beside after (`tasks/OWNER-PAGES.md`), **and five steps with which he tries one real square on his PC.** Then one `[full run]`, report, queue.

## Report (30 Dec 2026)

Built; the owner said OK to the pictures (30 Dec). Then the second AI's review (`tasks/0863f/REVIEW-2nd.md`) was mended whole, in the order of
"Night" (`tasks/answers/2026-12-30.md`).

## Sources, read again at the source on 30 Dec 2026
- **Heights:** AHN, 2020–2022, CC0 1.0, asked as before (WCS): one every metre, every 2 m in a square over 4 km² (the sheets have 0.5 m; not asked for). Read for real from here.
- **Photo:** Beeldmateriaal Nederland through PDOK, summer 2025 at 25 cm, layer `2025_ortho25`, CC BY 4.0. Read for real from here.
- **Roofs:** 3DBAG, CC BY 4.0, credit "© 3DBAG by tudelft3d and 3DGI" with its address. `api.3dbag.nl` is not on this environment's network list:
  the form was read from the makers' public documentation, **the service was never asked from here**. The owner's try is the first.
- **Border:** Kadaster, CC BY 4.0, made coarse (60 m); at sea by hand, 1 to 3 km true.

## Measured (4-core web machine, real servers, without roofs; other programs ran at the same time)
| Square | Fetch | Folder (heights / photo) | Working out | Most memory |
| --- | --- | --- | --- | --- |
| town 1 km² | 26 s | 8.0 MB (2.4 / 3.6) | 41 s, 4,589 buildings | 0.9 GB |
| country 1 km² | 44 s (map server busy once) | 6.7 MB (2.8 / 2.2) | 10 s, 874 buildings | 0.8 GB |
| town 4 km² | 90 s | 27.6 MB (10.8 / 13.2) | 128 s, 14,133 buildings | 2.1 GB |
| country 4 km² | not measured: the map server was too busy at every try (4 on 30 Dec) | | | |

Roofs (invented): 50 of 50 from data, 19 of them steeper than 45° and drawn at 45°. An L-shaped house with dormers, the slow case: 22 ms (was
60 ms before the fit took all shapes at once); a town of 4,600 of those would be about 100 s more. Megabytes of real roofs: an estimate (12 MB a km²).

## Tested
- Own tests: `test_place_nl_detail.py`, `test_place_nl_roofs.py`, additions in `test_place_fetch.py`, `test_place_photo.py`, `test_make_place.py`.
- **Independent tester** (a subagent that did not write the code; 46 tests, 24 failed at first; `test_place_0863f_independent.py`). Fixed: half a sheet
  of heights, half a list of roofs or a photo cut off taken for whole; one unreadable building took all roofs along; towers lost their spire; a 100 m tower
  told as 60 m "measured"; a street down from a dyke 2.8 m in the air; the photo's tick ignored while a place is made; credits of sources not used; the
  sea border; a small answer that unpacks to very much; squares too large for the roofs. Left: a house with three gabled wings becomes one roof with several ridges (0.6 m
  off on average).
- Seen in the pictures: with six sources Blender cut the last credit off (511 letters is all it writes): addresses go first now, never a name.

## After the review (`test_place_0863f_mends.py`, 39 tests)
- **Lost work.** "Get it again" keeps the old heights, roofs or photo when the new ones do not come whole. Another square fetched leaves the first place's
  photo on it. A photo taken off stays in the project: the tick brings it back, tried in the real Blender and with the folder deleted.
- **Wrong, and it read as right.** The ground under a house is that of the roof over it, not of the first box round it (a house moved by 4 m). A roof below its
  floor, or one that is refused, changes nothing, the floor neither, and counts as a guess. Past 45° the house itself says how steep and how high it really is.
- **Not whole.** The largest total any page names counts; under 99 % of the buildings no roof is used, a few missing are said. One unreadable entry costs one building.
  An answer in another grid is refused. Photo pieces go by their number. A fault page of a server is no longer called a log-in. What did not come is
  said with its reason, also when the project is opened later, and beside the shore too.
- **Enclaves** (Baarle) are not Dutch. "Every half metre" is gone from the words.
- **Roads outside the Netherlands** are exactly as 0863c makes them (tested). In a Dutch square off the shore a road says so itself (`Road.close`, saved): a street down
  from a dyke lies at most about 0.3 m over the ground in the test, 0863c's way 2.0 m. **This way is better everywhere; whether 0863c's roads take it is the lead's pick.**
- **With 0863d:** the photo's tick is `place_air`, the far land's stays `place_photo`; `wants` and `start` take their last arguments by name. The credit fits in Blender's
  511 bytes with everything on and a user's note: web addresses go first, then short names, whole text in `CREDITS.txt`. The Copernicus heights' words
  go short last, because their makers wrote them out themselves. What is drawn in a collection inside another counts, plants that were all taken away do not.
- **The first real answer of the roof service** is one line under "What is not there, and what is a guess": address, buildings, roofs, the first thing not as expected.
- The page's steps 3 and 5 name the true buttons and the Rendered view.
- **How often the roof service is asked** (the lead's question, 30 Dec): once for each 50 buildings, one request at a time; only a server that says it is busy
  is asked again by itself, three times in all; not again for the page, the photo's tick or another source that failed. One request was not needed: in a
  square where the map has no building. It is gone.

## Runs
- 52777349582 red (the functions' list, an undo step), 52781128467 green, before the owner's page. 52818421704 red: one test without its invented
  server, which passed here only because the real name cannot be looked up here; name look-ups are stopped in the tests now.
- 52856108913 green, on `main` with 0.2.739 (one piece run again: `test_server_0990b.py::test_100_interrupted_films`, a random order of 0990b's test,
  nothing of this task). Meanwhile 0.2.740 landed and clashed in `ground_looks.py` and `maker_workshop.py`: `main` merged in, one more `[full run]`: 52867248973 green.
- Queued with 0863c and 0863d in it (`--also`, the lead, 31 Dec): their own branches were sent back by the train and need nothing more.

## Open
- The roof service with a real answer (the owner's five steps). Roofs steeper than 45° (the Workshop tab's own limit).
- 0863c's row of the shore still says "0.5 m" for its own heights: true there.
- 25 minutes for 4,600 houses: 0820c, 1018d.
- Dark steps at some kerbs (there before this task).

**Model · effort:** Opus · High, right for the roofs; the photo and the texts needed less.
