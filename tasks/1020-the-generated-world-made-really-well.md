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

### 1020b – Along the street · core ready for the lead

Built on `task/1020b-along-the-street` from 0863c `f3de48ce5`, bringing in the brief from main. Last code commit `f469757b6`. Pushed only to this branch. No queue or change to the live task list.

- [Street API and wanted list](1020/STREET-API.md). Seeded rows of lamps and trees, bins, cabinets, bollards, signs and approach marks, bays, parked cars, work vans and skips. The planner uses fitted road geometry, local way tags and 1020p's weekday estimates. It reserves access, sight triangles, dropped kerbs, bus stops and supplied 0884b swept paths. Edits and deletions use lasting IDs. The caller retains the edits. No new models or looks.
- **Map limits.** Use the original map answers for tagged nodes. 0863c's parsed map drops stop and furniture nodes and its online query does not request all of them. A house with no door gets a guessed way out. Missing assets, including bus shelters, bicycle stands, road covers and street-name plates, have sizes and uses in the wanted list. A marked need is never drawn as another object.
- **Linux, four cores, Python 3.13.** The new test first failed at import. All 16 street tests passed. All 110 tests in `test_nasty_maps.py` passed with a local wrapper also planning each of the 60 places made, checking finite JSON and unique piece IDs. Task list and test group checks passed. In a separate copy with 1015a `eda81465c` and 1020d `332b755fc`, ran the planner after `place_fit.work_out` on all six invented maps. Village 474, port 703, industrial 671, river 194, coast 99 and farmland 17 pieces. Checked the data, no rendered views.
- **1 km² town.** Three fresh builds of `make_test_places.big("town", 1000)` with 1,150 buildings and 15.19 km of streets. Compared `real_place.make` from parsed data with that same build plus both planners. Street read the original bytes, land used the parsed map. Tested with separate copies of 1020c `bea4f2120` and 1020d `332b755fc`. Median times were 20.32 s for the base, 1.59 s for streets and 1.01 s for land. Combined ratios 1.128, 1.142 and 1.149, under 1.20. The town gave 2,882 street pieces but only one land piece. This measures planning on that town, not Blender or land-heavy scenes. All 16 tests passed again with 1020d present.
- **Next dependency.** 1015a is still awaiting approval on main at `4f2c449bb`. The maker call, Street things tick and Few · Usual · Many controls, guide, lane check of the app and one `[full run]` remain for that step. No full run requested. GitHub Actions results could not be read here under the Git-only repository connection. No Windows or GPU check.
- **Model.** Codex, GPT-6. The brief specified GPT-6.3 Astra · High. The session does not expose the exact picker variant or effort. High was appropriate for the geometry and the map exceptions. No subagents.
