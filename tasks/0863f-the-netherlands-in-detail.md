# 0863f – A real place from map data: the Netherlands in detail

**Who:** worker · **Model:** Opus · effort High · **Status:** open – can start · **Branch:** the session's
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
