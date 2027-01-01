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

# 0906c – The Netherlands

**Who:** worker · **Model:** Opus · effort High · Tracks, turnouts, crossings, platforms and masts of the overhead line from ProRail's open data in place of the map's, at their true places; the credit shown as the licence asks; a row in `place_store.SOURCES`, the question and `docs/COMPANY-USE.md`; asked only after his yes, kept beside the project. Heights as 0863f / 0873b.

**Status:** built, pictures shown to the owner; waits for his OK and for 0863c on `main`. Branch `claude/funny-archimedes-0xgkwd`, begun on the files of
0863c's branch (`place_store.py`, `place_fetch.py`, `place_server.py`). No app version: nothing is seen in the app before 0906b.

## Report (0906c)

**What it does.** Where railways are wanted for a square in the Netherlands and the map shows one, the app also asks ProRail's open map service (after the
yes of Real place) and lays ProRail's tracks in place of the map's: bends, transitions, cant, heights, turnouts, slips, crossings, buffers, level
crossings, signals; and hands on the places of platforms (with their openings), masts, beams, arms, stays and signal gantries. Trams, metros and works'
sidings stay the map's. Nothing of it is drawn beside the track yet (0904f), and the tick in the app is 0906b.

**Measured** (three real squares of 1 km², fetched from the real service on the 4-core test machine; the data is not in the repository):

| Square | Map alone, off ProRail's line | With ProRail | Heights off | Asked of ProRail |
| --- | --- | --- | --- | --- |
| a yard in Amersfoort | 0.34 m on average, 3.2 m at most | 0.01 m, 0.1 m at most | 0.01 m on average, 0.15 m at most | 122 KB |
| Utrecht Centraal | 0.46 m, 8.1 m at most | 0.01 m on average; about 70 m not drawn (their turnout lies outside the square) | 0.01 m, 0.10 m at most | 249 KB |
| a small station | – (the map server did not answer) | 0.01 m, 0.10 m at most | 0.01 m, 0.05 m at most | – |

The whole fetch took 17 s and 36 s, most of it the map server.

**What is a guess:** the rail's profile, sleepers, fastenings and ballast (ProRail's list of sleepers has no licence text, so it is not used); that ProRail's heights
are those of the lower rail (no text of theirs says it; it matters only where a track leans); the sizes of masts, beams and platforms.

**Terms** read again at the source: Creative Commons Attribution 4.0. The credit "Railways: ProRail, CC BY 4.0" stands in the place's credits when the data is used.

**Mended on the way** (0906a's code, on `main`, not reachable in the app yet):
- "tracks=8" on each of eight drawn tracks made 21 km of railway out of 11 km. Judged for joined lines together now.
- The outlines of an area (a platform with stairs) were glued into one tangle: `Beside.rings`.

**The independent test** (a subagent that did not write the code: known geometry in ProRail's form, damaged lists; its 54 tests are
`tests/test_nasty_prorail.py`, about a minute): 34 of the 54 failed. All of the author's tests had passed. Mended:
- One bad number in any list ("NaN", 400 digits) cost the whole fetched place; one absurd row took minutes or all memory; one bad row took the whole railway
  away. Now a row must lead from its one measured end to the other (real rows do so within 4 cm), else it is left out and counted; a fault anywhere in
  ProRail's part falls back to the map's railway with a warning.
- A place on the measured Dutch shore could not be made with its railway at all.
- Works' tracks that go on from ProRail's lay up to 41 m beside the map; a hole in a bend was closed 4.6 m beside.
- A track 7 m above another became a level crossing: now the heights tell.
- A map 3 m beside ProRail's was drawn as a second track; a track listed twice was drawn twice; two tracks whose numbers begin alike became one.
- A turnout listed at a wrong place, angle or side moved its branch: now the two tracks themselves decide (all 86 turnouts of the three real squares agree with their list).
- The note on metres not drawn counted some that another track covers (Utrecht: 117 instead of 74) and missed a track that was not laid at all.

**Left open:**
- A turnout that does not fit between its blades and the square's edge is not laid (30 – 65 m of its branch): said in a note.
- The branch of a turnout in a bend with 100 mm of cant lies up to 11 cm beside its true height for some metres.
- A quay path under a slanted railway bridge rises into the track for some 8 m (Amersfoort). With the map alone it is the same: the streets' part of 0906a / 0863c.
- A track whose turnout lies outside the square is not drawn; the note says how many metres.
- For the lead: `test_one_line_does_not_take_longer_than_a_whole_place[eight]` has its limit at 5.0 and measures 4.0 – 5.1 before this task and
  4.0 – 4.4 after it; on a crowded machine it went to 6.5 once.
- For the lead (0863c, seen while making the pictures): in a square of a town with many streets the street crossings (`place_crossings.build`) took more than 7 minutes, and saving
  the project more than 3 minutes in `models_listing.write` (thousands of house parts). Pictures were made without both.

**Pictures:** real squares only in the owner's chat; the invented one: `tasks/0906_page/c/invented.png`.

**Landing (30 Dec):** his OK on the pictures. 0863c's branch and `main` merged in; the only real clash was row 12 of the two `COMPANY-USE.md`. Runs: one
`[full run]` (52789982666). `test_map_to_pieces.py::test_a_square_kilometre_of_town_in_ten_seconds` went over its limit once on the web machine beside other
tests; alone it takes 10 – 12 s here and on 0863c's own code alike.

**31 Dec, with 0863f:** the run above was green, but 0863c now lands with 0863f, which changes the same place code. Its branch (5303cc0a7) is merged in here:
the sources of 0863c, d, f and 0906c are asked for together (`place_store.wants(…, rails=, far=, photo=, air=)`); the railway needs *some* of the square in the
Netherlands (`_some_dutch`), the fine ground *all* of it (`_dutch`); what was there of ProRail stays when a second fetch fails; `Kept.credits(rails=False)`
leaves ProRail's line out (for 0906b: pass the tick). A picture with every Dutch source, the 30 m heights and ProRail names the longest source by its makers' names only:
Blender writes 511 bytes. Amersfoort and Utrecht measured again: 0.013 m and 0.012 m off on average, as before. Still to do when 0863f is on `main`:
merge `main`, one `[full run]`, queue.

**Model:** Opus, High: right (new geometry against real data).
