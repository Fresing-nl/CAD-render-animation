# 0997b · Panels, search and picking · 29 Dec 2026

**Follow-up needed.** Type P in Find in the tree. At 25,000 parts one filter pass took 7.15 seconds. The same list took 55 ms for P000111. With four times the parts, the broad search took 16.3 times as long (116.3 s).

edfe1b831, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, All functions. Reopen the four 0997a files, one root, 100 uniquely named cubes per assembly. Median of five per operation. Times cover Python and the Blender data calls it makes.


| Action in ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Rebuild from cold tree | 42.20 | 288.27 | 520.40 | 2584.76 |
| Expand all | 0.99 | 32.80 | 96.14 | 1206.94 |
| Show open rows | 0.86 | 21.13 | 65.76 | 136.42 |
| Search P000111 | 1.08 | 19.98 | 55.27 | 244.28 |
| Search P | 38.77 | 1512.16 | 7153.40 | 116299.20 |
| Rebuild guide index | 52.62 | 142.56 | 65.59 | 79.66 |
| Search joint after clearing | 1.15 | 1.31 | 1.48 | 1.36 |
| Build hover boxes | 12.66 | 84.05 | 216.99 | 639.07 |
| Hover | 0.23 | 0.33 | 3.04 | 11.34 |
| First click, cold tree and row map | 57.43 | 414.41 | 947.14 | 2594.27 |
| Repeat click on adjacent part | 43.32 | 341.10 | 597.05 | 2013.59 |
| Select whole root from one part | 48.13 | 231.09 | 705.48 | 3163.34 |
| Looks search P | 14.72 | 35.25 | 89.39 | 748.38 |
| Trial with parent column, P | 3.49 | 19.72 | 53.75 | 402.01 |

In blender/tree.py:248–260, visible_rows follows every matching row back through Blender's collection by index. The panel asks for the count (ui.py:570), and its list filter asks again (ui.py:535). In a scratch process, reading parent_index once with foreach_get and following the resulting list cut the broad query to 54 ms at 25k and 402 ms at 100k. All rows were visible and the rare query still matched the original mask. Share one result between count and filter for the same redraw.

## Profiles and trials at 25,000

cProfile in a separate pass. Paths below are in fresing_render/blender. Scratch trials used the same machine and five-run medians.

| Slow operation | Where the time went | What to try and measured result |
|---|---|---|
| Broad Structure search | tree.py:248 visible_rows, nearly the whole profile inside this function | Bulk parents as above. Building lowercase label and parent pairs took 70 ms at 25k and 166 ms at 100k. Searching them took 5.6 and 19.4 ms respectively. |
| Web 3D first draw, 1,711 ms | ui_web3d.py:154 draw_export → web3d_env.py:350 caps_line → world.py:158 studio_image and ui_web3d.py:193 draw_before → web3d_around.py:687 time_of cost about half each | On a fresh load with no visible photo, bypass light_picture just for caps_line. Same empty hint, panel 784 ms. The unmodified hint alone took 1,125 ms and left a packed 32 MiB studio image with zero users. Short-circuit only when a pack photo cannot be shown. Defer the estimate. |
| Cold click, 947 ms | pick.py:188 click → logic.py:412 grow and tree.py:180 row_of, then view_layer.update | Reuse both maps while valid. Warm click 597 ms. Grouped cold click 17 ms. |
| Whole root, 705 ms | pick.py:116 select_level, then the native view layer update dominates | Select fixed assemblies as units where the user agrees. Grouped 17 ms. |
| Warm click, 597 ms | pick.py:188 click took under 1% in profile, almost all time at view_layer.update (same boundary as pccheck/stress.py:959) | Avoid extra updates. With fixed groups, 25 ms. |
| Rebuild, 520 ms | tree.py:94 walk, logic.py:412 grow, tree.py:180 row_of | Keep unchanged branches. Grouped 31 ms, fewer list rows. |
| Hover boxes, 217 ms | hover.py:104 fill → :374 _local for every mesh object | Keep the idle warm-up. Grouped 2 ms. |

**Repeat.** Drop the logic tree before each tree.rebuild. Expand after collapsing. Time tree.visible_rows with no filter and the two queries, finder.run_search on P (all names found), search_window.index(fresh=True) and find after clearing. Force hover.box_index after stale. Aim down through adjacent cube centres, alternate hits through hover.look and pick.click and update the view layer. Drop the tree and row map before each cold click. For the root use pick.select_level starting with one selected part. The grouped trial uses 0997a's 250 fixed meshes with 100 cubes apiece. Individual picking inside them is lost.

Other increases over 4× from 25k to 100k include rebuild (5.0×), rare search (4.4×), selecting the root (4.5×) and Looks search (8.4×). Profile the latter on an idle machine before inferring its growth law.

**Expand all also scales badly.** tree.py:233 enumerates rows then indexes back into the collection for every assembly. Set expanded and the object's OPEN flag directly through the current item instead. All rows showed. 96 → 17 ms at 25k, 1,207 → 149 ms at 100k.

**Cables takes seconds even with zero cables.** ui_paths.py:80 expires the count after five seconds. paths.py:5951 candidates then walks every name. Warm it once, expire the count and repeat on unchanged data. At 25k this took 204 ms with 25k name-cache hits. At 100k it took 2,172 ms with **zero hits, 100,000 misses** each time. The scan evicts the next entries of the 65,536-name cache at paths.py:5968. A 131,072-entry trial got 100k hits and 598 ms, still a full walk. Keep the count until names, groups, exclusions or cable membership change. A second complete panel pass at 100k was long enough for the count to expire again between draws.

**Memory and totals.** All panel callbacks in sequence took 902 / 47, 1,518 / 163, 2,176 / 142 and 6,786 / 2,335 ms on first / second draw in increasing size order. Median process RSS after the second pass → after returning to one part and collecting garbage was 1,327 → 1,295, 1,327 → 1,295, 1,352 → 1,288 and 3,684 → 3,531 MiB respectively. The 25k file ran first. Smaller files reused that process.


## All 112 registered panels

Set FRESING_UI_OPEN_FOLDS=1. For each of five fresh opens, rebuild and expand the tree, add an empty animation, set a paused lesson and update. Call draw_header, draw_header_preset and draw where present on every registered Panel in registration order, then repeat. Each cell gives first / second draw in ms. The two passes include panels normally hidden by poll. The total is a stress test across panels. FRESING_PT_ omitted.

<details>
<summary>Panel timings</summary>

| Panel | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| web3d | 763.63 / 1.53 | 1160.06 / 1.53 | 1710.73 / 1.40 | 3215.88 / 1.63 |
| cables | 0.70 / 0.60 | 55.62 / 2.58 | 148.12 / 1.93 | 1953.85 / 1787.38 |
| weather | 4.24 / 0.71 | 21.80 / 1.96 | 77.68 / 3.93 | 266.67 / 139.62 |
| lifting_equipment | 68.28 / 0.18 | 143.88 / 0.17 | 73.65 / 0.17 | 74.91 / 0.16 |
| structure | 6.66 / 2.43 | 36.14 / 28.67 | 69.94 / 32.26 | 309.54 / 208.42 |
| cleanup | 4.61 / 0.65 | 11.19 / 3.50 | 28.87 / 3.67 | 142.16 / 13.58 |
| xray | 1.74 / 0.58 | 8.72 / 3.45 | 25.28 / 18.65 | 74.34 / 68.51 |
| make_window | 2.34 / 0.19 | 8.36 / 0.37 | 21.72 / 0.76 | 96.88 / 3.07 |
| workspace | 2.97 / 1.31 | 10.13 / 3.10 | 20.62 / 2.23 | 92.19 / 7.45 |
| parts | 4.85 / 4.51 | 6.58 / 10.80 | 7.23 / 5.07 | 10.17 / 7.75 |
| materials_window | 3.43 / 3.64 | 4.36 / 9.28 | 4.74 / 3.44 | 3.88 / 3.38 |
| tabs | 0.51 / 0.48 | 2.00 / 6.39 | 3.53 / 3.66 | 24.17 / 17.18 |
| road_vehicles | 0.59 / 0.58 | 1.71 / 2.36 | 3.06 / 3.27 | 14.10 / 15.25 |
| TOPBAR_PT_fresing_measure | 0.72 / 0.57 | 1.76 / 2.80 | 3.26 / 2.77 | 41.66 / 21.49 |
| import | 0.96 / 0.78 | 2.07 / 5.41 | 2.48 / 3.08 | 12.93 / 11.96 |
| next | 0.54 / 0.52 | 1.59 / 3.59 | 2.39 / 2.56 | 16.10 / 11.34 |
| make_header | 0.55 / 0.45 | 1.24 / 1.31 | 2.53 / 2.52 | 9.68 / 16.68 |
| maker_window | 0.65 / 0.66 | 1.07 / 2.35 | 2.09 / 2.08 | 10.01 / 7.56 |
| place | 0.64 / 0.56 | 1.10 / 3.03 | 1.92 / 2.01 | 6.63 / 5.34 |
| looks | 0.69 / 0.58 | 0.83 / 0.84 | 1.78 / 1.25 | 4.76 / 3.66 |
| make_web | 1.41 / 1.50 | 1.89 / 1.76 | 1.57 / 1.33 | 1.34 / 1.56 |
| screens | 0.26 / 0.24 | 0.57 / 0.62 | 1.03 / 1.21 | 3.67 / 3.93 |
| add_list | 0.94 / 0.84 | 1.02 / 2.00 | 1.02 / 0.87 | 1.52 / 1.39 |
| scene | 0.65 / 0.80 | 1.32 / 0.69 | 0.99 / 0.83 | 0.60 / 1.55 |
| animation | 0.96 / 0.76 | 0.83 / 0.97 | 0.92 / 0.86 | 0.76 / 0.76 |
| ground_cut | 0.55 / 0.47 | 0.51 / 0.61 | 0.86 / 0.51 | 0.51 / 0.52 |
| brand | 0.45 / 0.54 | 1.95 / 0.45 | 0.85 / 0.48 | 0.54 / 0.49 |
| setup | 0.61 / 0.48 | 0.66 / 0.53 | 0.65 / 0.56 | 0.59 / 0.65 |
| cnc | 0.58 / 0.59 | 0.74 / 0.65 | 0.61 / 0.57 | 0.61 / 0.56 |
| patterns | 0.24 / 0.24 | 0.26 / 0.26 | 0.42 / 0.54 | 1.02 / 0.64 |
| soil | 0.24 / 0.23 | 0.33 / 0.34 | 0.43 / 0.54 | 0.71 / 0.77 |
| queue | 0.28 / 0.27 | 0.32 / 0.24 | 0.51 / 0.26 | 0.29 / 0.40 |
| moving_water | 0.29 / 0.19 | 0.44 / 0.30 | 0.43 / 0.42 | 0.68 / 0.77 |
| make_still | 0.42 / 0.33 | 0.43 / 0.32 | 0.41 / 0.36 | 0.42 / 0.29 |
| output | 0.37 / 0.34 | 0.55 / 0.38 | 0.37 / 0.40 | 0.39 / 0.36 |
| first_setup | 0.41 / 0.35 | 0.43 / 0.43 | 0.39 / 0.37 | 0.56 / 0.42 |
| joints | 0.20 / 0.27 | 0.29 / 0.34 | 0.39 / 0.28 | 0.60 / 0.67 |
| props | 0.35 / 0.31 | 0.36 / 0.48 | 0.36 / 0.34 | 0.39 / 0.38 |
| lifting | 0.30 / 0.36 | 0.41 / 0.34 | 0.34 / 0.31 | 0.31 / 0.35 |
| mechanisms | 0.18 / 0.17 | 0.23 / 0.23 | 0.26 / 0.32 | 0.58 / 0.57 |
| flex | 0.26 / 0.27 | 0.30 / 0.36 | 0.30 / 0.27 | 0.26 / 0.29 |
| make_anim | 0.33 / 0.27 | 0.33 / 0.30 | 0.29 / 0.30 | 0.29 / 0.29 |
| drive | 0.30 / 0.35 | 0.34 / 0.27 | 0.29 / 0.28 | 0.27 / 0.27 |
| cylinders | 0.24 / 0.27 | 0.25 / 0.26 | 0.29 / 0.26 | 0.33 / 0.27 |
| joint_kinds | 0.27 / 0.30 | 0.28 / 0.31 | 0.27 / 0.26 | 0.42 / 0.26 |
| finishing | 0.15 / 0.16 | 0.13 / 0.15 | 0.13 / 0.27 | 0.13 / 0.13 |
| make_queue | 0.23 / 0.26 | 0.27 / 0.21 | 0.25 / 0.22 | 0.22 / 0.20 |
| decals | 0.25 / 0.23 | 0.26 / 0.24 | 0.24 / 0.24 | 0.29 / 0.25 |
| welds | 0.47 / 0.23 | 0.24 / 0.25 | 0.24 / 0.21 | 0.21 / 0.22 |
| settings_window | 0.11 / 0.10 | 0.12 / 0.13 | 0.17 / 0.21 | 0.15 / 0.15 |
| tracks | 0.19 / 0.20 | 0.19 / 0.18 | 0.19 / 0.21 | 0.18 / 0.19 |
| own_gear_page | 0.18 / 0.21 | 0.20 / 0.21 | 0.20 / 0.21 | 0.26 / 0.25 |
| vehicles | 0.16 / 0.13 | 0.16 / 0.15 | 0.16 / 0.20 | 0.14 / 0.15 |
| transporters | 0.16 / 0.16 | 0.19 / 0.17 | 0.20 / 0.16 | 0.16 / 0.17 |
| loops | 0.16 / 0.15 | 0.17 / 0.17 | 0.20 / 0.16 | 0.16 / 0.17 |
| cutaway | 0.13 / 0.13 | 0.15 / 0.17 | 0.19 / 0.17 | 0.19 / 0.15 |
| milling | 0.18 / 0.19 | 0.18 / 0.18 | 0.18 / 0.18 | 0.18 / 0.18 |
| swashplates | 0.14 / 0.17 | 0.15 / 0.21 | 0.18 / 0.17 | 0.14 / 0.15 |
| lifting_load | 0.16 / 0.07 | 0.18 / 0.07 | 0.17 / 0.09 | 0.15 / 0.07 |
| platforms | 0.15 / 0.15 | 0.18 / 0.16 | 0.17 / 0.15 | 0.15 / 0.15 |
| update | 0.11 / 0.11 | 0.11 / 0.12 | 0.16 / 0.10 | 0.13 / 0.11 |
| track_sets | 0.15 / 0.16 | 0.15 / 0.16 | 0.16 / 0.15 | 0.15 / 0.14 |
| find | 0.13 / 0.13 | 0.17 / 0.17 | 0.16 / 0.14 | 0.18 / 0.14 |
| faces | 0.14 / 0.14 | 0.13 / 0.12 | 0.15 / 0.16 | 0.15 / 0.18 |
| floaters | 0.13 / 0.12 | 0.17 / 0.13 | 0.13 / 0.14 | 0.16 / 0.16 |
| people | 0.14 / 0.14 | 0.12 / 0.17 | 0.14 / 0.11 | 0.12 / 0.12 |
| left_quick | 0.14 / 0.10 | 0.11 / 0.14 | 0.11 / 0.14 | 0.29 / 0.12 |
| spools | 0.07 / 0.07 | 0.12 / 0.10 | 0.14 / 0.08 | 0.10 / 0.11 |
| hub | 0.13 / 0.09 | 0.12 / 0.09 | 0.14 / 0.09 | 0.14 / 0.11 |
| form_window | 0.09 / 0.08 | 0.10 / 0.08 | 0.12 / 0.13 | 0.12 / 0.13 |
| make_turn | 0.13 / 0.10 | 0.13 / 0.17 | 0.13 / 0.11 | 0.12 / 0.14 |
| clash | 0.15 / 0.13 | 0.15 / 0.16 | 0.13 / 0.12 | 0.12 / 0.13 |
| turntable | 0.12 / 0.12 | 0.14 / 0.15 | 0.13 / 0.12 | 0.13 / 0.15 |
| labels | 0.14 / 0.12 | 0.16 / 0.11 | 0.12 / 0.12 | 0.15 / 0.11 |
| make_strip | 0.08 / 0.06 | 0.11 / 0.07 | 0.12 / 0.08 | 0.12 / 0.09 |
| trails | 0.10 / 0.11 | 0.11 / 0.10 | 0.12 / 0.11 | 0.11 / 0.10 |
| cnc_changes | 0.04 / 0.04 | 0.05 / 0.05 | 0.11 / 0.04 | 0.04 / 0.04 |
| make_product | 0.10 / 0.09 | 0.14 / 0.09 | 0.11 / 0.09 | 0.09 / 0.09 |
| house | 0.09 / 0.12 | 0.11 / 0.10 | 0.11 / 0.10 | 0.13 / 0.12 |
| milling_toolpath | 0.10 / 0.10 | 0.10 / 0.10 | 0.11 / 0.10 | 0.14 / 0.10 |
| rules | 0.09 / 0.09 | 0.09 / 0.09 | 0.10 / 0.10 | 0.09 / 0.09 |
| camera | 0.08 / 0.08 | 0.10 / 0.09 | 0.10 / 0.10 | 0.10 / 0.10 |
| poses | 0.09 / 0.09 | 0.12 / 0.10 | 0.10 / 0.10 | 0.10 / 0.10 |
| watermark | 0.07 / 0.07 | 0.07 / 0.07 | 0.10 / 0.07 | 0.07 / 0.07 |
| shots | 0.08 / 0.08 | 0.09 / 0.09 | 0.09 / 0.09 | 0.09 / 0.11 |
| camera_tiles | 0.09 / 0.08 | 0.08 / 0.09 | 0.09 / 0.08 | 0.12 / 0.08 |
| cards | 0.08 / 0.09 | 0.11 / 0.09 | 0.08 / 0.09 | 0.07 / 0.08 |
| visibility | 0.08 / 0.07 | 0.08 / 0.09 | 0.09 / 0.09 | 0.10 / 0.12 |
| vessel_motion | 0.08 / 0.05 | 0.09 / 0.06 | 0.08 / 0.07 | 0.08 / 0.08 |
| app_layout | 0.08 / 0.08 | 0.08 / 0.08 | 0.08 / 0.07 | 0.10 / 0.08 |
| make | 0.07 / 0.06 | 0.07 / 0.08 | 0.08 / 0.08 | 0.12 / 0.10 |
| step_locations | 0.04 / 0.04 | 0.05 / 0.04 | 0.07 / 0.04 | 0.40 / 0.04 |
| multi_page | 0.08 / 0.07 | 0.07 / 0.07 | 0.07 / 0.07 | 0.08 / 0.07 |
| schemes | 0.07 / 0.07 | 0.09 / 0.07 | 0.07 / 0.07 | 0.07 / 0.07 |
| waycover | 0.07 / 0.06 | 0.06 / 0.07 | 0.07 / 0.06 | 0.06 / 0.06 |
| lesson | 0.06 / 0.06 | 0.06 / 0.06 | 0.07 / 0.07 | 0.07 / 0.06 |
| favourites | 0.06 / 0.06 | 0.06 / 0.07 | 0.06 / 0.06 | 0.08 / 0.07 |
| milling_chips | 0.06 / 0.06 | 0.07 / 0.06 | 0.06 / 0.06 | 0.06 / 0.06 |
| cnc_rotary | 0.06 / 0.06 | 0.08 / 0.06 | 0.06 / 0.06 | 0.06 / 0.06 |
| cnc_coolant | 0.04 / 0.04 | 0.07 / 0.06 | 0.06 / 0.04 | 0.05 / 0.04 |
| music | 0.05 / 0.05 | 0.06 / 0.06 | 0.05 / 0.05 | 0.05 / 0.06 |
| vessel_work | 0.04 / 0.04 | 0.04 / 0.04 | 0.05 / 0.04 | 0.04 / 0.04 |
| lifting_rigging | 0.05 / 0.04 | 0.05 / 0.04 | 0.05 / 0.04 | 0.05 / 0.04 |
| TOPBAR_PT_fresing_lead | 0.04 / 0.04 | 0.04 / 0.04 | 0.05 / 0.04 | 0.05 / 0.05 |
| cnc_tools | 0.04 / 0.04 | 0.04 / 0.04 | 0.04 / 0.04 | 0.04 / 0.04 |
| tour | 0.04 / 0.03 | 0.05 / 0.03 | 0.04 / 0.03 | 0.04 / 0.03 |
| lifting_path | 0.04 / 0.04 | 0.04 / 0.04 | 0.04 / 0.04 | 0.04 / 0.04 |
| review | 0.03 / 0.03 | 0.04 / 0.03 | 0.04 / 0.03 | 0.06 / 0.04 |
| lifting_hook | 0.04 / 0.03 | 0.04 / 0.04 | 0.04 / 0.03 | 0.04 / 0.03 |
| lifting_plan | 0.04 / 0.04 | 0.04 / 0.04 | 0.03 / 0.04 | 0.04 / 0.04 |
| lifting_zones | 0.04 / 0.04 | 0.04 / 0.04 | 0.04 / 0.03 | 0.04 / 0.04 |
| motion | 0.02 / 0.02 | 0.04 / 0.03 | 0.03 / 0.03 | 0.02 / 0.02 |

</details>

## Limits

Version-matched desktop archive and checksum returned HTTP 403. The installed desktop executable was 4.3.2. These are Blender 5.2.3 Python callback costs with layout calls accepted by a stand-in. No native list painting, GPU drawing, real window input, undo push or Windows measurements. Timing runs overlapped on this CPU. Small differences may be noise. RSS includes Blender's allocator and earlier files. No proof of a leak. Codex GPT-6, exact picker variant and effort unavailable. The requested High effort suits this work.

## Suggested fixes

| Title | Files in blender/ | Size |
|---|---|---|
| Read parents once and share the filter result | tree.py, ui.py | S |
| Skip invisible studio photos in the export licence hint | web3d_env.py, ui_web3d.py | S |
| Move the first export estimate off the panel draw | web3d_around.py, ui_web3d.py | M |
| Keep the cable count valid between edits | ui_paths.py, paths.py | M |
| Warm the row map with the tree and avoid indexing during expansion | tree.py, hover.py | M |
