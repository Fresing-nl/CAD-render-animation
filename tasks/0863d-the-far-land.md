# 0863d – A real place from map data: the far land

**Who:** worker · **Model:** Opus · effort High · **Status:** built, waits for the owner's OK on the pictures · **Branch:** the session's
**Started by:** lead, 30 Dec 2026, 14:4x · **Area:** new `core/place_far.py`, `blender/place_far.py`; one row in `core/place_store.py` `SOURCES`, one function in `blender/place_fetch.py` through `_asked`; one call in `make_place.py`, one tick in `ui_real_place.py`; `docs/COMPANY-USE.md`, tests, tour, PC check, guide. **Not:** the ground inside the square, houses and their roofs (0863f), bridges, quays and fences (1015a), halls (0820c)

**Starts from 0863c's finished branch** `claude/exciting-shannon-ssw60e` (green, queued): merge it in first when it is not on `main` yet. Queue only when it **is** on `main`.

## Goal

A real place no longer ends at the edge of its square. Behind it lie the hills, woods, fields, towns and the sea that are really there, up to the horizon.

## Background

- Seen by 0863c on its own pictures: "the ground ends at the square", "the sea ends in a grey line at the horizon".
- Study 0636, sections 1, 2 and 4, and its prototype `tasks/0636/scene_real.py` (the far ring), `s2.py` (the satellite picture). Take what is good, write it clean, never merge its branch.
- The app has a ground to the horizon with haze already (`core/open_ground.py`, `blender/outdoor_looks.py`; `python3 tools/notes.py open_ground`): build on it, not a second one.
- The owner's picks: close by the app's own grounds, **the satellite photo only on the far land**; the whole world first.

## Done when

- [ ] **Heights to about 30 km** round the square from the coarse world heights, finer near and coarser far. It joins the square's edge without a step or a slit, on hills and on a coast too, also when the user has changed the ground at the edge by hand.
- [ ] **Colour in two ways:** from the land cover (standard, nothing more is asked for), or from the free satellite photo with a tick. The photo is a new row in the table of what goes where, so **every user is asked once more**. Its terms read again at the source; its credit line comes into every picture, film, 3D page and copy by itself.
- [ ] Haze with the distance, following the project's weather and sight; the sea goes on to the horizon without the grey line; far lakes and wide rivers are water.
- [ ] Far woods as one canopy, far towns as simple blocks by the land cover, so the horizon is not bare. Nothing of it can be clicked by accident or counts for the clash check, the shadows near the machine or "Fit".
- [ ] A place fetched before this task gets it with one button, and only what is missing is asked for. Works later without a network. Cancel at any moment. Taking the place away takes the far land away.
- [ ] **Cost:** at most 150,000 triangles and 3 MB of heights; turning the view at most 5 % slower beside the Heavy machine; numbers in the report with the machine named.
- [ ] No test reaches the network (`tests/place_server.py`); an independent tester: a square on a mountain, at the date line, on an island, with no heights file, 9 km².
- [ ] **For the owner's OK** ("WAITING FOR YOU:"): hills, a flat polder and a coast, invented, each at eye height and from above, before beside after, by `tasks/OWNER-PAGES.md`. Then the usual end: one `[full run]`, report, queue.

## Design (24–30 Dec 2026, the worker; the independent tester's brief)

**Where the numbers come from.** Three more things are kept beside the project: `far_heights`, `far_cover` (the servers and rows
"heights" and "cover" the user said yes to already: no new question) and `photo` (a **new row**: ESA WorldCover's cloud-free
Sentinel-2 yearly picture of 2021, CC BY 4.0; asked for only with the tick, so the question comes once more then).
`core/place_store.py` keeps them (`FAR`, `ROW`), `blender/place_fetch.py` fetches them in its own loop; a fault there is only
a note, the place is made without them. Heights: the files' own 1/8 copies (~250 m) to 30 km, the square's own 30 m parts near it;
where those end close to the square, one 1/4 copy more – never over 3 MB.

**`core/place_far.py`** (no Blender): `files`, `request` (what is asked), `Source` (what was kept → height, land cover and photo at
any point), `work_out(source, border, sea, photo, say)` → `Land`:
- `Border` = every point of the terrain's edge, in turn, with its height and its colour.
- The ground: 384 rays x 108 rings from the edge to a circle of 30 km, rings further apart outwards, sewn to **every** point of the edge.
  `lifted`: near the edge the ground takes the edge's own height; the difference fades out over a width that
  grows with it. `base` is kept on the mesh, so an edge changed by hand only needs this one function again.
- The earth's curve; with the app's sea the land stays above it, sea cells lie under it. The last ring stands up inside the haze.
- Woods as one canopy (`woods`), its borders a curtain of tree tops (up to 700 m: single trees with round crowns, `trees`), towns as blocks (`town`); together never more than 150,000 triangles.
- The colour: one picture in ray / ring coordinates (fine near, coarse far), alpha = water.

**`blender/place_far.py`**: `put(scene, land)`, `refresh(scene)` (hooks: `AFTER_UPDATE`, `STROKE_END`), `remove(scene)`
(`BEFORE_REMOVE`), a job of its own (`start` / `make_now`) for a place that stands already. Objects "FR far …" in the collection
"FR far land" inside the terrain's: not selectable, no shadow, no part, no `fr_env`. Material by `outdoor_looks` (`far_ground`,
`far_woods`, `far_trees`, `far_town`), haze = clear air (sight 40 km); less sight is the weather's own fog over the picture.
`surroundings._own_ground` says yes while it stands (no second open ground).

**The page:** box 6 "The far land": the tick "Land to the horizon", the tick "Satellite photo on it", one button.


## Report (30 Dec 2026)

**What is there.** Box 6 "The far land" on the Real place page: behind the square the real hills, woods, fields, towns, lakes and the sea for 30 km; land cover colours, or a satellite
photo with a tick (a new row in the table: asked once more; credit by itself). An older place gets it with one button, only what is missing is fetched. It follows the edge when that
changes by hand and the sea's level, goes with the place or the tick, works later without a network, stops at Cancel.

**Measured** (the 4-core test machine without a graphics card; invented places from files shaped like the servers'):

| | |
| --- | --- |
| Triangles | hills 148,988 · polder 148,516 · coast 149,990 (limit 150,000) |
| Heights fetched | at most 2.4 MB (limit 3) · photo 9 to 31 MB |
| Worked out / put down | 3.4 to 6.4 s beside the user's work / 0.4 to 0.7 s |
| Turning the view, 3,000-part Heavy machine, village and far land, drawn by the processor | 651 → 683 ms, +4.9 % (4 rounds, −3 … +12 %); a first set +3.5 %. On the owner's graphics card not measured |

**The independent tester** (a subagent that did not write it): mountains, a cliff, a needle, squares of 50 m to 12 km, the date line, file corners, islands, missing and damaged files, edges
changed by hand, jobs stopped at every stage. 12 faults, all mended: the 3D views ended after some km; ground stood out of the sea beside steep shores; a river led to the edge later had an open
end; the photo was named though not seen; the size line left the far land out; the Client view and the tick did not stop a running job; two failures were silent or lost the old far land; the sea's
level was not followed; the budget of a 12 km square in a lake; a damaged file could not be fetched again. Its 48 checks are `tests/test_place_far_break.py`.

**Found on the way and mended:** snow and rain did not lie on it; in fog and snowfall the far mountains stayed as a speckled shape; in a flat view that sees far no click and no brush found the
ground; Blender cuts a long credit line in a picture (0863c's too).

**Open:** no picture of a real place was made (only invented ones; the real servers' files were read and measured by hand). The far land is not in the 3D web page. Looks and speed on a
graphics card: the owner's PC. Far houses are blocks and far trees simple crowns, for the background only.

**Model:** Opus · High, right for the geometry, the haze and the files. One subagent (the tester).
