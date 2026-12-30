# 0863d – A real place from map data: the far land

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** the session's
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
