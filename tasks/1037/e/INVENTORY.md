# 1037e · What is in the trucks

Counted before and after the change on the same fourteen open bodies. Numbers are uses in this set of trucks. There is no single count for all truck lengths, doors or loads. The four extra choices have their own columns below.

| What to look for | Number in the fourteen revised bodies |
|---|---:|
| Spare wheels on the workshop rack | 6 |
| Wheels on two covered cars, one in the box and one under the awning | 8 |
| Valve stems and clip weights, one pair per wheel | 14 |
| Racks of spare wheels | 1 |
| Jacks in floor cradles | 1 |
| Fuel cans | 1 |
| Bench tops | 5 |
| Tool boards | 1 |
| Spanners | 9 |
| Screwdrivers | 11 |
| Hammers | 2 |
| Open parts bins | 13 |
| Vices | 1 |
| Socket sets | 1 |
| Drawer labels on tool cabinets | 24 |
| Drawers pulled out | 1 |
| Rows of parcel shelves | 8 |
| Slotted uprights, counted at the feet | 11 |
| Parcels | 88 |
| Mail totes | 9 |
| Catering trolleys | 33 |
| Roll cages | 18 |
| Pallets under cartons and crates | 32 |
| Cartons on pallets | 404 |
| Crates | 616 |
| Gas bottles | 2 |
| Lashing fittings | 10 |
| Load bars | 4 |
| Strap ratchets | 7 |
| Meat rails | 5 |
| Meat hooks | 155 |
| Horse partitions | 4 |
| Livestock gates, counted by the centre latch | 4 |
| Stage lamps | 9 |
| Light strips with end caps | 37 |
| Pairs of covered sockets | 3 |
| Cable ducts with snap covers | 2 |
| Awning posts | 7 |
| Lift platforms, counted at the main edge markers | 1 |
| Chairs | 4 |
| Storage benches | 3 |
| Tables | 1 |
| Safes | 18 |
| Cash boxes | 22 |

## Cost

The [measurement script](measure.py) lists the exact choices. Default lengths except the 9 m race team truck. Extra choices are the mobile library and clinic with the side out, a car box with wheel nets and a 9.6 m workshop. Starting tree 54b4e31f6 includes the 1036b prerequisite.

From the root of each tree, use the same script with `PYTHONPATH=.:tests` and Blender's Python with bpy. The default counts geometry before the limit and after it. Use `--normal` for the time column, the median of seven builds of the body after one warm-up, in ms. CPU 2, one OpenBLAS thread, Linux. This measures building a body, excluding the cab, frame, material loading and picture rendering.

| Body | Close before → after, raw | Close before → after, fitted | Normal before → after, raw | Normal before → after, fitted | Normal ms before → after | Time ratio |
|---|---:|---:|---:|---:|---:|---:|
| race_team | 89210 → 89248 | 79464 → 79575 | 9964 → 9964 | 8936 → 8936 | 582.65 → 638.81 | 1.10× |
| car_box | 47488 → 60588 | 47488 → 60588 | 5212 → 5212 | 5212 → 5212 | 82.3 → 105.21 | 1.28× |
| parcel | 57240 → 54128 | 57240 → 54128 | 5032 → 5032 | 5032 → 5032 | 128.67 → 112.43 | 0.87× |
| catering | 74176 → 78508 | 74176 → 78508 | 8268 → 8268 | 8268 → 8268 | 255.66 → 192.52 | 0.75× |
| horse_box | 44178 → 46134 | 44178 → 46134 | 7614 → 7902 | 7614 → 7902 | 162.19 → 173.0 | 1.07× |
| livestock | 23980 → 24972 | 23980 → 24972 | 4368 → 4368 | 4368 → 4368 | 89.77 → 89.28 | 0.99× |
| food_truck | 51476 → 53776 | 51476 → 53776 | 7310 → 7310 | 7310 → 7310 | 179.42 → 177.42 | 0.99× |
| stage | 66328 → 68728 | 66328 → 68728 | 10046 → 10046 | 8960 → 8960 | 826.2 → 795.8 | 0.96× |
| mobile_room | 57892 → 59440 | 57892 → 59440 | 7406 → 7406 | 7406 → 7406 | 199.41 → 186.6 | 0.94× |
| money | 52616 → 53140 | 52616 → 53140 | 6770 → 6770 | 6770 → 6770 | 171.79 → 143.14 | 0.83× |
| reefer | 67152 → 76946 | 67152 → 76946 | 7804 → 7804 | 7804 → 7804 | 146.63 → 179.09 | 1.22× |
| beverage | 66828 → 69732 | 66828 → 69732 | 6640 → 6640 | 6640 → 6640 | 106.32 → 120.16 | 1.13× |
| curtain | 52896 → 57904 | 52896 → 57904 | 6136 → 6136 | 6136 → 6136 | 130.53 → 118.93 | 0.91× |
| box | 57120 → 61672 | 57120 → 61672 | 7008 → 7008 | 7008 → 7008 | 178.15 → 199.41 | 1.12× |
| library | 56736 → 59136 | 56736 → 59136 | 7342 → 7342 | 7342 → 7342 | 201.68 → 263.67 | 1.31× |
| clinic | 54412 → 55424 | 54412 → 55424 | 8578 → 8578 | 8578 → 8578 | 173.54 → 231.47 | 1.33× |
| nets | 48608 → 60908 | 48608 → 60908 | 6364 → 6364 | 6364 → 6364 | 133.61 → 164.03 | 1.23× |
| large | 91922 → 92020 | 79364 → 79459 | 10724 → 10724 | 9000 → 9000 | 1079.79 → 1126.11 | 1.04× |

Across all 18 bodies the sum of the Normal medians went from 4,828.31 to 5,017.08 ms (1.04×). Peak ratio 1.33×, below 1.5×. Normal triangles after fitting went from 128,748 to 129,036. Only the horse box changed. The rear leaf now fits, so it has four partitions instead of three.

To compare the same number on both builds, I also ran the open horse box with two stalls (`horses=2`). Three partitions in each, 7,058 triangles at Normal in both, 192.39 → 160.03 ms. Close 39,686 → 40,922. This separate check is outside the totals.

## All placed pieces

One use here is one named mesh in the close model before the triangle limit. A complete wheel uses several meshes, and a single mesh can contain a row of fasteners. The count includes the shell and exterior fittings too, so no filtering by name can hide a change. A name with fewer uses can mean the piece now has a more specific name or is made in one turning.

| Piece | Fourteen before | Fourteen after | Extra before | Extra after |
|---|---:|---:|---:|---:|
| AIR BOTTLE | 0 | 0 | 3 | 3 |
| AIR GRILLE | 22 | 22 | 0 | 0 |
| AIR GUARD | 11 | 11 | 0 | 0 |
| AIR HOSE | 0 | 0 | 1 | 1 |
| AIR PIPE | 0 | 0 | 1 | 1 |
| AIR REEL | 0 | 0 | 2 | 2 |
| AIR REGULATOR | 0 | 0 | 1 | 1 |
| ARMOUR BAND | 16 | 16 | 0 | 0 |
| BACKDROP | 5 | 5 | 0 | 0 |
| BACKDROP BAR | 3 | 3 | 0 | 0 |
| BALANCE WEIGHT | 0 | 14 | 0 | 14 |
| BAR EXTENSION | 0 | 4 | 0 | 0 |
| BAR FOOT | 0 | 8 | 0 | 0 |
| BAR LATCH | 10 | 10 | 0 | 0 |
| BAR LEVER | 0 | 4 | 0 | 0 |
| BAR LOCK | 0 | 4 | 0 | 0 |
| BAR PAD | 0 | 8 | 0 | 0 |
| BEAD RIB | 0 | 14 | 0 | 14 |
| BEAM BRACKET | 770 | 770 | 250 | 250 |
| BEAM STRIP | 28 | 28 | 8 | 8 |
| BELT END | 0 | 16 | 0 | 0 |
| BENCH BOX | 3 | 3 | 3 | 3 |
| BENCH CUSHION | 6 | 6 | 6 | 6 |
| BENCH NOSING | 0 | 5 | 0 | 3 |
| BENCH TOP | 5 | 5 | 3 | 3 |
| BIN | 0 | 0 | 2 | 2 |
| BLIND | 44 | 44 | 44 | 44 |
| BODY BEAM | 28 | 28 | 8 | 8 |
| BODY FLOOR | 14 | 14 | 4 | 4 |
| BOLT GRIP | 0 | 4 | 0 | 0 |
| BOLT HOUSING | 3 | 3 | 0 | 0 |
| BOOK RAIL | 0 | 0 | 0 | 38 |
| BOOK SPINE | 0 | 0 | 221 | 221 |
| BOOKCASE | 0 | 0 | 66 | 66 |
| BOOKEND | 0 | 0 | 16 | 16 |
| BOOKS | 0 | 0 | 659 | 659 |
| BOTTLE CAP | 16 | 16 | 0 | 0 |
| BOTTLE FOOT | 0 | 2 | 0 | 0 |
| BOTTLE STRAP | 0 | 0 | 1 | 0 |
| BOTTLE WELD | 0 | 2 | 0 | 0 |
| BOX DOOR | 14 | 14 | 0 | 0 |
| BOX FRONT | 14 | 14 | 4 | 4 |
| BOX HINGE | 642 | 642 | 0 | 0 |
| BOX LINING | 53 | 53 | 14 | 14 |
| BOX WALL | 26 | 26 | 8 | 8 |
| BRACE CLAMP | 12 | 12 | 0 | 0 |
| BRIDGE | 1 | 1 | 0 | 0 |
| BRIDGE BEAM | 2 | 2 | 0 | 0 |
| BRIDGE BUMPER | 1 | 1 | 0 | 0 |
| BRIDGE GATE | 2 | 2 | 0 | 0 |
| BRIDGE GUIDE | 2 | 2 | 0 | 0 |
| BRIDGE LUG | 2 | 2 | 0 | 0 |
| BRIDGE PIN | 2 | 2 | 0 | 0 |
| BRIDGE RAIL | 18 | 18 | 0 | 0 |
| BRIDGE TRAY | 2 | 2 | 0 | 0 |
| BRIDGE TREAD | 16 | 16 | 0 | 0 |
| BRIDGE WIRE | 4 | 4 | 0 | 0 |
| BRIDLE | 1 | 1 | 0 | 0 |
| BULB | 24 | 24 | 0 | 0 |
| BULB WIRE | 3 | 3 | 0 | 0 |
| CABLE DUCT | 12 | 12 | 5 | 5 |
| CABLE PIPE | 1 | 4 | 0 | 3 |
| CAGE BASE | 18 | 18 | 0 | 0 |
| CAGE BOARD | 18 | 18 | 0 | 0 |
| CAGE BUMPER | 72 | 72 | 0 | 0 |
| CAGE DOOR | 5 | 5 | 0 | 0 |
| CAGE FORK | 0 | 40 | 0 | 0 |
| CAGE FRAME | 150 | 150 | 0 | 0 |
| CAGE LABEL | 66 | 66 | 0 | 0 |
| CAGE LOAD | 135 | 135 | 0 | 0 |
| CAGE WHEEL | 144 | 72 | 0 | 0 |
| CAGE WIRE | 226 | 226 | 0 | 0 |
| CAMERA | 6 | 6 | 0 | 0 |
| CAN BELT | 0 | 3 | 0 | 3 |
| CAN CAP | 0 | 1 | 0 | 1 |
| CAN CLASP | 0 | 1 | 0 | 1 |
| CAN CRADLE | 0 | 1 | 0 | 1 |
| CAN HANDLE | 0 | 3 | 0 | 3 |
| CAN PRESSING | 0 | 2 | 0 | 2 |
| CAN SEAM | 0 | 1 | 0 | 1 |
| CANOPY SEAM | 0 | 7 | 0 | 10 |
| CANT RAIL | 2 | 2 | 0 | 0 |
| CAR UNDERSIDE | 2 | 2 | 2 | 2 |
| CAR WHEEL | 8 | 8 | 8 | 8 |
| CAR WHEEL RIM | 16 | 8 | 16 | 8 |
| CARD CLIP | 0 | 33 | 0 | 0 |
| CARGO BAR | 12 | 4 | 0 | 0 |
| CARTON JOINT | 0 | 64 | 0 | 0 |
| CARTON TAPE | 404 | 404 | 0 | 0 |
| CARTONS | 404 | 404 | 0 | 0 |
| CASTOR AXLE | 0 | 164 | 0 | 0 |
| CASTOR FORK | 0 | 328 | 0 | 0 |
| CASTOR HUB | 0 | 132 | 0 | 0 |
| CASTOR PLATE | 0 | 164 | 0 | 0 |
| CHAIR BACK | 4 | 4 | 1 | 1 |
| CHAIR FOOT | 44 | 44 | 11 | 11 |
| CHAIR SEAT | 4 | 4 | 1 | 1 |
| CHIMNEY | 5 | 5 | 0 | 0 |
| CHIMNEY FLANGE | 1 | 1 | 0 | 0 |
| CONTOUR TAPE | 150 | 150 | 52 | 52 |
| COOKER KNOB | 4 | 4 | 0 | 0 |
| COOLER | 2 | 2 | 0 | 0 |
| COOLER CATCH | 6 | 6 | 0 | 0 |
| COOLER FRAME | 3 | 3 | 0 | 0 |
| COOLER GRILLE | 1 | 1 | 0 | 0 |
| COOLER PANEL | 3 | 3 | 0 | 0 |
| COOLER PIPE | 8 | 8 | 0 | 0 |
| COOLER SEAM | 1 | 1 | 0 | 0 |
| COOLER SLAT | 35 | 35 | 0 | 0 |
| CORNER CAP | 56 | 56 | 16 | 16 |
| CORNER POST | 28 | 28 | 8 | 8 |
| COUCH | 0 | 0 | 1 | 1 |
| COUCH CUSHION | 0 | 0 | 2 | 2 |
| COUCH PANEL | 0 | 0 | 0 | 1 |
| COUCH PAPER | 0 | 0 | 1 | 1 |
| COUCH PIPING | 0 | 0 | 0 | 1 |
| COUCH ROLL | 0 | 0 | 4 | 4 |
| COUNTER | 1 | 1 | 0 | 0 |
| COUNTER ARM | 6 | 6 | 0 | 0 |
| COVERED CAR | 2 | 2 | 2 | 2 |
| CRATE BAND | 0 | 64 | 0 | 0 |
| CRATE GRIP | 194 | 194 | 0 | 0 |
| CRATE RIB | 0 | 308 | 0 | 0 |
| CRATE RIM | 154 | 154 | 0 | 0 |
| CRATE SLOT | 462 | 0 | 0 | 0 |
| CRATES | 616 | 616 | 0 | 0 |
| CROSS BEARER | 192 | 192 | 64 | 64 |
| CUPBOARD | 9 | 9 | 6 | 6 |
| CUPBOARD DOOR | 44 | 44 | 40 | 40 |
| CUPBOARD GRIP | 44 | 44 | 40 | 40 |
| CURTAIN | 2 | 2 | 1 | 1 |
| CURTAIN TRACK | 0 | 0 | 5 | 5 |
| CUSHION JOINT | 0 | 6 | 0 | 8 |
| CUSHION SEAM | 0 | 3 | 0 | 3 |
| CUTTING BOARD | 1 | 1 | 0 | 0 |
| DECK | 1 | 1 | 0 | 0 |
| DECK EDGE | 2 | 2 | 0 | 0 |
| DECK POST | 4 | 4 | 4 | 4 |
| DECK RIB | 9 | 9 | 10 | 10 |
| DECK ROLLER | 8 | 8 | 8 | 8 |
| DECK SIDE | 2 | 2 | 2 | 2 |
| DECK SLIDE | 4 | 4 | 4 | 4 |
| DESK | 28 | 28 | 7 | 7 |
| DESK DRAWERS | 28 | 28 | 7 | 7 |
| DESK LEAD | 0 | 8 | 0 | 2 |
| DOOR BEAD | 1 | 1 | 0 | 0 |
| DOOR BOWL | 32 | 32 | 16 | 16 |
| DOOR CATCH | 90 | 90 | 48 | 48 |
| DOOR EDGING | 39 | 39 | 7 | 7 |
| DOOR HOLDER | 42 | 42 | 0 | 0 |
| DOOR KEEPER | 18 | 18 | 12 | 12 |
| DOOR KICK PLATE | 23 | 23 | 6 | 6 |
| DOOR KNOB | 18 | 18 | 12 | 12 |
| DOOR SEAL | 85 | 85 | 0 | 0 |
| DOOR STAY | 1 | 1 | 0 | 0 |
| DRAIN CUP | 1 | 1 | 0 | 0 |
| DRAWER BED | 0 | 1 | 0 | 1 |
| DRAWER CASTOR | 16 | 16 | 4 | 4 |
| DRAWER FORK | 0 | 32 | 0 | 8 |
| DRAWER LABEL | 24 | 24 | 24 | 24 |
| DRAWER RUNNER | 0 | 2 | 0 | 2 |
| DRAWER SIDE | 0 | 2 | 0 | 2 |
| DRAWER SOCKET | 0 | 7 | 0 | 7 |
| DRINKER | 8 | 8 | 0 | 0 |
| DRIP RAIL | 12 | 12 | 6 | 6 |
| DUCT LID | 0 | 2 | 0 | 1 |
| EDGE SCREW | 0 | 8 | 0 | 8 |
| END MARKER | 56 | 56 | 16 | 16 |
| END POST | 4 | 4 | 0 | 0 |
| EVAPORATOR | 1 | 1 | 0 | 0 |
| EVAPORATOR DRAIN | 1 | 1 | 0 | 0 |
| EVAPORATOR SEAM | 2 | 2 | 0 | 0 |
| EVAPORATOR TRAY | 1 | 1 | 0 | 0 |
| EXTINGUISHER | 20 | 20 | 10 | 10 |
| EXTINGUISHER BRACKET | 8 | 8 | 4 | 4 |
| FAN | 89 | 89 | 0 | 0 |
| FLAG | 8 | 8 | 8 | 8 |
| FLAG FOOT | 4 | 4 | 4 | 4 |
| FLAG POLE | 4 | 4 | 4 | 4 |
| FLAP CATCH | 16 | 16 | 4 | 4 |
| FLAP RIB | 3 | 3 | 0 | 0 |
| FLOOR DRAIN | 57 | 57 | 16 | 16 |
| FLOOR JOINT | 20 | 20 | 12 | 12 |
| FLOOR RIB | 58 | 58 | 0 | 0 |
| FLOOR SEAL | 4 | 4 | 0 | 0 |
| FOLD LINK | 4 | 4 | 0 | 0 |
| FOLDER | 10 | 10 | 0 | 0 |
| FRIDGE | 2 | 2 | 0 | 0 |
| FRIDGE DOOR | 1 | 1 | 0 | 0 |
| FRIDGE GRIP | 1 | 1 | 0 | 0 |
| FRIDGE PANEL | 1 | 1 | 0 | 0 |
| FRONT RAIL | 14 | 14 | 4 | 4 |
| FRONT SILL | 14 | 14 | 4 | 4 |
| FUEL CAN | 0 | 1 | 0 | 1 |
| GAS BOTTLE | 6 | 4 | 0 | 0 |
| GAS HOSE | 2 | 2 | 0 | 0 |
| GAS INLET | 0 | 2 | 0 | 0 |
| GAS REGULATOR | 2 | 2 | 0 | 0 |
| GAS SCREEN | 1 | 1 | 0 | 0 |
| GAS SELECTOR | 0 | 1 | 0 | 0 |
| GAS SPRING | 4 | 4 | 0 | 0 |
| GAS SPRING ROD | 4 | 4 | 0 | 0 |
| GAS STRUT | 28 | 28 | 0 | 0 |
| GAS TRAY | 1 | 1 | 0 | 0 |
| GAS UNION | 0 | 2 | 0 | 0 |
| GATE | 40 | 40 | 0 | 0 |
| GATE BOLT | 0 | 4 | 0 | 0 |
| GATE HINGE | 16 | 16 | 0 | 0 |
| GATE LATCH | 4 | 4 | 0 | 0 |
| GATE PANEL | 8 | 8 | 0 | 0 |
| GATE PIN | 0 | 16 | 0 | 0 |
| GLOVE BOX | 0 | 0 | 6 | 6 |
| GRAB HANDLE | 21 | 21 | 12 | 12 |
| GRAB RAIL | 1 | 1 | 0 | 0 |
| GRILL | 2 | 2 | 0 | 0 |
| GRILL BAR | 10 | 10 | 0 | 0 |
| GRILLED | 5 | 5 | 0 | 0 |
| GROUND PAD | 12 | 12 | 8 | 8 |
| GUIDE BRACKET | 2 | 2 | 2 | 2 |
| HALTER | 6 | 6 | 0 | 0 |
| HAMMER PEG | 0 | 4 | 0 | 4 |
| HANDLE CATCH | 116 | 116 | 4 | 4 |
| HEAD GRILLE | 24 | 32 | 0 | 0 |
| HEADREST PIVOT | 0 | 0 | 0 | 2 |
| HOOD | 1 | 1 | 0 | 0 |
| HOOD EDGE | 1 | 1 | 0 | 0 |
| HOOD FILTER | 36 | 36 | 0 | 0 |
| HOOD LAMP | 1 | 1 | 0 | 0 |
| HOOK COLLAR | 0 | 12 | 0 | 0 |
| HOOK SHOE | 0 | 155 | 0 | 0 |
| HOT PLATE | 4 | 4 | 0 | 0 |
| INNER DECK | 1 | 1 | 1 | 1 |
| INSIDE LAMP | 78 | 78 | 44 | 44 |
| JACK ARM | 0 | 1 | 0 | 1 |
| JACK CLIP | 0 | 3 | 0 | 3 |
| JACK FRAME | 0 | 2 | 0 | 2 |
| JACK GRIP | 0 | 1 | 0 | 1 |
| JACK HANDLE | 0 | 1 | 0 | 1 |
| JACK PIN | 0 | 4 | 0 | 4 |
| JACK RAM | 0 | 1 | 0 | 1 |
| JACK SADDLE | 0 | 2 | 0 | 2 |
| JACK STOP | 0 | 6 | 0 | 6 |
| JACK WHEEL | 0 | 4 | 0 | 4 |
| KEYBOARD | 8 | 8 | 2 | 2 |
| KEYPAD | 2 | 2 | 0 | 0 |
| KICK PLATE | 2 | 2 | 0 | 0 |
| KICK RETURN | 0 | 8 | 0 | 0 |
| LAMP BEZEL | 0 | 74 | 0 | 44 |
| LAMP CAP | 0 | 74 | 0 | 44 |
| LAMP FOOT | 28 | 28 | 8 | 8 |
| LAMP LEAD | 0 | 9 | 0 | 0 |
| LAMP YOKE | 0 | 18 | 0 | 0 |
| LANDING | 1 | 1 | 0 | 0 |
| LANDING EDGE | 2 | 2 | 0 | 0 |
| LANDING FLOOR | 1 | 1 | 0 | 0 |
| LANDING LEG | 12 | 12 | 0 | 0 |
| LANDING RAIL | 8 | 8 | 0 | 0 |
| LANDING STEP | 4 | 4 | 0 | 0 |
| LASHING POINT | 12 | 12 | 12 | 12 |
| LASHING RAIL | 30 | 30 | 18 | 18 |
| LASHING RING | 12 | 12 | 12 | 12 |
| LASHING SLOT | 20 | 0 | 12 | 0 |
| LEG BEAM | 4 | 4 | 0 | 0 |
| LEG BRACE | 6 | 6 | 0 | 0 |
| LEG HOSE | 24 | 24 | 16 | 16 |
| LEG PIN | 8 | 8 | 0 | 0 |
| LEG PLATE | 8 | 8 | 0 | 0 |
| LEG SCREW | 8 | 8 | 0 | 0 |
| LEVEL LEG | 24 | 24 | 16 | 16 |
| LEVEL LEG FOOT | 24 | 24 | 16 | 16 |
| LEVEL LEG GLAND | 12 | 12 | 8 | 8 |
| LEVEL LEG PORT | 24 | 24 | 16 | 16 |
| LID HINGE | 0 | 6 | 0 | 6 |
| LID KNOB | 0 | 1 | 0 | 0 |
| LID TAB | 0 | 3 | 0 | 3 |
| LIFT ARM | 2 | 2 | 2 | 2 |
| LIFT CHAIN | 2 | 2 | 2 | 2 |
| LIFT GUIDE | 2 | 2 | 2 | 2 |
| LIFT GUIDE FOOT | 2 | 2 | 2 | 2 |
| LIFT HEAD | 2 | 2 | 2 | 2 |
| LIFT PIN | 2 | 2 | 2 | 2 |
| LIFT SHOE | 2 | 2 | 2 | 2 |
| LIFT SWITCH | 4 | 4 | 4 | 4 |
| LIGHT STRIP | 2 | 2 | 0 | 0 |
| LINING JOINT | 18 | 18 | 0 | 0 |
| LINK FOOT | 4 | 4 | 0 | 0 |
| LINK PIN | 4 | 4 | 0 | 0 |
| LOAD STRAP | 3 | 3 | 0 | 3 |
| LOADING BOARD | 6 | 6 | 6 | 6 |
| LOCK BAR | 31 | 31 | 1 | 1 |
| LOCK CAM | 58 | 58 | 2 | 2 |
| LOCK GUIDE | 137 | 137 | 3 | 3 |
| LOCK HANDLE | 319 | 319 | 11 | 11 |
| LOCK KEEPER | 232 | 232 | 8 | 8 |
| LOCK PANEL | 4 | 4 | 0 | 0 |
| LOUDSPEAKER | 6 | 6 | 0 | 0 |
| LOUDSPEAKER GRILLE | 12 | 12 | 0 | 0 |
| LUG SEAT | 0 | 70 | 0 | 70 |
| MAILER | 54 | 54 | 0 | 0 |
| MANGER | 3 | 3 | 0 | 0 |
| MAT | 1 | 1 | 0 | 0 |
| MEAT HOOK | 155 | 155 | 0 | 0 |
| MEAT RAIL | 5 | 5 | 0 | 0 |
| MEAT RAIL BEAM | 5 | 5 | 0 | 0 |
| MEAT RAIL HANGER | 25 | 25 | 0 | 0 |
| MENU BOARD | 1 | 1 | 0 | 0 |
| MICROPHONE | 4 | 4 | 0 | 0 |
| MICROPHONE STAND | 4 | 4 | 0 | 0 |
| MIDDLE WALL | 12 | 12 | 0 | 0 |
| MONEY BOX | 22 | 22 | 0 | 0 |
| MONEY BOX GRIP | 22 | 22 | 0 | 0 |
| MONEY BOX SEAL | 22 | 22 | 0 | 0 |
| MONITOR | 2 | 2 | 0 | 0 |
| MONITOR GRILLE | 2 | 2 | 0 | 0 |
| MOUSE | 4 | 4 | 1 | 1 |
| NAPKINS | 2 | 2 | 0 | 0 |
| NET ANCHOR | 0 | 0 | 0 | 8 |
| ORDER SHELF | 1 | 1 | 0 | 0 |
| ORDER SHELF ARM | 6 | 6 | 0 | 0 |
| PACKING BAND | 0 | 128 | 0 | 0 |
| PAD FASTENER | 0 | 16 | 0 | 0 |
| PAD PIPING | 0 | 8 | 0 | 0 |
| PALLET BLOCK | 288 | 288 | 0 | 0 |
| PALLET BOARD | 288 | 352 | 0 | 0 |
| PAN | 2 | 2 | 0 | 0 |
| PAN FOOD | 60 | 60 | 0 | 0 |
| PAN LID | 4 | 4 | 0 | 0 |
| PANEL JOINT | 39 | 39 | 24 | 24 |
| PANEL SCREW | 0 | 0 | 0 | 4 |
| PAPERS | 4 | 4 | 1 | 1 |
| PARCEL BELT | 0 | 8 | 0 | 0 |
| PARCEL LABEL | 61 | 61 | 0 | 0 |
| PARCEL TAPE | 43 | 43 | 0 | 0 |
| PARCELS | 88 | 88 | 0 | 0 |
| PARTITION | 4 | 4 | 3 | 3 |
| PARTITION DOOR | 3 | 3 | 2 | 2 |
| PARTITION EDGE | 3 | 3 | 2 | 2 |
| PARTITION GRIP | 6 | 6 | 4 | 4 |
| PARTS | 13 | 13 | 13 | 13 |
| PARTS BOX | 39 | 39 | 39 | 39 |
| PARTS RAIL | 1 | 1 | 1 | 1 |
| PIN WELL | 0 | 6 | 0 | 6 |
| PIVOT BRACKET | 0 | 8 | 0 | 0 |
| PIVOT SLEEVE | 0 | 8 | 0 | 0 |
| PLANT | 18 | 18 | 0 | 0 |
| PLANT POT | 2 | 2 | 0 | 0 |
| PLATFORM EDGE | 0 | 4 | 0 | 4 |
| PLATFORM GRIP | 0 | 16 | 0 | 16 |
| PLINTH | 4 | 4 | 2 | 2 |
| POST FOOT | 0 | 11 | 0 | 0 |
| POST RETURN | 0 | 22 | 0 | 0 |
| POT | 2 | 2 | 0 | 0 |
| POT EAR | 0 | 2 | 0 | 0 |
| PULL HANDLE | 4 | 4 | 4 | 4 |
| PUMP SOCKET | 0 | 1 | 0 | 1 |
| RACK BACK | 2 | 2 | 0 | 0 |
| RACK BOLT | 0 | 4 | 0 | 4 |
| RACK BRACE | 0 | 2 | 0 | 2 |
| RACK CHEEK | 4 | 4 | 0 | 0 |
| RACK FOOT | 0 | 4 | 0 | 4 |
| RACK GUSSET | 0 | 2 | 0 | 2 |
| RACK LIP | 0 | 16 | 0 | 0 |
| RACK SHELF | 18 | 18 | 0 | 0 |
| RACK TIE | 0 | 2 | 0 | 2 |
| RACK TYRE | 6 | 6 | 6 | 6 |
| RACK TYRE RIM | 12 | 6 | 12 | 6 |
| RAFTER PIN | 0 | 14 | 0 | 20 |
| RAFTER SOCKET | 0 | 14 | 0 | 20 |
| RAIL FERRULE | 0 | 0 | 0 | 76 |
| RAIL STOP | 0 | 10 | 0 | 0 |
| RAM BRACKET | 2 | 2 | 0 | 0 |
| RAM FOOT | 2 | 2 | 0 | 0 |
| RAMP | 2 | 2 | 0 | 0 |
| RAMP BATTEN | 29 | 29 | 0 | 0 |
| RAMP CATCH | 4 | 4 | 0 | 0 |
| RAMP EDGE | 8 | 8 | 0 | 0 |
| RAMP FLOOR | 2 | 2 | 0 | 0 |
| RAMP FOOT | 8 | 8 | 0 | 0 |
| RAMP GATE | 24 | 24 | 0 | 0 |
| RAMP HINGE | 6 | 6 | 0 | 0 |
| RAMP PANEL | 4 | 4 | 0 | 0 |
| RAMP RIB | 6 | 6 | 0 | 0 |
| RAMP SPRING | 4 | 4 | 0 | 0 |
| RAMP TOE | 2 | 2 | 0 | 0 |
| RAMP TOE LIP | 2 | 2 | 0 | 0 |
| RATCHET LEVER | 0 | 14 | 0 | 6 |
| RATCHET PAWL | 0 | 7 | 0 | 3 |
| RATCHET PIN | 0 | 21 | 0 | 9 |
| REAR DOOR TOP | 2 | 2 | 0 | 0 |
| REAR HEAD | 14 | 14 | 4 | 4 |
| REAR POST | 28 | 28 | 8 | 8 |
| REAR SILL | 14 | 14 | 4 | 4 |
| REAR WALL | 3 | 3 | 2 | 2 |
| REEL ARBOR | 0 | 0 | 0 | 1 |
| REEL FLANGE | 0 | 0 | 0 | 2 |
| REGULATOR NECK | 0 | 0 | 0 | 1 |
| RIM SPOKE | 0 | 140 | 0 | 140 |
| RIVET ROW | 126 | 126 | 36 | 36 |
| ROOF BOW | 125 | 125 | 47 | 47 |
| ROOF COVER | 2 | 2 | 0 | 0 |
| ROOF LINING | 13 | 13 | 4 | 4 |
| ROOF PROP | 4 | 4 | 0 | 0 |
| ROOF RAIL | 58 | 58 | 40 | 40 |
| ROOF RAM | 2 | 2 | 0 | 0 |
| ROOF RAM ROD | 2 | 2 | 0 | 0 |
| ROOF SHEET | 13 | 13 | 4 | 4 |
| RUBBER BUFFER | 88 | 88 | 16 | 16 |
| RUNNER STOP | 0 | 2 | 0 | 2 |
| SADDLE | 6 | 6 | 0 | 0 |
| SADDLE ARM | 2 | 2 | 0 | 0 |
| SADDLE GROOVE | 0 | 3 | 0 | 3 |
| SADDLE SPINE | 1 | 1 | 0 | 0 |
| SAFE | 18 | 18 | 0 | 0 |
| SAFE DOOR | 18 | 18 | 0 | 0 |
| SAFE HINGE | 36 | 36 | 0 | 0 |
| SAFE LABEL | 18 | 18 | 0 | 0 |
| SAFE LOCK | 36 | 36 | 0 | 0 |
| SAFE RAIL | 2 | 2 | 0 | 0 |
| SAUCE BOTTLE | 4 | 4 | 0 | 0 |
| SCISSOR ARM | 4 | 4 | 0 | 0 |
| SCISSOR FRAME | 3 | 3 | 0 | 0 |
| SCISSOR LUG | 8 | 8 | 0 | 0 |
| SCISSOR PIN | 9 | 9 | 0 | 0 |
| SCISSOR RAM | 4 | 4 | 0 | 0 |
| SCISSOR RAM ROD | 4 | 4 | 0 | 0 |
| SCISSOR ROLLER | 4 | 4 | 0 | 0 |
| SCISSOR TRACK | 2 | 2 | 0 | 0 |
| SCREEN | 4 | 4 | 1 | 1 |
| SCREEN FACE | 4 | 4 | 1 | 1 |
| SCREEN FOOT | 8 | 8 | 2 | 2 |
| SCREW HEADS | 1108 | 1108 | 261 | 261 |
| SELECTOR KNOB | 0 | 1 | 0 | 0 |
| SHELF | 8 | 8 | 0 | 0 |
| SHELF BEARER | 0 | 44 | 0 | 0 |
| SHELF EDGE | 8 | 8 | 0 | 0 |
| SHELF HOOK | 0 | 44 | 0 | 0 |
| SHELF LABEL | 0 | 0 | 38 | 38 |
| SHELF POST | 22 | 22 | 0 | 0 |
| SHELF STOP | 0 | 16 | 0 | 0 |
| SHIPPING LABEL | 0 | 108 | 0 | 0 |
| SHUTTER | 1 | 1 | 0 | 0 |
| SHUTTER BRUSH | 2 | 2 | 0 | 0 |
| SHUTTER DRUM | 12 | 12 | 0 | 0 |
| SHUTTER FOOT | 3 | 3 | 0 | 0 |
| SHUTTER GUIDE | 2 | 2 | 0 | 0 |
| SHUTTER LOCK | 3 | 3 | 0 | 0 |
| SHUTTER STRAP | 2 | 2 | 0 | 0 |
| SIDE DOOR | 10 | 10 | 7 | 7 |
| SIDE DOOR FRAME | 26 | 26 | 12 | 12 |
| SIDE DOOR HINGE | 199 | 199 | 120 | 120 |
| SIDE DOOR LINING | 11 | 11 | 7 | 7 |
| SIDE DOOR SEAL | 34 | 34 | 21 | 21 |
| SIDE FLAP | 2 | 2 | 0 | 0 |
| SIDE FLAP LINING | 2 | 2 | 0 | 0 |
| SIDE FLAP RIM | 4 | 4 | 0 | 0 |
| SIDE FLAP SEAL | 4 | 4 | 0 | 0 |
| SIDE MARKER | 98 | 98 | 30 | 30 |
| SIDE PLANK | 32 | 32 | 0 | 0 |
| SIDE POST | 12 | 12 | 0 | 0 |
| SIDE SILL | 28 | 28 | 8 | 8 |
| SILL GRIP | 696 | 696 | 200 | 200 |
| SILL STRIP | 88 | 88 | 16 | 16 |
| SINK | 2 | 2 | 2 | 2 |
| SINK DRAIN | 1 | 1 | 1 | 1 |
| SINK RIM | 1 | 1 | 1 | 1 |
| SLIDE BEAM | 4 | 4 | 6 | 6 |
| SLIDE BRACKET | 4 | 4 | 6 | 6 |
| SLIDE CARRIER | 8 | 8 | 0 | 0 |
| SLIDE EDGE | 2 | 2 | 3 | 3 |
| SLIDE END | 4 | 4 | 6 | 6 |
| SLIDE FLOOR | 2 | 2 | 3 | 3 |
| SLIDE RAIL | 2 | 2 | 0 | 0 |
| SLIDE ROLLER | 8 | 8 | 0 | 0 |
| SLIDE ROOF | 2 | 2 | 3 | 3 |
| SLIDE SEAL | 2 | 2 | 3 | 3 |
| SLIDE SLEEVE | 4 | 4 | 6 | 6 |
| SLIDE STOP | 3 | 3 | 0 | 0 |
| SLIDE THRESHOLD | 12 | 12 | 18 | 18 |
| SLIDE WALL | 2 | 2 | 3 | 3 |
| SLIDING LEAF | 1 | 1 | 0 | 0 |
| SOCKET | 10 | 10 | 10 | 10 |
| SOCKET BORE | 0 | 1 | 0 | 1 |
| SOCKET BOX | 9 | 3 | 9 | 3 |
| SOCKET INSERT | 0 | 3 | 0 | 3 |
| SOCKET LID | 0 | 6 | 0 | 6 |
| SOCKET TRAY | 1 | 1 | 1 | 1 |
| SPLASH BACK | 1 | 1 | 0 | 0 |
| SPRING FOOT | 4 | 4 | 0 | 0 |
| STAGE BOARDS | 1 | 1 | 0 | 0 |
| STAGE CATCH | 2 | 2 | 0 | 0 |
| STAGE EDGE | 2 | 2 | 0 | 0 |
| STAGE FLOOR | 1 | 1 | 0 | 0 |
| STAGE FRAME | 1 | 1 | 0 | 0 |
| STAGE HINGE | 10 | 10 | 0 | 0 |
| STAGE LAMP | 18 | 18 | 0 | 0 |
| STAGE LAMP LENS | 9 | 9 | 0 | 0 |
| STAGE LEAF | 1 | 1 | 0 | 0 |
| STAGE LEG | 24 | 24 | 0 | 0 |
| STAGE PODIUM | 1 | 1 | 0 | 0 |
| STAGE RAIL | 10 | 10 | 0 | 0 |
| STAGE RIB | 12 | 12 | 0 | 0 |
| STAGE ROOF | 1 | 1 | 0 | 0 |
| STAGE SEAL | 1 | 1 | 0 | 0 |
| STAGE SKIRT | 3 | 3 | 0 | 0 |
| STAGE STEP | 8 | 8 | 0 | 0 |
| STAIR | 30 | 30 | 20 | 20 |
| STAIR GRIP | 144 | 144 | 96 | 96 |
| STAIR HOOK | 6 | 6 | 4 | 4 |
| STAIR POST | 24 | 24 | 24 | 24 |
| STAIR RAIL | 16 | 16 | 16 | 16 |
| STAIR SIDE | 12 | 12 | 8 | 8 |
| STALL FOOT | 0 | 4 | 0 | 0 |
| STALL FRAME | 12 | 16 | 0 | 0 |
| STALL PARTITION | 3 | 4 | 0 | 0 |
| STALL SKIRT | 0 | 4 | 0 | 0 |
| STANCHION | 2 | 2 | 0 | 0 |
| STEP EDGE | 32 | 32 | 21 | 21 |
| STEP GRIP | 8 | 8 | 5 | 5 |
| STEP SIDE | 84 | 84 | 48 | 48 |
| STEP TREAD | 8 | 8 | 5 | 5 |
| STRAP | 14 | 14 | 0 | 0 |
| STRAP BUCKLE | 14 | 14 | 0 | 0 |
| STRAP CLEVIS | 0 | 8 | 0 | 0 |
| STRAP EYE | 2 | 2 | 0 | 2 |
| STRAP FOOT | 0 | 8 | 0 | 0 |
| STRAP RATCHET | 5 | 14 | 0 | 6 |
| SURGERY LAMP | 0 | 0 | 3 | 3 |
| SWIVEL RING | 0 | 1 | 0 | 1 |
| TABLE | 1 | 1 | 0 | 0 |
| TABLE FOOT | 2 | 2 | 0 | 0 |
| TACK LOCKER | 4 | 4 | 0 | 0 |
| TAP | 2 | 2 | 2 | 2 |
| TENT BEAM | 9 | 9 | 13 | 13 |
| TENT BRACE | 7 | 7 | 10 | 10 |
| TENT CLAMP | 7 | 7 | 10 | 10 |
| TENT EDGE | 2 | 2 | 3 | 3 |
| TENT FLOOR | 1 | 1 | 1 | 1 |
| TENT FOOT | 7 | 7 | 10 | 10 |
| TENT POST | 7 | 7 | 10 | 10 |
| TENT ROOF | 4 | 4 | 6 | 6 |
| TENT TRACK | 2 | 2 | 3 | 3 |
| TIE RING | 3 | 3 | 0 | 0 |
| TIP RIB | 6 | 6 | 6 | 6 |
| TOE STRIP | 2 | 2 | 0 | 0 |
| TOOL | 70 | 53 | 70 | 53 |
| TOOL CLIP | 0 | 22 | 0 | 22 |
| TOOL COLLAR | 0 | 11 | 0 | 11 |
| TOOL HOOK | 26 | 9 | 26 | 9 |
| TOOL OUTLINE | 0 | 9 | 0 | 9 |
| TOOL WALL | 1 | 1 | 1 | 1 |
| TOTE | 27 | 9 | 0 | 0 |
| TOTE BACK | 0 | 9 | 0 | 0 |
| TOTE FRONT | 0 | 9 | 0 | 0 |
| TOTE GRIP | 0 | 9 | 0 | 0 |
| TOTE LIP | 0 | 18 | 0 | 0 |
| TOTE SIDE | 0 | 18 | 0 | 0 |
| TRACK CATCH | 0 | 10 | 0 | 6 |
| TRACK EDGE | 8 | 8 | 8 | 8 |
| TRACK EYE | 0 | 10 | 0 | 6 |
| TRACK FITTING | 0 | 10 | 0 | 6 |
| TRACK HOLE | 4 | 4 | 4 | 4 |
| TRACK PIN | 0 | 10 | 0 | 6 |
| TREAD BLOCK | 0 | 14 | 0 | 14 |
| TROLLEY | 33 | 33 | 0 | 0 |
| TROLLEY BAR | 12 | 12 | 0 | 0 |
| TROLLEY CARD | 33 | 33 | 0 | 0 |
| TROLLEY CATCH | 33 | 33 | 0 | 0 |
| TROLLEY DOOR | 33 | 33 | 0 | 0 |
| TROLLEY EDGE | 0 | 14 | 0 | 0 |
| TROLLEY FRAME | 0 | 66 | 0 | 0 |
| TROLLEY HANDLE | 0 | 33 | 0 | 0 |
| TROLLEY HINGE | 0 | 66 | 0 | 0 |
| TROLLEY PEDAL | 66 | 66 | 0 | 0 |
| TROLLEY RAIL | 2 | 2 | 0 | 0 |
| TROLLEY RIVET | 0 | 28 | 0 | 0 |
| TROLLEY TOP | 33 | 33 | 0 | 0 |
| TROLLEY WHEEL | 264 | 132 | 0 | 0 |
| TRUSS | 55 | 55 | 0 | 0 |
| TRUSS CLAMP | 4 | 4 | 0 | 0 |
| TYRE RACK | 8 | 8 | 8 | 8 |
| TYRE STRAP | 1 | 1 | 1 | 1 |
| TYRE STRAP EYE | 2 | 2 | 2 | 2 |
| VALVE GUARD | 0 | 4 | 0 | 0 |
| VALVE STEM | 0 | 14 | 0 | 14 |
| VALVE WHEEL | 0 | 2 | 0 | 0 |
| VENT BACK | 3 | 3 | 3 | 3 |
| VENT FRAME | 6 | 6 | 6 | 6 |
| VENT SLAT | 53 | 53 | 53 | 53 |
| VICE | 6 | 6 | 6 | 6 |
| VICE BOLT | 0 | 4 | 0 | 4 |
| VICE JAW | 2 | 2 | 2 | 2 |
| VICE STOP | 0 | 2 | 0 | 2 |
| VICE SWIVEL | 0 | 1 | 0 | 1 |
| WALL BRACKET | 8 | 8 | 0 | 0 |
| WALL CATCH | 4 | 4 | 0 | 0 |
| WALL FRAME | 4 | 4 | 0 | 0 |
| WALL HANDLE | 4 | 4 | 0 | 0 |
| WALL HINGE | 16 | 16 | 0 | 0 |
| WALL LINING | 4 | 4 | 0 | 0 |
| WARM PANS | 2 | 2 | 0 | 0 |
| WAY CATCH | 4 | 4 | 4 | 4 |
| WAY EDGE | 4 | 4 | 4 | 4 |
| WAY FACE | 2 | 2 | 2 | 2 |
| WAY GRIP | 49 | 49 | 49 | 49 |
| WAY HINGE | 12 | 12 | 12 | 12 |
| WAY PLATE | 2 | 2 | 2 | 2 |
| WAY RIB | 8 | 8 | 8 | 8 |
| WAY SPRING | 4 | 4 | 4 | 4 |
| WAY TIP | 2 | 2 | 2 | 2 |
| WHEEL CENTRE | 0 | 14 | 0 | 14 |
| WHEEL CHOCK | 8 | 8 | 8 | 8 |
| WHEEL NET | 0 | 0 | 36 | 36 |
| WHEEL NUT | 0 | 70 | 0 | 70 |
| WHEEL STOP | 2 | 2 | 0 | 0 |
| WHEEL STRAP | 4 | 4 | 0 | 0 |
| WHEEL TRACK | 4 | 4 | 4 | 4 |
| WINCH | 6 | 6 | 6 | 6 |
| WINCH EYE | 2 | 2 | 2 | 2 |
| WINCH HOOK | 1 | 1 | 1 | 1 |
| WINCH LEAD | 2 | 2 | 2 | 2 |
| WINCH ROLLER | 2 | 2 | 2 | 2 |
| WINCH ROPE | 2 | 2 | 2 | 2 |
| WINDOW | 13 | 13 | 11 | 11 |
| WINDOW BORDER | 7 | 7 | 6 | 6 |
| WINDOW FRAME | 27 | 27 | 21 | 21 |
| WINDOW HINGE | 7 | 7 | 6 | 6 |
| WINDOW STAY | 84 | 84 | 72 | 72 |
| WIRE HOUSING | 2 | 2 | 0 | 0 |
| YOKE BOLT | 0 | 18 | 0 | 0 |
