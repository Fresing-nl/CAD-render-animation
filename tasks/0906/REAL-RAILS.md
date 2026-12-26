# REAL-RAILS – from a map's railway to tracks (task 0906a)

For 0906b (the page in the app), 0906c (ProRail's own data for the Netherlands), 0904c / f (drawing, what stands beside the
track) and 0905 (trains). No Blender, no network. `core/real_rails.py` = the tracks, `core/real_rail_heights.py` = how high they
lie, `core/real_place.py` calls both. The tracks themselves are 0904a's (`tasks/0904/RAIL-API.md`).
**It looks right; it is no survey:** the map is good to 0.5 – 2 m, rails and sleepers are the usual ones of the country.

## In one example

```python
place = real_place.make(map, lat, lon, 1000, ground=heights, rails=True)      # country=None: by the place
r = place.rails                 # None without ``rails=True``: then a place is, number for number, what 0863a makes
r.summary                       # "5 tracks (3.3 km), 1,500 V overhead line, 5 turnouts, 6 level crossings; rails and sleepers: …"
r.net                           # rail_net.Net – THE thing to save (``rail_net.to_text``); ordinary tracks, changed like any other
place.terrain                   # holds them already as the stamp "rails" (``rail_bed.Rails``, order 36), the streets meet them
```

Without a terrain: `real_rails.make(lines, points, rect, lat, lon, country, port, roads, old)` → `Rails`, flat; then
`real_rail_heights.lay(rails, ground, water)`.

## `Rails`

| Field | What |
| --- | --- |
| `net`, `worked` | the tracks (choices), the same worked out |
| `drawn` | track id → `Drawn`: the map's things it comes from, `off` / `mean` = m from the map's line at most / on average, `family` rail / tram / metro, `spans` (bridge, tunnel, cutting, embankment: from, to), `power` = (kind, volts, hertz) – `power_words` |
| `open` | (track, from, to): metres that touch no ground – bridges, tunnels; already in the stamp |
| `bridges` | (track, from, to, over what, height at both ends); **not drawn yet**, also in `place.bridges` with `rail=True` |
| `level_crossings` | track, metre, place, the street (`road`), `foot`, angle, the map's tags (`crossing:barrier`, `crossing:light` …) |
| `passes` | a street over or under a track |
| `pins` | (street, place, height it must have there); done by `real_place` |
| `high` | a track over a track: (upper, its metre, lower, its metre) |
| `beside` | signals, platforms, milestones, stops: `what`, nearest `track` and metre `m`, `points`, `tags`; `of("signal")` |
| `tunnels`, `left_out`, `notes` | metro in a tunnel; what the map has and is not there, in words; what to tell the user |
| `facts` | (piece, what, value, "map" / "guess", words, the map's number); `what`: use, speed, gauge, power, kind, size, buffer, country, kind of track, distance from the map |

## How a track is found

1. Lines put together at their common points: which goes on into which (the straightest; the same line first), where a turnout,
   a crossing or a slip is. Points a hand's width apart that should be one are one.
2. A line of straights and arcs per track (`rail_fit`), bends widened to what the use needs where the map allows it.
3. Tracks beside each other over a stretch get one common line and their own distance: exactly parallel.
4. Main lines first, then what branches from them. A turnout = the row of the country nearest to the angle the tracks really
   part at; it moves along its track until the branch runs on smoothly. No real one fits: the track ends there, and is said.
5. Speed: the map's, lowered to what the bends as drawn are made for (a fact, "guess").
6. Heights: the ground, made smooth to the use's steepest slope. Over water and other tracks it climbs what it takes; over a
   street what it climbs in 100 m, for the rest the street goes down. Short tunnels in flat ground stay level.
7. Mountains: `rack` or `incline` in the map, or a narrow line on ground too steep for its use, makes it a "Mountain railway"
   (70 per mille) or a "Rack railway" (480) – two new uses in `rail_types.USES`. Where two tracks cross on a slope of more than
   10 %, the steeper one goes over the other.
8. A river without a bridge in the map gets one (up to 150 m of water, a guess, said); a lake a dam (said). A track more than
   20 m over or under its ground is said.

**A country = its row in `rail_types.COUNTRIES`, its outline in `real_tables.COUNTRY_OUTLINES`** (rough, 5 – 20 km; near a border
it says "guess") and the names of who runs it, `RAIL_OWNERS`. Anywhere else: "plain".

## For 0906b

- `rails=True` and the country's choice are all the page needs; words: `summary`, `notes`, `left_out`.
- The map's question asks for the railway's points since this task: a place kept before has none – turnouts are then found by the
  lines alone, signals and platforms are missing. Fetch it again for them.
- **A level crossing needs a stamp of its own above the tracks** (0904f): now the street reaches the rails' top and the ballast
  goes through it.
- Trams lie in their street, the street is not cut open.

## For 0906c

- ProRail's tracks can go in as `lines`: `mapdata.Thing`s of the kind "rail" with their points in metres, turnouts as "rail_point".
  Everything after that is the same. What is better known there (a turnout's own angle) goes in as tags of the point:
  `railway:switch` (wye, three_way, single_slip, double_slip), `railway:turnout_side`, `railway:turnout_radius`.

## Measured (web machine, 4 cores, 26 Dec 2026, invented places; the whole place, not only its tracks)

- 1 km²: country line 5 tracks 2.5 s · station of twelve tracks 2.8 s · yard 18 tracks 3.0 s · port 8 tracks 1.9 s.
- 25 km² with 35 km of track: 5.7 s.
- The invented places lie 0.1 – 0.2 m from the map's lines on average, 3 m at most.

**Broken by an agent that did not write it** (`tests/test_nasty_rails.py`, `rail_faults.py`: ten nasty maps and more, 134
checks): 45 failed at first, all pass now. `rail_faults.faults(result, map)` says in words what is wrong with any result.

Pictures: `tasks/0906_page/a/`; the four places: `tools/make_test_rails.py`; little maps for tests: `tests/rail_maps.py`.

## Not there yet

Bridges and tunnels are open stretches, not drawn. A turntable's bridge has the app's own size. Two gauges in one track, and
tracks of several gauges joined, are drawn as separate tracks. A loop
that comes back to its own track at too sharp an angle for a turnout ends just before it. Ways the map draws sharper than any
train can go (a zigzag of 40 m bends) are drawn as near as a real line gets: up to 18 m off, said in `notes`.
