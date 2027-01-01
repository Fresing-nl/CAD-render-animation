# 1028b – Things for the land

Use [1015c’s API](../1015/THINGS-API.md) for all 53 entries. [Pictures](../1028_page/b/README.md) · [Photo and size notes on main](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1028/REF-b.md)

## 1020c and 1015e

Use the map first. Keep 1020c’s original record and edits. The table maps a wanted kind to a drawing when the caller can place it. Check the actual footprint and all `G.info(a).free` polygons in world space, including after rotating. Omit a guess when there is too little space. The approach distances are for scene layout only.

| Request | Ask for | Placement |
|---|---|---|
| bench | `wayside_bench` | Face −y towards the path, leave the seat side clear. |
| trough | `trough` | By the gate, beyond its swing. Allow for the inlet. |
| swing | `play_swing` | The footprint includes the impact mat. Leave the fore and aft strips clear. |
| goal | `goal` or `small_goal` | Clear openings 7.32 × 2.44 and 3 × 2 m. The posts and crossbar add to those sizes. |
| basket | `basket` | Ring at 3.05 m. |
| tennis_net | `tennis_net` | Centre on the court, across the short axis. Posts 12.8 m apart. |
| headstone | `headstone` | Face the plot. Leave 2 m before it. No inscriptions. |
| vine | `vine` | One trained plant per 1.4 m of row along x. |
| crop | A crop ID below | Repeat at 1 m centres. Use the planner’s named crop and keep its paint for unsupported species. |

Turns in 1020c are radians from east. Here the heading is in degrees. The front is −y, z is up. To face down the positive length of a pitch, add 90° to the pitch heading. At the opposite end subtract 90°. Align the mouth with the line by moving the centre away from the pitch by half the depth less the post radius (0.06 or 0.04 m). A net runs along local x. Check openings with `G.info(a).door`.

For 1020d pass the resolved regional table to `land_things.gate_style(region)` when the map has no gate details. Timber suggests a five-bar gate, iron suggests rails, mesh suggests mesh. A wall or hedge says little about a farm gate, so the five-bar fallback is a guess. A street lamp or a distribution pole in that table says nothing about a sports light or a hop pole. The planner already chooses crops by profile.

```python
from fresing_render.core import garden_things as G, land_things

a = G.ask("field_gate", style=land_things.gate_style(region), door="open")
patch = G.ask("maize", stage="high", number=2)
```

For fields use `GT.add_many(scene, rows)`. Reuse three asks per crop and stage with `number` 0, 1 or 2. Vary orientation and scale in the rows. Map sown → young, growing → high, harvested → stubble. The origin of a patch is on the soil, in its centre. Plant height is separate from row spacing. Leaves can reach over the patch boundary. The seven patches are small samples of a field. Far substitutes open strips for individual stems and grain.

## Catalogue

Metres, width × depth × height. Default choices first. Sizes are planning envelopes from the outline and height, rounded here. Clearance is extra. All stand free. Triangle counts for the first choice use close / normal / far.

### At the field gate

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `trough` | 2.24 × 1.06 × 0.65 | `style` rolled, cast, round | grass | front 1.10 | 2,216 / 904 / 132 |
| `feeder` | 2.1 × 0.9 × 1.22 | `style` slant, upright, timber | any | front 1.00, back 1.00 | 14,156 / 2,072 / 256 |
| `hay_rack` | 1.8 × 0.9 × 1.27 | `style` timber, upright, slant | any | front 1.00, back 1.00 | 13,080 / 2,600 / 300 |
| `salt_lick` | 0.46 × 0.46 × 0.77 | `style` block, wheel, hood | grass | front 0.80 | 876 / 684 / 84 |
| `electric_fence` | 3.34 × 0.52 × 1.19 | `style` wire, tape, low | grass | front 0.60, back 0.60 | 4,282 / 1,688 / 242 |
| `field_gate` | 3.9 × 0.34 × 1.36 | `style` five_bar, rails, mesh, picket, stock, cross<br>`door` shut, open | grass | front 3.65, back 3.65 | 1,556 / 1,060 / 296 |
| `stile` | 1.17 × 1.8 × 1.46 | `style` step, double, ladder | grass | front 0.90, back 0.90 | 1,248 / 528 / 144 |

### Harvest and irrigation

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `round_bale` | 1.4 × 1.2 × 1.4 | `style` roll, upright, wide | grass | — | 34,952 / 2,632 / 90 |
| `square_bale` | 2.74 × 1.22 × 0.91 | `style` large, small, narrow | grass | — | 27,232 / 2,200 / 12 |
| `wrapped_bale` | 1.3 × 1.3 × 1.3 | `style` roll, upright, pack | grass | — | 2,400 / 1,320 / 90 |
| `silage_heap` | 6.2 × 4.4 × 1.85 | `style` covered, cut, strips | grass | front 3.00 | 58,100 / 5,276 / 330 |
| `silage_clamp` | 6 × 4.8 × 2.1 | `style` cut, covered, strips | hard | front 3.00 | 58,804 / 5,980 / 330 |
| `water_tank` | 1.72 × 2.14 × 1.75 | `style` ribbed, low, tall | hard | front 0.80 | 3,980 / 1,532 / 154 |
| `irrigation_pipe` | 3 × 0.25 × 0.96 | `style` sprinkler, lateral, tall | soil | — | 700 / 388 / 130 |
| `irrigation_reel` | 2.22 × 3.2 × 2.34 | `style` tow, tandem, shield | any | front 2.00 | 19,328 / 5,698 / 400 |
| `log_pile` | 2.26 × 0.84 × 1 | `style` pyramid, stack, split | any | front 0.80 | 22,848 / 4,284 / 72 |

### Orchards, allotments and paths

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `beehive` | 0.55 × 0.75 × 0.78 | `style` deep, tower, cottage | any | front 1.40 | 1,600 / 880 / 240 |
| `scarecrow` | 1.6 × 0.6 × 1.85 | `style` coat, lean, smock | soil | — | 5,304 / 2,176 / 276 |
| `hunting_stand` | 2 × 2.8 × 4.42 | `style` blind, roof, platform | grass | front 1.00 | 5,900 / 3,740 / 384 |
| `wayside_sign` | 1.56 × 1.56 × 2.34 | `style` fork, trail, junction | grass | front 1.00 | 1,448 / 1,208 / 56 |
| `wayside_bench` | 1.8 × 0.65 × 0.92 | `style` arms, plain, stone | any | front 1.00 | 1,512 / 792 / 180 |
| `picnic_table` | 1.8 × 1.9 × 0.77 | `style` trestle, straight, back | any | front 0.90, back 0.90 | 2,648 / 968 / 156 |
| `chapel_bench` | 2.1 × 0.88 × 0.92 | `style` high, simple, shelf | hard | front 0.85 | 1,560 / 840 / 188 |
| `headstone` | 0.7 × 0.25 × 0.9 | `style` arch, slab, broken | grass | front 2.00 | 508 / 468 / 122 |
| `hand_pump` | 0.72 × 1.8 × 1.15 | `style` basin, plain, wet | hard | front 0.85, back 0.85 | 2,876 / 998 / 214 |
| `compost` | 1.26 × 1.2 × 1.05 | `style` single, double, triple | soil | front 1.25 | 8,632 / 2,396 / 148 |
| `allotment_shed` | 2.66 × 2.24 × 2.68 | `style` gable, mono, flat<br>`door` shut, open | hard | front 1.10 | 7,948 / 6,580 / 392 |
| `allotment_greenhouse` | 2 × 2.6 × 2.19 | `style` alu, painted, wood<br>`door` shut, open | soil | front 0.90 | 18,920 / 10,842 / 356 |

### Playgrounds

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `play_swing` | 4.3 × 5.4 × 2.57 | `style` double, single, trapeze | hard | front 1.50, back 1.50 | 15,072 / 1,448 / 396 |
| `play_slide` | 2.6 × 5.4 × 2.02 | `style` high, twin, low | hard | front 1.10, back 1.10 | 5,576 / 2,220 / 258 |
| `sand_pit` | 3 × 3 × 0.34 | `style` square, round, long | hard | front 0.80 | 4,036 / 1,602 / 168 |
| `climbing_frame` | 3.8 × 3.5 × 2.02 | `style` cube, step, arch | hard | front 0.80, back 0.80 | 5,956 / 1,752 / 300 |
| `seesaw` | 4.6 × 2.7 × 1.01 | `style` long, short, twin | hard | front 0.80, back 0.80 | 5,356 / 1,700 / 178 |
| `spring_horse` | 2.2 × 1.7 × 1.06 | `style` pony, donkey, foal | hard | front 0.70, back 0.70 | 9,972 / 2,982 / 298 |

### At the pitch

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `goal` | 7.56 × 2 × 2.56 | `style` box, deep, slant | grass | front 4.00 | 48,236 / 9,256 / 390 |
| `small_goal` | 3.16 × 1.34 × 2.08 | `style` slant, box, deep | grass | front 2.00 | 18,260 / 4,420 / 234 |
| `basket` | 1.8 × 1.8 × 3.95 | `style` post, swept, pair | hard | front 2.00 | 3,468 / 2,714 / 298 |
| `tennis_net` | 13.4 × 0.9 × 1.07 | `style` round, square, mobile | hard | front 2.00, back 2.00 | 88,676 / 17,708 / 326 |
| `volleyball_net` | 10.6 × 0.38 × 2.55 | `style` match, lower, practice | hard | front 2.00, back 2.00 | 20,224 / 5,268 / 292 |
| `floodlight` | 2.25 × 0.84 × 8.58 | `style` bank, pair, single | hard | front 1.00 | 9,016 / 4,616 / 292 |
| `dugout` | 4.24 × 1.52 × 2.08 | `style` curve, flat, bench | hard | front 1.30 | 3,956 / 1,376 / 398 |
| `small_stand` | 5.4 × 3.42 × 2.31 | `style` terrace, low, high | hard | front 1.50 | 5,988 / 2,524 / 376 |

### Training wires and crops

| ID | Size | Choices | On | Clearance | Triangles |
|---|---|---|---|---|---|
| `bean_poles` | 2.16 × 1.1 × 2.26 | `style` ridge, tent, long | soil | — | 38,400 / 5,308 / 398 |
| `vine` | 1.4 × 0.7 × 1.66 | `style` triple, pair, tiered | soil | — | 22,656 / 3,326 / 310 |
| `orchard_row` | 2.4 × 0.79 × 2.48 | `style` triple, pair, tiered | soil | — | 39,096 / 9,866 / 398 |
| `hop_poles` | 3.4 × 0.6 × 5.4 | `style` triple, pair, tiered | soil | — | 32,384 / 2,694 / 194 |
| `maize` | 1 × 1 × 2.35 | `stage` high, young, stubble<br>three forms by number | soil | — | 3,432 / 1,440 / 72 |
| `wheat` | 1 × 1 × 0.94 | `stage` high, young, stubble<br>three forms by number | soil | — | 74,688 / 2,880 / 72 |
| `grass` | 1 × 1 × 0.68 | `stage` high, young, stubble<br>three forms by number | soil | — | 18,480 / 2,160 / 48 |
| `rapeseed` | 1 × 1 × 1.3 | `stage` high, young, stubble<br>three forms by number | soil | — | 34,160 / 7,280 / 72 |
| `potato` | 1 × 1 × 0.56 | `stage` high, young, stubble<br>three forms by number | soil | — | 11,016 / 4,680 / 48 |
| `sugar_beet` | 1 × 1 × 0.45 | `stage` high, young, stubble<br>three forms by number | soil | — | 7,812 / 1,566 / 48 |
| `sunflower` | 1 × 1 × 1.9 | `stage` high, young, stubble<br>three forms by number | soil | — | 18,480 / 2,400 / 72 |
