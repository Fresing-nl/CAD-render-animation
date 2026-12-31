# 0979 – Heights after thinning

## Aerial tops on trains, metres above the rail

The same default builds at 16e645db7 before the fix and with the end rings protected. Each entry is **before → after**. Measured the highest vertex of AERIAL plus its module’s vertical position, using the train frame test’s method. Equal module keys are drawn once. The locomotive uses `trains/cab_box.py` and the passenger cabs use `trains/cab_rail.py`.

| First train using this build | Cab | Near (m) | Light (m) |
| --- | --- | --- | --- |
| `coach_cab` | `cab_flat` | 4.129 → 4.129 | 4.129 → 4.129 |
| `diesel_car` | `cab` | 4.029 → 4.029 | 4.029 → 4.029 |
| `diesel_fast` | `loco_cab` | 3.950 → 3.977 | 3.950 → 3.977 |
| `double_end` | `cab_tall` | 4.744 → 4.749 | 4.744 → 4.749 |
| `dual_four` | `loco_cab` | 3.950 → 3.977 | 3.950 → 3.977 |
| `dual_six` | `loco_cab` | 4.012 → 4.017 | 4.012 → 4.017 |
| `electric_nose` | `loco_cab` | 3.890 → 3.917 | 3.890 → 3.917 |
| `fast_end` | `cab_fast` | 3.964 → 3.969 | 3.964 → 3.969 |
| `fast_power` | `cab_fast` | 4.174 → 4.179 | 4.174 → 4.179 |
| `intercity_end` | `cab_slope` | 4.124 → 4.129 | 4.124 → 4.129 |
| `light_end` | `cab` | 3.974 → 3.979 | 3.974 → 3.979 |
| `metro_tube` | `cab_flat` | 2.962 → 2.962 | 2.962 → 2.962 |
| `regional_end` | `cab` | 4.024 → 4.029 | 4.024 → 4.029 |

On `diesel_fast`, the aerial itself grew from 128 to 155 mm at both levels. Its base stayed at 3.822 m. At Near it took 22 triangles instead of 18, at Light 12 both times. On the same cab at Near, the side camera went from 38 to 52 mm along Y and the wiper bearing from 72 to 75 mm along X. Those fittings are left out at Light.

## Individual profiles under a fixed triangle limit, millimetres

These are separate checks of the tools. A complete model shares its triangle limit between parts and may leave a fitting out altogether. The table measures a part’s own height along the named axis before placement, including horizontal parts. It shows **before → after** for the same mesh with end protection off and on. Every final height matched the unthinned profile within 0.001 mm.

I took top-down, capped calls with literal coordinates in the vehicle code and added examples with calculated dimensions from default builds (first example per source line and name). For each I built both levels, even if a model uses the part at only one level. I used the specified segment count or the level’s pick where available, otherwise 24 before the kit’s own cap. For calculated examples available at just one level I reused the dimensions at the other. Train profiles went through the train thinner with a target of 20 triangles. Other profiles went through the vehicle kit thinner at a quarter of the starting count. This checks the same shape under pressure without depending on which neighbours share its budget. It does not cover every custom size or option.

Paths are relative to `fresing_render/core/vehicles/`.

| Source | Part | Axis | Near (mm) | Light (mm) |
| --- | --- | --- | --- | --- |
| `bus_parts/bellows.py:44` | TURNTABLE FLOOR | z | 64.00 → 64.00 | 64.00 → 64.00 |
| `cab_kit.py:911` | CAB FRONT MOUNT | z | 80.00 → 80.00 | 80.00 → 80.00 |
| `cab_kit.py:911` | CAB FRONT MOUNT PLATE | z | 10.00 → 10.00 | 10.00 → 10.00 |
| `cab_kit.py:911` | CAB FRONT SPRING | z | 305.00 → 305.00 | 305.00 → 305.00 |
| `cab_kit.py:911` | CAB FRONT SPRING PLATE | z | 10.00 → 10.00 | 10.00 → 10.00 |
| `cab_kit.py:911` | CAB REAR MOUNT | z | 80.00 → 80.00 | 80.00 → 80.00 |
| `cab_kit.py:911` | CAB REAR MOUNT PLATE | z | 10.00 → 10.00 | 10.00 → 10.00 |
| `cab_kit.py:911` | CAB REAR SPRING | z | 265.00 → 265.00 | 265.00 → 265.00 |
| `cab_kit.py:911` | CAB REAR SPRING PLATE | z | 10.00 → 10.00 | 10.00 → 10.00 |
| `cab_kit.py:916` | CAB FRONT SPRING SEAT | z | 16.00 → 16.00 | 16.00 → 16.00 |
| `cab_kit.py:916` | CAB REAR SPRING SEAT | z | 16.00 → 16.00 | 16.00 → 16.00 |
| `cab_kit.py:919` | CAB FRONT DAMPER | z | 215.21 → 215.21 | 205.21 → 215.21 |
| `cab_kit.py:919` | CAB REAR DAMPER | z | 251.40 → 261.40 | 251.40 → 261.40 |
| `cab_kit.py:919` | CAB TILT CYLINDER | z | 345.00 → 345.00 | 335.00 → 345.00 |
| `cab_kit.py:920` | CAB FRONT DAMPER ROD | z | 355.51 → 355.51 | 355.51 → 355.51 |
| `cab_kit.py:920` | CAB REAR DAMPER ROD | z | 430.00 → 430.00 | 430.00 → 430.00 |
| `cab_kit.py:920` | CAB TILT CYLINDER ROD | z | 564.83 → 564.83 | 564.83 → 564.83 |
| `cab_kit.py:922` | CAB FRONT DAMPER EYE | y | 44.00 → 44.00 | 44.00 → 44.00 |
| `cab_kit.py:922` | CAB REAR DAMPER EYE | y | 44.00 → 44.00 | 44.00 → 44.00 |
| `cab_kit.py:922` | CAB TILT CYLINDER EYE | y | 44.00 → 44.00 | 44.00 → 44.00 |
| `cab_kit.py:925` | CAB LOCK | z | 95.00 → 95.00 | 95.00 → 95.00 |
| `cab_kit.py:1382` | BEACON | z | 35.00 → 35.00 | 35.00 → 35.00 |
| `cab_kit.py:1464` | CAB HINGE | y | 120.00 → 120.00 | 120.00 → 120.00 |
| `cabs/old_bonnet.py:217` | ENGINE FILTER | x | 380.00 → 380.00 | 380.00 → 380.00 |
| `cabs/site.py:187` | TOW PIN | y | 170.00 → 170.00 | 170.00 → 170.00 |
| `designs/forklift_heavy_16t.py:98` | AIR INTAKE | z | 160.00 → 160.00 | 140.00 → 160.00 |
| `designs/telehandler_site.py:50` | AIR INTAKE | z | 290.00 → 290.00 | 275.00 → 290.00 |
| `designs/truck_draft.py:431` | AIR SPRING | z | 290.00 → 290.00 | 290.00 → 290.00 |
| `extras/on_cab.py:17` | BEACON | z | 35.00 → 35.00 | 35.00 → 35.00 |
| `heavy_parts/marks.py:37` | FLAG FOOT | z | 30.00 → 30.00 | 30.00 → 30.00 |
| `heavy_parts/pairs.py:128` | HINGE PIN | y | 296.00 → 296.00 | 296.00 → 296.00 |
| `heavy_parts/pairs.py:172` | CYLINDER BARREL | z | 320.00 → 340.00 | 320.00 → 340.00 |
| `heavy_parts/pairs.py:191` | LEAN PIN CAP | x | 35.00 → 35.00 | 35.00 → 35.00 |
| `heavy_parts/pairs.py:195` | BRAKE CAN | z | 100.00 → 100.00 | 100.00 → 100.00 |
| `machine_looks/forklift_diesel.py:112` | TOW PIN | z | 20.00 → 20.00 | 20.00 → 20.00 |
| `machine_looks/forklift_diesel.py:114` | PLUG | z | 14.00 → 14.00 | 11.00 → 14.00 |
| `machine_looks/forklift_diesel.py:131` | LOCK | y | 8.00 → 8.00 | 8.00 → 8.00 |
| `machine_looks/forklift_diesel.py:277` | LOCK | z | 20.00 → 20.00 | 20.00 → 20.00 |
| `machine_looks/forklift_diesel.py:360` | CHAIN NUT | z | 13.00 → 13.00 | 13.00 → 13.00 |
| `machine_looks/forklift_diesel.py:452` | FORK LATCH | z | 19.00 → 20.00 | 19.00 → 20.00 |
| `machine_looks/forklift_diesel.py:542` | STEERING KNOB | z | 60.00 → 62.00 | 60.00 → 62.00 |
| `machine_looks/telehandler_site.py:554` | STEERING KNOB | z | 60.00 → 62.00 | 60.00 → 62.00 |
| `machine_looks/telehandler_site.py:572` | LEVER BOOT | z | 48.00 → 50.00 | 48.00 → 50.00 |
| `machine_looks/telehandler_site.py:669` | RAM NUT | x | 30.00 → 30.00 | 30.00 → 30.00 |
| `machine_parts/forklift_35.py:158` | FILLER CAP | y | 20.00 → 20.00 | 20.00 → 20.00 |
| `machines.py:330` | LEVER KNOB | z | 43.00 → 47.00 | 43.00 → 47.00 |
| `trailer_chassis/couplings.py:51` | BALL HEAD | z | 85.00 → 85.00 | 75.00 → 85.00 |
| `trains/body_box.py:204` | FRAME SOCKET | y | 50.00 → 66.00 | 50.00 → 66.00 |
| `trains/body_box.py:255` | TANK DRAIN | z | 50.00 → 50.00 | 50.00 → 50.00 |
| `trains/cab_box.py:206` | AERIAL | z | 150.00 → 155.00 | 128.00 → 155.00 |
| `trains/cab_box.py:250` | WIPER BEARING | x | 72.00 → 75.00 | 72.00 → 75.00 |
| `trains/cab_box.py:268` | RAIL FOOT | y | 8.00 → 8.00 | 8.00 → 8.00 |
| `trains/cab_box.py:283` | SIDE CAMERA | y | 52.00 → 52.00 | 52.00 → 52.00 |
| `trains/cab_box.py:286` | DOOR LOCK | y | 8.00 → 12.00 | 8.00 → 12.00 |
| `trains/cab_box.py:294` | SIDE CAMERA | y | 50.00 → 52.00 | 30.00 → 52.00 |
| `trains/cab_box.py:344` | FRAME SOCKET | y | 50.00 → 66.00 | 50.00 → 66.00 |
| `trains/cab_rail.py:392` | SIDE CAMERA | y | 63.00 → 65.00 | 63.00 → 65.00 |
| `trains/cab_rail.py:395` | AERIAL | z | 100.00 → 125.00 | 100.00 → 125.00 |
| `trains/gear_coach.py:56` | SPRING POT | z | 202.00 → 220.00 | 202.00 → 220.00 |
| `trains/low_loco.py:102` | BOX LOCK | y | 10.00 → 10.00 | 10.00 → 10.00 |
| `truck_kit.py:443` | AIR SPRING | z | 250.00 → 250.00 | 250.00 → 250.00 |
| `van_base/below.py:25` | BRAKE DRUM | y | 80.00 → 80.00 | 80.00 → 80.00 |
