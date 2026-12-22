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
`Rosette`, `Blades`); an unknown or impossible number is refused in words. Most trees are a `Crown`: height, radius,
where the crown starts, its form (round, flat, column, tiers), stems, roots, twigs, leaves. Leaves always sit on a twig.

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

0814's spruce and birch are above the new limits near and light (as merged); left as they are.

`far=` of a `Crown` = how much larger the few leaves of the far version are: `tests/test_plants_regions_blender_0818.py` renders
light and far at the size of the switch: as full (0.80 – 1.25 ×) and as bright (0.82 – 1.22 ×).

**When which version is drawn:** by the size in the picture – distance × (35 / lens) × (1,280 / picture width) ÷ (the
plant's height / its layer kind's height) against `Kind.lod` (near → light) and `Kind.far` (light → far).

**Look at it:** `~/venv/bin/python tools/plant_sheet.py <out.png> <plant ids …>` draws near, light, far and view side by side.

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
