# 0904 – Railway tracks, with every kind of turnout, crossing and part (0904a – g, p)

**Started by:** owner, 25 Dec 2026 · **Order:** **p, a** now, side by side · b, c on a's note · d after b · the rest by the table
**Belongs together:** 0905 trains · 0906 the real railway of a real place · 0907 work on the track

## What the owner said

> "Want to add trains as well. And train tracks and all kinds of intersections and parts. And also generate from world generation from satellite data and 3D map. The generated tracks should be the same type and size as the real counterpart one. And trains can drive on them. And service trucks. And a train-track building train."

(Spelling put right by the lead.)

## Rules for every part of 0904 – 0907

1. **Real sizes from the source,** each number marked opened (link) / from a search / estimate, in the REF note of the group. Where no source says which type lies somewhere, the app takes the usual type of that country and use, and **says that it is a guess.**
2. **The Netherlands first,** then Germany, Belgium, France, United Kingdom, United States and one plain style. A country is one row of values (as `core/road_look.py`), never a fork in the code. A type is a row too: another rail or sleeper = a new row.
3. **Looks:** built by looking up real ones and mixing several; no make, name, railway company's colours or logo, no reference picture in the repository; links are fine. 0885's depth rule and levels of detail hold; the grey picture is on every page he gets.
4. **Made once, used thousands of times:** a sleeper, clip or bolt is one mesh; a kilometre of track may not make the 3D view slow. Measured on a 25,000-part project.
5. **Everything can be changed by hand afterwards,** also what came from a map. Saved are only the choices; shapes are made again. New saved fields in `fields.json`; settings in the feature's own module (`module_props`), never in `props.py`.
6. **Looks right, is no design tool:** no approval of a track, a bend or a speed. Said once in the guide.
7. Nothing in Python while playing or rendering.
8. What the owner can see brings guide, tooltip, tour stop, PC-check line and function entry; else `--no-version`. Notes on new modules go in `tasks/layout/<task>.md`.

| Part | What | Model · effort | Starts when | His OK |
| --- | --- | --- | --- | --- |
| **p** | Which real tracks, turnouts and trackside things there are | Opus · Medium | **now** | – |
| **a** | The core: line, height, cant, turnouts, the net. No Blender | Opus · High | **now** | drawn sheet |
| **b** | The look of plain track, proven on three | Opus · High | a's note, p's part 1 | **pictures** |
| **c** | Tracks on the Outdoor tab: draw, join, split | Opus · High | a's note; 0629e on `main` | – |
| **d** | Turnouts and crossings, all kinds, that move | Opus · High | his OK on b | **pictures + clip** |
| **e** | Level crossings, with barriers that close | Opus · Medium | c, d; 0629e on `main` | clip |
| **f** | Beside and above the track: overhead line, signals, platforms, fences … | Opus · High | his OK on b, p's part 3 | **pictures** |
| **g** | Bridges, dams, cuttings, tunnel mouths, workshop and port track | Opus · High | c | pictures |

---

# 0904p – Which real tracks there are

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec 2026) · **Area:** `tasks/0904/REF-track.md` only (findings, `[skip ci]` pushes to `main`)

**Push part by part; b waits for part 1, d for part 2, f for part 3.**

1. **Plain track:** rail profiles as measured outlines (54E1, 60E1, the older Dutch and German ones, UK, US, grooved tram rail, crane rail) with head, foot, height, weight a metre · gauges, and where on the rail the gauge is measured · sleepers (timber, concrete in one and two pieces, steel, slab track): sizes, spacing, how they look new and old · fastenings and pads · joints: welded, bolted, insulated, expansion · ballast: stone size, shoulder, slope, depth, new and dirty · distance between tracks · rail leaning inwards. **Which one lies where:** main line, side line, yard, port, tram, metro, industry, by country and age.
2. **Turnouts and crossings:** for each usual angle: radius, length, place of blades, frog, check rails, long sleepers, machine, heater, lantern · left, right, curved, wye, three-way · diamond crossing, single and double slip · crossover and scissors · tram turnouts, embedded track, gauntlet track, two gauges in one track · derailer, buffer stops, turntable, traverser. **How the blades move:** way, time.
3. **Beside and above:** overhead line (masts, arms, wire heights, zigzag, tension weights, section points) for 1,500 V, 15 kV and 25 kV, third rail · signals and boards by country, in general words · platforms: heights, distance to the track · level crossings: surface, barriers, lights, times · balises, cabinets, cable troughs, kilometre posts, fences, noise walls.
4. **Bends:** smallest radii, transition curves, cant and its largest value, slopes, by use and speed; the space a train needs (gauge outline) on straight track and in a bend.
5. **What open map data says and does not say** about a track (for 0906): OpenStreetMap's keys (gauge, electrified, voltage, service, speed, track class, sleepers, rails, switches, signals, crossings) and how often they are filled in; ProRail's open data for the Netherlands (tracks, turnouts, crossings, posts of the overhead line, …): which layers, which fields, does any layer name the rail or sleeper type, the licence read at its own page, how it is asked for; the same in short for Germany and Belgium. Is there an aerial photo sharp enough to tell timber from concrete sleepers, and may it be used so?
6. What one sees most in the Netherlands, in ports (Rotterdam, Vlissingen) and at factories; what is missing above; what is too rare.

**Not:** designs, code, pictures in the repository, data of a real place.

**Report (25 Dec 2026).** All six parts are in `tasks/0904/REF-track.md`. Documents only, no test run.
- **The find for 0906:** ProRail's open data (CC BY 4.0, no key) gives for the Netherlands the true bends, transition curves, cant, slopes, every turnout with its angle, posts and beams of the overhead line, signals, platforms, crossings and fences. The counts in the note are our own from it (7,291 turnouts: 62 % are 1:9 with R 195). Belgium has open totals per sleeper, rail and fastening kind.
- **The rail profile stands in no open data;** OpenStreetMap has hardly any sleeper kinds either: both stay a guess by country and use (table in part 1).
- **Sleeper kind in NL:** one public ProRail layer has it for nearly every track, but **without a licence text, a copy of January 2022, in no catalogue**. Ask before building on it (address in part 5).
- **Aerial photo:** shows single sleepers and their spacing; timber and concrete looked almost the same on the three places looked at. No proof either way.
- **Estimates:** sizes of machines, levers, cabinets, signals, boards, lamps, tram parts and most US values, all marked E. **A picture should be laid beside a real photo before his OK in 0904b, d and f.**
- **Not read:** the drawings of the clearance outline (its half widths are E), the German open data's terms, ProRail's own rules for signals and turnouts, how well OpenStreetMap is filled in the Netherlands alone (server too busy).
- **Model:** Opus, Medium: right. The session was long (many pages and data layers).
- **For the lead:** 1. the owner (or you) mails ProRail about the sleeper layer; with a yes, 0906d is not needed for NL. 2. 0906c takes bends and cant as given, no fitting. 3. Rail bridges are in no task of 0904. 4. Slab panels, walking path and "how often used" (rust, weeds) fit 0904b. 5. Leave the rare turnouts (part 6.5) to the end of 0904d.

# 0904a – The core

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec 2026) · **Starts from:** `main`
**Area:** new `core/rail_line.py`, `core/rail_net.py`, `core/rail_points.py`, `core/rail_types.py` (tables; filled from p as it comes, till then the usual values, marked), tests, **`tasks/0904/RAIL-API.md` early on `main`** (`[skip ci]`). Reads `tasks/0629/ROADS-API.md`, `tasks/0627/TERRAIN-API.md`, `tasks/0846/CORE-API.md`; changes nothing there

1. **A track line is straights, true arcs and transition curves between them** – not the roads' free spline: a rail bend has one radius. From clicked points, from given radii, or **fitted to a map's points** (which stand up to a few metres off and make corners): the simplest line within a given distance, the same every time.
2. **Height and lean:** slopes with rounded changes, cant that grows along the transition, by speed and use or by hand. Asked at any metre: place, direction, bend, slope, lean, both rail heads.
3. **Turnouts and crossings from a table row:** straight and branch line, blades (with their place at 0 – 100 % set), frog, check rails, lengths of the long sleepers; on a bent track too. Each kind of p's part 2 has its row or is named as "later".
4. **The net:** tracks joined at turnouts, crossings, buffers, turntables. Ways through it: from here to there with each turnout's position; a place on it moves on by metres, also through a turnout from its rear and backwards. Two tracks beside each other keep their distance in a bend.
5. **What fits:** a bend too tight for its use, a slope too steep, a turnout that has no room, tracks too close: said in words with the place and the number, never blocked.
6. **Its bed as a terrain stamp:** dam or cutting with slopes, ballast on top, gravel painted, plants kept off; `areas()` in small boxes along the line, or a town's ground gets slow (0863a).
7. **Settings as one text** that opens again the same; 10 km with 60 turnouts worked out within 2 s on the web machine.

**Independent tester (yes, a solver):** S-bends without a straight, a loop, a turnout in a canted bend, a double slip driven all four ways, a line fitted to a noisy map, 1,000 random nets, a jump into the middle.
**Done when:** tests · the note · a drawn sheet for the owner: plain bends, each kind of turnout and crossing, a small yard with ten tracks. No version.

**Report (26 Dec 2026).** The core is there: seven files `core/rail_*.py`, no Blender, nothing to see in the app yet. How to use it:
`tasks/0904/RAIL-API.md` (on `main`). Modules: `tasks/layout/0904a.md`. **The drawn sheet for the owner:**
`tasks/0904_page/a/1_bends.png`, `2_turnouts.png`, `3_yard.png`.
- **All seven points of the brief.** Kinds without a row, named "later": gauntlet track, two gauges parting, expansion joints, moving frogs.
- **Measured on the 4-core web machine:** a net with two main tracks of ~9 km and 60 turnouts, ~27 km of track in all, is worked
  out in 1.0 s (asked: 10 km in 2 s), its turnouts' parts 0.65 s, its sleepers 0.13 s. Five parallel tracks of 20 km: 0.5 s. A
  line from a map's points: 1 – 1.5 s per km, so it belongs in the background; it can be stopped.
- **Tests:** 207 in `tests/test_rail_*.py` (~33 s), 73 of them by the **independent tester** (a subagent that did not write the code).
  35 of its 73 failed at first. Real faults, all put right: a ring where it begins (turnouts, loops, heights) · a loop too close to its
  main track was not said · the ground differed after save and open when a bank reached less far · a wall ahead of a track's end ·
  plain circles not found in a map · the lean jumped between two touching bends and at a joint · a parallel that runs the other way
  leaned to the wrong side · a turntable's tracks at two heights · damaged settings gave a traceback · heights over the ground
  that were then complained about. **One of its tests I changed:** ahead of a track's end it also measured the last metre of the
  user's own cliff, which the bed leaves alone.
- **Found by my own random nets after that:** no crossover fitted between tram tracks 3 m apart; two tracks side by side got
  different heights over the ground, so the link between them was too steep. Both put right, each with a test.
- **One line in a shared file:** `core/terrain.py`, `STAMP_MODULES` gets "rails".
- **Open:** the gauge does not widen in tight bends and parallel tracks do not move apart there · in the middle of a crossover or
  scissors crossing some long sleepers lie over each other (0904b draws one of two) · a turntable's pit, and a level crossing's own
  stamp (0904f / e) · a yard off a main track that climbs is said to be too steep: it is · three tram turnouts in a scissors 3 m apart overlap, said.
- **Not mine, please look:** `tests/test_terrain_save_breakers.py::test_real_undo_and_redo_in_a_real_blender` fails on the web machine,
  on `main` too (the small pieces of the grounds after undo and in a render).
- **Runs:** two full ones, no lane run (the tests of the area run here in half a minute). The first: one red test, the kinds `fr_main` / `fr_side`
  had the prefix of the app's saved fields, now `france_…`. The second: one piece stopped at 15 minutes on a slow runner while
  `test_parts_kinds.py` (not this task's) ran, that piece run again: green.
- **Model:** Opus, High: right; the geometry and the tester's list needed it. Two sessions' worth of work: splitting the map fit off
  would have been better.

# 0904b – The look of plain track, proven on three

**Who:** worker · **Model:** Opus · effort High · **Status:** done (26 Dec), pictures wait for his OK · **Area:** new `core/rail_shapes.py`, `blender/rails.py`, `blender/rail_looks.py`

**Three:** a main line on concrete sleepers · an old yard track on timber, weeds and oil in the ballast · track in a port's paving with grooved rails. Rails with the true outline, worn bright on top and rusty at the sides, clips, pads, joints, welds; **ballast as real stones near the camera**, as a surface further away, with the change unseen; sleepers not all alike and not quite straight. New, used, old by 0848's words. All rows of `rail_types` work, not only the three.
**Levels** for 1 m to 5 km; near the ground it must hold in a film at eye height beside the rail. Measured: 1 km and 25 km, view and render, beside a 25,000-part project.
**Page for his OK** `tasks/0904_page/b/`, a clip along the rail included: stones and sleepers may not shimmer.

**Report (26 Dec 2026).** Built; the pictures and the ride wait for his OK: `tasks/0904_page/b/index.html`. How the next tasks use it:
`tasks/0904/LOOK-API.md`. Nothing to see in the app yet (0904c makes the page), so no version, guide, tour stop or PC-check line.

- **Drawn:** all 28 kinds of `rail_types`, not only the three. Rails with the outline of their row (their steel weighs what the table says, within
  8 %; the smallest within 13 %), bright on top as much as they are used, rust, welds, bolted joints with plates and a gap; sleepers in six
  versions that lie less straight with age; fastenings; real stones laid down on the bed, none in a rail or a sleeper; paving
  in slabs or asphalt with the groove left open; dirt, oil, weeds. No picture files: everything is numbers.
- **Levels:** real stones to 115 m, clips to 26 m, sleepers to 130 m, then boxes and a plain surface. The same picture with all levels pushed
  2.6 times further away differs by 1.6 % on average; by eye I saw no difference.
- **Measured** (4-core web machine, no graphics card, beside 25,000 objects; without track → 1 km → 25 km): the view's update when a part
  moves 72 → 77 → 73 ms, when the camera moves 73 → 76 → 83 ms; a tiny render 2.5 → 2.7 → 3.8 s; laying the track 1.9 / 3.9 s; the stones 4 s once a
  session; memory 1.8 → 2.3 → 2.9 GB; a changed look 0.05 / 1.2 s. Drawing the view with a software screen: no difference beyond the noise.
- **The ride:** 5 s at 1.5 m, 800 × 450, 32 samples. Looked at frame by frame in the distance: stones and sleepers stay where they are.
- **Saved:** the net's text and the looks that differ from the usual ones; a project with three tracks is under 1.4 MB.
- **Undo:** two rounds of 160 random steps (put, change, remove, undo, redo, brush) in the real Blender without a fault.
- **Changed in 0904a's files:** the ground lies 18 mm under the rails' tops beside a paved track (was 5) and is dug out under its middle, or
  grass came up through old paving.
- **Not there:** in a turnout only the long sleepers; both tracks' rails run through each other there (0904d). No turntable bridge. The 3D web page says
  "the railway tracks" stay behind.
- **Not done:** no real photo was laid beside the pictures (0904p asked for that); he judges by eye. No independent tester: the brief asked for none.
- **Model:** Opus, High: right.
- **Runs:** two full runs. The first planned a full run by itself (the branch adds lines to shared files); one piece hung in GitHub's
  checkout. The second, on the finished code, had two pieces hang the same way before any test; each time only those pieces were run again.
  Only this task's own two new test files were added to the recorded times: recording that whole run made the plan 184 jobs, over the limit.
- **His page** is also at https://claude.ai/artifact/F9kQNtNZZRzoqu89a8939h (only he can open it).

# 0904c – Tracks on the Outdoor tab

**Who:** worker · **Model:** Opus · effort High · **Status:** done 30 Dec · **Area:** new `blender/maker_rails.py`, `ops_maker_rails.py`, `ui_maker_rails.py`, `maker_rails_view.py`

Draw a track with clicks as a road (0629c): kind, one or more tracks side by side, points dragged, added, deleted with no button first; the bend's radius shown and typed. A track ended on another one makes a **turnout** that fits (the nearest usual angle), drawn across it a **crossing**; "Yard…" lays a ladder of n tracks. Also on a hall's floor, a quay and the user's own model. Problems of a's point 5 as words at the place. Terrain, plants, roads and buildings give way as they do for a road.

**Owner, 28 Dec, on 0904b:** "I'm not that knowledgeable in this area. But I want all the different options." → All 28 kinds are offered, **by what they are for first** (main line, branch line, yard, port, tram in a street, crane rail, workshop, narrow gauge …), a picture and one plain sentence each; the technical name and
each single part under More.

**Report (30 Dec).** Step 10 Railway tracks of the Outdoor tab. How to call it from a later task: `tasks/0904/DRAW-API.md`; notes `tasks/layout/0904c.md`.

- **What it does:** a track drawn with clicks (the real track lies there after the second one); begun or ended on another one: the turnout with the nearest usual
  angle; on an end: it goes on; across: a crossing; the first point again: a ring; one or more side by side. **Yard…**: a click on the track, a click for side and
  length. Points dragged, put in, deleted (X) with no button first; radius beside each bend, radius and height typed; cut in two, cut loose, remove.
- **Choices:** 12 uses first (main line, high-speed, side line, yard, port, factory, tram, metro, mountain, rack, broad gauge, crane), then its kinds with a picture and
  one sentence, the country's usual one first. 34 kinds: `rail_types` had grown from 28. Under More: age, stones, dirt, weeds and what it is made of (shown, not changed one by one).
- **On his own model:** on a deck, quay or hall floor the track lies on it and the ground stays. It does not go along with a joint.
- **What gives way:** terrain and plants (they come back when the track goes), roads (cut beside the stones; a tram lies in the paving), buildings (they say on what they would stand).
- **Problems** stand red at the place with their reason, and at the bottom of the page with a button that goes there.
- **Measured** (4-core web machine, no graphics card; 1.7 km of track with a yard; without → with 25,000 parts): the light form while dragging 20 → 23 – 33 ms; letting go
  0.56 → 0.79 s; one more track 0.3 → 0.5 s, the first of a new kind 2 s. How it feels in the view on his PC is not measured.
- **Tested:** 49 + 17 new tests; the other rail tests (687 with them), road and building tests; a click test in the real app (23 checks, 1920 x 1080); the PC-check line; the tour stop.
- **Not there:** no level crossing (0904e), no bridge: a road over a track on a high dam climbs the dam, a track fills a pond or river in (0904g); a yard ends without buffer stops
  to see (0904f2); turnouts still show plain rails (0904d). No single part (rail, sleeper) of a kind can be changed alone.
- **No independent tester:** the brief asked for none; the second AI's review comes after the merge.
- **Model:** Opus, High: right. **Runs:** three full runs. 1: red through this task – the PC-check line's `order=` had a decimal, which the tools that read the lists do not follow
  (use a whole number; it had been red on the web machine too and was overlooked), and `test_idprops` took `_SHAPE["line"] = np…` for an ID property. `main` merged for 2:
  there Blender crashed while Windows p12 installed it ("Failed to replace function free in module ucrtbase.dll"; green on the re-run), and real-app `loops` was red
  twice (10 / 12). Not chance: `ui_test_panel` left "knows Ctrl+click" in the user's settings, so a hint line was gone and `loops`, now packed behind it, dragged 47 px beside
  the value. `panel` puts the setting back now (`--only panel,loops` shows it). 3: with that, green.
- **Queued with `--as-merged`:** the check named `fr_format` in `fields.json` as lost in the merge of `main`. Nothing was: `compat_fields.py --record` added
  `blender/open_check_run.py` (a file of `main`'s that its list did not name yet) to the key's files. No field and no key is missing, no kind changed.

# 0904d – Turnouts and crossings, all kinds, that move

**Who:** worker · **Model:** Opus · effort High · **Status:** done, his OK 30 Dec · **Area:** new `core/rail_points_shapes.py`, `blender/rail_points.py`

Every kind of p's part 2 in b's look: tapered blades that lie against the rail, frog, check rails, long sleepers, rods, machine with its cover, hand lever with its weight, lantern, heaters. **They move:** one joint a turnout (0 – 100 %), a step on the time line, set by itself for a train's way (0905e). Turntable and traverser turn and slide with what stands on them. **Pictures and a clip for his OK:** a scissors crossover and a double slip from close by, blades going over.

**Lead, 28 Dec – can start from `main` (his OK on 0904b is there):** read `tasks/0904/RAIL-API.md`, `LOOK-API.md`, `REF-track.md` part 2. He wants **all** kinds, and does not know the names: every kind gets a plain name, one sentence "what it is for" and a picture, for 0904c's page. Tracks cannot be drawn in the app yet (0904c): make shapes, joints and
the step's core with a scene of 0904a's; the button comes with 0904c. Hand-over note `tasks/0904/POINTS-API.md`. Beside you runs 0904f (masts over turnouts are his).

**Report (28 Dec 2026).** Built; the pictures and the clip wait for his OK: `tasks/0904_page/d/index.html`. How the next tasks use it:
`tasks/0904/POINTS-API.md`. Nothing to see in the app yet (0904c makes the page), so no version, guide, tour stop or PC-check line.

- **Kinds:** 16, each with a plain name, a sentence what it is for and a picture (`core/rail_kinds.py`): turnout, fast turnout (its point moves too), wye, three-way,
  crossover, scissors crossover, crossing, single and double slip, tram turnout, two tracks slid into each other, turntable, traverser, derailer, expansion joint,
  buffer stop (six sorts). They stand for all rows of `rail_types.POINTS`. **Left out:** a turnout where two gauges part (very rare; `RT.LATER`).
- **Drawn:** blades that lie against the rail, frogs, check rails, plates, long sleepers, rods in a hollow of the stones, machine, hand lever with its weight, lantern, heating;
  stones between it all; the street's paving with its grooves; the pit of a turntable, also dug in the terrain.
- **They move:** a value from 0 to 1 per drive (a turntable an angle, a traverser metres), keyed on the time line, or one of the app's own joints (0 – 100 %), or
  set by itself for a train's trip (`ride_keys`, from 0905's drive). No Python while it plays or renders. What stands on a bridge moves with it.
- **Tested:** a calculated wheel rolls over every kind, straight and bent, both ways: no flange touches, no gap is too wide; a blade set wrong is noticed. No sleeper in
  another, every thing a closed body, the choices, the joint, keys, undo and loading. Eight rounds, 1,000 random steps with undo, in the real Blender: no fault, no crash. (One earlier round, on the unfinished code, stopped once in `set_points` with "no tracks" while things still stood there; it never came back and its cause was not found.)
- **Measured** (4-core web machine, no graphics card, beside 25,000 objects): one turnout 0.2 s, a scissors crossover 1 s, a net with 68 turnouts and crossings on 18 km
  27 s, once (11 s of it the drawing; it was over 100 s before `Line.locate` was made quicker). A frame when one ordinary part moves 71 – 84 ms, one turnout going over 92 ms, 60 of them 94 ms.
- **Changed in others' files:** 0904a's `rail_types`, `rail_points`, `rail_net` (moving frog, expansion joint, gauntlet track), `rail_bed` (pit, ground under paving), `rail_line` (`locate`
  quicker, the same numbers); 0904b's `rail_track`, `rails.py`.
- **Not there:** a big net is laid again as a whole after every change of one turnout (11 s for 68; 0904c will notice it while drawing). Small dents in the stones where a turnout begins.
- **Not done:** no photo of a real turnout was laid beside the pictures; he judges by eye. No independent tester: the brief asked for none.
- **Model:** Opus, High: right.
- **Runs:** two full runs. The first had one red test, `test_rail_shapes`: it counted the sleepers that lie in a turnout's stones as missing; the test was wrong, not the drawing. The second (8fa0bb32a, with that test corrected) is green; its piece 67 hung while it fetched the code and was run once more alone.
- **His page** is also at https://claude.ai/artifact/64jv8W2VHtHT8oSLphNrWN (only he can open it).

**Report, 30 Dec 2026 – his OK ("Good, now or later more variations for different areas of the world": 0904h), and what was mended after it.**

- **Two trains in a row** (second AI, 0976e): keys were worked out per train, so the second train's took the first one's away and the blades moved under it. Now all trains of
  the film go into one call (`ride_keys(scene, trips)`, `core/rail_meet.py`); two trains at one place at the same time are said in words. **0905e2 must call it that way**: `POINTS-API.md`.
- **Found with it:** a turntable turned the short way with a hard start while the train on it turned the long way softly – up to half a turn apart. Now they turn as one.
- **In the app since 0904c:** `main` merged, and its example looked at. **Mended there:** beside a dam the edge of a turnout's stones hung in the air (up to 0.64 m, worst
  under the point machine); now it runs into the ground. A test measures it.
- **No button sets a turnout yet:** the page has only the row that picks which turnout it is. Setting it, moving it on the time line, and lever, lantern or buffer stop are
  there for the other tasks to call (`POINTS-API.md`), not for him to click. A brief for that is the lead's; the guide says "comes with a later update".
- **Measured** (4-core web machine, the example: 6 tracks, 1.7 km, 4 turnouts): letting go of a dragged track 1.1 – 1.4 s (0904c measured 0.8 s with the plain turnouts), first drawing 4.3 s.
- **Tested here:** the rail tests, the page's 23 clicks in the real app, the PC-check line, guide and function list. The app's example picture in the guide is new.
- **For 0904h's page** (second AI, 0992m, on the pictures): the four slips and crossovers from straight above at one scale; light on the drive-side blade; hand lever and rod in one picture;
  the grooves of a square crossing and a tram turnout from close by; buffer stops also from behind.
- **With 0904g (bridges, tunnels, walls) on one track:** its finished, green branch is merged in here (it is ahead in the queue; both changed how a track is drawn). Looked at together: a
  turnout's stones hung out under the deck, and on open timbers they floated. Now they stay in the trough, in the tunnel and behind the wall, and a steel bridge gets a deck with stones where
  a turnout lies on it, with a sentence that says so (`rail_works.Site.stones`). Tested for every kind of bridge, tunnel and wall. **Queued only when 0904g is on `main`.**
- **Runs:** five full runs. The third (52791880474), the merge with the mends: 170 of 171 jobs green at once, no test red; piece 45 ran into its 19 minutes three times over
  `test_train_frame.py`, which takes as long without this task. The fourth (52816651677), with that test cut and 0904g in it, was green (piece r42 once more alone: a slow machine).
  While it waited for 0904g, 1027 landed the same cut in seven files: a conflict in the test. `main`'s way is taken, this task's own files `test_train_drawn_1 … 4`
  and their recorded times are gone on purpose (queued with `--as-merged` for that; 1027's seven files check all 83 sorts); hence the fifth, on the merge.
  The fifth (52866346042, 56c380e4ce) is green; its piece r45 once more alone: the render-server test found the server still tidying up, here 25 of 25.
  0904g landed with 0.2.741; no conflict with `main`.

# 0904e – Level crossings

**Who:** worker · **Model:** Opus · effort Medium · **Status:** waits for c, d, and 0629e on `main`

Road over track makes one by itself: the road's height meets the rails without a step, panels (rubber, concrete, timber) with the gap for the wheels, barriers half or whole, lights that blink, bell mast, signs, fence, by country; foot and farm crossings plain. **It closes for a train on the way** (0905e) with its real times, and opens again; vehicles of the drive tool stop when asked to. Clip for his OK.

# 0904f – Beside and above the track

**Who:** worker · **Model:** Opus · effort High · **Status:** part 1 done, his OK 30 Dec; the masts in more detail and part 2 are 0904f2 below

1. **Overhead line** by itself along a track: masts at their real distances, arms for straight and bend, contact wire at its height in its zigzag, carrying wire with its sag and droppers, tension weights, over turnouts and through stations on portals; third rail. **A pantograph can touch the wire at any metre** (a number for 0905e).
2. Signals that change, boards, balises, cabinets, cable troughs, kilometre posts · platforms with edge, tactile strip, shelter, lamps, stairs · buffer stops, fences, noise walls. Placed by themselves by use, each moved or removed with a click.

**Lead, 28 Dec – can start from `main` (his OK on 0904b is there):** new files only; read `RAIL-API.md`, `LOOK-API.md`, `REF-track.md` part 3, and `core/rail_drive.py`'s way of asking for the wire (`tasks/0905/DRIVE-API.md`). f1 first; when the session grows long, stop after f1 and name f2 as its own task. He wants all options and
does not know the names: a plain name, one sentence and a picture for each, for 0904c's page; the buttons come with 0904c. Hand-over note `tasks/0904/BESIDE-API.md`. Beside you runs 0904d. Pictures for his OK, then "WAITING FOR YOU:".

**Report (28 Dec 2026).** Part 1 is built: overhead line and third rail. **His OK: 30 Dec** ("The masts could probably get some more details": point 1 of 0904f2). Pictures and clip: `tasks/0904_page/f/index.html`
(online: https://claude.ai/artifact/T1ajSAJpJLqbEuDc9ccjKJ). How the next tasks use it: `tasks/0904/BESIDE-API.md`. Nothing to see in the app yet (0904c makes the buttons): no version, guide, tour or PC-check line.

- **Drawn:** 11 kinds of overhead line (NL three, DE, BE, FR, GB, US, two for trams, a plain one) and 2 third rails, each with a plain name and a
  sentence for 0904c's page. The country and the track's use pick the usual one. Gates or posts with arms, closer together in bends; zigzag; a
  carrying wire with sag and droppers; the ends with wheel and weights every 1.4 km; own wires at turnouts; over many tracks a wide gate or
  wires across; zinc, green or grey, new to old.
- **A train can touch the wire at any metre:** height, sideways place and slope from the core, 25,000 metres asked in 8.7 ms (0905e).
- **By hand:** a post is moved, taken away or added, a track gets another kind or none; the rest follows. Only these choices are saved.
- **Measured** (4-core web machine, no graphics card, beside 25,000 parts; 1 km / 25 km): putting the line 0.66 / 1.17 s; the view's update 91 → 63 /
  62.7 → 62.1 ms, so no slowdown (the first pair is noise, not a gain); a post moved 0.02 / 0.71 s; memory +36 / +53 MB.
- **Tested:** 192 own tests; 1,200 nets of tracks made by chance: no crash, no post inside another. About 10 of the 1,200 keep something small: two posts
  too near or a wire 0.55 – 0.66 m off the middle (both said in words as a problem), twice a height step of 7 – 8 cm (not said). Undo: 320 random
  steps (put, change, move, take away, undo, redo) in the real Blender without a fault.
- **For 0904d:** in a turnout the ballast of both tracks (0904b) lies in one plane and renders black. For these pictures only, `scene.py` lowers the second
  bed by 4 mm; the app itself is unchanged. The new turnouts must not have two beds at one height.
- **Changed in 0904b's `rails.py`:** it tells who follows the tracks (`FOLLOW`, `READY`), and gives its weathering per key.
- **Not done:** no real photo was laid beside the pictures; he judges by eye. Many sizes are estimates, marked in the rows. The 3D web page says the line
  stays behind. No independent tester: the brief asked for none.
- **Model:** Opus, High: right for the solver. **Runs:** two full runs: 1a70e586e, green at once; 1e7968953 (after the merge of `main`): one red
  piece, `lessoni` ("side panel closed: Show me still does the step", the known random one; 40/40 on the web machine), green on the re-run of that piece.
- **Merged with `main` on 30 Dec** (0904c, the tracks' page, was new): the line now goes along into a terrain made after the tracks; tested with the page's own
  drawing, dragging, yard and removing, and looked at on its example. The picture test had leaned on the start look (0855a changed it) and has its own sky now.
- **The second AI on the clip** (`tasks/0904f/CLIP-2nd.md`): the contact holds; the wires jump where the clip starts again. That is the loop of a
  4-second clip, not the line; the clip stays as he saw it.

# 0904f2 – Masts in more detail, signals, platforms, buffer stops, fences

**Who:** worker · **Model:** Opus · effort High · **Status:** built, the pictures wait for his OK (31 Dec) · **Area:** new files beside `core/rail_wire*.py` and `blender/rail_beside.py`

**1. The masts first** (owner, 30 Dec, on 0904f's pictures: "The masts could probably get some more details."): what a real mast has and ours lacks, by
kind and country, near the camera only – for example bolts and plates at the joints, stiffeners, clamps of the arms, an earthing wire down to the rail, number
and warning plates, a footing with grout, weathering where water runs. Shapes in `core/rail_beside_shapes.py` (two levels, `@part`). Sources first
(`REF-track.md` part 3), estimates marked; the far level and the times beside 25,000 parts stay as they are.

**2. The rest:** 0904f's part 2, for a session of its own. **Read:** `tasks/0904/BESIDE-API.md` (its way of standing along the tracks, `rails.FOLLOW`), `RAIL-API.md`, `LOOK-API.md`,
`REF-track.md` part 3. Point 2 of 0904f above says what: signals that change, boards, balises, cabinets, cable troughs, kilometre posts · platforms with
edge, tactile strip, shelter, lamps, stairs · buffer stops, fences, noise walls. Placed by themselves by use, each moved or removed with a click. For every
thing a plain name, one sentence and a picture; no makes, no logos. A platform and a post of the overhead line may not stand in each other. Measured beside
25,000 parts. No buttons (0904c), no version. Page for his OK `tasks/0904_page/f2/`, then "WAITING FOR YOU:".

**Report (31 Dec 2026).** Built; the pictures wait for his OK: `tasks/0904_page/f2/index.html`, private page for him: https://claude.ai/artifact/FouqQDjfnGysKoUKcb6MN1. How to call it: `tasks/0904/BESIDE-API.md`; sizes and sources:
`tasks/0904/REF-track.md` 3.6. No button in the app yet (0904c's page): no version, guide, tour or PC-check line.

- **Masts:** a third, nearest level (to about 14 m): concrete block with grout, base plate, double nuts, stiffeners, earth strap to the rail; number plate, warning sign, bird guard; clamps and bands of
  arms and beams, insulators with sheds; weights with guide and guard, wheel with its rope; switch with rod and box; the old lattice mast with angles, bars and rivets; a tram mast with foot and door. Rust runs down below what
  rusts. From farther away the shapes are the old ones.
- **Beside the track:** signals of six countries and a low one, speed and kilometre boards, track beacons, cabinets, equipment house, cable troughs, end boards · platforms (NL, DE, BE, FR, GB, US, metro, tram, between two
  tracks) with edge line, ribbed strip, lamps, shelter, benches, bins, signs, stairs, slopes, railing · four fences, five noise walls. The app puts down what a track's use asks for; each thing moved, added or taken away by a call that takes a click's place.
- **Signals change** by frames that lie with the lamp; nothing runs in Python in a film. `by_trains` makes them from trains' rides (tried in numbers, no train is drawn yet: 0905e).
- **A platform and a mast** cannot stand in each other: the masts move away, also those a user drags there. Tried on 265 nets of tracks made by chance: 3 of the first 80 failed (a mast between two tracks, one behind a buffer); after the repair none. In a terrain the ground under a platform is made level.
- **Buffer stops** are 0904d's; this task adds the board and lamp behind them.
- **Measured** (4-core web machine, no graphics card, beside 25,000 parts): `tasks/0904_page/f2/numbers.txt`. One change in the view 54 → 59 ms (1 km), 57 → 62 ms (25 km) with everything there; a film's frame 62 ms. Drawing the masts and
  wires the first time takes longer than before: 1.7 → 2.1 s and 2.8 → 4.1 s (more pieces to make once); all the rest 2.2 / 5.1 s; a signal moved 0.3 / 1.8 s; memory +87 / +156 MB.
- **Tested here:** 108 tests of the things and their places, 252 of the overhead line, 24 in Blender, the older railway tests, the lists of saved fields and colours.
  Undo and redo of five steps in the real Blender: each state came back exactly.
- **Found with pictures or on the way, each with a test:** two faces in one plane drawn black (a door frame; 1,280 rivets that lay double), the bars behind a board through its number, a cap of 2 m on a post, lamps so bright that they lost their colour.
- **Not done:** no photo could be laid beside the pictures (the sites with photos cannot be reached from here); many sizes are estimates, marked in 3.6. The arms of BE, FR, GB, US have no close picture. No signal gantry, no roof over a
  whole platform, no footbridge; a platform between two tracks has slopes, no stairs. The number box under the Dutch signal is dark.
- **Open from the second AI on 0904f** (`tasks/1007`, not in this brief): number 18, a second "Add post" at the same place puts two posts there, **is repaired** (it was the same fault as a post dragged past the track's end). Not touched: choices of a deleted track go to a new one with its name (2, 16); a gap in
  given posts lets the carrying wire sag to the ground (9). 11–13 are 0904i's. A small follow-up for the lead.
- **Shared files changed:** `rail_bed.py` (level ground under a platform, one more part of the track's stamp), `rail_wire.py` (keeps out of platforms), `rail_wire_parts.py`, `rail_beside.py`, `rail_beside_looks.py`.
- **Model:** Opus · High was right (new shapes and a solver). No subagent. **Runs:** none yet; one `[full run]` after his OK, then the queue with `--no-version`.

# 0904g – Bridges, dams, tunnel mouths, workshop and port track

**Who:** worker · **Model:** Opus · effort High · **Status:** running (30 Dec), from 0904c's finished branch

Track over roads and water: steel girder, truss, concrete, with a lifting or turning one as "later" · dams and cuttings with drains and stairs · tunnel mouths (a tunnel: the train goes into the dark) · track in a hall with pit, wheel-set stands and doors on it · quay track under a port crane, crane rails · retaining walls.

**Design (worker, 30 Dec).** One new thing in the net: a **work** (`rail_net.Work`): a kind, the track it is on, from metre – to metre, and a few choices. The tracks
that run along beside it are found, so one bridge carries both. Saved is only that. Files: `core/rail_work_kinds.py` (rows: name, sentence, looks), `core/rail_works.py`
(where it lies, what is under it, the ground it needs, heights for tracks that follow the ground), `core/rail_work_mesh.py` + `rail_bridge_shapes.py` + `rail_tunnel_shapes.py` +
`rail_hall_shapes.py` (shapes), `blender/rail_works.py`, `rail_work_looks.py`, `ops_rail_works.py`, `ui_rail_works.py`. One line each in `rail_bed` (ground), `rail_track` (no stones on open
steel), `rail_draw` (works come along), `maker_rails`, `maker_roads.holes` (the ground's faces in a tunnel mouth). Not touched: anything of 0905e2 (`rail_drive`, `rail_pose`, `rail_ways` through the net).

**Report (30 Dec).** Built; the pictures wait for his OK: `tasks/0904_page/g/index.html`. How to call it: `tasks/0904/WORKS-API.md`; sizes and their sources: `tasks/0904/REF-track.md` part 7.

- **In the app:** Surroundings maker…, Outdoor, step 10, "Bridges, tunnels, walls and more": pick a picture, **Put it on a track**, click on the track. Nine kinds: concrete bridge,
  steel beam bridge, lattice bridge, tunnel, retaining walls, drains and stairs, inspection pit, wheelset stands, a port crane's rails. Ends dragged in the view; look, sides and distances on the
  page. **Doors where it enters the hall** on a picked track. A track too low over a road is lifted, with words; a bridge stays in its place when its track changes.
- **Brings along:** guide (two sections, three pictures), tour set and stop `rail_works`, PC-check line `scene.rail_works`, functions `scene.rail_works` and `scene.rail_hall`, 8 page fields (derived).
- **Tested here:** 56 tests of the shapes and places, 11 in Blender, the older railway tests, the real app 28 of 28 (click, drag an end, undo twice). A full run happened at the first push because the
  branch carries 0904c's shared files.
- **GitHub, first push** (run 52753294348, everything ran): two tests failed. `test_colour_inventory` – the new page had no row in the colour list, added. `test_library_keep::
  test_mine_has_the_two_folders` – not from this task: it reads a folder's "can be reached" before the helper thread has answered on a busy machine; passes alone (31 of 31). Not changed here.
- **GitHub, second push** (run 52757027591): two red. `docs/img/rail_bridge.png` was 275 kB, 250 are allowed – now 210. `queue.server` on Windows ("no permission to write there") is not from this
  task (the lead, 30 Dec). Then `main` merged, lists settled, one `[full run]`: 52787572362.
- **The page** has the owner's four lines at the top and at every part (`tasks/OWNER-PAGES.md`).
- **Found on the way, each with a test or a picture:** a river's bank cut the dam away beside the bridge (the bridge now reaches past it); two faces in one place rendered black at a tunnel's mouth.
- **Measured** (4-core test machine, no graphics card, 25,000 simple parts): `tasks/0904_page/g/numbers.txt`.
- **Not done, on purpose:** a bridge that lifts or turns; a road over a track; the port crane itself; the pit does not cut the user's own model. A bridge's end dragged back into a river's bank leaves
  the track in the air there. Most sizes are estimates.
- **Model:** Opus · High was right (new geometry). No subagent: the brief asks for none.

---

# 0904f2 – first point, new (owner, 30 Dec, on 0904f; the rest of the brief comes to `main` with 0904f)

"The masts could probably get some more details." Today's masts beside photos of the same kinds, from close by and from 20 m: foot with its concrete, base plate, bolts and earth strap; the lattice's or beam's real pieces with their welds; arm with tubes, clamps, insulators with sheds, ties, pulleys, weights with their guide and guard; number plate, warning sign, bird guard, switches with their rod; rust streaks, zinc, paint. Three levels as in 0885, so that 25 km cost what they cost today. These pictures come first on the page for his OK.

# 0904h – Turnouts, crossings and track as each part of the world has them

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – after 0904d is on `main` · **Area:** data files and pieces beside 0904b's and 0904d's; no new geometry core

Owner, 30 Dec, on 0904d: "now or later more variations for different areas of the world to make them fit in." The country on the page (0904c) decides what a turnout looks like: sleepers, rail foot and fastening, blades and their drive (box beside the track, lever with weight, hand wheel, in the sleeper), heating, signs and lamps at the blades, frog, guard rails, the stones, crossing surfaces. **Start:** Netherlands, Germany, France, United Kingdom, Scandinavia, North America, Japan, plus desert and heavy-haul lines; tram and port track where they differ. A country without its own takes its neighbour's and says so. Each row with its source; a guess says so. Angles and lengths of 0904d stay where no source says otherwise.
**Page for his OK** (`tasks/OWNER-PAGES.md`): the same turnout and the same crossing in all of them side by side, from 2 m and from 15 m. Then "WAITING FOR YOU:".

**Report (31 Dec 2026) – built, waits for the owner's OK on the pictures; no full run yet, not queued.** Page: `tasks/0904_page/h/index.html`. Online: https://claude.ai/artifact/CSskUxCHHzr6oVKZoLpQAu

- **Nine looks**, one row of values each (`core/rail_regions.py`): NL, DE, FR, GB, SE, US, JP, desert, heavy haul. The country decides long sleepers, fastening, machine, lever, sign, heating, cast frog and
  the check rail's height. Belgium takes NL's, Norway and Denmark Sweden's; the page says so under Country. Nothing new is saved in a project.
- **Eight new kinds of track** (42 in all), three rails, four sleepers, red stones, dark tarred and synthetic sleepers. Real places in SE, NO, DK and JP use them.
- **Changed on an approved look:** American wooden sleepers are dark. **Mended, 0904d's:** the hand lever lay 0.7 m from the track's middle and 0.6 m up, in the train's way;
  now its pin is at 2.20 m and it lies low (a test keeps all of it clear).
- **Not there:** hand wheel (no source); crossing surfaces are data only (0904e draws them); no frog without guard rails; no drifting sand; desert, GB lever, JP machine and sign are estimates.
  **Known fault, older than this task:** behind a buffer stop the bed ends in a pit with a dark edge.
- **Sources:** `REF-track.md` part 8. Two articles opened; the makers' and railways' sheets were refused by the network. Asked once to allow five sites; the environments service rejected the change.
- **Measured** (4-core web machine, core only): one turnout with its tracks 0.19 – 0.21 s in NL, US, GB, JP and heavy haul alike, 41,000 – 46,000 points. Not measured: beside 25,000 parts.
- **Tested here:** the rail, place, guide, function and saved-field tests; precheck. The function list's dump and `compat/fields.json` are written again (two titles; new items only). Not run: the page's clicks in the real app, the PC-check line, Windows (the `[full run]` after his OK).
- Opus · effort Medium was right. No subagents.

# 0904i – Railway bridges and tunnels of many kinds, with what stands on and round them

**Started by:** owner, 30 Dec 2026, on 0904g: "Looks ok, but these should also have a lot of different variations and objects that can spawn and look more realistic."
**Who:** worker · **Model:** Opus · effort High (new shapes) · **Status:** built, waits for his OK on the pictures (31 Dec) · **Area:** `core/rail_works.py`, `core/rail_tunnel_shapes.py`, new `core/rail_bridge_kinds/`, `core/rail_works_things.py`, `core/rail_wire*.py` only for point 1, tests, page `tasks/0904_page/i/`. Read `tasks/0904/WORKS-API.md`

1. **First what is wrong today** (`tasks/1007/g/REVIEW-2nd.md`): the overhead line goes through the tunnel's roof and its posts stand in the walls. In a tunnel the wire hangs low from the roof, or the tunnel is as high as its wire needs; on a truss it hangs from the truss. With the numbers of all kinds of wire, tested on a line of 3 km.
2. **At least 12 kinds of bridge and 8 of tunnel mouth** of the reading, each a file of its own that says for which spans, ages and countries it fits. One is proposed by itself from what it crosses; every one can be chosen.
3. **Built as they are built:** bearings, joints, stiffeners, rivets or welds by age, arch rings, wing walls, parapets, drains, inspection walks; what cannot carry its span is refused with a sentence.
4. **What stands there by itself, by number, Few · Usual · Many:** the list of the reading. Nothing in the train's way (the clearance of 0904a) and nothing in a road or river below.
5. **Age and care:** rust runs, soot at old mouths, moss, streaks, graffiti (invented, can be switched off), patched concrete, fresh paint.
6. The levels and limits of 0904g; a bridge of 200 m at Normal stays under them.
**Page for his OK** (`tasks/OWNER-PAGES.md`): each kind from eye height, the same track, and four put together with everything round them; from a passing train; a grey picture. Then "WAITING FOR YOU:"; one `[full run]`, report, queue.

**Design (worker, 31 Dec).** One file per kind (`core/rail_bridge_kinds/`, `core/rail_tunnel_kinds/`), found by themselves; the shared shapes in `rail_bridge_shapes.py`, `rail_bridge_truss.py`,
`rail_bridge_arches.py`. `rail_work_fits.py` proposes, `rail_works_things.py` puts what stands there, `rail_wire_fixed.py` keeps the wire out of roofs and walls. Five new saved choices per work, all
empty = as before. Notes: `tasks/layout/0904i.md`, `tasks/0904/WORKS-API.md` ("Since 0904i"), sources `tasks/0904/REF-track.md` part 9.

**Report (31 Dec), before his OK.** His page: https://claude.ai/artifact/Q8dyiw1rxKufwoAtTVE6oi (`tasks/0904_page/i/`). Branch `claude/kind-babbage-qirxht`.

- **Point 1:** in tunnels and on lattice bridges the wire hangs from above, posts stand on decks or brackets; every kind of line tried on 3 km with bridges and tunnels, over every bridge, into every mouth.
- **Points 2, 3:** 17 kinds of bridge, 8 mouths. "The one that fits" is the first choice on the page and says why; what cannot carry its distance is refused with a sentence. The seven faults named in
  `tasks/1024/g/REF.md` ("What cannot work as drawn") are mended; tracks at unequal heights get a deck with stones.
- **Points 4, 5:** Few · Usual · Many (more only adds); as the track, fresh, used, old; paint by others can be switched off.
- **Point 6, measured** (4-core test machine, no graphics card, 25,000 simple parts, bridge of 200 m): `tasks/0904_page/i/numbers.txt`. Moving a part stays under 0904g's 62 ms; a picture 2.7–2.8 s (2.7),
  memory 2.6 GB (2.5), putting the heaviest bridge 1.0 s (0.7). So **not under every one** of 0904g's numbers, whose bridge was 52 m; 0904g's own measurement run again on this code: 55 ms, 2.8 s, 2.5 GB,
  bridge 0.5 s, tunnel 0.8 s (0.6 s since only the materials in use are made).
- **Also mended:** the dam's slope lay on the street beside a bridge; the pictures of three PC-check lines about railways showed the test crane.
- **Brings along:** guide section and three pictures, tour stop `rail_work_kinds`, PC-check line and function `scene.rail_work_kinds`, `changes/0904i.md`.
- **Tested here:** the area's tests, the two PC-check lines, the real app 28 of 28. No GitHub run yet (`[skip ci]`); no test on Windows or a graphics card. `main` is not merged in yet; 0904f2 and 0904h touch
  `rail_wire.py`, `rail_wire_parts.py`, `rail_track.py`, the guide file and `fields.json` too.
- **Not done, on purpose:** the lift and swing bridge do not move and their wire has no gap; no strength is worked out; which distances fit and how often a thing stands there are estimates.
- **After his OK:** his remarks, `main` merged, one `[full run]`, this report finished, `merge_train.py --queue --task 0904i`.
- **Model:** Opus · High was right (new shapes). No subagent: the brief asks for none.
