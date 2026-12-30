# 1028a · Street furniture for 1020b and 1015e

Use the [1015c interface](../1015/THINGS-API.md). [Pictures](../1028_page/a/index.html) and [photo and size notes](https://github.com/Fresing-nl/CAD-render-animation/blob/main/tasks/1028/REF-a.md).

```python
from fresing_render.core import garden_things as G

a = G.ask("shelter", line="tram", country="DE", wear=.32)
b = G.ask("bicycle", pose="lie", style="electric")
clear = G.info(a).free
```

All pieces stand on hard ground, free of walls. The table gives the usual size in metres.
Use `G.info(a).outline`, `height`, `door` and `free` for the actual choice. The last column gives the
depth of the **additional** strip in front in metres. The skip needs its strip at the +X loading end. The kiosk also reserves a metre at the back for staff.
The dimensions are for pictures. Allow separate road clearances, pedestrian routes and kerb access.

### From the street planner

- For the planner's bench ask for `street_bench`, for its skip use `street_skip`, for its bin use `collection_bin`,
  for its cabinet use `electric_cabinet` or `phone_cabinet`. Garden ids have their old meanings.
  For several bicycles ask for `cycle_rack`, for one locking hoop use `cycle_stand`.
  The shelter includes a flag, a case, a bench and a litter bin. Separate pieces cover unsheltered stops.
- Origin on the paving, front towards −Y. A sign's width is along X. Convert the planner's turn from
  radians to degrees for Blender and aim −Y into approaching traffic. The lamp stands at its mast with the arm
  towards +X. The twin has a second arm towards −X. Keep the lamp's overhead space clear.
- On items marked **profile**, pass 1020d's `profile` as `country`. Accepted values are NL, BE, DE, FR, GB, IE, DK,
  NO, SE, ES, IT, PT, PL, JP, AU, US and `default`. The usual one is NL. They are visual approximations.
  They share common sign forms. Differences include a US speed panel, yellow Swedish circles,
  blue Japanese numerals, green destination boards and local parking plates.
  Town and road lamp arms follow the profile. Old and path lights use lanterns.
  A stop can have a round, tall or yellow flag, the German H, a case on the pole, timber posts, shade roof or solid panels.
  The local collection choice selects a wheeled bin, communal bin, cage or cart. Lid colours use the six 1015c
  palettes, falling back to NL. Give an explicit colour for a different lid.
- Names, routes and notices are invented. The limit, signal and waste streams are fixed choices.
  Do not substitute a different number for a mapped speed. The signal is a still indication.
  No place maker, app control or project field changes in this task.

### Catalogue

First choice is the default. The counts give triangles for close-up, normal and far at that setting.

#### Collection

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `recycling` | 1.5 × 1.47 × 1.81 | `style` cap, round, slope<br>`waste` glass, paper, clothes | 2,952 / 1,096 / 206 | 1.24 |
| `underground_bin` | 1.5 × 1.5 × 1.34 | `style` slope, cap, round<br>`waste` glass, paper, clothes | 3,160 / 1,128 / 232 | 0.93 |
| `collection_bin` | 0.6 × 0.84 × 1.08 | `style` local, small, communal, cage, cart<br>profile<br>`waste` rest, paper, green, plastic | 2,240 / 1,272 / 296 | 1.44 |
| `street_skip` | 3.58 × 2.06 × 1.536 | `style` open, drop, mini<br>`load` rubble, empty | 5,304 / 3,540 / 400 | 2.5 at end |

#### Cycles

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `cycle_stand` | 0.9 × 0.14 × 0.855 | `style` bar, hoop, plain | 852 / 228 / 54 | 1.86 |
| `cycle_rack` | 2 × 0.52 × 0.84 | `style` rail, high_low, hoops | 6,556 / 1,612 / 270 | 1.82 |
| `bicycle` | 1.95 × 0.92 × 1.11 | `style` town, electric, sport, old, cargo<br>`pose` stand, lie | 13,580 / 4,944 / 296 | 0.8 |
| `street_scooter` | 1.17 × 0.54 × 1.17 | `style` electric, seat, kick<br>`pose` stand, lie | 3,336 / 1,964 / 296 | 0.62 |

#### Market

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `kiosk` | 2.6 × 3.49 × 2.52 | `style` flat, gable, closed | 5,696 / 3,844 / 396 | 1.15 |
| `market_stall` | 2.8 × 1.86 × 2.68 | `style` ridge, lean, flat | 50,448 / 13,432 / 400 | 1.17 |

#### Paving

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `bollard` | 0.25 × 0.25 × 0.9 | `style` cast, ball, square, oak, hinged, socket, flex, stone | 1,192 / 720 / 94 | – |
| `guard_rail` | 3 × 0.34 × 0.77 | `style` crash, tubes, pickets | 1,848 / 648 / 120 | – |
| `guard` | 1.08 × 1.08 × 1.61 | `style` round, square, hex | 12,224 / 3,728 / 288 | – |
| `tree_grate` | 1.21 × 1.21 × 0.03 | `style` square, round, hex | 6,992 / 2,880 / 292 | – |
| `drain` | 0.5 × 0.3 × 0.025 | `style` bars, cross, grid | 780 / 660 / 120 | – |
| `gully` | 0.5 × 0.5 × 0.035 | `style` grid, bars, cross | 1,120 / 936 / 120 | – |
| `manhole` | 0.65 × 0.65 × 0.025 | `style` diamond, rings, square | 4,928 / 1,536 / 124 | – |
| `lowered_kerb` | 2.4 × 0.376 × 0.15 | `style` ramp, lip, flush<br>profile | 176 / 176 / 48 | 1.2 |

#### Services

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `parking_meter` | 0.29 × 0.23 × 1.47 | `style` dial, card, tilt | 1,932 / 1,268 / 296 | 0.72 |
| `pay_post` | 0.46 × 0.51 × 1.72 | `style` hood, solar, beacon | 1,980 / 1,356 / 108 | 1.1 |
| `electric_cabinet` | 1.05 × 0.36 × 1.22 | `style` double, ridge, single | 2,396 / 1,628 / 60 | 1.1 |
| `phone_cabinet` | 0.78 × 0.32 × 1.04 | `style` single, double, ridge | 1,336 / 952 / 48 | 0.84 |
| `letter_box` | 0.55 × 0.65 × 1.26 | `style` arch, pillar, cap | 1,812 / 948 / 264 | 0.87 |
| `hydrant` | 0.55 × 0.55 × 0.95 | `style` triple, fluted, double | 4,132 / 1,786 / 280 | 1.1 |
| `charge_post` | 0.7 × 0.45 × 1.45 | `style` single, twin, visor | 3,168 / 1,514 / 138 | 1.2 |

#### Stops

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `street_bench` | 1.8 × 0.66 × 0.89 | `style` slats, cast, arms, slim, slab, sleeper, block | 2,800 / 880 / 192 | 0.9 |
| `shelter` | 3.6 × 2.12 × 2.7 | `style` arch, flat, open<br>profile<br>`line` bus, tram | 18,996 / 4,824 / 392 | 1.5 |
| `stop_flag` | 0.44 × 0.26 × 2.7 | `style` panel, disc, blade<br>profile<br>`line` bus, tram | 752 / 360 / 28 | 0.6 |
| `timetable` | 0.45 × 0.34 × 1.8 | `style` times, map, hood | 9,916 / 756 / 28 | 0.85 |
| `stop_bin` | 0.4 × 0.4 × 0.98 | `style` round, square, cage | 2,004 / 708 / 176 | 0.6 |
| `poster` | 1.2 × 0.24 × 2.2 | `style` roof, pillar, twin | 2,358 / 1,326 / 60 | 0.9 |
| `board` | 1.5 × 0.24 × 2.06 | `style` twin, pillar, roof | 4,146 / 2,602 / 48 | 0.9 |

#### Traffic

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `name` | 1.2 × 0.19 × 2.6 | `style` post, twin, panel<br>profile | 1,200 / 688 / 64 | – |
| `speed` | 0.65 × 0.19 × 2.8 | `style` post, twin, band<br>profile<br>`limit` 30, 50, 80 | 1,744 / 848 / 148 | – |
| `parking` | 0.6 × 0.19 × 2.6 | `style` post, panel, twin<br>profile | 1,008 / 496 / 64 | – |
| `direction` | 1.25 × 0.19 × 2.6 | `style` post, twin, panel<br>profile | 1,152 / 640 / 88 | – |
| `traffic_light` | 1.13 × 0.9 × 3.2 | `style` border, plain, across<br>profile<br>`signal` red, amber, green | 13,888 / 2,382 / 258 | – |
| `lamp` | 2.56 × 0.55 × 5.164 | `style` town, road, old, path<br>profile | 2,892 / 830 / 140 | – |

#### Works

| Id | Width × depth × height | Choices | Triangles | Clear |
|---|---|---|---|---|
| `barrier` | 2 × 0.5 × 0.98 | `style` picket, fold, mesh | 1,500 / 1,140 / 300 | – |
| `cone` | 0.406 × 0.406 × 0.75 | `style` tall, short, motorway | 860 / 364 / 110 | – |
| `work_lamp` | 0.22 × 0.19 × 0.43 | `style` double, dome, single | 1,776 / 1,384 / 56 | – |
| `road_plate` | 2.4 × 1.39 × 0.024 | `style` grip, ramp, plain | 4,928 / 1,512 / 120 | – |
| `sandbag` | 0.6 × 0.36 × 0.15 | `style` long, broad, plump | 4,704 / 2,162 / 28 | – |
| `site_hut` | 3.2 × 3.17 × 2.54 | `style` awning, shutter, plain | 3,348 / 2,868 / 354 | 1.17 |
