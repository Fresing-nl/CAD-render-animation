# 1015 – A real place looks lived in

**Started by:** lead, 30 Dec 2026, 14:4x (the owner, today: "World gen is also a priority"). From 0863c's own list of what still looks wrong on its pictures.

| Part | What | Model · effort | Waits for |
| --- | --- | --- | --- |
| **a** | Bridges, quays, fences and gardens | Opus · Medium | – (from 0863c's finished branch) |
| **b** | Fronts of houses: windows, doors, chimneys | Opus · High | 0820c and 0863f on `main` (same buildings) |

# 1015a – Bridges, quays, fences and gardens

**Who:** worker · **Status:** open – can start · **Branch:** the session's
**Area:** new `core/place_extras.py` and its tests; one call each in `core/place_fit.py` and `blender/make_place.py`; the reader's lines for fences (`core/mapdata.py`, adds only); guide, tour stop. **Not:** `core/road_decks.py`, `roads.py`, `area_pieces.py` beyond a fault found; the far land (0863d), roofs and ground (0863f), rails (0904g, 0906b)

**Starts from 0863c's finished branch** `claude/exciting-shannon-ssw60e` (green, queued): merge it in first when it is not on `main` yet. Queue only when it **is** on `main`.

Everything exists already and is only not used by a real place: bridges since 0629e (`tasks/0629/ROADS-API.md`), quay walls with bollards, fenders and ladders, and fences with gates since 0860g (`tasks/0860/AREA-API.md`), plants (0818).

1. **Bridges:** `Place.bridges` becomes real decks with piers and railings, joined to their streets at both ends. The free height below by what passes under it. Several beside each other stay apart; one that cannot be built stays a gap and is named. No pier in a street, in water that ships use, or in a railway's way.
2. **Tunnels:** the street goes down between walls and ends at a dark mouth, or stays a gap and is named. The simplest that looks right.
3. **Quays:** where the map says quay or pier, or a harbour's water meets paving, the quay of 0860g with its bollards, fenders and ladders. Otherwise today's bank.
4. **Fences, walls, hedges** of the map at their places, with a gate where a street or path goes through.
5. **Gardens:** behind houses that stand in a row or alone in a village, a lawn, a hedge or low fence, a path to the door, now and then a shed. A guess, and said so. Switched off with one tick; none in an industrial area or a harbour.
6. All of it are ordinary pieces that can be changed or deleted one by one. Make again and "what you changed" know them.
7. **Found by 1011c, mend it here:** a rapid or waterfall the user added is thrown away when the place is made again, and nothing warns (`make_place._stamp` does not know `maker_falls`' choices). It is named like the other things that would go. A test that fails before.
8. 1 km² of town at most 1.3 x the time and memory of 0863c's table.

**Done when:** all points, each with a test · an independent tester with 0863a's ten nasty maps and 20 invented ones by chance: nothing stands in a street · **pictures for the owner's OK** ("WAITING FOR YOU:"): 0863c's village and harbour again, the same cameras, before beside after (`tasks/OWNER-PAGES.md`) · one `[full run]`, report, queue.

# 1015b – Fronts of houses (when 0820c and 0863f are on `main`)

Windows, doors, sills, gutters, chimneys and house numbers on the plain buildings of a place, by kind, age and country, from a number so that it stays the same. Near: real depth; far: a picture. Ten looks for the owner to pick from first. The lead completes this brief when it can start.
