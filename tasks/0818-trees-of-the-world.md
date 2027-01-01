# 0818 – Trees and plants of the world (0818a – 0818d)

**Started by:** lead, 22 Dec 2026 (owner: "I want many types of trees for different environments around the world, is needed for the area generation from satellite data. and need to be well optimized and not all look the same.")
**Order:** 0814 merged → **0818a** → **0818b** ∥ **0818c** → **0818d**. Big woods seen from far: **0819**. One owner per file.

## Goal

Pick a place on earth and the right plants grow there. A port in Taiwan does not get Dutch oaks. No two trees side by side look like copies, and a scene stays quick.

## Today

- 0814 (on its branch, waits to merge) grows real plants from numbers: oak, birch, alder; spruce and Scots pine; hawthorn, dogwood, grey willow; six grass clumps. **All of them are Dutch.** Every plant comes from a few numbers per kind (`Tree`, `Bush`), so a new kind is mostly a new row plus a way of growing where the form differs.
- A painted layer names a kind (`core/scatter.KINDS`: broadleaf, conifer, bush …), never a shape. That stays: a region only decides **which shapes** a kind uses.
- **Triangles per shape** (counted by the lead on 0814's branch): near 72,000 – 148,000 for a tree, light 27,000 – 70,000, in the 3D view 16 – 26. Making one shape takes less than 0.1 s. Nothing lies between 27,000 and 26: that step is missing for trees far away in a render.
- **Memory:** about 1.7 GB per million single trees (study 0636, section 4).
- What makes an outdoors look poor is **sameness** (study 0799): one green, one size, one kind.

## Rules for every part

1. **Everything is grown by our own code.** No downloaded models, no pictures from others. Look at how a plant grows, with a source for each fact, and link it.
2. **Only what a scene uses is made**, on first use, and never saved in the project (as 0628 does).
3. **Cost, the same for a new kind as for 0814's:** near at most 100,000 triangles, light at most 30,000, **far at most 1,500**, view at most 40. Compare the outline and the colour at every switch.
4. **0628's test area and the Heavy line** before and after: at most 1.1 x 0814's render time; the 3D view not slower.
5. An older project keeps every plant's place and its Dutch set until the user picks a region.
6. Pictures for the owner's OK before queueing, with a machine or a person in the picture for the size.

---

# 0818a – The base: ways of growing, regions, variety, the missing far version (no button)

**Who:** worker · **Model:** Opus · effort High · **Status:** done (23 Dec, queued for the merge train) · **Branch:** claude/determined-johnson-1qa911
**Area:** new `core/plant_regions.py`, new package `core/plant_sets/` (one file per set), `core/plant_shapes.py`, `core/scatter.py` (additive), the shape and colour part of `blender/maker_scatter.py`, a maker for the region file in `tools/`, tests
**Not:** the Outdoor tab (0629c runs there; 0818d) · far woods as one surface (0819) · ground (0800)

1. **Ways of growing** the app cannot do yet, each a function of a few numbers: palm (one stem, a crown of fronds) · umbrella (stone pine, acacia) · column (cypress, poplar) · hanging (willow, eucalyptus) · layered cone (cedar) · thick trunk (baobab) · stems from one foot (bamboo, olive) · stilt roots (mangrove) · cactus and rosettes · dead and leafless.
2. **A region** = a list of kinds with their share, per layer kind, and per place: wood, row along a road, yard or town, dune or shore, wet ground. The mix of a wood differs from that of a street.
3. **Which region is this place?** From latitude and longitude, without the network. Make a small grid file (aim: under 1 MB) from **RESOLVE Ecoregions 2017** (846 ecoregions in 14 biomes and 8 realms). Google's and UNEP's catalogues name CC BY 4.0: **read the licence at the source first** and add the credit to `THIRD-PARTY-NOTICES.md`. Write down which ecoregion gives which region.
4. **What the map says wins over the region** (for 0636's R2): OpenStreetMap's `genus`, `species`, `leaf_type` and `leaf_cycle`; WorldCover's classes for mangrove, shrubs, wetland and moss. A function that takes these and gives a kind; an unknown name falls back to its leaf type, then to the region.
5. **How tall?** A tree height per point may be given (for example from ETH's 10 m canopy height map; read its licence, do not fetch it here). None: the region's own heights.
6. **Variety without memory:** few shapes, many looks. Per plant: size, slimness, lean, turn, mirrored or not, age, a colour of its own; per wood: patches where one kind rules. **Neighbours never share a shape.** Measure it: in 1,000 trees, how often the nearest neighbour is the same shape at nearly the same turn and size.
7. **The far version** (at most 1,500 triangles) and the switch by size in the picture, not by metres only.
8. Season: leave a place in the numbers for autumn and bare trees. Build nothing for it.
9. `tasks/0818/PLANT-API.md`: how to add a kind, what it may cost, with a picture.

**Done when:** [x] one test kind per way of growing, pictures near / light / far / view beside each other, owner's OK · [x] 40 places on earth with the region they should get, as a test (ports and coasts among them) · [x] the grid file, its maker and its credit · [x] costs of rule 3 and 4 in a table · [x] no leaf loose in the air (0814's test for every new way) · [x] an independent subagent tried odd numbers, poles, the date line and open sea · [x] the usual end, no version

# 0818b – Set 1: cold and temperate lands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (23 Dec, with 0818a on its branch) · **Area:** `core/plant_sets/cold.py`, `temperate.py`, their tests and pictures

| Region | At least |
| --- | --- |
| Northern forest (Norway, Canada, Siberia) | spruce, larch, Scots pine, birch, aspen, dwarf shrubs |
| Temperate Europe and North America | beech, lime, maple, ash, Lombardy poplar, weeping willow, Douglas fir, beside 0814's |
| North Sea coast and dunes | wind-bent pine, sea buckthorn, marram grass, reed |
| Mediterranean | stone pine, cypress, olive, holm oak, low scrub |
| East Asia, temperate | Japanese cedar, black pine, Japanese maple, ginkgo, bamboo |
| Mountain and tundra | dwarf pine, low willow, cushions, moss |

# 0818c – Set 2: warm, dry and tropical lands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start once 0818a is on `main` · **Area:** `core/plant_sets/dry.py`, `tropic.py`, their tests and pictures

| Region | At least |
| --- | --- |
| Tropical coast | coconut palm, mangrove on its roots in shallow water, casuarina, sea grape |
| Rain forest | tall tree with buttress roots, broad-crowned tree, fan palm, banana, tree fern |
| Monsoon Asia | rain tree, teak, giant bamboo, sugar palm |
| Savanna | umbrella acacia, baobab, tall dry grass |
| Desert and Gulf coast | date palm, tamarisk, ghaf, thorn bush; saguaro and agave for America |
| Australia | two eucalypts, wattle, spinifex |
| Prairie and steppe | few trees along water, long grass, sagebrush |

**Both sets, done when:** [ ] every kind checked against a source for height, crown, bark and leaf · [ ] at least 3 shapes per tree · [ ] per region one picture: a road or quay with 30 – 60 plants and a machine, at eye height, and one from a crane · [ ] owner's OK to the pictures · [ ] rule 3 per kind in a table · [ ] the usual end

# 0818d – In the app: Region

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** done (31 Dec, queued for the merge train) · **Branch:** claude/nice-sagan-f6d5ul · **Area:** `ops_maker_scatter.py`, the Plants step in `ui_maker_outdoor.py`, `core/functions/scene.py`, tour set, PC check, guide

One row **Region** above the plant layers: a list with a small picture each, and **From a place…** (a map link or coordinates, through `core/geo.read_place`). The region changes the look of all layers at once, Ctrl+Z takes it back, painted places stay. Under More: the kinds with their share. One new saved choice (`fields.json`). Tour stop, PC-check line, function entry, guide section with a picture per region. 0636's R5 calls the same function.

---

## Report – 0818a (each part adds its own section below)

**What there is now** (no button yet: 0818d). Hand-over note: `tasks/0818/PLANT-API.md`; facts + links: `LOOK.md`; which
ecoregion gives which region: `REGIONS.md`; pictures: `ways.jpg`, `regions.jpg`.

- **13 ways of growing** (`core/plant_ways.py`), each with a test kind: palm, umbrella, column, hanging, tiers, thick trunk,
  bamboo, several stems, stilt roots, cactus, rosette, dead tree, tall dry grass. A new kind = one row in a set file.
- **15 regions** from latitude / longitude without network (`core/plant_regions.py`; grid 0.84 MB, 847 ecoregions, 0.05°, made
  by `tools/make_plant_regions.py`; Ecoregions2017 © Resolve, CC BY 4.0, in the notices). The test holds 58 places. What a map
  says (OSM, WorldCover) goes before the region.
- **Variety:** a plant's shape, turn, size, width, age and mirror come from its place alone; no plant shares its shape with one
  beside it (1,000 trees: 0); in a thin wood a neighbour further off may have the same shape, at most 1 % also the same
  turn and size.
- **Far version** (≤ 1,500 triangles) and the switch by size in the picture. Rendered at the switch: as full 0.96 – 1.12 x, as
  bright 0.89 – 1.18 x the light one.
- Heights per point from outside (`maker_scatter.HEIGHTS`); a taller tree keeps its crown off pads and roads.
- An older project keeps every plant's place and its Dutch plants until a region is picked (golden test: places the same).
- Seasons: places kept free in the rows, nothing built.

**Measured** (4-core web machine, processor time, best of 3, old = 0814's code; alternating runs):

| | old | new | |
| --- | --- | --- | --- |
| Forest of 1,446 trees, 960 x 540 | 13.6 s | 13.3 s | 0.97 x |
| Forest of 3,754 trees | 12.8 s | 12.9 s | 1.01 x (single runs scatter by 15 %) |
| 0628's test area | 14.3 s | 13.6 s | 0.95 x |
| Camera move in the 3D view (1,446 trees), the plants' own share, median of 3 runs | 1.8 ms | 1.1 ms | |
| Peak memory, 1,446 trees | 1.11 GB | 1.23 GB | the far shapes |
| Making the test area's layers the first time | 3.6 s | 7.3 s | the shapes of the far version and more variants |

Not measured: a graphics card (only on the owner's PC); the Heavy line `heavy.plants` ran green on GitHub, its time was not compared.

**The independent tester** (one subagent, did not write the code) found 13 faults and 25 wrong regions; fixed with tests: palms
at the Bohai Sea, Lake Victoria counted as sea, crowns over a pad when heights are given, a saved project showing the wrong
plants after a mix changes, same shapes in a slanting row, numbers that crashed a way of growing. Left as they are:
Khartoum = savanna, Ushuaia = tundra, Bogotá and Quito = rainforest, Xiamen = East Asia (doubtful, `REGIONS.md`); Berbera
and Namibe = savanna (their ecoregion runs far inland).

**Left open:** 0814's spruce (147,533 near / 69,911 light), birch and pine (light) stay above the new limits, as merged · the
rainforest has no plants of its own yet (0818c) · where a region has no bushes or grass of its own the Dutch ones show (0818b, c).

**Owner's OK:** 23 Dec 2026, to the pictures of 0818a and 0818b together.

**GitHub runs:** three full runs for 0818a: the first red (four new saved fields not marked in `fields.json`: my omission), the
second red (one skipped test too many in a group: a test of mine), the third green. **Subagents:** one, the independent
tester above. **Model and effort:** Opus · High fitted (new geometry and a map of the world).

## Report – 0818b (done in 0818a's session and on its branch, after the owner's answer to 0818a's pictures)

The owner on 0818a's two pictures (22 Dec): "Improve and make more trees types for environments like norway and netherlands and
more." So set 1 was built before queueing. Pictures: `tasks/0818/kinds_b.jpg` (the kinds, two shapes each, with a person),
`regions_b_eye.jpg` and `regions_b_crane.jpg` (each region at eye height and from a crane); facts + links: `LOOK.md`; cost per
kind: `PLANT-API.md` section 3.

- **51 new kinds** (4 shapes each, grasses 6) in `core/plant_sets/cold.py` (16) and `temperate.py` (35): Norway – spruce, narrow
  spruce, larch, tall Scots pine, silver and mountain birch, aspen, rowan, juniper, bilberry, heather, dwarf birch, downy willow,
  dwarf pine, cushions, sedge; the Netherlands – beech, old oak, lime, maples, ash, elm, horse chestnut, plane, Lombardy poplar,
  white and pollard willow, cherry, Douglas fir, fir, hazel, elder, bramble; coast – wind-bent pine, wind-shorn oak, sea
  buckthorn, gorse, marram, reed; Mediterranean and Japan / China / Korea as the brief lists.
- **Better trees:** three new ways of growing (conifers with rings of branches, pollards, shrubs) and dense crowns without holes
  (`form="full"`). In these regions none of 0814's oak, birch, spruce and pine is used any more.
- Wood, road, yard, shore and wet ground each have their own mix; wind-bent trees all lean the same way.
- 0814's shapes are untouched: a project without a region looks as before.

**Measured** (4-core web machine, processor time; the same scene, Dutch set of 0814 → region "temperate"; two runs side by side):

| | 0814's set | new plants | |
| --- | --- | --- | --- |
| 0628's test area, 960 x 540, best of 3 | 14.9 s | 14.4 s | 0.97 x |
| Forest of 1,446 trees, best of 2 | 14.7 s | 15.9 s | 1.08 x |
| Camera move in the 3D view, 1,446 trees | 1.2 – 1.3 ms | 1.0 – 1.3 ms | median of 60, two runs; Norway 1.6 ms, one run |
| Peak memory, test area | 1.04 GB | 1.60 GB | more kinds at once |
| Making the plants the first time a region is picked | 5.6 s | 15.5 s | Norway 12.3 s; one run each |

Every kind rendered near, light and far at the size of the switch: as full 0.80 – 1.25 x, as bright 0.82 – 1.22 x (test).

**Left open:** the first pick of a region takes about 10 s more (0818d: show progress) and more memory · the owner's graphics card
is not measured · no independent tester for 0818b (rows on 0818a's tested base; the cost, loose-leaf, far and switch
tests run over every kind) · the source facts come from search results, not every page read in full · the shares of the kinds
are a judgement · warm, dry and tropical lands: 0818c.

**Done when, for 0818b** (the list under 0818c is for both sets): every kind has a source for its numbers, mostly read in search
results (above) · 4 shapes per tree · pictures per region at eye height and from a crane · owner's OK 23 Dec · cost per kind in
`PLANT-API.md` · 0818c's half stays open.

**GitHub runs:** one full run for the new kinds (51172318204, green, 168 jobs, 13.9 min) and one after `main` was merged in (290
commits, one conflict: `CLAUDE.md`, both sides' lines kept): 51194599420, green at the first attempt, 168 jobs, 35 min (GitHub was busy). It ran full, not as a catch-up.
**Subagents:** none. **Model and effort:** done at Opus · High in 0818a's session; Medium should do for 0818c, as the ways of
growing are there now.

## Report – 0818c (done; the owner's OK 30 Dec 2026)

Pictures: `tasks/0818/regions_c_eye.jpg` and `regions_c_crane.jpg` (eight regions, each with the test crane, a person, a road and a
pond; 33 – 42 trees and up to 19 bushes, the steppe few trees and many bushes), `kinds_c.jpg` (the new kinds, two shapes each).
Facts + links: `LOOK.md`; cost per kind: `PLANT-API.md` section 3; how the pictures and numbers are made: `region_pictures.py`,
`measure_regions.py`.

- **40 new kinds** (4 shapes each, grasses 6): `core/plant_sets/tropic.py` (22), `dry.py` (18). Every plant of the brief's table is
  there. Wood, road, yard, shore and wet ground have their own mix where they differ.
- **New ways to grow:** buttress roots, fan leaves, a green neck, a skirt of dead leaves, several stems from one foot.
- **A mangrove stands in up to 0.7 m of water** (`wades`); every other plant stays off the water as before.
- **A map's genus** with several plants (Acacia) gives the one of the region: a wattle in Australia, an umbrella in Africa.
- 0818b's stand-in mix for the steppe is replaced; the dry grass of 0818a has fewer, wider blades (speed).
- The loose-leaf test for palms was rewritten: it looked at a stalk's own pieces, now at every leaflet's foot; same 12 cm limit.

**Measured** (4-core web machine, processor time; Dutch set → region, in turns, 3 renders each, two programs side by side; median):
0628's test area: desert 1.05 x, tropical coast 1.03 x, rain forest 1.03 x, American desert 0.96 x, Australia 1.05 x; monsoon
1.03 x and steppe 1.01 x (second render of two); **savanna 1.15 x (single renders between 26 and 35 s against 26 – 28 s: over the
1.1 x of the brief, within a large spread)**. A forest of 909 trees: **rain forest about 1.3 x** (its trees are 30 m tall and fill
more of the picture), before the last changes monsoon 1.18 x, Australia 1.03 x, savanna 0.90 x, tropical coast 0.84 x. Camera
move with the forest 0.7 – 1.0 ms against 0.85 ms; in the test area 5.4 – 8.3 ms against 5.9 ms (one run, before the grass was made
lighter). 0628's Heavy line has no region: its plants are untouched. Memory and the owner's graphics card: not measured.

**Tests** (web machine): the plant tests 644 passed; scatter, terrain, water and 0814's plants 866 passed, 1 failed:
`test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` (its check `undo_core`). It fails the same way on `main`'s code
from before this task (8c7c08d66) on the same machine, so it is not from 0818c; the cause was not looked for. The `[full run]` on GitHub comes after the owner's OK.

### Round 2 (the owner's answer of 26 Dec 2026: "more realistic close up"; his OK 30 Dec)

**Built:** a close-up form, 0.5–5 m, for coconut palm, date palm, umbrella acacia, river red gum and kapok
(`core/plant_close.py`, its materials in `blender/plant_close.py`; a kind asks for one with `close={…}` in its row). Bark with real
depth in five patterns, leaf scars, cut leaf bases, forked roots that go under the ground, buttresses with folds, dead twigs,
folded and curled leaves with veins, each its own colour, 5 in 100 dry, light through them, fruit, fallen leaves that lie on the ground.
Sources: `LOOK.md`. How to give a kind one: `PLANT-API.md` section 5.

**It is not in the app yet:** no picture shows it until it is handed to 0918's switch (`tasks/0918/CLOSE-API.md`: `plant_ways.CLOSE`), after
the OK and once 0918 is on `main`. Today's near, light and far shapes are unchanged: all 904 (every plant, 2 shapes, 4 versions) bit for bit.

**Measured** (4-core web machine): triangles 360,000 (coconut), 550,000 (date), 591,000 (the other three) (limit 600,000; the near versions stay as they were); made in 0.3–1.4 s. Making and rendering one
1,600 px picture, today → new, the five kinds together, two programs side by side, one run each: from 2 m 1.4 x, 5 m 1.1 x, 15 m 1.2 x, sun
behind the leaves 1.3 x. Memory and the owner's graphics card: not measured. Pictures: `tasks/0818/close_*.jpg`.

**Tests:** `test_plant_close_0818.py` 37 passed (limit, same trunk and crown as the near version, leaves on their twigs, roots and leaves
on a slope, the same every time, words for what there is not); all plant tests 813 passed after merging `main`. 
Scatter, terrain and water: 772 passed, 1 failed: `test_terrain_save_breakers.py::test_real_undo_and_redo_in_a_real_blender`; the same
failure on `main` without this branch (b946f08c2, same machine), cause not looked for.

**What the Dutch and temperate sets need** (0814, 0818b; their kinds are as they were): a `close` row per broadleaf tree of the way `crown`
(bark, cell, leaf: birch needs a paper bark with black scars, plane and beech have `peel` and `smooth`); **new drawing** for needles
(firs, spruces, pines), lobed leaves (oak, maple – the forms now are blade, feather and hand), the Dutch set's own shapes (`dutch`),
pollards, shrubs and grass. **In this set** after the OK: the other trees and single-stem palms need a row; bamboo, several-stem palms and
bananas, saguaro, agave, shrubs and grasses need their drawing first.

**Open:** the acacia's leaflets (0.5–4 mm in life) are drawn as side leaves, not one by one: 600,000 triangles do not reach further.

### To `main` (30 Dec 2026)

Merged with `main` (2,879 commits, no clash). The red of run 51975550942: `test_compat_fields` (the new mesh attribute `fr_tone` was not
in the list of saved fields: listed, it is worked out, not saved) and `test_big_woods` (0819's stand-in for far trees covered 0.5 x of a date
palm and 0.4 x of a tree fern seen from above: `scatter_cells.crown` now makes such a flat, open crown wider and shallower, 0.7 x; the
coconut palm goes from 0.5 x to 0.7 x with it); suite 69 hung in the checkout's git fetch, nothing of the task. Tests here: 873 passed.
The terrain undo test that fails on this web machine: its Blender has no `manifold3d` (an error at the import); GitHub's has it.
One `[full run]`, 52787781176: green at the first try, 171 jobs, 43 minutes.

**Left for follow-up tasks (lead):** a) hand the five forms to 0918's switch once it is on `main` (`plant_ways.CLOSE`; until then no picture shows them);
b) close-up rows for the other trees of this set, his "after my OK the other kinds" – not done here, as the answer of 30 Dec asks to bring this to
`main`; c) the same for the Dutch and temperate sets (what they need: above). No version: the regions come into the app with 0818d.
**Model and effort:** Opus, as given; right for the shapes.

## Report – 0818d (done)

**What the owner has now** (Surroundings maker > Outdoor > 5 Plants and rocks):
- A row **Region: …** opens a list of the 15 regions, each with a small picture, plus **Dutch plants** (as before). Every
  layer changes at once, painted places stay, Ctrl+Z takes it back.
- **From a place…**: a map link or coordinates; no network. At sea more than 300 km from land it says so and changes nothing.
- With **More**: the picked layer's plants and their shares.
- PC check line `scene.plants_region`, tour stop `outdoor_region`, function entry, guide section with a picture per region,
  the guide's panel picture renewed.
- For 0636's R5: `ops_maker_scatter.region_from_place(context, lat, lon)`.

**Tested** (4-core web machine): the new tests (buttons; real Blender undo and redo), the real app (`maker_plants`, 13 checks),
the PC check line: first pick of a region 5.9 s (one run, processor). GitHub `[full run]` green. Not measured: the owner's graphics card.

**Differences from the brief:** the region is stored with the plants (0818a's field), no new field. The list is a small popup, not a
menu (a menu could not lay out the pictures). The mix under More is read-only. No lesson: the learning set has none for plants.

**Frozen lists written again** (on purpose): tour, PC check and function dumps; the two new windows in `test_client_view_frozen.py`
(neither works in the Client view).

**Left open:** the close-up forms of 0818c still wait for 0918's switch.

**GitHub runs:** two full runs: the first red in four test pieces (the frozen lists above and a decimal `order=` on the PC check
line, both mine), the second green. **Subagents:** none. **Model and effort:** Sonnet · Medium fitted.

