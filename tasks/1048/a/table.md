# 1048a · Near and Distant by design

107 of 188 default designs measured on Linux, Intel Xeon Platinum 8573C, four CPU cores, Blender 5.2.3. The list includes hidden designs. Cars have a category but no design in this checkout.

* Near and Distant count triangles, including repeated parts. **mm** rounds up the largest distance a corner moves in the bake. A point between corners moves by at most that much. A face that shrinks to a line or point must still lie on a remaining edge or vertex. The same 3D bound applies from every direction.
* The five columns give the equivalent size of that bound in **pixels** at the indicated depth, rounded up. The scale is 1,920 pixels across a 36 mm sensor with a 35 mm lens. These are geometric comparisons at five scales. The strip shows the perspective views of one example. Build can keep Near at any distance, depending on the closest approach, picture size and lens.
* **Wheel mm** gives the range of lowest points beneath unraised axle ends relative to the road. Negative values extend into it. A single range means both meshes match. An arrow shows Near then Distant. A dash means no road axle to sample, including ships and rail vehicles. A rail flange extends below the rail top.
* **Lamp** counts lamp triangles checked for matching positions and normals. Every row also checks matching material sets and paint zones where used. Zero means no tagged lamp faces.

| Design | Near | Distant | mm | 25 m | 50 m | 100 m | 200 m | 400 m | Wheel mm | Lamp |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| driveline_usual | 4254 | 4163 | 16.7 | 1.25 | 0.63 | 0.32 | 0.16 | 0.08 | – | 0 |
| forklift_diesel_cab | 45310 | 37593 | 19.8 | 1.48 | 0.74 | 0.37 | 0.19 | 0.1 | -4.33 to -3.35 | 3792 |
| forklift_electric_round | 31622 | 25381 | 18.4 | 1.37 | 0.69 | 0.35 | 0.18 | 0.09 | -1.08 to -0.97 | 3132 |
| forklift_gas_old | 35140 | 28969 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | -4.17 to -3.28 | 2802 |
| forklift_heavy_16t | 58836 | 51206 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | -7.47 | 3792 |
| semi_box_long | 28926 | 27479 | 14.3 | 1.07 | 0.54 | 0.27 | 0.14 | 0.07 | -11 | 3556 |
| semi_box_ribbed | 23418 | 21759 | 17.4 | 1.3 | 0.65 | 0.33 | 0.17 | 0.09 | -11 | 3364 |
| semi_container_long | 33806 | 30990 | 18.4 | 1.38 | 0.69 | 0.35 | 0.18 | 0.09 | -11 | 2932 |
| semi_container_short | 23886 | 21723 | 16.5 | 1.24 | 0.62 | 0.31 | 0.16 | 0.08 | -11 | 2716 |
| semi_curtain_boards | 39830 | 36935 | 16.4 | 1.23 | 0.62 | 0.31 | 0.16 | 0.08 | -11 | 3836 |
| semi_curtain_long | 34346 | 32579 | 17.6 | 1.32 | 0.66 | 0.33 | 0.17 | 0.09 | -11 | 3556 |
| semi_flat_long | 34348 | 32619 | 15.7 | 1.17 | 0.59 | 0.3 | 0.15 | 0.08 | -11 | 3404 |
| semi_flat_step | 27438 | 25747 | 15.6 | 1.16 | 0.58 | 0.29 | 0.15 | 0.08 | -11 | 3148 |
| semi_heavy_bridge | 29680 | 28142 | 14.3 | 1.07 | 0.54 | 0.27 | 0.14 | 0.07 | -11 | 4012 |
| semi_heavy_flat | 31450 | 30048 | 14.3 | 1.07 | 0.54 | 0.27 | 0.14 | 0.07 | -11 | 3364 |
| semi_long_flat | 28822 | 27031 | 16.2 | 1.21 | 0.61 | 0.31 | 0.16 | 0.08 | -11 | 3148 |
| semi_long_pole | 27406 | 25231 | 15.6 | 1.16 | 0.58 | 0.29 | 0.15 | 0.08 | -11 | 2932 |
| semi_low_deep | 26398 | 25432 | 15.6 | 1.16 | 0.58 | 0.29 | 0.15 | 0.08 | -11 | 3364 |
| semi_low_ramps | 27766 | 26227 | 15.6 | 1.16 | 0.58 | 0.29 | 0.15 | 0.08 | -11 | 2932 |
| semi_reefer_long | 30914 | 28753 | 16.2 | 1.21 | 0.61 | 0.31 | 0.16 | 0.08 | -11 | 3556 |
| semi_reefer_town | 26566 | 24321 | 20.6 | 1.54 | 0.77 | 0.39 | 0.2 | 0.1 | -11 | 3452 |
| semi_tank_fuel | 31598 | 30429 | 17.0 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | -11 | 2764 |
| semi_tank_silo | 31754 | 30391 | 15.1 | 1.13 | 0.57 | 0.29 | 0.15 | 0.08 | -11 | 2972 |
| semi_tipper_box | 35202 | 31899 | 16.0 | 1.2 | 0.6 | 0.3 | 0.15 | 0.08 | -11 | 2972 |
| semi_tipper_round | 29036 | 27121 | 18.4 | 1.38 | 0.69 | 0.35 | 0.18 | 0.09 | -11 | 2500 |
| telehandler_compact | 35962 | 31288 | 18.7 | 1.4 | 0.7 | 0.35 | 0.18 | 0.09 | -6.32 | 3462 |
| telehandler_rotating | 47488 | 40391 | 18.9 | 1.41 | 0.71 | 0.36 | 0.18 | 0.09 | -8.65 | 3462 |
| telehandler_site | 46326 | 38273 | 19.9 | 1.49 | 0.75 | 0.38 | 0.19 | 0.1 | -9.25 | 3462 |
| trailer_car_flat | 12986 | 11597 | 24.8 | 1.86 | 0.93 | 0.47 | 0.24 | 0.12 | -12 | 2284 |
| trailer_centre_box | 22054 | 20764 | 17.3 | 1.29 | 0.65 | 0.33 | 0.17 | 0.09 | -11 | 3124 |
| trailer_dolly | 16282 | 16032 | 17.3 | 1.29 | 0.65 | 0.33 | 0.17 | 0.09 | -11 | 2068 |
| trailer_link_box | 22886 | 21323 | 16.6 | 1.24 | 0.62 | 0.31 | 0.16 | 0.08 | -11 | 3340 |
| trailer_turning_flat | 19730 | 19200 | 17.3 | 1.29 | 0.65 | 0.33 | 0.17 | 0.09 | -11 | 2972 |
| truck_draft | 59199 | 55671 | 19.2 | 1.43 | 0.72 | 0.36 | 0.18 | 0.09 | -10 | 4893 |
| van_draft | 59333 | 54584 | 19.2 | 1.44 | 0.72 | 0.36 | 0.18 | 0.09 | -10 | 5081 |
| bus_articulated | 58429 | 55672 | 16.8 | 1.26 | 0.63 | 0.32 | 0.16 | 0.08 | -9.6 | 4153 |
| bus_city | 47001 | 44808 | 16.8 | 1.26 | 0.63 | 0.32 | 0.16 | 0.08 | -9.6 | 3889 |
| bus_coach | 48143 | 45930 | 17.0 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | -10.5 | 1578 |
| bus_double_city | 54984 | 53383 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | -9.6 | 4463 |
| bus_double_coach | 53295 | 51790 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | -9.6 | 1863 |
| bus_old_city | 45630 | 44190 | 18.6 | 1.39 | 0.7 | 0.35 | 0.18 | 0.09 | -9.6 | 978 |
| bus_old_coach | 45500 | 43289 | 18.2 | 1.36 | 0.68 | 0.34 | 0.17 | 0.09 | -10.5 | 1052 |
| bus_regional | 33731 | 32264 | 15.6 | 1.17 | 0.59 | 0.3 | 0.15 | 0.08 | -9.6 | 4944 |
| machine_boom_lift_bent | 56613 | 47787 | 22.0 | 1.65 | 0.83 | 0.42 | 0.21 | 0.11 | -5.74 | 0 |
| machine_boom_lift_old | 44540 | 37736 | 20.3 | 1.52 | 0.76 | 0.38 | 0.19 | 0.1 | -5.82 | 0 |
| machine_boom_lift_straight | 50658 | 43916 | 22.0 | 1.65 | 0.83 | 0.42 | 0.21 | 0.11 | -6.29 | 0 |
| machine_digger | 28754 | 25394 | 20.6 | 1.54 | 0.77 | 0.39 | 0.2 | 0.1 | – | 328 |
| machine_excavator | 48747 | 46830 | 20.6 | 1.54 | 0.77 | 0.39 | 0.2 | 0.1 | – | 24 |
| machine_forklift | 51485 | 46393 | 20.1 | 1.5 | 0.75 | 0.38 | 0.19 | 0.1 | -4.5 | 1942 |
| machine_mast_lift | 35804 | 29056 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | -1.9 | 0 |
| machine_rope_crawler | 15898 | 13277 | 20.5 | 1.53 | 0.77 | 0.39 | 0.2 | 0.1 | – | 328 |
| machine_scissor | 43672 | 35150 | 22.0 | 1.64 | 0.82 | 0.41 | 0.21 | 0.11 | -2.3 | 0 |
| machine_scissor_old | 37476 | 30968 | 18.8 | 1.4 | 0.7 | 0.35 | 0.18 | 0.09 | -2.5 | 0 |
| machine_scissor_rough | 50722 | 45111 | 18.3 | 1.36 | 0.68 | 0.34 | 0.17 | 0.09 | -6.15 | 0 |
| machine_spider | 50580 | 41354 | 22.0 | 1.65 | 0.83 | 0.42 | 0.21 | 0.11 | – | 0 |
| machine_telehandler | 49045 | 45769 | 19.2 | 1.44 | 0.72 | 0.36 | 0.18 | 0.09 | -9.32 | 1040 |
| machine_telehandler_compact | 53526 | 47004 | 22.0 | 1.64 | 0.82 | 0.41 | 0.21 | 0.11 | -5.21 | 1202 |
| machine_telehandler_farm | 54110 | 48637 | 22.6 | 1.69 | 0.85 | 0.43 | 0.22 | 0.11 | -8.78 | 1470 |
| machine_telehandler_farm_old | 52190 | 46243 | 21.0 | 1.57 | 0.79 | 0.4 | 0.2 | 0.1 | -8.78 | 908 |
| machine_telehandler_heavy | 54825 | 49407 | 20.9 | 1.56 | 0.78 | 0.39 | 0.2 | 0.1 | -11.07 | 1470 |
| machine_telehandler_turning | 49904 | 46280 | 20.9 | 1.56 | 0.78 | 0.39 | 0.2 | 0.1 | -8.27 | 396 |
| machine_trailer_lift | 48731 | 39652 | 22.0 | 1.64 | 0.82 | 0.41 | 0.21 | 0.11 | -5.3 to -2.4 | 0 |
| machine_walker | 55789 | 52158 | 19.2 | 1.43 | 0.72 | 0.36 | 0.18 | 0.09 | -9.93 | 24 |
| machine_wheel_loader | 27530 | 23410 | 19.0 | 1.42 | 0.71 | 0.36 | 0.18 | 0.09 | -9 | 904 |
| spmt | 20604 | 19964 | 16.9 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | 0 | 756 |
| rail_box_four | 23948 | 23458 | 18.0 | 1.35 | 0.68 | 0.34 | 0.17 | 0.09 | – | 0 |
| rail_box_short | 19268 | 18628 | 18.0 | 1.35 | 0.68 | 0.34 | 0.17 | 0.09 | – | 0 |
| rail_box_two | 19664 | 19081 | 18.1 | 1.35 | 0.68 | 0.34 | 0.17 | 0.09 | – | 0 |
| rail_cars_half | 13696 | 12598 | 14.5 | 1.08 | 0.54 | 0.27 | 0.14 | 0.07 | – | 0 |
| rail_coach | 36002 | 35540 | 16.1 | 1.2 | 0.6 | 0.3 | 0.15 | 0.08 | – | 12 |
| rail_coach_cab | 42302 | 41073 | 17.3 | 1.29 | 0.65 | 0.33 | 0.17 | 0.09 | – | 862 |
| rail_coils | 26120 | 25495 | 18.9 | 1.41 | 0.71 | 0.36 | 0.18 | 0.09 | – | 0 |
| rail_container_40 | 23274 | 22859 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | – | 0 |
| rail_container_60 | 30716 | 29878 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | – | 0 |
| rail_container_80 | 34836 | 33602 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | – | 0 |
| rail_container_80_half | 23676 | 23135 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | – | 0 |
| rail_container_90_half | 23758 | 23233 | 17.1 | 1.27 | 0.64 | 0.32 | 0.16 | 0.08 | – | 0 |
| rail_diesel_car | pending | | | | | | | | | |
| rail_diesel_dutch | 49334 | 47343 | 16.1 | 1.2 | 0.6 | 0.3 | 0.15 | 0.08 | – | 4944 |
| rail_diesel_fast | 51940 | 50103 | 16.8 | 1.26 | 0.63 | 0.32 | 0.16 | 0.08 | – | 232 |
| rail_diesel_hood | 49334 | 47376 | 16.1 | 1.2 | 0.6 | 0.3 | 0.15 | 0.08 | – | 4944 |
| rail_diesel_middle | 49098 | 47804 | 16.1 | 1.2 | 0.6 | 0.3 | 0.15 | 0.08 | – | 4944 |
| rail_diesel_six | 47730 | 45468 | 18.0 | 1.35 | 0.68 | 0.34 | 0.17 | 0.09 | – | 246 |
| rail_diesel_two_cabs | pending | | | | | | | | | |
| rail_double_end | pending | | | | | | | | | |
| rail_double_mid | 33371 | 32515 | 17.9 | 1.34 | 0.67 | 0.34 | 0.17 | 0.09 | – | 24 |
| rail_dual_four | pending | | | | | | | | | |
| rail_dual_six | pending | | | | | | | | | |
| rail_electric | pending | | | | | | | | | |
| rail_electric_nose | pending | | | | | | | | | |
| rail_electric_second | pending | | | | | | | | | |
| rail_electric_six | pending | | | | | | | | | |
| rail_fast_end | pending | | | | | | | | | |
| rail_fast_mid | pending | | | | | | | | | |
| rail_fast_power | pending | | | | | | | | | |
| rail_fast_shared_end | pending | | | | | | | | | |
| rail_fast_shared_mid | pending | | | | | | | | | |
| rail_fast_wire | pending | | | | | | | | | |
| rail_field | pending | | | | | | | | | |
| rail_field_tub | pending | | | | | | | | | |
| rail_flat_six | pending | | | | | | | | | |
| rail_flat_stakes | pending | | | | | | | | | |
| rail_heavy_half | pending | | | | | | | | | |
| rail_heavy_load | pending | | | | | | | | | |
| rail_hopper | pending | | | | | | | | | |
| rail_hopper_ballast | pending | | | | | | | | | |
| rail_hopper_grain | pending | | | | | | | | | |
| rail_intercity_end | pending | | | | | | | | | |
| rail_intercity_mid | pending | | | | | | | | | |
| rail_light_end | pending | | | | | | | | | |
| rail_light_power | pending | | | | | | | | | |
| rail_metro_end | pending | | | | | | | | | |
| rail_metro_mid | pending | | | | | | | | | |
| rail_metro_tube | pending | | | | | | | | | |
| rail_open | pending | | | | | | | | | |
| rail_open_large | pending | | | | | | | | | |
| rail_pocket | pending | | | | | | | | | |
| rail_pocket_half | pending | | | | | | | | | |
| rail_regional_end | pending | | | | | | | | | |
| rail_regional_mid | pending | | | | | | | | | |
| rail_shunter_battery | pending | | | | | | | | | |
| rail_shunter_four | pending | | | | | | | | | |
| rail_shunter_new | pending | | | | | | | | | |
| rail_shunter_three | pending | | | | | | | | | |
| rail_shunter_two | pending | | | | | | | | | |
| rail_silo | pending | | | | | | | | | |
| rail_sleeper | pending | | | | | | | | | |
| rail_sliding_four | pending | | | | | | | | | |
| rail_sliding_two | pending | | | | | | | | | |
| rail_steam_goods | pending | | | | | | | | | |
| rail_tank | pending | | | | | | | | | |
| rail_tank_gas | pending | | | | | | | | | |
| rail_tender | pending | | | | | | | | | |
| rail_timber | pending | | | | | | | | | |
| rail_tipping | pending | | | | | | | | | |
| rail_tram_end | pending | | | | | | | | | |
| rail_tram_mid | pending | | | | | | | | | |
| rail_tram_old | pending | | | | | | | | | |
| rail_tram_short | pending | | | | | | | | | |
| rail_us_big | pending | | | | | | | | | |
| rail_us_four | pending | | | | | | | | | |
| rail_us_hopper | pending | | | | | | | | | |
| rail_us_six | pending | | | | | | | | | |
| rail_us_switcher | pending | | | | | | | | | |
| rail_us_tank | pending | | | | | | | | | |
| rail_us_well | pending | | | | | | | | | |
| rail_well_eight | pending | | | | | | | | | |
| rail_well_twelve | pending | | | | | | | | | |
| truck_electric | pending | | | | | | | | | |
| truck_long_round | pending | | | | | | | | | |
| truck_long_square | pending | | | | | | | | | |
| truck_old_bonnet | pending | | | | | | | | | |
| truck_site | pending | | | | | | | | | |
| truck_town | 51078 | 48721 | 21.1 | 1.58 | 0.79 | 0.4 | 0.2 | 0.1 | -8.7 to -7.6 | 2344 |
| van_city | 57485 | 53337 | 20.0 | 1.49 | 0.75 | 0.38 | 0.19 | 0.1 | -7.2 | 1552 |
| van_electric | pending | | | | | | | | | |
| van_large | pending | | | | | | | | | |
| van_large_old | pending | | | | | | | | | |
| van_medium | pending | | | | | | | | | |
| van_old | pending | | | | | | | | | |
| bulk_carrier | 81861 | 79656 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2248 |
| car_carrier | 61194 | 59220 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2404 |
| container_ship | 110918 | 108411 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2251 |
| container_ship_large | 610579 | 601563 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2443 |
| crane_platform | 53170 | 51681 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 3720 |
| crane_ship | 68569 | 67614 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 3332 |
| ctv_axe_bows | 48967 | 46117 | 19.0 | 1.42 | 0.71 | 0.36 | 0.18 | 0.09 | – | 4409 |
| ctv_large | 45986 | 44081 | 18.3 | 1.37 | 0.69 | 0.35 | 0.18 | 0.09 | – | 3322 |
| ctv_long_foredeck | 47249 | 45240 | 18.9 | 1.42 | 0.71 | 0.36 | 0.18 | 0.09 | – | 4177 |
| ctv_long_foredeck_2 | 74618 | 71304 | 23.5 | 1.76 | 0.88 | 0.44 | 0.22 | 0.11 | – | 914 |
| ctv_wheelhouse_forward | 44183 | 41920 | 18.9 | 1.42 | 0.71 | 0.36 | 0.18 | 0.09 | – | 3726 |
| fast_ferry | 48644 | 47292 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 3726 |
| gas_carrier | 102891 | 99723 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2250 |
| general_cargo | 47542 | 46537 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2252 |
| heavy_lift | 59324 | 58252 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 3613 |
| heavy_transport | 88823 | 87501 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2953 |
| heavy_transport_open | 100358 | 98840 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2656 |
| hopper_dredger | 96886 | 95174 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 2656 |
| inland_ship | 41861 | 40481 | 21.3 | 1.59 | 0.8 | 0.4 | 0.2 | 0.1 | – | 1253 |
| landing_craft | 25692 | 23433 | 18.3 | 1.37 | 0.69 | 0.35 | 0.18 | 0.09 | – | 3262 |
| production_ship | pending | | | | | | | | | |
| rib_console | 24084 | 22405 | 19.9 | 1.48 | 0.74 | 0.37 | 0.19 | 0.1 | – | 1758 |
| roro | pending | | | | | | | | | |
| service_ship | pending | | | | | | | | | |
| tanker | pending | | | | | | | | | |
| wind_installer | pending | | | | | | | | | |
| work_boat | 37660 | 35665 | 20.4 | 1.53 | 0.77 | 0.39 | 0.2 | 0.1 | – | 4522 |
| work_boat_2 | pending | | | | | | | | | |
