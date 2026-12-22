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

**Who:** worker · **Model:** Opus · effort High · **Status:** running (22 Dec) · **Branch:** claude/determined-johnson-1qa911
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

**Done when:** [ ] one test kind per way of growing, pictures near / light / far / view beside each other, owner's OK · [ ] 40 places on earth with the region they should get, as a test (ports and coasts among them) · [ ] the grid file, its maker and its credit · [ ] costs of rule 3 and 4 in a table · [ ] no leaf loose in the air (0814's test for every new way) · [ ] an independent subagent tried odd numbers, poles, the date line and open sea · [ ] the usual end, no version

# 0818b – Set 1: cold and temperate lands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0818a · **Area:** `core/plant_sets/cold.py`, `temperate.py`, their tests and pictures

| Region | At least |
| --- | --- |
| Northern forest (Norway, Canada, Siberia) | spruce, larch, Scots pine, birch, aspen, dwarf shrubs |
| Temperate Europe and North America | beech, lime, maple, ash, Lombardy poplar, weeping willow, Douglas fir, beside 0814's |
| North Sea coast and dunes | wind-bent pine, sea buckthorn, marram grass, reed |
| Mediterranean | stone pine, cypress, olive, holm oak, low scrub |
| East Asia, temperate | Japanese cedar, black pine, Japanese maple, ginkgo, bamboo |
| Mountain and tundra | dwarf pine, low willow, cushions, moss |

# 0818c – Set 2: warm, dry and tropical lands

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – waits: 0818a; beside 0818b · **Area:** `core/plant_sets/dry.py`, `tropic.py`, their tests and pictures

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

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – waits: 0818b, 0818c and 0629c · **Area:** `ops_maker_scatter.py`, the Plants step in `ui_maker_outdoor.py`, `core/functions/scene.py`, tour set, PC check, guide

One row **Region** above the plant layers: a list with a small picture each, and **From a place…** (a map link or coordinates, through `core/geo.read_place`). The region changes the look of all layers at once, Ctrl+Z takes it back, painted places stay. Under More: the kinds with their share. One new saved choice (`fields.json`). Tour stop, PC-check line, function entry, guide section with a picture per region. 0636's R5 calls the same function.

---

## Report – 0818a (each part adds its own section below)

_Not started._
