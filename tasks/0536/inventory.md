# Task 0536 – inventory of quantities (made by tasks/0536/inventory.py)

## Settings (properties) by kind and how the unit is shown

| kind | Blender unit | unit in its name | unit in the code name | unit in its tooltip | total |
|---|---|---|---|---|---|
| length | 114 | 2 | 2 | 8 | 126 |
| mass | · | 1 | 3 | 2 | 6 |
| speed | 1 | 2 | · | 2 | 5 |
| feed | · | 5 | · | · | 5 |
| turning speed | · | 3 | · | · | 3 |
| angle | 30 | · | 1 | 7 | 38 |
| acceleration | · | 6 | · | · | 6 |
| time | 16 | · | · | · | 16 |
| **total** | **161** | **19** | **6** | **19** | **205** |

### Settings with a hand-written unit: what they store

| kind | stored as | settings |
|---|---|---|
| length | mm | 7 |
| length | m | 5 |
| mass | t | 5 |
| mass | kg | 1 |
| speed | knots | 2 |
| speed | mm/s | 1 |
| speed | m/min | 1 |
| feed | mm/min | 5 |
| turning speed | rpm | 3 |
| angle | ° | 7 |
| angle | deg | 1 |
| acceleration | mm/s² | 3 |
| acceleration | °/s² | 3 |

### Settings by area and kind

| area | length | mass | force | pressure | speed | feed | turning speed | angle | area | volume | flow | acceleration | time | total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CNC / milling | 26 | · | · | · | · | 5 | 2 | 14 | · | · | · | 6 | 6 | 59 |
| cables, hoses, tracks | 24 | 1 | · | · | · | · | · | 4 | · | · | · | · | 1 | 30 |
| clash check | 2 | · | · | · | · | · | · | · | · | · | · | · | · | 2 |
| import + structure | 2 | · | · | · | · | · | · | · | · | · | · | · | · | 2 |
| lifting | 18 | 5 | · | · | · | · | · | 4 | · | · | · | · | · | 27 |
| looks, decals, assets | 5 | · | · | · | · | · | · | 2 | · | · | · | · | · | 7 |
| measure + section | 4 | · | · | · | · | · | · | 1 | · | · | · | · | · | 5 |
| motion | 15 | · | · | · | · | · | · | 5 | · | · | · | · | · | 20 |
| other | 4 | · | · | · | · | · | · | 1 | · | · | · | · | · | 5 |
| people, props, placing | 2 | · | · | · | · | · | · | · | · | · | · | · | 2 | 4 |
| render, video, labels | 8 | · | · | · | 3 | · | 1 | 4 | · | · | · | · | 2 | 18 |
| sea, weather, surroundings | 10 | · | · | · | 2 | · | · | 1 | · | · | · | · | 5 | 18 |
| web 3D page | · | · | · | · | · | · | · | 1 | · | · | · | · | · | 1 |
| welds | 6 | · | · | · | · | · | · | 1 | · | · | · | · | · | 7 |
| **total** | **126** | **6** | **0** | **0** | **5** | **5** | **3** | **38** | **0** | **0** | **0** | **6** | **16** | **205** |

## Hand-written units in texts, by kind and where they go

| kind | panel label | tooltip | setting name | message | error | other text | check line | page text | log | total |
|---|---|---|---|---|---|---|---|---|---|---|
| length | 34 | 52 | 2 | 6 | 30 | 744 | 44 | 5 | · | 917 |
| mass | 4 | 8 | 1 | · | 2 | 56 | 2 | 10 | · | 83 |
| force | 1 | · | · | · | · | 8 | · | · | · | 9 |
| pressure | 1 | · | · | · | · | 9 | · | · | · | 10 |
| speed | 5 | 7 | 2 | · | · | 29 | 4 | · | · | 47 |
| feed | · | · | 5 | · | · | 2 | · | · | · | 7 |
| turning speed | 2 | 2 | 3 | · | · | 10 | · | · | · | 17 |
| angle | 9 | 37 | 1 | 3 | 3 | 216 | 11 | 4 | · | 284 |
| area | · | · | · | · | · | 5 | · | · | · | 5 |
| volume | 1 | 1 | · | · | 2 | 24 | · | 8 | · | 36 |
| flow | 1 | 1 | · | · | · | · | · | · | · | 2 |
| acceleration | · | · | 6 | · | · | 1 | · | · | · | 7 |
| **total** | **58** | **108** | **20** | **9** | **37** | **1104** | **61** | **27** | **0** | **1424** |

## Hand-written units in texts, by area and kind

| area | length | mass | force | pressure | speed | feed | turning speed | angle | area | volume | flow | acceleration | time | total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| CNC / milling | 34 | · | · | · | 1 | · | 1 | 9 | 2 | 2 | 1 | · | · | 50 |
| app, settings, panels | 5 | · | · | · | · | · | · | 3 | · | · | · | · | · | 8 |
| cables, hoses, tracks | 76 | · | 3 | · | 6 | · | · | 19 | · | · | · | · | · | 104 |
| clash check | 3 | · | · | · | · | · | · | · | · | · | · | · | · | 3 |
| house | 1 | · | · | · | · | · | · | 6 | · | · | · | · | · | 7 |
| import + structure | 11 | · | · | · | · | · | · | · | · | · | · | · | · | 11 |
| lessons | 7 | · | · | · | · | 1 | · | 2 | · | · | · | · | · | 10 |
| lifting | 170 | 60 | 4 | 9 | 1 | · | · | 40 | · | 1 | · | · | · | 285 |
| looks, decals, assets | 18 | 2 | · | · | · | · | · | 5 | · | · | · | · | · | 25 |
| measure + section | · | · | · | · | · | · | · | 3 | · | · | · | · | · | 3 |
| motion | 31 | · | · | · | 3 | · | 1 | 5 | · | · | · | · | · | 40 |
| other | 72 | 2 | · | · | 10 | 5 | 5 | 46 | · | 1 | · | 6 | · | 147 |
| owner checks (PC check, test tour, self-test) | 404 | 8 | 2 | 1 | 17 | 1 | 9 | 114 | 3 | 22 | 1 | 1 | · | 583 |
| people, props, placing | 19 | · | · | · | 5 | · | · | 7 | · | · | · | · | · | 31 |
| render, video, labels | 1 | · | · | · | · | · | · | 2 | · | · | · | · | · | 3 |
| sea, weather, surroundings | 39 | 1 | · | · | 4 | · | 1 | 16 | · | 1 | · | · | · | 62 |
| web 3D page | 10 | 10 | · | · | · | · | · | 5 | · | 9 | · | · | · | 34 |
| welds | 16 | · | · | · | · | · | · | 2 | · | · | · | · | · | 18 |
| **total** | **917** | **83** | **9** | **10** | **47** | **7** | **17** | **284** | **5** | **36** | **2** | **7** | **0** | **1424** |

## Hand-written units in texts, by layer (where the code sits) and kind

| layer | length | mass | force | pressure | speed | feed | turning speed | angle | area | volume | flow | acceleration | time | total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| panel code | 55 | 6 | 3 | 2 | 6 | · | 2 | 24 | · | 2 | 1 | · | · | 101 |
| operators | 29 | 3 | · | · | 4 | · | · | 10 | · | · | · | · | · | 46 |
| blender (other) | 379 | 18 | 2 | 3 | 18 | 6 | 7 | 126 | 3 | 13 | · | 6 | · | 581 |
| core | 240 | 43 | 4 | 5 | 10 | · | 1 | 71 | 1 | 8 | 1 | · | · | 384 |
| web page (JS) | 5 | 10 | · | · | · | · | · | 4 | · | 8 | · | · | · | 27 |
| checks | 209 | 3 | · | · | 9 | 1 | 7 | 49 | 1 | 5 | · | 1 | · | 285 |
| **total** | **917** | **83** | **9** | **10** | **47** | **7** | **17** | **284** | **5** | **36** | **2** | **7** | **0** | **1424** |

## Unit words used

| kind | units (places) |
|---|---|
| length | mm (553), m (309), in (16), cm (12), km (12), ft (9), µm (5), inch (1) |
| mass | t (78), kg (5) |
| force | kN (9) |
| pressure | kPa (10) |
| speed | m/min (17), m/s (14), knots (8), kn (6), mm/s (2) |
| feed | mm/min (7) |
| turning speed | rpm (17) |
| angle | ° (270), degrees (7), deg (5), rad (2) |
| area | mm² (3), m² (2) |
| volume | cm³ (12), l (9), L (9), mm³ (3), m³ (1), litres (1), litre (1) |
| flow | l/min (2) |
| acceleration | mm/s² (4), °/s² (3) |

## Files with the most hand-written units

| file | places |
|---|---|
| blender/tour.py | 277 |
| pccheck/checks.py | 272 |
| blender/props.py | 106 |
| core/lifting.py | 44 |
| core/lifting_zones.py | 26 |
| blender/ui_lifting.py | 24 |
| core/lifting_gear.py | 24 |
| core/lifting_path.py | 20 |
| core/lifting_reach.py | 17 |
| core/lifting_hoist.py | 15 |
| core/liquid_lab.py | 15 |
| blender/ui_motion.py | 14 |
| core/finishes.py | 14 |
| core/flex_kinds.py | 14 |
| blender/lifting_rig.py | 13 |
| blender/paths.py | 13 |
| blender/ui_paths.py | 13 |
| core/surroundings.py | 13 |
| core/lifting_set.py | 12 |
| core/people.py | 11 |
| core/sea_types.py | 11 |
| core/tracks.py | 11 |
| blender/lifting.py | 10 |
| blender/spool.py | 10 |
| core/lifting_shapes.py | 10 |
| core/lifting_snap.py | 10 |
| core/place.py | 10 |
| core/tools.py | 10 |
| pccheck/heavy.py | 10 |
| web/fr_tools.js | 10 |
