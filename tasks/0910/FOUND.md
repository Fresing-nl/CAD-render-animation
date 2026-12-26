# Smooth surfaces: what the check found (task 0910, 26 Dec 2026)

The vehicles, boats and ships on `main` and on the finished branches (25 groups), at Close-up and Normal: every design; of eighteen ship designs six; for truck bodies, cranes and the truck's frame every choice once. Measured on the web machine, numbers only; pictures: `tasks/0910_page/index.html`.

**33,420 uneven places before, 7,310 after** the shared kit was mended (the same vehicles; a shape is counted once per group; a truck's cab and wheels count in every group of bodies; three groups that hold the same as another are left out of the sum: bodies set freely, vans for people and for work).
How bad they are together (1 = just over what one sees): 72,116 → 12,666. Not covered: 0883k and 0903a (paint and slots, no new shapes of their own checked), 0885a (traffic), and branches still being built on 26 Dec (0883c, d, f, 0884n, 0887b2, c, d, i, 0888b, 0891c – g, 0892c – f, 0894b, 0903b, c, 0908).

## Per group

| Group | Task | Vehicles | Places before | after | Worst jump in the shine before | after |
| --- | --- | --- | --- | --- | --- | --- |
| Vans: the large van | 0887b | 2 | 1,447 | 1,194 | 45° | 69° |
| Trailers: boats, cars, machines | 0884h | 24 | 1,819 | 748 | 85° | 69° |
| Car transporter | 0894c | 30 | 1,846 | 644 | 85° | 77° |
| Truck cabs, the two proven ones | 0883b | 4 | 1,688 | 588 | 80° | 35° |
| Truck: chassis, axles, wheels, tanks | 0883a, e | 118 | 1,919 | 587 | 85° | 16° |
| Trailers: drawbar and small | 0884i | 80 | 2,646 | 539 | 28° | 12° |
| Big ships | 0890b | 12 | 1,578 | 243 | 33° | 33° |
| Truck bodies 3: special | 0883i | 116 | 1,818 | 375 | 85° | 16° |
| Trailers: under the bed | 0884d | 18 | 1,724 | 403 | 43° | 8° |
| Vans: on a chassis | 0887e | 2 | 525 | 273 | 80° | 31° |
| Vans: people | 0887g | 2 | 525 | 273 | 80° | 31° |
| Vans: work and delivery | 0887f | 2 | 525 | 273 | 80° | 31° |
| Machines: the frame | 0891a | 28 | 2,015 | 288 | 21° | 12° |
| Trailers 1: closed | 0884e | 38 | 1,410 | 237 | 33° | 28° |
| Boats | 0892b | 4 | 426 | 207 | 90° | 10° |
| Buses: the frame | 0888a | 16 | 2,577 | 214 | 29° | 10° |
| Cranes on the truck | 0883j | 30 | 862 | 151 | 90° | 16° |
| Machines: what they carry in front | 0891h | 134 | 1,076 | 126 | 21° | 12° |
| Trailers 2: flat, tanks, tippers | 0884f | 50 | 1,591 | 141 | 33° | 11° |
| Trailers: heavy and long | 0884g | 50 | 1,635 | 113 | 33° | 11° |
| Truck bodies 2: open and tipping | 0883h | 150 | 1,868 | 114 | 85° | 16° |
| Truck bodies 1: closed | 0883g | 80 | 593 | 99 | 85° | 16° |
| Bodies set freely | 0893a | 16 | 593 | 99 | 85° | 16° |
| Self-propelled transporters | 0889a | 28 | 640 | 20 | 24° | 0° |
| Straddling machines | 0889e | 8 | 1,717 | 6 | 90° | 8° |

## One cause, one mend (all in `fresing_render/core/vehicles/kit.py`; no limit raised, no size changed)

| What one saw | Cause | Mend |
| --- | --- | --- |
| Stripes that swim over flat sheets (nearly everything) | the shine of a flat face was mixed with the bevel's beside it | a flat face keeps its own; the bevel does the turning |
| Bent stripes on boxes | a rounded box was made from loose points | `rbox` knows its exact shine |
| A round corner of straight pieces, 9 – 15° each | `rounded` always took five | as many as keep within 0.5 mm, for who does not say a number |
| Dark flecks at the corners of cuts and pressings (up to 85°) | one point, two directions | `light_right`: a second direction there, no triangle more |
| Dark rolled edges on arches, bumpers | `add_lips` bent the shine at sharp corners | two directions at a corner over 40° |
| Black seat, crooked shine on a piece made larger or smaller | the shine was scaled along | turned the right way and made one long again |
| Black specks in castings | a triangle of no size gave no direction | it always says a little |

## Drawn so on purpose (told apart by name in `tools/smooth_check.py`, `MEANT`)

- **TYRE**: tread blocks and raised letters.
- **LETTERS**: letters.
- **STICKER, PRINT**: flat print.
- **CHAIN**: links.
- **BOLT**: a bolt's head.
- **HOSE**: a hose hangs as it likes.
- **SEAT BELLOWS**: folds.
- **GRIP**: ribs to hold on to.
- **MAT RIB**: ribs.
- **ROLLER**: turned.
- **REFLECTOR**: ribs inside a lamp.
- **LENS**: ribs in a lamp's glass.
- **BADGE**: raised letters.
- **PERSON**: folds and thin bands of clothes.
- **LOAD GRAVEL, LOAD SAND, LOAD SOIL, SALT**: a loose heap.
- **DRUM CABLE**: turn beside turn.
- **CURTAIN**: a tarpaulin pulled in by its straps.
- **SHUTTER**: slats.
- **MESH**: a mesh.
- **NUT POINTER**: small plastic pointers.
- **WIPER**: thin arm.
- **SPRING**: a coil.
- **castiron**: a rough casting under the truck.

Pieces under 7 cm are left out, and what nobody can see (a place buried in another piece). Pieces over 20 m² (a ship's side) are looked at for shine only.

## What is left, worst first

### Vans: the large van (0887b)
Whose: 0887b2, c, d, i: `van_kit.Stairs` (line in the brief).

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| BODY | shine jumps | 217 | 41° | -0.31, -0.90, 1.66 | van_large (Close-up) |
| ROOF | shine jumps | 103 | 29° | -3.73, -0.66, 2.51 | van_large (Normal) |
| ROOF | dent or bump | 88 | 7° | -2.52, 0.82, 2.46 | van_large (Normal) |
| ROOF | straight steps in a bend | 70 | 10° | -2.51, -0.87, 2.25 | van_large (Close-up) |
| RIM | shine jumps | 40 | 34° | -0.05, 0.92, 0.49 | van_large (Normal) |
| BODY | straight steps in a bend | 69 | 8° | -3.21, 0.99, 1.23 | van_large (Close-up) |
| FRONT DOOR | straight steps in a bend | 45 | 10° | -0.33, -0.99, 1.17 | van_large (Normal) |
| BODY | dent or bump | 46 | 6° | -0.55, 0.70, 0.31 | van_large (Close-up) |
| SIDE PANEL | straight steps in a bend | 43 | 8° | -1.47, 0.99, 1.21 | van_large (Normal) |
| REAR DOOR | shine jumps | 46 | 15° | -4.87, -0.80, 0.93 | van_large (Normal) |

### Trailers: boats, cars, machines (0884h)
Whose: 0884h: the same cars, and two boats as loads.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| CAR BODY | shine jumps | 140 | 69° | -1.53, 0.73, 2.30 | semi_cars_open (Close-up) |
| CAR LAMP | shine jumps | 33 | 51° | 2.33, 0.67, 2.80 | semi_cars_open (Close-up) |
| CAR DOOR | shine jumps | 107 | 10° | 0.21, 0.84, 3.12 | semi_cars_open (Close-up) |
| HOUSE | dent or bump | 77 | 7° | 0.67, 0.85, 3.41 | semi_boat_sail (Close-up) |
| FOREDECK | dent or bump | 66 | 7° | 1.44, 0.92, 2.63 | trailer_boat_yard (Normal) |
| RIM | shine jumps | 74 | 11° | 0.23, 1.21, 0.38 | semi_trucks_open (Close-up) |
| CAR BODY | dent or bump | 65 | 7° | -4.17, 0.11, 3.14 | trailer_cars_open (Close-up) |
| CAR BODY | straight steps in a bend | 42 | 9° | -2.19, -0.66, 3.93 | trailer_cars_open (Close-up) |
| CAR DOOR | straight steps in a bend | 25 | 10° | -0.33, 0.84, 2.41 | semi_cars_open (Close-up) |
| INNER SHELL | shine jumps | 15 | 28° | 3.11, 1.04, 2.69 | semi_trucks_open (Normal) |

### Car transporter (0894c)
Whose: 0894c: the loaded cars, one line (in the brief).

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| CAR BODY | shine jumps | 65 | 77° | -8.50, -0.62, 1.25 | truck_long_round body=car_transporter (Close-up) |
| CAR DOOR | shine jumps | 131 | 33° | -3.93, -0.70, 1.96 | truck_long_round body=car_transporter (Close-up) |
| CAR TAIL LAMP | shine jumps | 29 | 65° | -1.17, 0.67, 1.78 | truck_long_round body=car_transporter (Normal) |
| CAR LAMP | shine jumps | 33 | 48° | -1.32, -0.68, 3.25 | truck_long_round body=car_transporter (Close-up) |
| CAPSTAN | shine jumps | 134 | 6° | -3.13, 0.65, 2.08 | truck_long_round body=winch (Close-up) |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| CAR BODY | dent or bump | 30 | 7° | -5.22, -0.40, 1.27 | truck_long_round body=car_transporter (Normal) |
| ARROW LAMP | shine jumps | 40 | 7° | -4.51, 0.82, 2.30 | truck_long_round body=road_works (Close-up) |
| CAR TAILGATE | shine jumps | 19 | 21° | -1.14, 0.45, 1.86 | truck_long_round body=car_transporter (Close-up) |
| CAR BODY | straight steps in a bend | 19 | 9° | -2.68, 0.65, 2.43 | truck_long_round body=car_transporter (Close-up) |

### Truck cabs, the two proven ones (0883b)
Whose: 0883b, c, d, 0903b: end with `kit.lit` (line in the brief).

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 77 | 8° | -0.16, 0.92, 0.72 | truck_long_round (Close-up) |
| MIRROR | shine jumps | 49 | 12° | 1.16, 1.32, 2.56 | truck_site (Close-up) |
| BUMPER CORNER | shine jumps | 28 | 28° | 1.18, 1.06, 0.35 | truck_site (Close-up) |
| CAB DOOR | dent or bump | 20 | 7° | 0.12, 1.20, 1.48 | truck_long_round (Close-up) |
| SUN VISOR | straight steps in a bend | 21 | 10° | 1.36, 0.09, 2.71 | truck_site (Normal) |
| LOWER LIP | shine jumps | 21 | 27° | 1.00, 1.16, 0.28 | truck_long_round (Normal) |
| MIRROR FOOT | shine jumps | 24 | 10° | 0.96, 1.19, 2.90 | truck_long_round (Close-up) |
| CAB | dent or bump | 18 | 6° | -0.81, 1.03, 2.38 | truck_long_round (Close-up) |
| HATCH | dent or bump | 16 | 6° | 1.20, -1.17, 1.13 | truck_long_round (Normal) |
| CHASSIS RAIL | shine jumps | 30 | 6° | -4.47, 0.42, 0.86 | truck_long_round (Close-up) |

### Truck: chassis, axles, wheels, tanks (0883a, e)
Whose: the frame of the truck: thin rounded edges just over the limit; 0883e.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 285 | 9° | -0.15, 1.15, 0.36 | truck_long_round rim=old (Close-up) |
| CHASSIS RAIL | shine jumps | 92 | 6° | -3.57, 0.42, 0.86 | truck_long_round (Close-up) |
| TRAILER CABLE | shine jumps | 28 | 8° | -1.74, 0.03, 1.42 | truck_long_round axles=4x4 (Close-up) |
| WORK LAMP | shine jumps | 16 | 10° | 0.58, -0.69, 3.86 | truck_long_round roof=light_bar (Normal) |
| STABILISER LINK | shine jumps | 24 | 6° | -0.37, 0.37, 0.52 | truck_long_round height=high (Close-up) |
| ADBLUE TANK | dent or bump | 9 | 5° | -0.95, 0.70, 0.87 | truck_long_round left=adblue (Close-up) |
| STABILISER LINK | dent or bump | 8 | 5° | -0.38, 0.38, 0.50 | truck_long_round height=low (Close-up) |
| GEARBOX | dent or bump | 7 | 6° | -0.74, 0.10, 0.99 | truck_long_round (Normal) |
| ADBLUE TANK | shine jumps | 12 | 8° | -1.35, 0.91, 0.60 | truck_long_round left=adblue (Normal) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |

### Trailers: drawbar and small (0884i)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 403 | 12° | 0.09, 1.13, 0.24 | trailer_car_carrier (Normal) |
| TARP ROPE | shine jumps | 24 | 7° | -1.16, 0.72, 0.88 | trailer_car_box_tarp (Close-up) |
| REAR LAMP | shine jumps | 22 | 6° | -3.87, 1.12, 0.64 | trailer_rolloff (Close-up) |
| MUDGUARD | edge wavers | 12 | 5mm | -0.18, 0.83, 0.91 | trailer_timber (Close-up) |
| AIR TANK | shine jumps | 16 | 7° | 2.74, 0.41, 0.87 | trailer_centre_box (Close-up) |
| BRAKE CYLINDER | shine jumps | 11 | 8° | -1.15, -0.65, 0.58 | trailer_link_box (Close-up) |
| LASHING RING | shine jumps | 12 | 6° | 0.50, 1.29, 1.16 | trailer_turning_flat (Close-up) |
| LAMP CABLE | shine jumps | 8 | 8° | -3.49, 0.41, 0.66 | trailer_farm_slurry (Close-up) |
| SWING ARM | straight steps in a bend | 4 | 9° | -0.06, 0.70, 0.36 | trailer_site_winch (Close-up) |
| DRAWBAR | shine jumps | 8 | 8° | 0.69, 0.42, 0.36 | trailer_car_bikes (Close-up) |

### Big ships (0890b)
Whose: 0890b: the hull's shine at the bow (0890c – e use the same).

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| HULL HULL | shine jumps | 146 | 33° | 42.93, 0.00, -3.16 | inland_ship (Close-up) |
| RADAR SCANNER | shine jumps | 17 | 14° | 33.40, 0.79, 16.45 | fast_ferry (Normal) |
| PROPELLER HUB | shine jumps | 27 | 6° | -50.73, -0.07, -2.22 | inland_ship (Close-up) |
| DOME | shine jumps | 20 | 9° | 29.13, 0.88, 24.35 | service_ship (Normal) |
| LAMP SHELF | dent or bump | 11 | 6° | 86.59, -0.08, 42.58 | car_carrier (Normal) |
| POD | shine jumps | 17 | 6° | -40.23, -4.97, -3.80 | service_ship (Close-up) |
| RADAR BOX | shine jumps | 1 | 11° | 87.58, -0.10, 40.35 | car_carrier (Normal) |
| HORN | edge wavers | 1 | 4mm | 29.70, 0.48, 22.03 | service_ship (Normal) |
| NOZZLE | dent or bump | 1 | 3° | -41.25, -5.95, -4.95 | service_ship (Normal) |
| LAMP SHELF | straight steps in a bend | 1 | 5° | 48.25, 0.14, 21.70 | hopper_dredger (Normal) |

### Truck bodies 3: special (0883i)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| CRATE STRAP | straight steps in a bend | 66 | 9° | -4.01, 1.18, 1.32 | truck_long_round body=slide_bed body_carries=crate (Close-up) |
| CAPSTAN | shine jumps | 134 | 6° | -3.13, 0.65, 2.08 | truck_long_round body=winch (Close-up) |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| ARROW LAMP | shine jumps | 40 | 7° | -4.53, 0.84, 2.31 | truck_long_round body=road_works (Close-up) |
| LASHING RING | shine jumps | 10 | 9° | -1.42, 1.13, 1.28 | truck_long_round body=cable_drums (Close-up) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |
| TANK STRAP | shine jumps | 8 | 10° | -2.21, 0.56, 0.34 | truck_long_round (Normal) |
| DRUM ARM | dent or bump | 6 | 6° | -2.76, -0.93, 2.72 | truck_long_round body=cable_drums body_pose=work (Normal) |
| MIRROR | straight steps in a bend | 6 | 8° | 1.07, -1.59, 2.18 | truck_long_round (Close-up) |
| CAB | straight steps in a bend | 6 | 8° | -0.73, -1.12, 3.45 | truck_long_round (Close-up) |

### Trailers: under the bed (0884d)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 306 | 8° | -0.13, 0.86, 0.78 | semi_curtain_long (Close-up) |
| MUDGUARD | edge wavers | 17 | 4mm | -3.12, 0.88, 0.85 | semi_curtain_long (Close-up) |
| REAR LAMP | shine jumps | 22 | 6° | -5.72, 1.12, 0.64 | semi_curtain_boards (Close-up) |
| DAMPER EYE PIN | straight steps in a bend | 10 | 7° | -0.03, -0.49, 0.61 | semi_curtain_long (Close-up) |
| AIR TANK | shine jumps | 16 | 7° | 3.18, 0.41, 0.87 | semi_curtain_long (Close-up) |
| LASHING RING | shine jumps | 12 | 6° | 0.50, 1.29, 1.16 | trailer_turning_flat (Close-up) |
| SPARE RIM | shine jumps | 8 | 6° | 2.58, -0.11, 0.58 | semi_curtain_boards (Close-up) |
| BRAKE CYLINDER | shine jumps | 2 | 8° | -1.15, -0.65, 0.58 | trailer_link_box (Close-up) |
| AIR PIPE | shine jumps | 2 | 8° | 4.15, 0.41, 0.95 | semi_container_long (Normal) |
| MUDGUARD | shine jumps | 2 | 7° | 0.20, 0.82, 1.04 | semi_curtain_long (Normal) |

### Vans: on a chassis (0887e)
Whose: 0887e: the same van.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| BODY | dent or bump | 92 | 6° | -3.45, -0.23, 2.56 | van_large (Close-up) |
| BODY | shine jumps | 29 | 24° | -4.56, 0.52, 2.52 | van_large (Close-up) |
| BODY | straight steps in a bend | 38 | 9° | -4.80, -0.40, 2.49 | van_large (Close-up) |
| RIM | shine jumps | 20 | 10° | -0.05, 0.93, 0.44 | van_large (Close-up) |
| FRONT DOOR | straight steps in a bend | 13 | 5° | -0.40, -1.01, 1.07 | van_large (Close-up) |
| INNER SHELL | shine jumps | 5 | 31° | -0.97, -0.86, 1.98 | van_large (Close-up) |
| REAR BUMPER | shine jumps | 6 | 24° | -4.12, -1.01, 0.67 | van_large (Close-up) |
| INNER SHELL | straight steps in a bend | 6 | 8° | -3.22, 0.96, 0.35 | van_large (Close-up) |
| SEAT | dent or bump | 6 | 5° | -1.36, 0.21, 1.55 | van_large (Close-up) |
| BUMPER LOWER | shine jumps | 6 | 9° | 0.77, 0.88, 0.51 | van_large (Close-up) |

### Vans: people (0887g)
Whose: 0887g: the same van.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| BODY | dent or bump | 92 | 6° | -3.45, -0.23, 2.56 | van_large (Close-up) |
| BODY | shine jumps | 29 | 24° | -4.56, 0.52, 2.52 | van_large (Close-up) |
| BODY | straight steps in a bend | 38 | 9° | -4.80, -0.40, 2.49 | van_large (Close-up) |
| RIM | shine jumps | 20 | 10° | -0.05, 0.93, 0.44 | van_large (Close-up) |
| FRONT DOOR | straight steps in a bend | 13 | 5° | -0.40, -1.01, 1.07 | van_large (Close-up) |
| INNER SHELL | shine jumps | 5 | 31° | -0.97, -0.86, 1.98 | van_large (Close-up) |
| REAR BUMPER | shine jumps | 6 | 24° | -4.12, -1.01, 0.67 | van_large (Close-up) |
| INNER SHELL | straight steps in a bend | 6 | 8° | -3.22, 0.96, 0.35 | van_large (Close-up) |
| SEAT | dent or bump | 6 | 5° | -1.36, 0.21, 1.55 | van_large (Close-up) |
| BUMPER LOWER | shine jumps | 6 | 9° | 0.77, 0.88, 0.51 | van_large (Close-up) |

### Vans: work and delivery (0887f)
Whose: 0887f: the same van.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| BODY | dent or bump | 92 | 6° | -3.45, -0.23, 2.56 | van_large (Close-up) |
| BODY | shine jumps | 29 | 24° | -4.56, 0.52, 2.52 | van_large (Close-up) |
| BODY | straight steps in a bend | 38 | 9° | -4.80, -0.40, 2.49 | van_large (Close-up) |
| RIM | shine jumps | 20 | 10° | -0.05, 0.93, 0.44 | van_large (Close-up) |
| FRONT DOOR | straight steps in a bend | 13 | 5° | -0.40, -1.01, 1.07 | van_large (Close-up) |
| INNER SHELL | shine jumps | 5 | 31° | -0.97, -0.86, 1.98 | van_large (Close-up) |
| REAR BUMPER | shine jumps | 6 | 24° | -4.12, -1.01, 0.67 | van_large (Close-up) |
| INNER SHELL | straight steps in a bend | 6 | 8° | -3.22, 0.96, 0.35 | van_large (Close-up) |
| SEAT | dent or bump | 6 | 5° | -1.36, 0.21, 1.55 | van_large (Close-up) |
| BUMPER LOWER | shine jumps | 6 | 9° | 0.77, 0.88, 0.51 | van_large (Close-up) |

### Machines: the frame (0891a)
Whose: 0891c – g: counterweights; the rest is the forklift's and telehandler's own.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| COUNTERWEIGHT | straight steps in a bend | 52 | 9° | -1.73, 0.57, 1.14 | forklift_diesel_cab (Close-up) |
| RIM | shine jumps | 61 | 8° | 0.12, 1.16, 0.96 | machine_wheel_loader (Normal) |
| FRAME | shine jumps | 26 | 11° | -2.89, -1.15, 1.28 | machine_rope_crawler (Normal) |
| HOOD | shine jumps | 23 | 12° | -2.94, -1.19, 1.27 | telehandler_rotating (Normal) |
| CAB ROOF | straight steps in a bend | 12 | 10° | -0.84, -0.66, 2.95 | forklift_heavy_16t (Close-up) |
| COUNTERWEIGHT | shine jumps | 14 | 11° | -4.58, -0.92, 2.13 | machine_digger (Close-up) |
| FRAME | straight steps in a bend | 8 | 9° | -2.83, 0.38, 0.39 | telehandler_compact (Normal) |
| CAB ROOF | shine jumps | 8 | 12° | -2.12, 0.61, 2.86 | forklift_heavy_16t (Close-up) |
| MIRROR | straight steps in a bend | 6 | 7° | -0.62, 1.25, 1.95 | telehandler_site (Normal) |
| TANKS | shine jumps | 8 | 8° | -0.48, -0.49, 1.35 | machine_telehandler_turning (Normal) |

### Trailers 1: closed (0884e)
Whose: 0884e: the sliding cover.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| SLIDING COVER | shine jumps | 132 | 10° | -2.53, -1.22, 3.78 | semi_curtain_cover (Close-up) |
| RIM | shine jumps | 60 | 11° | 0.23, 1.21, 0.38 | semi_box_furniture (Close-up) |
| CHIPS | shine jumps | 16 | 28° | 5.28, -0.97, 3.33 | semi_walking_chips (Close-up) |
| REAR LAMP | shine jumps | 22 | 6° | -5.72, 1.12, 0.64 | semi_curtain_boards (Close-up) |
| CANT RAIL | shine jumps | 3 | 9° | 7.90, -1.26, 3.98 | semi_curtain_coil (Normal) |
| HUB | shine jumps | 3 | 6° | -0.05, 1.22, 0.53 | semi_curtain_boards (Close-up) |
| CHIPS | dent or bump | 1 | 4° | 5.25, -1.11, 3.26 | semi_walking_chips (Normal) |

### Boats (0892b)
Whose: 0892b: the bow fender.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| BOW FENDER | straight steps in a bend | 69 | 9° | 13.06, 4.27, 3.04 | ctv_long_foredeck_2 (Normal) |
| HULL HULL | dent or bump | 40 | 7° | 9.08, 3.27, -0.65 | ctv_long_foredeck_2 (Close-up) |
| EXTINGUISHER | shine jumps | 13 | 7° | -10.75, 1.57, 2.05 | ctv_long_foredeck_2 (Close-up) |
| FENDER | straight steps in a bend | 13 | 6° | -8.22, 0.95, 0.46 | work_boat_2 (Normal) |
| ROPE | shine jumps | 9 | 10° | 5.99, 1.59, 1.59 | work_boat_2 (Normal) |
| BOW FENDER | dent or bump | 8 | 4° | 13.13, 4.18, 3.23 | ctv_long_foredeck_2 (Close-up) |
| ROPE | edge wavers | 6 | 4mm | 4.04, 2.21, 1.60 | work_boat_2 (Close-up) |
| ROOF | dent or bump | 4 | 6° | -7.93, 2.57, 6.46 | ctv_long_foredeck_2 (Close-up) |
| RAIL TOP | shine jumps | 6 | 7° | 7.64, -1.16, 4.68 | ctv_long_foredeck_2 (Close-up) |
| PROPELLER HUB | shine jumps | 6 | 6° | -10.88, 3.55, -1.58 | ctv_long_foredeck_2 (Close-up) |

### Buses: the frame (0888a)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 169 | 8° | -7.01, 1.08, 0.68 | bus_coach (Close-up) |
| MIRROR | straight steps in a bend | 12 | 9° | 3.00, 1.47, 2.30 | bus_city (Normal) |
| STEERING WHEEL | shine jumps | 13 | 10° | 2.17, 0.80, 1.84 | bus_coach (Normal) |
| RIM | straight steps in a bend | 4 | 7° | -6.57, 1.19, 0.58 | bus_double_coach (Normal) |
| DASH | shine jumps | 5 | 8° | 2.56, 1.19, 0.89 | bus_city (Normal) |
| SEAT | shine jumps | 4 | 8° | 1.68, 0.66, 0.70 | bus_city (Close-up) |
| DRIVER WALL | straight steps in a bend | 2 | 9° | 0.90, 0.27, 2.05 | bus_coach (Normal) |
| RIM | dent or bump | 2 | 5° | -5.88, 1.20, 0.19 | bus_old_city (Normal) |
| SEAT | straight steps in a bend | 2 | 9° | 1.24, 0.53, 0.75 | bus_city (Close-up) |
| HUB | dent or bump | 1 | 3° | -5.96, -1.13, 0.53 | bus_old_city (Normal) |

### Cranes on the truck (0883j)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| TANK STRAP | shine jumps | 18 | 10° | -2.21, 0.56, 0.34 | truck_long_round (Normal) |
| CRANE HOOK | shine jumps | 12 | 12° | -1.67, -0.35, 1.72 | truck_long_round crane=loader crane_jib=jib (Normal) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |
| MIRROR | straight steps in a bend | 6 | 8° | 1.07, -1.59, 2.18 | truck_long_round (Close-up) |
| CAB | straight steps in a bend | 6 | 8° | -0.73, -1.12, 3.45 | truck_long_round (Close-up) |
| KNUCKLE LINK | straight steps in a bend | 6 | 5° | -1.12, -0.77, 1.50 | truck_long_round crane=loader crane_size=s (Close-up) |
| LOWER BUMPER | straight steps in a bend | 4 | 8° | 1.33, 0.56, 0.31 | truck_long_round (Close-up) |
| CRANE COLUMN | dent or bump | 3 | 6° | -1.31, 0.55, 2.64 | truck_long_round crane=loader (Close-up) |
| MAIN BOOM FLANGE | straight steps in a bend | 4 | 6° | -1.12, -0.69, 1.47 | truck_long_round crane=loader (Close-up) |

### Machines: what they carry in front (0891h)
Whose: 0891h.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| COUNTERWEIGHT | straight steps in a bend | 32 | 8° | -4.07, 0.55, 1.49 | machine_telehandler_turning (Normal) |
| GRAB ARM | dent or bump | 22 | 5° | 0.68, 0.25, 1.14 | machine_forklift tool=pipe_grab (Close-up) |
| FRAME | shine jumps | 20 | 11° | -2.89, -1.15, 1.28 | machine_rope_crawler (Normal) |
| RIM | shine jumps | 23 | 8° | 0.12, 1.16, 0.96 | machine_wheel_loader (Normal) |
| PEEL LEAF | shine jumps | 25 | 8° | 2.35, 0.08, 0.29 | machine_digger tool=grab_peel (Close-up) |
| HOOD | shine jumps | 15 | 10° | -0.79, -0.34, 1.40 | machine_telehandler (Normal) |
| HOOK SWIVEL | shine jumps | 10 | 7° | 2.56, 0.02, 0.50 | machine_forklift tool=jib (Close-up) |
| TANKS | shine jumps | 8 | 8° | -0.48, -0.49, 1.35 | machine_telehandler_turning (Normal) |
| AUGER FLIGHT | edge wavers | 5 | 4mm | 1.92, -0.27, 0.81 | machine_digger tool=auger (Normal) |
| FRONT | shine jumps | 6 | 12° | -0.09, 0.20, 1.01 | machine_forklift (Close-up) |

### Trailers 2: flat, tanks, tippers (0884f)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 60 | 11° | 0.23, 1.21, 0.38 | semi_flat_step (Close-up) |
| SILO SHELL | straight steps in a bend | 32 | 5° | 6.32, 0.58, 2.10 | semi_tipper_silo (Close-up) |
| MANHOLE | shine jumps | 23 | 7° | 5.41, 0.05, 3.87 | semi_tank_silo (Close-up) |
| REAR LAMP | shine jumps | 22 | 6° | -5.72, 1.12, 0.64 | semi_flat_long (Close-up) |
| HUB | shine jumps | 3 | 6° | -0.05, 1.22, 0.53 | semi_flat_long (Close-up) |
| SPARE RIM | shine jumps | 1 | 8° | 3.00, -0.23, 0.59 | semi_flat_long (Close-up) |

### Trailers: heavy and long (0884g)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 104 | 11° | 0.23, 1.21, 0.38 | semi_low_ramps (Close-up) |
| POWER PACK | shine jumps | 3 | 7° | 0.82, -0.56, 1.98 | semi_heavy_girders (Normal) |
| HUB | shine jumps | 3 | 6° | -0.05, 1.22, 0.53 | semi_long_pipes (Close-up) |
| EYE HEAD | shine jumps | 2 | 7° | 3.89, -0.07, 0.89 | semi_heavy_girders (Normal) |
| DRAWBAR | shine jumps | 1 | 7° | 1.33, 0.70, 0.87 | semi_heavy_girders (Close-up) |

### Truck bodies 2: open and tipping (0883h)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |
| TANK STRAP | shine jumps | 8 | 10° | -2.21, 0.56, 0.34 | truck_long_round (Normal) |
| MIRROR | straight steps in a bend | 6 | 8° | 1.07, -1.59, 2.18 | truck_long_round (Close-up) |
| CAB | straight steps in a bend | 6 | 8° | -0.73, -1.12, 3.45 | truck_long_round (Close-up) |
| LOAD RUBBLE | dent or bump | 8 | 3° | -4.50, 0.53, 2.66 | truck_long_round body=hook_lift body_cargo=rubble (Close-up) |
| LOWER BUMPER | straight steps in a bend | 4 | 8° | 1.33, 0.56, 0.31 | truck_long_round (Close-up) |
| LOAD ASPHALT | dent or bump | 5 | 4° | -1.64, 0.82, 2.16 | truck_long_round body=tipper body_cargo=asphalt (Close-up) |
| CAB | dent or bump | 2 | 7° | -0.24, 1.24, 1.99 | truck_long_round (Close-up) |
| BUMPER | shine jumps | 3 | 11° | 1.32, 1.10, 0.59 | truck_long_round (Close-up) |

### Truck bodies 1: closed (0883g)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |
| TANK STRAP | shine jumps | 8 | 10° | -2.21, 0.56, 0.34 | truck_long_round (Normal) |
| MIRROR | straight steps in a bend | 6 | 8° | 1.07, -1.59, 2.18 | truck_long_round (Close-up) |
| CAB | straight steps in a bend | 6 | 8° | -0.73, -1.12, 3.45 | truck_long_round (Close-up) |
| LOWER BUMPER | straight steps in a bend | 4 | 8° | 1.33, 0.56, 0.31 | truck_long_round (Close-up) |
| CAB | dent or bump | 2 | 7° | -0.24, 1.24, 1.99 | truck_long_round (Close-up) |
| BUMPER | shine jumps | 3 | 11° | 1.32, 1.10, 0.59 | truck_long_round (Close-up) |
| CORNER PANEL | shine jumps | 3 | 10° | 1.20, -1.19, 0.90 | truck_long_round (Close-up) |
| ARCH TRIM | dent or bump | 2 | 5° | 0.61, -1.22, 0.33 | truck_long_round (Close-up) |

### Bodies set freely (0893a)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| RIM | shine jumps | 52 | 8° | -3.61, 1.08, 0.66 | truck_long_round (Close-up) |
| CAB | shine jumps | 6 | 16° | -0.18, 1.18, 3.02 | truck_long_round (Close-up) |
| TANK STRAP | shine jumps | 8 | 10° | -2.21, 0.56, 0.34 | truck_long_round (Normal) |
| MIRROR | straight steps in a bend | 6 | 8° | 1.07, -1.59, 2.18 | truck_long_round (Close-up) |
| CAB | straight steps in a bend | 6 | 8° | -0.73, -1.12, 3.45 | truck_long_round (Close-up) |
| LOWER BUMPER | straight steps in a bend | 4 | 8° | 1.33, 0.56, 0.31 | truck_long_round (Close-up) |
| CAB | dent or bump | 2 | 7° | -0.24, 1.24, 1.99 | truck_long_round (Close-up) |
| BUMPER | shine jumps | 3 | 11° | 1.32, 1.10, 0.59 | truck_long_round (Close-up) |
| CORNER PANEL | shine jumps | 3 | 10° | 1.20, -1.19, 0.90 | truck_long_round (Close-up) |
| ARCH TRIM | dent or bump | 2 | 5° | 0.61, -1.22, 0.33 | truck_long_round (Close-up) |

### Self-propelled transporters (0889a)
Whose: 0889a: the girder's slanted corner on long beds.

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| GIRDER | straight steps in a bend | 706 | 7° | -2.58, 0.08, 0.87 | spmt type=light (Close-up) |
| GIRDER | dent or bump | 197 | 6° | -0.17, 0.24, 1.11 | spmt type=wide_single (Close-up) |
| RIM | shine jumps | 163 | 8° | -0.00, 1.38, 0.19 | spmt type=wide (Close-up) |
| GIRDER RIM | shine jumps | 33 | 15° | -0.14, 0.12, 1.22 | spmt modules=5 (Close-up) |
| SWING ARM CHEEK | straight steps in a bend | 11 | 5° | 0.04, 0.99, 0.49 | spmt type=wide (Close-up) |
| DECK | dent or bump | 2 | 3° | -2.02, -0.39, 1.48 | spmt modules=2 (Close-up) |
| DECK | shine jumps | 2 | 6° | -4.92, -0.65, 1.51 | spmt type=heavy (Close-up) |

### Straddling machines (0889e)

| Piece | What | Places | Worst | Where (m) | Seen on |
| --- | --- | --- | --- | --- | --- |
| SEAT | shine jumps | 4 | 8° | 0.58, -2.05, 8.55 | straddle_container (Close-up) |
| SEAT | straight steps in a bend | 2 | 6° | 0.33, -2.77, 9.20 | straddle_container (Close-up) |

