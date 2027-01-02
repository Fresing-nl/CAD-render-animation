# What the user waits for

Milliseconds before → after, longest completion after the change first. One 4K run per project and build. The display uses software rendering. A change in one sample does not establish a speedup.

**First** is a proxy. For windows and tabs it is the next timer turn. **Done** is the ready or closed state and one further turn. A timer can run again before the screen refreshes. For wheel and pointer events both columns give one event turn. For panels both give the forced window draw. For actions both give the end of the first forced draw following the update. No measurement of physical display latency or of later background jobs was available.

**Call** includes Blender, any synchronous drawing inside the operator and its scene update. **Panels** is the time in the app’s outer draw callbacks inside the measured swap. **Draw CPU** is CPU time spent on the main thread during that swap, including Blender. Dashes mean no separate measurement. The last column names the work done, the slowest measured handler and panel where available, with their times after the change. The call count covers all outer panel, menu and list callbacks in that draw. These are parts of the total. See [handler and panel detail](HANDLERS.md).

| Project | Action | First | Done | Call | Panels | Draw CPU | Work included |
|---|---|---:|---:|---:|---:|---:|---|
| ship | Truck open | 19126.96 → 26946.01 | 54491.18 → 92873.32 | 7024.19 → 5711.06 | – | – | Vehicle form and preview, Blender split, copy and draw |
| ship | Workshop open | 11682.21 → 18042.05 | 35114.88 → 61795.93 | 3.78 → 2.96 | – | – | Blender split, copy and draw |
| ship | Maker open | 9161.30 → 12763.64 | 30691.23 → 57300.27 | 31.81 → 7.43 | – | – | Blender split, copy and draw |
| ship | Real place close | 28107.10 → 31417.16 | 44659.61 → 53859.64 | 7.74 → 0.84 | – | – | Maker page and event loop |
| ship | Settings open | 8345.83 → 22231.18 | 44839.05 → 46943.96 | 2.24 → 23.15 | – | – | Blender split, copy and draw |
| ship | Make open | 7350.88 → 8566.18 | 26071.63 → 46295.57 | 1.68 → 6.91 | – | – | Blender split, copy and draw |
| coast | Maker open | 8300.69 → 17345.93 | 26977.01 → 45298.05 | 42.15 → 110.29 | – | – | Blender split, copy and draw |
| coast | Truck open | 31844.22 → 11728.71 | 75060.73 → 41554.57 | 4378.95 → 2516.35 | – | – | Vehicle form and preview, Blender split, copy and draw |
| coast | Real place open | 24876.78 → 22000.47 | 50070.93 → 40667.80 | 3.07 → 0.72 | – | – | Maker page and event loop |
| coast | Real place close | 32276.02 → 16818.51 | 59253.88 → 33792.30 | 1.00 → 2.86 | – | – | Maker page and event loop |
| ship | Real place open | 12601.67 → 14397.67 | 27817.34 → 29742.66 | 1.01 → 2.00 | – | – | Maker page and event loop |
| coast | Settings open | 22591.25 → 7801.46 | 62084.42 → 26295.40 | 12.56 → 1.98 | – | – | Blender split, copy and draw |
| ship | Make close | 7893.74 → 20946.89 | 14357.55 → 25651.94 | 3677.16 → 6093.49 | – | – | Blender close and draw |
| ship | Truck close | 18170.42 → 17043.87 | 27469.97 → 24754.89 | 8601.27 → 7435.26 | – | – | Vehicle form and preview, Blender close and draw |
| ship | Workshop close | 8486.67 → 18557.55 | 12289.61 → 23613.44 | 3679.37 → 4769.27 | – | – | Blender close and draw |
| ship | Maker close | 7501.46 → 15866.37 | 11158.92 → 21951.36 | 3149.89 → 7176.61 | – | – | Blender close and draw |
| ship | Redo | 9361.79 → 19805.17 | 9361.79 → 19805.17 | 4959.19 → 9930.37 | 128.90 → 124.97 | 2114.90 → 3710.80 | Restore and redraw, Blender update, workspaces._after_undo 57.55, structure 72.72 (16 calls in all) |
| ship | Undo | 9322.01 → 18086.88 | 9322.01 → 18086.88 | 5036.81 → 11043.38 | 108.67 → 381.69 | 2293.70 → 3632.00 | Restore and redraw, Blender update, lock._after_change 22.68, workspace 184.76 (16 calls in all) |
| coast | Make open | 6947.57 → 5052.58 | 28275.45 → 17280.69 | 7.75 → 15.29 | – | – | Blender split, copy and draw |
| coast | Workshop open | 12284.49 → 4770.30 | 39003.04 → 17064.86 | 3.13 → 3.81 | – | – | Blender split, copy and draw |
| coast | Select one | 4090.51 → 15381.68 | 4090.51 → 15381.68 | 172.41 → 304.08 | 70.49 → 420.75 | 1309.10 → 4421.90 | Blender update, handlers._on_depsgraph 53.89, structure 317.42 (16 calls in all) |
| ship | Settings close | 8053.06 → 9690.08 | 12603.56 → 14694.61 | 3148.28 → 4449.81 | – | – | Blender close and draw |
| coast | Workshop tab | 16001.66 → 12888.01 | 16003.81 → 12888.38 | 0.03 → 0.02 | – | – | Maker page and event loop |
| ship | Hide | 4861.20 → 12296.10 | 4861.20 → 12296.10 | 2666.30 → 3535.10 | 145.55 → 371.69 | 763.30 → 1967.90 | Visibility flags and eyes, Blender update, web3d._changed 36.31, structure 167.82 (16 calls in all) |
| coast | Left open | 7898.90 → 11221.00 | 7898.90 → 11221.00 | – | 36.51 → 11.44 | 2199.20 → 4465.90 | Panel layout and swap, add_list 6.02 (16 calls in all) |
| coast | Truck close | 24030.42 → 6657.33 | 40521.83 → 11219.32 | 893.61 → 1277.15 | – | – | Vehicle form and preview, Blender close and draw |
| coast | 1 Import expanded | 3549.60 → 10612.20 | 3549.60 → 10612.20 | – | 33.60 → 21.80 | 1444.10 → 2760.00 | Panel layout and swap, import 6.46 (16 calls in all) |
| coast | Maker close | 5076.86 → 6694.73 | 7760.68 → 10522.66 | 1332.59 → 1147.24 | – | – | Blender close and draw |
| coast | 5 Scene & Render | 3391.70 → 10091.70 | 3391.70 → 10091.70 | – | 152.84 → 1657.82 | 811.00 → 2569.80 | Panel layout and swap, scene 1331.93 (30 calls in all) |
| coast | 3 Looks expanded | 2599.90 → 9617.10 | 2599.90 → 9617.10 | – | 32.06 → 72.36 | 492.10 → 2375.50 | Panel layout and swap, looks 17.41 (25 calls in all) |
| coast | Settings close | 5201.22 → 5261.03 | 9360.40 → 9366.75 | 1093.43 → 934.41 | – | – | Blender close and draw |
| coast | Right folded | 5718.40 → 9020.90 | 5718.40 → 9020.90 | – | 46.37 → 208.33 | 2392.30 → 2051.00 | Panel layout and swap, workspace 74.97 (16 calls in all) |
| ship | Hover | 4402.00 → 8776.76 | 4402.00 → 8776.76 | – | – | – | Pointer event |
| coast | Left folded | 4415.80 → 8740.00 | 4415.80 → 8740.00 | – | 13.91 → 24.25 | 821.60 → 2162.70 | Panel layout and swap, next 4.80 (16 calls in all) |
| ship | Select one | 5450.73 → 8365.19 | 5450.73 → 8365.19 | 1374.63 → 2296.39 | 63.91 → 7.09 | 1592.20 → 1423.80 | Blender update, handlers._on_depsgraph 474.85, make 1.07 (16 calls in all) |
| coast | 1 Import | 3548.10 → 8255.40 | 3548.10 → 8255.40 | – | 67.77 → 184.16 | 1319.50 → 2853.80 | Panel layout and swap, import 125.13 (16 calls in all) |
| coast | Show | 12531.22 → 8168.37 | 12531.22 → 8168.37 | 487.52 → 794.07 | 146.11 → 198.28 | 3307.40 → 2808.10 | Visibility flags and eyes, Blender update, handlers._on_depsgraph 2.29, structure 183.09 (16 calls in all) |
| ship | Show | 3895.20 → 8004.73 | 3895.20 → 8004.73 | 1468.40 → 3589.33 | 136.51 → 130.11 | 733.30 → 1182.20 | Visibility flags and eyes, Blender update, handlers._on_depsgraph 51.55, structure 78.20 (16 calls in all) |
| ship | 1 Import | 5000.40 → 7799.20 | 5000.40 → 7799.20 | – | 168.48 → 2393.46 | 1893.40 → 2408.10 | Panel layout and swap, import 2331.77 (16 calls in all) |
| ship | Select many | 3992.04 → 7582.24 | 3992.04 → 7582.24 | 371.84 → 447.44 | 207.47 → 238.58 | 1122.10 → 2345.30 | Blender update, web3d._changed 11.98, structure 176.81 (16 calls in all) |
| coast | 4 Motion | 3456.50 → 7582.20 | 3456.50 → 7582.20 | – | 111.31 → 102.37 | 606.50 → 2593.60 | Panel layout and swap, big_ships 23.97 (39 calls in all) |
| ship | 2 Structure expanded | 2513.40 → 7343.60 | 2513.40 → 7343.60 | – | 232.67 → 224.33 | 1070.70 → 3298.20 | Panel layout and swap, parts 104.22 (21 calls in all) |
| coast | Make close | 6588.48 → 2803.35 | 30124.89 → 7274.08 | 1771.65 → 710.61 | – | – | Blender close and draw |
| coast | Undo | 16929.35 → 7207.54 | 16929.35 → 7207.54 | 10624.85 → 2039.94 | 579.15 → 186.49 | 1630.20 → 966.50 | Restore and redraw, Blender update, live_made._on_undo_pre 135.40, structure 172.46 (16 calls in all) |
| coast | Workspace | 5218.96 → 7169.75 | 5218.96 → 7169.75 | 38.76 → 19.95 | 21.25 → 33.84 | 1880.90 → 1848.80 | Blender update, make 18.27 (13 calls in all) |
| coast | Select many | 6889.94 → 6990.40 | 6889.94 → 6990.40 | 689.64 → 595.60 | 228.62 → 402.28 | 2673.40 → 1993.90 | Blender update, clash._on_depsgraph 4.19, structure 346.71 (16 calls in all) |
| coast | 2 Structure | 5411.70 → 6939.10 | 5411.70 → 6939.10 | – | 699.76 → 695.99 | 1876.90 → 1946.40 | Panel layout and swap, structure 541.90 (21 calls in all) |
| coast | Hide | 10169.11 → 6803.29 | 10169.11 → 6803.29 | 794.81 → 1673.19 | 210.80 → 140.10 | 1980.90 → 1791.50 | Visibility flags and eyes, Blender update, usage._on_change 19.83, structure 115.97 (16 calls in all) |
| coast | Hover | 8780.15 → 6709.51 | 8780.15 → 6709.51 | – | – | – | Pointer event |
| coast | Number entered | 6288.65 → 6621.03 | 6288.65 → 6621.03 | 1344.15 → 2269.13 | 149.16 → 173.94 | 2086.20 → 2189.70 | Blender update, web3d._changed 24.28, structure 121.45 (16 calls in all) |
| ship | Select all parts | 4734.25 → 6418.44 | 4734.25 → 6418.44 | 382.05 → 528.14 | 167.20 → 211.05 | 1301.00 → 1877.70 | Blender update, handlers._on_depsgraph 5.81, structure 115.49 (16 calls in all) |
| ship | Slider, five exposure values | 3316.47 → 6372.58 | 3316.47 → 6372.58 | 665.77 → 806.38 | 140.72 → 271.11 | 890.70 → 1479.10 | Blender update, handlers._on_depsgraph 4.92, structure 166.57 (16 calls in all) |
| ship | 2 Structure | 4445.40 → 6343.60 | 4445.40 → 6343.60 | – | 160.57 → 246.42 | 1771.80 → 2309.60 | Panel layout and swap, cleanup 191.80 (21 calls in all) |
| ship | Left folded | 3284.00 → 6154.70 | 3284.00 → 6154.70 | – | 35.48 → 71.88 | 983.60 → 1427.10 | Panel layout and swap, motion 37.50 (16 calls in all) |
| coast | 2 Structure expanded | 9117.10 → 5962.90 | 9117.10 → 5962.90 | – | 82.39 → 192.35 | 5110.10 → 1658.30 | Panel layout and swap, parts 133.33 (21 calls in all) |
| coast | Colour | 6451.05 → 5893.19 | 6451.05 → 5893.19 | 93.65 → 73.99 | 120.05 → 179.61 | 3171.30 → 2697.10 | Blender update, handlers._on_depsgraph 2.15, structure 150.86 (16 calls in all) |
| ship | 1 Import expanded | 4792.20 → 5861.30 | 4792.20 → 5861.30 | – | 75.05 → 37.13 | 1382.30 → 2190.90 | Panel layout and swap, workspace 10.34 (16 calls in all) |
| ship | 5 Scene & Render expanded | 1870.30 → 5666.20 | 1870.30 → 5666.20 | – | 468.01 → 1441.40 | 707.30 → 1978.90 | Panel layout and swap, web3d 1226.16 (30 calls in all) |
| ship | Left open | 7174.70 → 5465.90 | 7174.70 → 5465.90 | – | 147.83 → 141.50 | 2184.20 → 1495.60 | Panel layout and swap, add_list 84.46 (16 calls in all) |
| ship | Colour | 3036.23 → 5424.41 | 3036.23 → 5424.41 | 94.13 → 177.51 | 162.72 → 179.49 | 937.60 → 1105.00 | Blender update, handlers._on_depsgraph 4.89, structure 122.53 (16 calls in all) |
| coast | Slider, five exposure values | 8631.51 → 5155.49 | 8631.51 → 5155.49 | 2168.21 → 207.69 | 225.41 → 128.67 | 2608.30 → 1267.60 | Blender update, handlers._on_depsgraph 2.56, structure 113.31 (16 calls in all) |
| ship | Right folded | 4820.80 → 5104.70 | 4820.80 → 5104.70 | – | 30.15 → 11.25 | 1121.60 → 977.80 | Panel layout and swap, next 4.79 (16 calls in all) |
| coast | Redo | 15470.29 → 5053.82 | 15470.29 → 5053.82 | 8625.49 → 1170.02 | 715.11 → 81.14 | 1399.90 → 998.60 | Restore and redraw, Blender update, xview_trails._gone 12.33, structure 69.51 (16 calls in all) |
| ship | Workshop tab | 4095.98 → 5019.09 | 4096.36 → 5022.66 | 0.03 → 0.02 | – | – | Maker page and event loop |
| ship | Workspace menu | 4750.30 → 4731.30 | 4750.30 → 4731.30 | – | 103.80 → 28.56 | 1684.00 → 1241.10 | Panel layout and swap, workspace 8.24 (16 calls in all) |
| ship | Number entered | 4641.46 → 4645.92 | 4641.46 → 4645.92 | 360.16 → 396.22 | 353.84 → 177.40 | 2034.50 → 1026.70 | Blender update, web3d._changed 7.00, structure 102.46 (16 calls in all) |
| ship | 3 Looks expanded | 2435.60 → 4612.30 | 2435.60 → 4612.30 | – | 186.78 → 200.71 | 691.30 → 1301.50 | Panel layout and swap, xray 79.23 (25 calls in all) |
| ship | 8 Lifting plan expanded | 1328.90 → 4489.50 | 1328.90 → 4489.50 | – | 69.11 → 120.32 | 234.20 → 801.30 | Panel layout and swap, workspace 100.96 (16 calls in all) |
| coast | Workspace menu | 6303.80 → 4451.80 | 6303.80 → 4451.80 | – | 116.02 → 16.08 | 1428.80 → 1620.60 | Panel layout and swap, workspace 4.83 (16 calls in all) |
| coast | Workshop close | 6845.13 → 2464.42 | 11144.48 → 4386.49 | 3347.52 → 894.63 | – | – | Blender close and draw |
| coast | Select all parts | 5651.05 → 4383.12 | 5651.05 → 4383.12 | 146.95 → 120.02 | 108.07 → 64.57 | 1604.40 → 1190.50 | Blender update, handlers._on_depsgraph 1.08, structure 52.91 (16 calls in all) |
| coast | 4 Motion expanded | 2715.60 → 4373.00 | 2715.60 → 4373.00 | – | 119.76 → 707.12 | 426.50 → 1626.20 | Panel layout and swap, tabs 219.86 (44 calls in all) |
| coast | 3 Looks | 1791.70 → 4313.50 | 1791.70 → 4313.50 | – | 79.04 → 361.50 | 440.20 → 1202.70 | Panel layout and swap, looks 304.61 (25 calls in all) |
| ship | 6 Animation | 1764.00 → 4191.00 | 1764.00 → 4191.00 | – | 38.97 → 63.55 | 383.40 → 975.30 | Panel layout and swap, animation 10.87 (22 calls in all) |
| ship | 8 Lifting plan | 2693.20 → 4060.30 | 2693.20 → 4060.30 | – | 42.91 → 13.30 | 330.40 → 416.90 | Panel layout and swap, workspace 3.92 (16 calls in all) |
| ship | 7 Render queue expanded | 1567.20 → 4043.60 | 1567.20 → 4043.60 | – | 65.52 → 62.73 | 209.00 → 775.30 | Panel layout and swap, looks 13.76 (16 calls in all) |
| ship | 4 Motion expanded | 3696.00 → 4033.80 | 3696.00 → 4033.80 | – | 757.64 → 512.73 | 1580.20 → 890.20 | Panel layout and swap, cables 268.41 (44 calls in all) |
| ship | Workspace | 3433.77 → 4025.38 | 3433.77 → 4025.38 | 19.27 → 34.18 | 45.99 → 42.13 | 1292.70 → 748.90 | Blender update, scene 10.22 (13 calls in all) |
| coast | 5 Scene & Render expanded | 2607.00 → 3579.30 | 2607.00 → 3579.30 | – | 505.46 → 990.44 | 1322.50 → 2003.40 | Panel layout and swap, web3d 731.53 (30 calls in all) |
| ship | 3 Looks | 3553.40 → 3437.20 | 3553.40 → 3437.20 | – | 227.37 → 368.89 | 1186.90 → 831.00 | Panel layout and swap, looks 210.79 (25 calls in all) |
| coast | 6 Animation expanded | 1644.30 → 3346.80 | 1644.30 → 3346.80 | – | 29.68 → 50.59 | 150.20 → 606.40 | Panel layout and swap, brand 21.96 (22 calls in all) |
| coast | 7 Render queue expanded | 1433.50 → 3319.40 | 1433.50 → 3319.40 | – | 30.29 → 40.83 | 200.10 → 290.30 | Panel layout and swap, add_list 21.32 (16 calls in all) |
| ship | 5 Scene & Render | 1836.00 → 3310.50 | 1836.00 → 3310.50 | – | 92.38 → 110.98 | 388.40 → 747.30 | Panel layout and swap, scene 74.69 (30 calls in all) |
| ship | 6 Animation expanded | 1245.20 → 3264.70 | 1245.20 → 3264.70 | – | 58.87 → 42.82 | 259.60 → 601.90 | Panel layout and swap, brand 10.45 (22 calls in all) |
| ship | 4 Motion | 1753.20 → 3163.80 | 1753.20 → 3163.80 | – | 56.98 → 216.21 | 509.00 → 1103.00 | Panel layout and swap, vehicle_supports 73.04 (39 calls in all) |
| coast | 7 Render queue | 1460.60 → 3068.30 | 1460.60 → 3068.30 | – | 15.66 → 104.83 | 131.70 → 315.80 | Panel layout and swap, queue 43.47 (16 calls in all) |
| ship | 7 Render queue | 1504.40 → 3010.30 | 1504.40 → 3010.30 | – | 35.81 → 11.40 | 240.90 → 322.00 | Panel layout and swap, queue 6.05 (16 calls in all) |
| ship | Structure list | 1455.80 → 2605.10 | 1455.80 → 2605.10 | – | 20.45 → 19.87 | 357.50 → 463.50 | Panel layout and swap, structure 19.87 (1 calls in all) |
| coast | 8 Lifting plan expanded | 1131.30 → 2111.40 | 1131.30 → 2111.40 | – | 23.48 → 16.06 | 105.60 → 893.70 | Panel layout and swap, lifting 3.40 (16 calls in all) |
| coast | 6 Animation | 1166.40 → 1467.10 | 1166.40 → 1467.10 | – | 24.40 → 10.47 | 198.30 → 317.40 | Panel layout and swap, workspace 1.51 (22 calls in all) |
| coast | Structure list | 1092.30 → 1350.90 | 1092.30 → 1350.90 | – | 2.07 → 3.19 | 223.00 → 269.20 | Panel layout and swap, structure 3.19 (1 calls in all) |
| coast | 8 Lifting plan | 2401.20 → 1271.40 | 2401.20 → 1271.40 | – | 36.93 → 11.11 | 196.30 → 111.50 | Panel layout and swap, import 4.75 (16 calls in all) |
| ship | Scroll | 161.75 → 116.76 | 161.75 → 116.76 | – | – | – | Wheel event |
| coast | Scroll | 73.82 → 22.13 | 73.82 → 22.13 | – | – | – | Wheel event |
| ship | Outdoor tab | 0.07 → 6.63 | 0.09 → 6.68 | 0.06 → 5.78 | – | – | Maker page and event loop |
| coast | Outdoor tab | 0.09 → 0.12 | 0.10 → 0.13 | 0.06 → 0.06 | – | – | Maker page and event loop |
