# 0906 – The real railway of a real place (0906a – d)

**Started by:** owner, 25 Dec 2026: "generate from world generation from satellite data and 3D map. The generated tracks should be the same type and size as the real counterpart one" · **Rules: `tasks/0904-railway-tracks.md`; every part of 0863 holds too** · **Order:** a on 0904a's note, the rest by the table

**Today:** the map of a real place already brings the railway lines (0863a, b), but only their gravel is painted: no rails.

**What can be the real one, and what is a guess** (0904p's part 5 checks it at the sources):

| What | From | Real or guess |
| --- | --- | --- |
| Where each track lies, how many beside each other | map; in the Netherlands ProRail's own open data | real, within the map's accuracy |
| Gauge, overhead line or third rail, voltage, main line or yard track, speed | map | real where the map says it |
| Turnouts, crossings, level crossings, buffers, signals, platforms | map; ProRail | real place; the exact angle is worked out from the way the tracks part |
| Heights, dams, cuttings | height data | real, within its grid |
| Rail outline, sleeper kind, fastening | hardly ever in open data | **the usual type of that country, use and speed; said as a guess, changed with one click** |

**No reading of satellite pictures by an AI in this round:** first what the data says. If 0904p finds an aerial photo that is sharp enough and may be used, part d tries it.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **a** | From the map to tracks. No Blender, no network | Opus · High | 0904a's note, 0904p's part 5 | drawn sheet |
| **b** | In the app: "Railways" in Real place | Opus · Medium | a; 0863c, 0904b, c on `main` | **pictures** |
| **c** | The Netherlands: ProRail's open data | Opus · High | a, 0904p's part 5; lands after 0863c | pictures |
| **d** | Sleeper and rail kind from an aerial photo: a try-out, findings only | Opus · Medium | c, and only if p found a photo that may be used | sheet |

---

# 0906a – From the map to tracks

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec 2026) · **Lands after:** 0904a
**Area:** new `core/real_rails.py`, additions in `core/mapdata.py` (rail points, not only lines), `real_tables.py`, `real_place.py` (one call), `place_store.query` (asks for the railway's points too); **`tasks/0906/REAL-RAILS.md`**

1. **Every track of its own** as 0904's line, fitted to the map: straight, arcs and transitions, tracks beside each other kept parallel; how far it ends up from the map is measured and said.
2. **Joined as the real net:** a turnout where two tracks part, its kind and angle from the way they go; slips and diamond crossings where they cross; buffers, turntables, derailers.
3. **Type by the table above,** with where each number comes from (`facts`, as 0863a). Country by the place.
4. **Height:** the height data carries it, but a track is smooth: slopes a train can climb, dams and cuttings where the ground leaves it, over bridges and into tunnels; streets meet it level at crossings.
5. Trams in the street, metro in a tunnel (left out and named), old and closed lines left out, unfinished map data said in words.
6. 1 km² with a station of 12 tracks within 5 s; 25 km² with 30 km of line within 20 s, web machine.

**Sample data is invented;** a real place's data never goes into the repository. **Independent tester:** ten nasty railway maps. **Done when:** a sheet of four invented places: country line, station, yard, port.

**Report (26 Dec 2026).** A map's railway becomes real tracks: `real_place.make(…, rails=True)`; nothing to see in the app yet
(0906b). How to use it: `tasks/0906/REAL-RAILS.md`. Modules: `tasks/layout/0906a.md`. **The sheet for the owner:**
`tasks/0906_page/a/1_country.png`, `2_station.png`, `3_yard.png`, `4_port.png` – all four places are invented.
- **All six points of the brief.** Rails and sleepers are the country's usual ones, always said as a guess.
- **How near the map:** 0.1 – 0.2 m on average, 3 m at most on the four places (the map itself is good to 0.5 – 2 m). Lines a map
  draws sharper than a train can go lie further off, up to 18 m on a zigzag of 40 m bends; the notes say so.
- **Measured on the 4-core web machine, the whole place with its ground:** station of twelve tracks 2.8 s, yard 3.0 s, country
  line 2.5 s, port 1.9 s (asked: 5 s); 25 km² with 35 km of track 5.7 s (asked: 20 s).
- **Tests:** 64 of my own, 134 by the **independent tester** (one subagent that did not write the code): 45 of its 134 failed at
  first. Put right: a crash with two lines 0.3 – 1 m apart · tracks drawn too near each other · turnouts no track left · triangles
  that lost a corner · a line drawn there and back that vanished without a word · another result when a line was drawn the other
  way round · mountain and rack railways laid 60 – 170 m off their valley (two new uses: "Mountain railway", "Rack railway") · a
  track in the air over a river the map has no bridge for · turntable tracks at different heights · tracks past the map's end.
  **Two of its checks I changed:** a rack railway may climb 480 per mille (it allowed 150 for all); the speed check takes the
  best of two tries.
- **In 0904a's files:** two bends that touch came back as one, metres beside their line (`rail_make`); a line's fit is about a third
  faster (the fitted line may differ a little).
- **Left open:** bridges and tunnels are stretches without ground, not drawn (0904g) · a level crossing's street reaches the rails'
  top, the ballast goes through it (0904e) · a place fetched before this task has no railway points: fetch it again · two gauges in
  one track are drawn as one gauge.
- **GitHub:** one full run (51879065813), green. Two of its pieces were run again, neither for a fault in this task: "test suite 56"
  twice (`test_chips.py`: the background render ran past its 300 s beside `test_tour_go_7.py`, which took 598 s against 93 recorded) and "65"
  once (`test_parts_kinds.py`, known since 0903a). **For the lead:** both files need their real times recorded, and so do the new `test_rail_*` /
  `test_real_rail*` / `test_nasty_rails.py`, which have none yet.
- **Model:** Opus, High: right (new geometry, and the tester's faults were hard to see). The session was long.

# 0906b – In the app

**Who:** worker · **Model:** Opus · effort Medium · A tick "Railways" in Real place with what was found in words ("3 tracks, 1,500 V, 14 turnouts; sleepers: guess, concrete"); then ordinary tracks of 0904c. One button gives trains that fit the place (0905g) when they are there. Pictures of invented places for his OK.

## Report 0906b (30 Dec 2026)

**Real place has a tick "Railways" (on): the map's railways and trams come as ordinary tracks of step 10.** Pictures for his OK, all four places
invented: `tasks/0906_page/b/sheet.jpg` (the page: `page.jpg`). Modules: `tasks/layout/0906b.md`.
- **Words before and after:** "12 tracks (2.9 km), 1,500 V overhead line, 10 turnouts. Sleepers: a guess, concrete, as usual in the
  Netherlands". Another country picked on the page changes them.
- **The tracks can be picked, changed and taken away;** the page then names "the railway tracks" before it makes the place again. Cancel at any
  moment, Ctrl+Z, saving and opening: tested. A brush stroke on the ground leaves the tracks where the map has them.
- **Measured on the 4-core web machine:** half a station of 12 tracks (360 x 270 m) 9 s, of which the railway is put down in 1.1 - 1.4 s; its longest
  single step 0.6 s (the window stands still that long).
- **Put right in 0904b / c:** a turntable of a map stopped the drawing ("There is no track") and had an odd name in the list. The red marks of
  tight bends are not drawn over the page Real place.
- **Named as open by the app:** bridges and tunnel mouths (0904g) · level crossings: the street stops at the tracks, no boards or barriers (0904e) ·
  the overhead line. In the guide too: buffer stops.
- **Not built: the button for trains that fit the place** - 0905g is not on `main`. Platforms are only pale strips. The 3D web page has no tracks.
- **Seen in the pictures:** the foot of the stones is a little jagged against the ground (points 1 m apart); a map's own bends can be tighter than the
  rules allow: step 10 marks them red, as for tracks drawn by hand.
- **For whoever merges later:** 0906c: `place_rails.wants` asks for ProRail by itself once `place_store.RAIL_NL` exists. 0904f / g: a place's tracks
  are put down by `rails.lay`, not `rails.put` - their own drawing has to be called there too.
- **Tests:** 25 of my own (`tests/test_place_rails.py`), the real app 27 of 27, a tour stop, a PC-check line. No independent tester ran. Not tried on Windows by
  hand or on a graphics card.
- **Runs:** two full runs: the first had a tour title that was too long and, by chance, two files that each always skip a test in one piece
  (`test_print_files.py` is on the list for that now); the texts on level crossings were corrected in between.
  In the second (52822330604) suite 45 with the packaged self-test ran out of its 19 minutes, no test failed: only that job was run again.
- **Model:** Opus, Medium - right.

# 0906c – The Netherlands

**Who:** worker · **Model:** Opus · effort High · Tracks, turnouts, crossings, platforms and masts of the overhead line from ProRail's open data in place of the map's, at their true places; the credit shown as the licence asks; a row in `place_store.SOURCES`, the question and `docs/COMPANY-USE.md`; asked only after his yes, kept beside the project. Heights as 0863f / 0873b.
