# 1020 – The generated world, made really well

**Started by:** owner, 30 Dec 2026, about 17:00: "What about the normal world generation being made really well. But then also being able to have it be AI assisted." The second half is **1021**.
**Rule above all:** the world is whole **without AI**. What an AI would have to put right in every place is a fault of the generator and is mended here; 1021 is for what only an eye can see.
**Goes on from:** 0863 (Real place), 0860 (yards, quays), 0820 (halls), 1018 (houses), 0629 (roads), 0904 – 0906 (rails), 0818 (plants). Beside it run: 0863d (far land), 0863f (Netherlands), 0820c (many buildings), 1015a (bridges, quays, fences, gardens), 1018a, b, p.

| Part | What | Model · effort | Starts when |
| --- | --- | --- | --- |
| **p** | A whole place judged: twelve invented places, what gives each away, in order (findings only) | GPT-6.3 Astra · High | **now** |
| **a** | The world check: finds by itself what is wrong or looks generated, with place and view | GPT-6.3 Astra · High | **now**, from 0863c's finished branch |
| **b** | Along the street: lamps, signs, parked cars, bins, bicycles, stops, trees in rows, by class of street | GPT-6.3 Astra · High | **now**, core only; its line in the app after 1015a is on `main` |
| **c** | The land between: fields by crop, orchards, woods with an edge, parks, playgrounds, car parks, sports fields | GPT-6.3 Astra · High | **now**, core only; its line in the app after 1015a |
| **d** | Every country its own: markings, signs, lamps, poles, driving side, usual houses and fences by place and year | GPT-6.3 Astra · Medium | **now**, tables only |
| **e** | The ground: edges between grounds, wear where people and cars go, wet and dry | Opus · High | p's list, 1018b on `main`; brief later (lead) |
| **f** | Put together and measured: 1, 4 and 25 km², eye height to horizon | Opus · High | a – d, 0863d, f, 0820c, 1015a on `main`; brief later (lead) |

**For b, c and d:** they place only what the app **has**; what is missing goes on a list "wanted" with a size and a use. No new shapes, no new looks. New files only until their last step; the files that many change (`make_place.py`, `place_fit.py`, `real_place.py`, `ui_real_place.py`) get **one line each, at the end**, when 1015a is on `main`. They hand over plain data: kind, place, turn, size, why, `sure` (from the map) or `guess`.
**For all:** invented places only, never the data of a real one in the repository · the same number gives the same place · everything is an ordinary piece that can be changed, moved, deleted, and stays changed when the place is made again · a tester's "nasty maps" of 0863a must pass · 1 km² of town: all of b and c together at most 1.2 x the time.

---

# 1020p – A whole place judged (findings only)

**Who:** second AI · no code changed, no branch · **File:** `tasks/1020/REF-judged.md`, to `main` with `[skip ci]` early and again as it grows
Take `origin/claude/exciting-shannon-ssw60e` (0863c) with `claude/wizardly-hamilton-edl371` (1015a) in a detached copy.
1. **Make twelve invented places** with `tools/make_test_places.py` and 0863c's maker: Dutch village, terrace suburb, old town centre, port with quay, industrial area, farmland with ditches, river bend, coast with dunes, motorway junction, station, hills with wood, building site at a town's edge. From each ten fixed views: six at eye height in the street, two from 30 m, two from 150 m. Small pictures are enough.
2. **For each view: what gives it away in the first second,** then in ten. Beside links to photos of such places (links only). The same words for the same fault over all views, so that they can be counted.
3. **The list:** fault · in how many of 120 views · how much it spoils · which module makes it (file and line) · who mends it: runs already (task number), b, c, d, e, or new. Mended first = most seen, least work.
4. **Numbers of real places** for what is only felt today: things per 100 m of street by class, share of parked cars by hour, tree distance, how high kerbs and hedges are, how much of a yard is covered. Each with source or "guess".
5. What only an eye can see and a rule never will: that list goes to 1021.

# 1020a – The world check

**Who:** second AI · **Branch:** `task/1020a-world-check`, from 0863c's finished branch · **Area:** new `core/world_check.py`, `blender/world_check.py`, tests, `tasks/1020/CHECK-API.md`. Not in a panel yet: no version, no guide
A function that goes over a made place and gives a list: **what · where (point) · how bad · seen from (eye place and direction) · which piece (its lasting name) · what would mend it.** Nothing is changed. It is used by the tests, by 1020f, by the user ("Look over the place", later) and by the AI of 1021.
1. **Wrong:** something stands in a street, in water, in another thing, in the air, in the ground; a door without a way to it, a gate that leads nowhere, a road that ends in a wall, a step in a road, a tree through a roof, a wire through a house, two surfaces in one plane.
2. **Looks generated:** the same thing in the same pose within sight of itself; the same colour or roof in a row where the style does not say so; a straight empty edge over 40 m; a bare surface over 600 m²; everything at right angles; distances that are all the same; a wood without an edge.
3. **Empty:** at 100 points on streets chosen by number: what is seen within 10, 50 and 200 m, against 1020p's numbers when they are there, else your own marked as guess.
4. Each kind has a limit that can be set, a test place that has the fault and one like it that has not. **Few false ones count more than finding all:** on 0863a's six places at most 5 % false, looked at one by one.
5. 1 km² of town in under 10 s on the 4-core machine, beside 25,000 parts.

# 1020b – Along the street

**Who:** second AI · **Branch:** `task/1020b-along-the-street`, from 0863c's finished branch · **Area:** new `core/place_street.py`, `core/place_street_rules.json`, tests, `tasks/1020/STREET-API.md`
From a `Place` (streets with class, width, crossings, houses, stops of the map): lamp posts at their real distances and sides, signs and markings that belong (give way, stop, speed, parking, street names invented), parked cars in bays and at kerbs by hour and quarter, bins, bicycle stands, benches, stops with shelter, cabinets, bollards, manholes and drains, trees in rows with their guards, posters, a skip, a van at work now and then. **Nothing** in a doorway, a crossing's sight triangle, a drive, a swept way (0884b), a dropped kerb. What the map gives wins over the rule.
**Last step, when 1015a is on `main`:** the line in the maker, a tick "Street things" with Few · Usual · Many; then lane tests, one `[full run]`.

# 1020c – The land between

**Who:** second AI · **Branch:** `task/1020c-the-land-between`, from 0863c's finished branch · **Area:** new `core/place_land.py`, its rules file, tests, `tasks/1020/LAND-API.md`
From land use of the map: fields with a direction, tramlines and a headland, crops by country and month; meadow with fence, trough, gate and worn way; orchards and vineyards in rows; woods with shrubs and grass at the edge, rides, felled patches; heath, reed at water; parks with paths, benches and single large trees; playground, sports fields with lines and goals, allotments, cemetery, car parks with bays, lanes and trees, a school yard. Hedges, ditches and rows of trees between fields. Where the map says nothing, what lies round it decides, and it says "guess".
**Last step** as in b, a tick "Land in detail".

# 1020d – Every country its own

**Who:** second AI · **Branch:** `task/1020d-every-country-its-own` · **Area:** new `core/place_region.py` with data files `core/place_regions/<code>.json`, tests, `tasks/1020/REGION-API.md`
A place on the earth gives: driving side, road markings, sign family, lamp and pole kinds, power lines over ground or not, kerb, paving, usual fences and hedges, bins, bus stops, usual plants (0818's regions), house styles by year (names of 1018's styles; missing ones as "wanted"), rail kinds (0904c's countries). First: NL, BE, DE, DK, NO, SE, GB, IE, FR, ES, PT, IT, PL, US, JP, AU, and one plain default. Every line with its source or "guess". A country without a file takes its neighbour's and says so. b and c read it when it is there.

---

## Reports

### 1020c – The land between · 30 Dec 2026

**Core ready for the lead** on `task/1020c-the-land-between`, from 0863c `f3de48ce5` with the brief from main. [Land API](1020/LAND-API.md) covers the two inputs, editable records and missing pieces. Only this branch was pushed. No queue entry.

- The planner reads the original map alongside the made place. It plans seasonal fields and shared boundaries, grazing land, fruit and vine rows, woods, heath, banks, park and play areas, sports grounds, allotments, cemetery plots, parking and school yards. It flags inferred gaps and distinguishes mapped crops and bearings from guesses. Changes and deletions are reapplied by id.
- Existing assets only. The wanted list gives sizes and uses for troughs, benches, swings, goals, hoops, nets, grave markers, crops and vines. Ground paints stand in for crops and low shrubs for vines. No new shapes, looks or project fields.
- **284 distinct tests passed locally** across `test_place_land` (29), `test_map_to_pieces` (93), `test_nasty_maps`, `test_make_place` and `test_place_parts` (162 together). The planner ran on all ten nasty maps without changing saved data. Checked edits, slopes, holes, plant and paint ids, fence, marking and parking settings. The six invented places produced 365, 1, 61, 43, 38 and 279 records in village, port, industrial, river, coast and farmland order. Local checks of test groups, functions, compatibility, counts, task list and stamps passed.
- **1 km² town on four Linux cores** with 1,150 buildings and 71 roads. One `real_place.make` took 35.17 s. Adding the median of three paired runs of 1020b `f469757b6` and 1020c `f5237e7b1` gave 40.54 s, **1.153×** against the 1.2× limit. Used the same parsed map, NL, 1020d `332b755fc` available, other tests running. This town had 2,882 street pieces and just one land mask. The farmland plan alone took 1.26 s. Core timings exclude drawing.
- **Open for the lead.** 1015a still awaits approval on main (`ffa97c41b`). The shared maker lines, **Land in detail** tick, app checks, guide and What's new follow that dependency. One `[full run]` requested on `f5237e7b1`. Its verdict is unverified here because the Cloud environment permits Git transport only and no workflow reader is available.
- Second AI, Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. The exact picker label and effort were unavailable to verify. High was appropriate for the geometry and repeatability checks. No subagents.
