# 0979 – Contacts still to check

For each design at seed 3, move each split node with nonzero travel relative to its immediate parent in ten equal steps. Measure how far its vertices lie inside each closed part of that parent. A nearest surface normal and an exit ray must agree. Rounded to 0.01 mm. These are geometry readings, including nested metalwork such as pins and sliding legs. Moving a joint on its own can also reach positions that the machine controller prevents.

Run `python -m pytest tests/test_vehicle_sweep.py --runxfail` for the strict Light check. To repeat the diagnostic for Near, change the level in the test's bake.model call to near and print hits before comparing to the Light readings. Inspect the door contacts first, especially the regional bus mirror, site cab arch flares and refrigerated trailer side door.

## Light

| Design | Moving node into parent part, maximum depth in mm |
| --- | --- |
| bus_regional | `leaf_a_1` into MIRROR 16.49 |
| machine_digger | `stick` into BOOM 61.5, `stick` into BOOM PIN 41.5 |
| machine_scissor | `wheel_fl` into CHASSIS 70.37, `wheel_fr` into CHASSIS 70.37 |
| machine_telehandler_turning | `boom` into ARM FOOT 11.95, `beam_fl` into OUTRIGGER BOX 35, `leg_fl` into LEG SLEEVE 68.77, `beam_fr` into OUTRIGGER BOX 35, `leg_fr` into LEG SLEEVE 68.77, `beam_rl` into OUTRIGGER BOX 35, `leg_rl` into LEG SLEEVE 68.77, `beam_rr` into OUTRIGGER BOX 35, `leg_rr` into LEG SLEEVE 68.77 |
| machine_walker | `stick_box` into BOOM 113.67, `stick_box` into BOOM PIN 36.96, `wheel_fl` into LEG HEAD 9.72, `foot_fl` into FOOT SLEEVE 16.39, `wheel_fr` into LEG HEAD 9.72, `foot_fr` into FOOT SLEEVE 16.39, `wheel_rl` into LEG HEAD 9.72, `wheel_rr` into LEG HEAD 9.72 |
| machine_wheel_loader | `arms` into FRONT FRAME 19.12, `rocker` into CROSS TUBE 63.76 |
| semi_box_long | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_box_ribbed | `legs` into LEG 9, `legs` into LEG HEAD 29 |
| semi_container_long | `legs` into LEG 16, `legs` into LEG HEAD 36, `legs` into BOLSTER 10 |
| semi_container_short | `legs` into LEG 9, `legs` into LEG HEAD 29 |
| semi_curtain_boards | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_curtain_long | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_flat_long | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_flat_step | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_long_flat | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_long_pole | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_low_deep | `legs` into NECK ARM 100 |
| semi_low_ramps | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_reefer_long | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_reefer_town | `legs` into LEG 16, `legs` into LEG HEAD 36, `tail_lift` into RUBBER BUFFER 41.18, `door_side` into BOX SIDE 14.7, `door_side` into SIDE DOOR FRAME 14.02 |
| semi_tank_fuel | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_tank_silo | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_tipper_box | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| semi_tipper_round | `legs` into LEG 16, `legs` into LEG HEAD 36, `tip` into GIRDER FLANGE 5.04 |
| trailer_car_flat | `legs` into DRAWBAR 23.24 |
| trailer_centre_box | `legs` into LEG 10 |
| trailer_dolly | `legs` into LEG 10 |
| trailer_link_box | `legs` into LEG 16, `legs` into LEG HEAD 36 |
| trailer_turning_flat | `dolly` into GIRDER FLANGE 8, `dolly` into GIRDER WEB 5.33 |
| truck_site | `door_fl` into ARCH FLARE 7.09, `door_fr` into ARCH FLARE 9.56 |

30 designs with readings above 5 mm.

## Near

| Design | Moving node into parent part, maximum depth in mm |
| --- | --- |
| bus_articulated | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 20.4, `leaf_a_1` into DOOR POST 19.52, `leaf_b_1` into DOOR FRAME 20.4, `leaf_b_1` into PILLAR 22.18, `leaf_b_1` into DOOR POST 19.52, `leaf_a_2` into DOOR FRAME 20.4, `leaf_a_2` into PILLAR 22.18, `leaf_a_2` into DOOR POST 19.52, `leaf_b_2` into DOOR FRAME 20.4, `leaf_b_2` into PILLAR 22.18, `leaf_b_2` into DOOR POST 19.52, `leaf_a_3` into DOOR FRAME 20.4, `leaf_a_3` into PILLAR 22.18, `leaf_a_3` into DOOR POST 19.52, `leaf_b_3` into DOOR FRAME 20.4, `leaf_b_3` into PILLAR 22.18, `leaf_b_3` into DOOR POST 19.52 |
| bus_city | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 20.4, `leaf_a_1` into DOOR POST 19.52, `leaf_b_1` into DOOR FRAME 20.4, `leaf_b_1` into PILLAR 22.18, `leaf_b_1` into DOOR POST 19.52, `leaf_a_2` into DOOR FRAME 20.4, `leaf_a_2` into PILLAR 22.18, `leaf_a_2` into DOOR POST 19.52, `leaf_b_2` into DOOR FRAME 20.4, `leaf_b_2` into PILLAR 22.18, `leaf_b_2` into DOOR POST 19.52 |
| bus_coach | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 19, `leaf_a_1` into PILLAR 8 |
| bus_double_city | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into FLOOR 8, `leaf_a_1` into DOOR FRAME 20.4, `leaf_a_1` into PILLAR 14.55, `leaf_a_1` into DOOR POST 19.52, `leaf_b_1` into FLOOR 8, `leaf_b_1` into DOOR FRAME 20.4, `leaf_b_1` into PILLAR 22.18, `leaf_b_1` into DOOR POST 19.52, `leaf_a_2` into FLOOR 8, `leaf_a_2` into DOOR FRAME 20.4, `leaf_a_2` into DOOR POST 19.52, `leaf_b_2` into FLOOR 8, `leaf_b_2` into DOOR FRAME 20.4, `leaf_b_2` into PILLAR 22.18, `leaf_b_2` into DOOR POST 19.52 |
| bus_double_coach | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 19, `leaf_a_1` into PILLAR 8, `leaf_a_2` into DOOR FRAME 19, `leaf_a_2` into PILLAR 8 |
| bus_old_city | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 19.8, `leaf_a_1` into PILLAR 10.23, `leaf_a_1` into DOOR POST 17.45, `leaf_b_1` into DOOR FRAME 19.8, `leaf_b_1` into PILLAR 19.58, `leaf_b_1` into DOOR POST 17.45, `leaf_a_2` into DOOR FRAME 19.8, `leaf_a_2` into DOOR POST 17.45, `leaf_b_2` into DOOR FRAME 19.8, `leaf_b_2` into PILLAR 19.58, `leaf_b_2` into DOOR POST 17.45 |
| bus_old_coach | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into DOOR FRAME 19, `leaf_a_1` into PILLAR 8, `leaf_a_2` into DOOR FRAME 19 |
| bus_regional | `drivers_window_1` into WINDOW FRAME 6, `leaf_a_1` into FRONT PANEL 18, `leaf_a_1` into PILLAR 9, `leaf_a_1` into DOOR FRAME 20, `leaf_a_1` into MIRROR 5.08, `leaf_b_1` into DOOR FRAME 20, `leaf_b_1` into PILLAR 8, `leaf_a_2` into DOOR FRAME 20, `leaf_a_2` into PILLAR 8, `leaf_b_2` into DOOR FRAME 20, `leaf_b_2` into PILLAR 8 |
| machine_digger | `stick` into BOOM PIN 41.5, `rocker` into TOOL PIN 7.93 |
| machine_forklift | `wheel_rl` into COUNTERWEIGHT 22.12, `wheel_rl` into AXLE 32.02, `wheel_rl` into STEERING PIN 21.18, `wheel_rr` into COUNTERWEIGHT 22.12, `wheel_rr` into AXLE 32.02, `wheel_rr` into STEERING PIN 21.18 |
| machine_scissor | `wheel_fl` into AXLE 29.2, `wheel_fl` into STEERING PIN 6.97, `wheel_fr` into AXLE 29.2, `wheel_fr` into STEERING PIN 6.97 |
| machine_telehandler | `wheel_fl` into AXLE 35.3, `wheel_fl` into STEERING PIN 29.5, `wheel_fr` into AXLE 35.3, `wheel_fr` into STEERING PIN 29.5, `wheel_rl` into AXLE 35.3, `wheel_rl` into STEERING PIN 29.5, `wheel_rr` into AXLE 35.3, `wheel_rr` into STEERING PIN 29.5 |
| machine_telehandler_turning | `upper` into FENDER 6.51, `wheel_fl` into AXLE 35.12, `wheel_fl` into STEERING PIN 29.57, `wheel_fr` into AXLE 35.12, `wheel_fr` into STEERING PIN 29.57, `wheel_rl` into AXLE 35.12, `wheel_rl` into STEERING PIN 29.57, `wheel_rr` into AXLE 35.12, `wheel_rr` into STEERING PIN 29.57, `boom` into ARM FOOT 11.95, `leg_fl` into LEG SLEEVE 83.37, `leg_fr` into LEG SLEEVE 83.37, `leg_rl` into LEG SLEEVE 83.37, `leg_rr` into LEG SLEEVE 83.37 |
| machine_walker | `stick_box` into BOOM PIN 43.72, `stick_box` into BOOM 8.41, `rocker` into TOOL PIN 5.81, `wheel_fl` into FOOT SLEEVE 9.6, `wheel_fl` into LEG HEAD 11.32, `wheel_fr` into FOOT SLEEVE 9.6, `wheel_fr` into LEG HEAD 11.32, `wheel_rl` into LEG HEAD 5.94, `wheel_rr` into LEG HEAD 5.94 |
| machine_wheel_loader | `arms` into FRONT FRAME 19.12, `rocker` into CROSS TUBE 76.84 |
| semi_box_long | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_box_ribbed | `legs` into LEG 15, `legs` into LEG HEAD 35 |
| semi_container_long | `legs` into LEG 22, `legs` into LEG HEAD 42, `legs` into BOLSTER 16 |
| semi_container_short | `legs` into LEG 15, `legs` into LEG HEAD 35, `legs` into LEG BRACE 6.36 |
| semi_curtain_boards | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_curtain_long | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_flat_long | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_flat_step | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_long_flat | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_long_pole | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_low_deep | `legs` into NECK ARM 108 |
| semi_low_ramps | `legs` into LEG 22, `legs` into LEG HEAD 42, `ramps` into RAMP HINGE 10.19 |
| semi_reefer_long | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_reefer_town | `legs` into LEG 22, `legs` into LEG HEAD 42, `tail_lift` into RUBBER BUFFER 42.39, `door_side` into BOX SIDE 12.62, `door_side` into SIDE DOOR FRAME 14.8 |
| semi_tank_fuel | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_tank_silo | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_tipper_box | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| semi_tipper_round | `legs` into LEG 22, `legs` into LEG HEAD 42, `tip` into GIRDER FLANGE 5.04 |
| spmt | `pair_1_1L.arm` into KNEE CHEEK 7.5, `pair_1_1L.axle` into SWING ARM CHEEK 11.65, `pair_1_1R.arm` into KNEE CHEEK 7.5, `pair_1_1R.axle` into SWING ARM CHEEK 11.65, `pair_1_2L.arm` into KNEE CHEEK 7.5, `pair_1_2L.axle` into SWING ARM CHEEK 11.65, `pair_1_2R.arm` into KNEE CHEEK 7.5, `pair_1_2R.axle` into SWING ARM CHEEK 11.65, `pair_1_3L.arm` into KNEE CHEEK 7.5, `pair_1_3L.axle` into SWING ARM CHEEK 11.65, `pair_1_3R.arm` into KNEE CHEEK 7.5, `pair_1_3R.axle` into SWING ARM CHEEK 11.65, `pair_1_4L.arm` into KNEE CHEEK 7.5, `pair_1_4L.axle` into SWING ARM CHEEK 11.65, `pair_1_4R.arm` into KNEE CHEEK 7.5, `pair_1_4R.axle` into SWING ARM CHEEK 11.65 |
| trailer_car_flat | `legs` into LEG 9.18, `legs` into LEG HOLDER 21, `legs` into DRAWBAR 22.97 |
| trailer_centre_box | `legs` into LEG 16, `legs` into LEG HOLDER 30 |
| trailer_dolly | `legs` into LEG 16, `legs` into LEG HOLDER 30 |
| trailer_link_box | `legs` into LEG 22, `legs` into LEG HEAD 42 |
| trailer_turning_flat | `dolly` into GIRDER FLANGE 8, `dolly` into GIRDER WEB 5.52 |
| truck_electric | `door_fl` into WHEEL HOUSE 5.24, `door_fr` into WHEEL HOUSE 5.75 |
| truck_long_square | `door_fl` into ENTRY SILL 6.36, `door_fr` into ENTRY SILL 6.36 |
| truck_site | `door_fl` into ARCH FLARE 11.55, `door_fr` into ARCH FLARE 9.78, `tip` into SUBFRAME MEMBER 22 |
| truck_town | `door_fl` into ENTRY SILL 5.92, `door_fr` into ENTRY SILL 5.92, `rear_door_l` into BOX HINGE 8.28, `rear_door_r` into BOX HINGE 8.28 |

43 designs with readings above 5 mm.
