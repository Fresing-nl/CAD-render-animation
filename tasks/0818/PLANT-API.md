# Plants of the world – how to add a kind (hand-over note, task 0818a)

For 0818b, 0818c (new sets), 0818d (the Region row) and 0636 (an area from a map). Facts and links per plant: `LOOK.md`;
which ecoregion gives which region: `REGIONS.md`.

![Every way of growing: near, light, far and the 3D view, with a person of 1.75 m](ways.jpg)

## 1. Add a kind of plant = one row in a set file

A set = one file in `fresing_render/core/plant_sets/` (`cold.py`, `dry.py` …), found by its name – no list to edit.

```python
from . import Plant

PLANTS = (
    Plant("date_palm", "Date palm", "Phoenix dactylifera", "broadleaf", "palm", (12.0, 20.0),
          {"frond": 4.0, "sag": 0.25, "trunk": 0.22, "mat": "leaf_date"},      # only what differs from the way's numbers
          genera=("phoenix",), ground={"sand": 1.0}, source=("https://…",)),
)
MATS = {"leaf_date": ("leaf", (0.06, 0.10, 0.05), (0.13, 0.18, 0.09))}          # what it is, its dark, its pale colour
MIXES = {"desert": {"broadleaf": {"": {"date_palm": 0.5, "tamarisk": 0.5}, "yard": {"date_palm": 1.0}}}}
LIKE = {"washingtonia": "date_palm"}                                            # a genus drawn as one that has a shape
```

- **Never rename or remove an id**: a project may name it (`Layer.mix`).
- **`shapes`: at least 4** (0818b's and c's briefs say 3): from 4 on no two neighbours can share a shape.
- `tall` = the heights it is drawn at when no map says how tall; its numbers are for its own `height`.
- `ground` = on what it grows besides its layer kind's ground (a palm on sand); `steep` for slopes.
- `autumn`, `bare` are kept free for the seasons: nothing reads them yet.
- Colours are linear, as real leaves reflect. The words: `leaf`, `silver` (white below), `needle` (no light through), `grass`,
  `bark`, `birch`, `ring` (a palm's scars, a bamboo's joints), `skin` (cactus, agave).
- A region without conifers shows its broadleaf mix where conifers were painted (no spruces under palms).
- `MIXES` of a set take the place of `base.py`'s `STOPGAP_MIXES` for the same region and layer kind.
- `plant_sets.problems()` must stay empty: it names a missing colour, source or plant, and a shape that costs too much.

## 2. The ways of growing (`core/plant_ways.WAYS`)

`tree` · `palm` (`fan=True`: a fan palm) · `umbrella` · `column` · `hanging` · `tiers` · `thick` · `stems` · `culms` · `stilts` ·
`cactus` · `rosette` · `dead` · `blades`. Each is a row of numbers with a comment (`Crown`, `Palm`, `Culms`, `Cactus`,
`Rosette`, `Blades`); an unknown or impossible number is refused in words. Task 0818b added `whorls` (`Whorls`: a
conifer that keeps its trunk to the top – rings of branches, side twigs in a flat fan), `pollard` (`Pollard`: a head cut at 2 m
with long shoots) and `shrub` (`Shrub`: stems from one foot, leaves to the ground; low mats with `feet` 0.8 – 0.9), and for a
`Crown`: `form="full"` (dense, no holes – use it for a broadleaf tree), `wind` (bent; every one leans the same way in the
scene), `mat_b` + `part_b` (berries, flowers on a share of the twigs). Most trees are a `Crown`: height, radius,
where the crown starts, its form (round, flat, column, tiers), stems, roots, twigs, leaves. Leaves always sit on a twig.

**Task 0818c** added numbers to the ways, none of which changes a plant that does not use them. A `Crown`: `fins`, `fin_high`,
`fin_out` (buttress roots). A `Palm`: `fan` with `blade` (a fan palm's leaf, and which share of the frond it is), `shaft` +
`shaft_mat` (a royal palm's green neck), `skirt` + `skirt_long` (dead fronds that stay on the stem), `stems` + `spread` (several
from one foot: a banana), `far`. A thick trunk whose branches look too thin: raise `limb`. A plant's `wades` = how deep in water it
stands (the mangrove 0.7 m); 0 = water keeps it off, crown and all. When one genus has several plants (Acacia), a map's word gives
the one that grows in the region (`plant_regions._match`).

## 3. What a kind may cost

At most **100,000** triangles near, **30,000** light, **1,500** far, **40** in the 3D view. The leaves fill up what the wood
leaves over (`AIM`), so a `Crown` or `Culms` stays inside by itself. The largest of 4 shapes, seconds per near shape:

| Plant | Way | Near | Light | Far | View | s |
| --- | --- | --- | --- | --- | --- | --- |
| Coconut palm | palm | 10,404 | 3,338 | 1,385 | 28 | 0.02 |
| Umbrella acacia | umbrella | 88,196 | 27,899 | 1,440 | 26 | 0.17 |
| Italian cypress | column | 88,037 | 27,598 | 1,410 | 26 | 0.14 |
| Weeping willow | hanging | 86,273 | 27,716 | 1,430 | 26 | 0.07 |
| Cedar of Lebanon | tiers | 88,522 | 27,682 | 1,338 | 30 | 0.21 |
| Baobab | thick | 58,310 | 23,300 | 1,447 | 30 | 0.06 |
| Moso bamboo | culms | 68,264 | 27,662 | 1,396 | 38 | 0.04 |
| Olive | stems | 88,143 | 27,736 | 1,400 | 26 | 0.15 |
| Red mangrove | stilts | 66,680 | 26,914 | 1,370 | 38 | 0.10 |
| Saguaro | cactus | 22,680 | 6,300 | 385 | 36 | 0.01 |
| Century plant | rosette | 1,904 | 816 | 816 | 28 | 0.01 |
| Dead tree | dead | 7,538 | 2,538 | 654 | 36 | 0.04 |
| Tall dry grass | blades | 240 | 78 | 30 | 24 | 0.00 |
| Oak | 0814 | 80,351 | 29,851 | 1,394 | 26 | 0.19 |
| Birch | 0814 | 78,351 | 36,392 | 1,400 | 26 | 0.18 |
| Alder | 0814 | 72,661 | 27,238 | 1,480 | 26 | 0.11 |
| Spruce | 0814 | 147,533 | 69,911 | 1,480 | 16 | 0.08 |
| Scots pine | 0814 | 92,270 | 46,316 | 1,398 | 26 | 0.08 |
| Hawthorn | 0814 | 58,366 | 8,459 | 1,002 | 20 | 0.04 |
| Dogwood | 0814 | 35,925 | 5,379 | 1,020 | 20 | 0.03 |
| Grey willow | 0814 | 56,274 | 8,118 | 1,026 | 20 | 0.04 |
| Meadow grass | 0814 | 94 | 36 | 30 | 24 | 0.00 |

**Task 0818b** (`cold.py`, `temperate.py`):

| Plant | Way | Near | Light | Far | View | s |
| --- | --- | --- | --- | --- | --- | --- |
| Norway spruce | whorls | 88,202 | 27,826 | 1,414 | 34 | 0.10 |
| Narrow northern spruce | whorls | 87,994 | 27,704 | 1,418 | 34 | 0.05 |
| Larch | whorls | 71,334 | 27,546 | 1,422 | 34 | 0.04 |
| Scots pine, tall | tree | 88,086 | 27,599 | 1,370 | 26 | 0.09 |
| Silver birch | hanging | 75,481 | 27,768 | 1,430 | 26 | 0.08 |
| Mountain birch | stems | 85,129 | 27,553 | 1,370 | 26 | 0.07 |
| Aspen | tree | 88,069 | 27,983 | 1,346 | 26 | 0.10 |
| Rowan | tree | 84,168 | 27,514 | 1,360 | 26 | 0.08 |
| Juniper | shrub | 60,016 | 13,775 | 1,006 | 20 | 0.04 |
| Bilberry | shrub | 60,203 | 13,600 | 1,004 | 20 | 0.06 |
| Heather | shrub | 59,980 | 15,873 | 1,016 | 20 | 0.06 |
| Dwarf birch | shrub | 60,332 | 9,578 | 1,014 | 20 | 0.05 |
| Downy willow | shrub | 60,058 | 8,889 | 1,056 | 20 | 0.04 |
| Dwarf mountain pine | shrub | 59,994 | 14,433 | 1,046 | 20 | 0.04 |
| Cushions and moss | shrub | 60,067 | 15,397 | 1,064 | 20 | 0.05 |
| Sedge and hair grass | blades | 160 | 66 | 30 | 24 | 0.00 |
| Beech | tree | 88,151 | 27,659 | 1,428 | 26 | 0.13 |
| Old oak | tree | 88,278 | 27,543 | 1,408 | 26 | 0.09 |
| Lime (linden) | tree | 88,166 | 27,722 | 1,448 | 26 | 0.13 |
| Norway maple | tree | 86,552 | 27,519 | 1,424 | 26 | 0.13 |
| Purple Norway maple | tree | 84,723 | 27,621 | 1,366 | 26 | 0.08 |
| Ash | tree | 88,234 | 27,594 | 1,358 | 26 | 0.11 |
| Dutch elm | tree | 88,118 | 27,668 | 1,422 | 26 | 0.10 |
| Horse chestnut | tree | 83,013 | 27,572 | 1,374 | 26 | 0.13 |
| London plane | tree | 80,424 | 27,449 | 1,458 | 26 | 0.10 |
| Lombardy poplar | column | 88,370 | 27,636 | 1,362 | 26 | 0.23 |
| White willow | tree | 88,149 | 27,514 | 1,374 | 26 | 0.14 |
| Pollard willow (knotwilg) | pollard | 72,076 | 27,684 | 1,451 | 26 | 0.03 |
| Cherry | tree | 85,856 | 27,678 | 1,396 | 26 | 0.07 |
| Douglas fir | whorls | 88,200 | 27,564 | 1,404 | 34 | 0.04 |
| Fir | whorls | 88,182 | 27,672 | 1,392 | 34 | 0.05 |
| Hazel | shrub | 49,758 | 7,406 | 1,004 | 20 | 0.03 |
| Elder | shrub | 44,472 | 6,807 | 1,024 | 20 | 0.03 |
| Bramble | shrub | 58,395 | 8,472 | 1,032 | 20 | 0.04 |
| Wind-bent pine | tree | 88,081 | 27,492 | 1,362 | 26 | 0.06 |
| Wind-shorn dune oak | stems | 86,266 | 27,602 | 1,414 | 26 | 0.07 |
| Sea buckthorn | shrub | 59,122 | 10,721 | 1,120 | 20 | 0.04 |
| Gorse | shrub | 57,361 | 12,834 | 1,038 | 20 | 0.04 |
| Marram grass | blades | 200 | 72 | 30 | 24 | 0.00 |
| Reed | blades | 150 | 30 | 30 | 24 | 0.00 |
| Stone pine | umbrella | 88,126 | 27,639 | 1,400 | 26 | 0.13 |
| Aleppo pine | tree | 88,246 | 27,612 | 1,338 | 26 | 0.09 |
| Holm oak | tree | 88,176 | 27,663 | 1,382 | 26 | 0.11 |
| Mastic (maquis scrub) | shrub | 59,922 | 10,679 | 984 | 20 | 0.04 |
| Lavender and rosemary | shrub | 47,260 | 10,711 | 1,042 | 20 | 0.03 |
| Japanese cedar (sugi) | whorls | 88,362 | 27,774 | 1,350 | 34 | 0.04 |
| Japanese black pine | tiers | 88,103 | 27,533 | 1,400 | 30 | 0.07 |
| Japanese maple | stems | 88,075 | 27,510 | 1,388 | 26 | 0.10 |
| Ginkgo | tree | 88,048 | 27,848 | 1,444 | 26 | 0.07 |
| Camphor tree | tree | 88,073 | 27,559 | 1,360 | 26 | 0.12 |
| Azalea | shrub | 57,764 | 12,213 | 1,008 | 20 | 0.05 |

**Task 0818c** (`tropic.py`, `dry.py`):

| Plant | Way | Near | Light | Far | View | s |
| --- | --- | --- | --- | --- | --- | --- |
| Royal palm | palm | 7,904 | 2,408 | 1,331 | 28 | 0.03 |
| Casuarina (beach she-oak) | tree | 86,990 | 27,672 | 1,392 | 26 | 0.06 |
| Sea grape | stems | 59,954 | 25,047 | 1,368 | 26 | 0.06 |
| Sea almond | tiers | 88,043 | 27,684 | 1,416 | 30 | 0.08 |
| Beach naupaka | shrub | 60,270 | 9,544 | 1,044 | 20 | 0.04 |
| Bougainvillea | shrub | 53,289 | 10,172 | 1,000 | 20 | 0.05 |
| Hibiscus | shrub | 58,892 | 8,942 | 1,032 | 20 | 0.06 |
| Cogon grass | blades | 94 | 30 | 30 | 24 | 0.00 |
| Kapok tree | tree | 88,185 | 27,733 | 1,394 | 26 | 0.14 |
| Meranti | tree | 88,144 | 27,596 | 1,384 | 26 | 0.09 |
| Fig tree (banyan) | tree | 88,102 | 27,646 | 1,414 | 26 | 0.10 |
| Forest fan palm | palm | 6,068 | 1,716 | 1,385 | 28 | 0.01 |
| Banana | palm | 8,676 | 3,024 | 1,295 | 28 | 0.01 |
| Tree fern | palm | 7,212 | 2,256 | 1,385 | 28 | 0.00 |
| Heliconia | rosette | 840 | 360 | 360 | 28 | 0.00 |
| Rain tree | umbrella | 88,530 | 27,767 | 1,414 | 26 | 0.12 |
| Teak | tree | 52,367 | 21,169 | 1,400 | 26 | 0.07 |
| Giant bamboo | culms | 73,456 | 27,024 | 1,390 | 38 | 0.03 |
| Sugar palm (palmyra) | palm | 9,708 | 2,804 | 1,409 | 28 | 0.02 |
| Mango | tree | 88,293 | 27,640 | 1,424 | 26 | 0.11 |
| Flame tree | umbrella | 88,463 | 27,889 | 1,406 | 26 | 0.13 |
| Elephant grass | blades | 100 | 36 | 30 | 24 | 0.00 |
| Marula | tree | 88,061 | 27,888 | 1,442 | 26 | 0.11 |
| Sickle bush | shrub | 54,570 | 7,739 | 1,032 | 20 | 0.04 |
| Date palm | palm | 16,768 | 5,430 | 1,433 | 28 | 0.01 |
| Ghaf | tree | 88,373 | 27,677 | 1,488 | 26 | 0.10 |
| Tamarisk (athel) | stems | 88,470 | 27,768 | 1,462 | 26 | 0.11 |
| Desert thorn bush | shrub | 60,439 | 10,083 | 968 | 20 | 0.05 |
| Palo verde | stems | 84,386 | 27,653 | 1,462 | 26 | 0.10 |
| Desert fan palm | palm | 17,508 | 5,022 | 1,405 | 28 | 0.02 |
| Creosote bush | shrub | 60,342 | 12,111 | 1,022 | 20 | 0.05 |
| River red gum | tree | 88,133 | 27,672 | 1,446 | 26 | 0.11 |
| Ghost gum | tree | 88,091 | 27,732 | 1,384 | 26 | 0.08 |
| Golden wattle | stems | 86,156 | 27,702 | 1,428 | 26 | 0.10 |
| Old man saltbush | shrub | 60,361 | 12,126 | 1,020 | 20 | 0.05 |
| Spinifex hummock | shrub | 54,531 | 12,312 | 1,024 | 20 | 0.05 |
| Plains cottonwood | tree | 88,179 | 27,656 | 1,374 | 26 | 0.10 |
| Sagebrush | shrub | 60,266 | 12,268 | 1,030 | 20 | 0.04 |
| Tall prairie grass | blades | 128 | 36 | 30 | 24 | 0.00 |
| Feather grass | blades | 162 | 36 | 30 | 24 | 0.00 |


0814's spruce and birch are above the new limits near and light (as merged); left as they are.

`far=` of a `Crown` = how much larger the few leaves of the far version are: `tests/test_plants_regions_blender_0818.py` renders
near, light and far at the size of the switch: as full (0.80 – 1.25 ×) and as bright (0.82 – 1.22 ×).

**When which version is drawn:** by the size in the picture – distance × (35 / lens) × (1,280 / picture width) ÷ (the
plant's height / its layer kind's height) against `Kind.lod` (near → light) and `Kind.far` (light → far).

**Look at it:** `~/venv/bin/python tools/plant_sheet.py <out.png> <plant ids …>` draws near, light, far and view side by side
(`--near`: only the near version, two shapes each).

## 4. Regions

![The same ground, the same places, six regions](regions.jpg)

```python
from fresing_render.core import plant_regions as R
R.region_at(24.25, 120.52)      # Place(region="tropic_coast", words="Tropical coast", ecoregion=…, at_sea=False, …)
R.mix("tropic_coast", "road", "broadleaf")       # the plants, their shares, how patchy
R.pick({"species": "Olea europaea"}, cover=10, region="mediterranean")   # what a map says: Pick(kind, plant, place, why)
```

- `region_at` never uses the network. At sea it takes the nearest land within 300 km; further off `region` is "" and
  `words` says so. A wrong latitude is refused in words (`RegionError`).
- `R.REGIONS` = {id: (words, one line)}, `R.PLACES` = wood, road, yard, shore, wet.
- `pick`: species → genus (also `LIKE`) → leaf type and cycle → WorldCover's class → the region. `plant=None` = the
  region's mix; `kind=""` = nothing grows there.

**In Blender (0818d calls these):**

```python
from fresing_render.blender import maker_scatter as MS
MS.set_region(scene, "tropic_coast")   # every plant layer at once; places stay; "" = the plants of before
MS.region(scene)
MS.change_layer(scene, lid, place="road")                # what the layer stands for
MS.change_layer(scene, lid, mix={"coconut_palm": 3, "moso_bamboo": 1})   # the user's own shares; None = the region's
MS.HEIGHTS.append(lambda scene: heights_or_None)         # heights(x, y) in m, NaN or 0 = not known there
```

`set_region` makes no undo step of its own (the button does). The region is saved in the project's plant settings only
when one was picked; shapes are made on first use and never saved.

## 5. The close-up form (0818c, round 2)

Seen from 0.5–5 m. A kind gets one with **`close={…}`** in its row; what is not given comes from `core/plant_close.Close` (every number
explained there). `plant_close.shape(id, shape, ground=None)` = the same tree as the near version (the same chance numbers: `crown` and
`palm` hand the wood or the fronds they grew to their `close=`), ≤ 600,000 triangles, which it shares itself: the bark up to 2.6 m
and the leaves nearest to a person's eyes get the most.

- **Bark:** `furrow` (long cracks), `peel` (smooth, patches, `tints` = its colours, `rough_foot` m of rough bark below), `scar` (rings), `boots`
  (cut leaf bases), `smooth`; `depth`, `cell` (m between cracks), `long`, `twist`. **Foot:** `lobes`, `roots` (m they reach).
- **Leaves:** `blade` (folded, curled; `sickle`), `feather` (feathered twice), `hand` (leaflets from one point); `dry` = the share of dry ones.
- **More:** `thorns`, `spikes`, `sticks` (dead twigs), `pods` + `pod`, `strips` (hanging bark), `litter`, `litter_far`.
- `ground(x, y)` = the height there: roots, fallen leaves and a palm's fallen frond lie on it.
- Materials: `blender/plant_close.py` ("FR plant close <colour>"), from the same `MATS` colours. A look needs nothing per kind.
- Pictures: `tasks/0818/close_pictures.py <id> <out.png> --at 2|5|15|sun|leaves|scene [--form near] [--grey]`.

**Ways without a close-up form yet** (`shape` says so in words): several stems of a palm or banana, whorls (firs, spruces), pollard, shrub,
culms (bamboo), cactus, rosette, blades (grass), and the Dutch set's own shapes ("dutch"). Trees of the way `crown` work with a `close` row
alone, conifers of it only once there is a needle leaf.
