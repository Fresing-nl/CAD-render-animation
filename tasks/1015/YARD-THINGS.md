# Things for quays, ports and industrial yards (task 1015d)

Asked for exactly as the garden's (`THINGS-API.md`): the same words, the same frame, the same calls. Only the module's name differs.

```python
from fresing_render.core import yard_things as Y
from fresing_render.blender import yard_things as YT
a = Y.ask("bollard", kind="double", colour="green", wear=0.6, number=17)      # Y.info · Y.things · Y.nearest · Y.shape_key · Y.colour_of
ob = YT.add(scene, a, at=(4, 2, 0), heading=90)
ob = YT.add_many(scene, [(a, (4, 2, 0), 90), …], name="Quay")                 # one object for thousands; YT.rows(ob), YT.row_at(ob, matrix)
YT.take_out(scene, ob, row) · YT.change(ob, row, colour="red") · YT.asked(ob, row) · YT.set_level(ob, "AUTO" | "NEAR" | "FAR" | "CLOSE") · YT.remove(ob)
```

**What differs from the garden's**

- `info(a).flat` is True for a mark on the ground (oil, tyre marks, a pool, sand, weeds, a cloth, a strap, litter): other things may stand on it.
- The quay's things have the **water at −y**: `quay_ladder` hangs down the wall there; put its origin 0.15 m from the edge.
- `container`, `safety_barrier` and `gas_rack` are the props the app has already, asked for the same way. Stack containers with `at=(x, y, 2.591 * n)`.
- Real numbers are never on a thing: containers, tanks and boxes carry invented ones, by `number`.

**Limits (triangles):** small / middle / large – Close-up 40,000 / 120,000 / 250,000 · Normal 2,500 / 9,000 / 16,000 · Far 120 / 300 / 400.
A thing over its limit is drawn again with less round tubes and bevels, then its smallest pieces go; the piece that makes its height or
width on a side always stays. Each file's things: `THINGS = (…)` in `core/yard_things/<family>.py`, found by itself.

**Look at them:** `~/venv/bin/python tools/yard_pictures.py <folder> close:reel,what=hose family:port:1 scene:quay --samples 12 --wear 0.6`.

↔ = its size can be asked for. Triangles are of the usual one.

<!-- things: tools/yard_things_table.py -->
**quay.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `bollard` | 0.62 × 0.5 × 0.45 ↔ | `kind`: tee, kidney, pillar, double, horn | free | hard | 652 | 112 |
| `mooring_rope` | 1.2 × 1.1 × 0.45 ↔ | `laid`: coil, loops, heap | free | any | 4,532 | 48 |
| `quay_fender` | 1.8 × 1.2 ↔ | `kind`: tyres, cylinder, air, panel | free | any | 5,824 | 256 |
| `quay_ladder` | 0.5 × 0.5 × 1.1 ↔ | – | free | hard | 752 | 112 |
| `lifebuoy_post` | 0.8 × 0.3 × 1.76 | – | free | hard | 4,634 | 128 |
| `shore_power` | 0.7 × 0.45 × 1.35 ↔ | – | may | hard | 1,395 | 36 |
| `supply_post` | 0.6 × 0.5 × 1.08 | `kind`: water, fuel | free | hard | 1,678 | 252 |
| `quay_gangway` | 6 × 1 × 2.6 ↔ | – | free | hard | 3,404 | 300 |
| `rail_stop` | 0.9 × 2.2 ↔ | – | free | hard | 500 | 120 |
| `quay_hose_reel` | 0.9 × 1.1 × 1.05 | – | free | hard | 8,320 | 300 |
| `fishing_net` | 2.6 × 2 × 0.8 ↔ | – | free | any | 7,210 | 32 |
| `fish_boxes` | 0.8 × 0.45 | `count`: 6, 3, 10, 14, 20 | free | any | 4,224 | 72 |
| `crab_pots` | 1.6 × 0.6 | `kind`: arched, round; `count`: 6, 1, 3, 10, 16 | free | any | 5,508 | 384 |
| `anchor` | 1.9 × 1.2 ↔ | `kind`: stockless, stock, delta | free | any | 380 | 120 |
| `chain_heap` | 1.4 × 1.2 × 0.4 ↔ | – | free | any | 3,712 | 48 |
| `buoy` | 1.6 × 1.6 × 3.6 ↔ | `kind`: can, cone, ball | free | any | 2,258 | 276 |
| `capstan` | 1.2 × 0.85 × 0.9 ↔ | – | free | hard | 2,160 | 252 |
| `lamp_mast` | 1 × 1 × 12 ↔ | `heads`: 2, 1, 4 | free | hard | 572 | 80 |
| `office_box` | 3 × 2.4 × 2.6 ↔ | – | free | hard | 2,086 | 238 |
| `sign` | 0.62 × 0.1 × 2.2 ↔ | `kind`: danger, stop, speed, helmet, no_entry, quay, load | free | any | 522 | 76 |

**port.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `reel` | 3.2 × 2.2 × 3 ↔ | `load`: full, half, empty; `what`: cable, wire, hose; `stand`: cradle, chocks | free | hard | 12,496 | 400 |
| `cable_drum` | 1.4 × 0.9 × 0.9 ↔ | `load`: full, half, empty; `laid`: upright, flat | free | any | 4,726 | 300 |
| `pipe_rack` | 12 × 2.4 × 2 ↔ | `pipe`: 0.27, 0.11, 0.5, 0.76; `load`: full, half, empty | free | hard | 7,572 | 356 |
| `pipe_bundle` | 6 × 1.2 × 0.9 ↔ | `pipe`: 0.22, 0.06, 0.11, 0.4, 0.76, 1.2; `what`: steel, coated, plastic, zinc, rusty; `stack`: heap, bundle | free | any | 2,844 | 232 |
| `lifting_basket` | 4 × 1.4 × 1.25 ↔ | `kind`: basket, skip | free | hard | 3,790 | 188 |
| `gas_quad` | 1.16 × 1.16 | – | free | hard | 5,828 | 288 |
| `tank_container` | 6.058 × 2.438 ↔ | – | free | hard | 4,978 | 394 |
| `half_height` | 6.058 × 2.438 × 1.3 ↔ | `load`: goods, empty, cover | free | hard | 2,704 | 260 |
| `sea_fastening` | 2.4 × 1.3 ↔ | – | free | hard | 4,796 | 296 |
| `spreader_beam` | 5 × 1.1 ↔ | `kind`: beam, pipe | free | hard | 1,594 | 132 |
| `grillage` | 6 × 3 × 0.8 ↔ | – | free | hard | 1,192 | 192 |
| `chain_stopper` | 1.6 × 1 ↔ | – | free | hard | 1,228 | 156 |
| `big_bags` | 2 × 2 | `count`: 4, 1, 2, 6, 9 | free | any | 4,776 | 336 |
| `bulk_heap` | 9 × 8 × 2.4 ↔ | `what`: sand, gravel, coal, ore, salt, chips, soil; `walls`: none, back, bay | free | any | 2,014 | 124 |
| `conveyor` | 12 × 2.4 × 4.2 ↔ | `load`: still, running | free | hard | 5,538 | 232 |
| `hopper` | 5 × 5 × 7 ↔ | – | free | hard | 2,208 | 272 |
| `grab` | 2.1 × 1.75 × 2.6 ↔ | `kind`: clamshell, orange | free | any | 1,480 | 278 |
| `dunnage` | 2.4 × 1.2 × 0.8 ↔ | `laid`: stack, heap | free | any | 1,848 | 36 |

**yard.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `beam_rack` | 6.2 × 1.3 × 2.6 ↔ | `load`: full, half, empty | free | hard | 3,024 | 396 |
| `plate_rack` | 3 × 1.6 × 1.7 ↔ | – | free | hard | 688 | 288 |
| `steel_coil` | 1.25 × 1.5 ↔ | `count`: 1, 2, 3, 5; `what`: black, zinc, rusty | free | hard | 3,550 | 144 |
| `scaffold` | 2.2 × 1 × 1.9 ↔ | `what`: frames, tubes, decks | free | any | 3,664 | 360 |
| `concrete_pipes` | 2.4 × 1 ↔ | `pipe`: 0.8, 0.5, 1.2, 1.6; `count`: 3, 1, 6, 10 | free | any | 2,048 | 176 |
| `concrete_blocks` | 3.2 × 0.8 | `count`: 4, 1, 2, 6, 9 | free | any | 236 | 48 |
| `formwork` | 2.7 × 1.35 × 1.1 ↔ | – | free | any | 2,228 | 120 |
| `ibc` | 1.2 × 1 | `count`: 1, 2, 4 | free | hard | 2,988 | 52 |
| `drums` | 1.2 × 1.2 | `count`: 4, 1, 2, 6 | free | any | 4,640 | 204 |
| `gas_cage` | 2.4 × 1 × 2.1 ↔ | – | may | hard | 3,960 | 290 |
| `silo` | 2.6 × 2.6 × 9 ↔ | – | free | hard | 4,756 | 308 |
| `tank` | 5 × 2.6 × 2.7 ↔ | `kind`: lying, upright | free | hard | 3,236 | 340 |
| `generator` | 2.6 × 1.1 × 1.6 ↔ | `on`: skid, wheels; `kind`: generator, compressor | free | hard | 2,276 | 60 |
| `transformer_box` | 3 × 2.2 × 2.4 ↔ | – | free | hard | 1,998 | 36 |
| `site_hut` | 6 × 2.44 ↔ | `floors`: 1, 2 | free | any | 2,788 | 276 |
| `waste_skip` | 3.6 × 1.8 × 1.3 ↔ | `kind`: skip, rolloff, lid; `waste`: mixed, rubble, wood, metal, green, empty | free | any | 4,140 | 380 |
| `pallet_stack` | 1.2 × 0.8 | `count`: 8, 1, 4, 12, 15; `state`: good, broken | free | any | 3,056 | 12 |
| `weighbridge` | 18 × 3.2 ↔ | – | free | hard | 712 | 92 |
| `truck_wash` | 14 × 5 × 4.8 ↔ | – | free | hard | 3,559 | 244 |
| `barrier_arm` | 4.5 × 0.6 ↔ | `arm`: down, up | free | hard | 936 | 204 |
| `height_gate` | 4.5 × 0.64 × 4.2 ↔ | – | free | hard | 2,902 | 288 |
| `shelter` | 3 × 1.6 × 2.3 ↔ | `kind`: smoking, bikes | may | hard | 948 | 278 |
| `picnic_table` | 1.8 × 1.55 ↔ | – | free | any | 620 | 204 |
| `loading_ramp` | 11 × 2.2 × 1.4 ↔ | – | free | hard | 2,152 | 352 |
| `jersey_barrier` | 2 × 0.6 ↔ | `count`: 1, 2, 4, 8; `kind`: concrete, plastic | free | any | 110 | 36 |
| `cone` | 0.42 × 0.42 × 0.75 ↔ | `count`: 1, 3, 5, 8; `laid`: row, stack | free | any | 364 | 140 |
| `container` | 6.058 × 2.438 × 2.591 | – | free | hard | 3,660 | 220 |
| `safety_barrier` | 2 × 0.6 × 1 | – | free | any | 1,164 | 100 |
| `gas_rack` | 1.1 × 0.5 × 1.5 | – | may | hard | 2,292 | 252 |

**traces.py**

| Id | Usual size (m) | Choices (the usual one first) | Wall | Ground | Normal | Far |
| --- | --- | --- | --- | --- | --- | --- |
| `oil_stain` | 0.9 × 0.7 ↔ | – | free | hard | 96 | 10 |
| `tyre_marks` | 7 × 2.2 ↔ | `way`: straight, bend | free | hard | 92 | 16 |
| `puddle` | 1.8 × 1.1 ↔ | – | free | hard | 56 | 10 |
| `sand_corner` | 1.2 × 1 × 0.1 ↔ | – | back | hard | 1,576 | 42 |
| `weeds` | 1.6 × 0.25 × 0.2 ↔ | `grown`: row, tuft | free | any | 165 | 48 |
| `cloth` | 0.6 × 0.5 × 0.1 ↔ | – | free | any | 1,058 | 32 |
| `strap` | 1.6 × 0.7 ↔ | – | free | any | 388 | 48 |
| `litter` | 1.6 × 1.2 ↔ | – | free | any | 1,156 | 10 |
<!-- /things -->
