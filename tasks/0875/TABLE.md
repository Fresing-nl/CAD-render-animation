# What the user waits for, in the real app (task 0875a, 24 Dec 2026)

Milliseconds, median (best – worst). **Machine:** the web machine – Intel Xeon 2.10 GHz, 4 cores, 15 GB, **no graphics card**, real Blender 5.2.3 in a window of 1800 x 1200 on a virtual screen. Models: small = the test crane, stress = 11,558 objects (11,228 parts), ship = 24,934 objects (23,840 parts); "built" with an animation, "outdoor" with a terrain, a road and a drive.

The times are the action with the update of the scene it causes. The drawing of the 3D view is **not** in them (here the processor draws it: 130 – 1,000 ms a picture, on a PC the graphics card does), but for the rows that say "drawn". "–" = not measured. **before** = 0.2.662, **after** = this task; an empty **after** = nothing of it changed and it was not measured again. Rows over 200 ms were profiled.

| what | small | stress before | stress after | ship before | ship after | feels on the ship (after) |
| --- | --- | --- | --- | --- | --- | --- |
| the app started until it answers | – | – |  | – |  | – |
| the playhead dragged, one step | 0.3 (0.3 – 0.5) | 27 (25 – 32) | 26 (24 – 26) | 90 (65 – 95) | 65 (59 – 74) | fine |
| Build | 6.8 (5.3 – 8.2) | 639 (610 – 667) | 648 (631 – 666) | 1771 (1523 – 2019) | 1528 (1492 – 1564) | needs a progress line |
| a step added (Pause) | 4.8 (4.7 – 6.7) | 209 (194 – 259) | 121 (120 – 124) | 843 (828 – 939) | 265 (256 – 368) | noticed |
| a step's Start changed | 0.2 (0.1 – 0.3) | 1.9 (1.9 – 2.0) | 1.9 (1.6 – 2.1) | 4.3 (3.7 – 4.4) | 4.2 (4.0 – 4.5) | at once |
| a step moved down the list | 2.8 (2.6 – 2.9) | 135 (134 – 142) | 52 (50 – 53) | 602 (588 – 736) | 123 (114 – 128) | fine |
| a step removed | 2.8 (2.6 – 3.2) | 158 (153 – 158) | 78 (75 – 79) | 714 (618 – 827) | 180 (166 – 195) | fine |
| Stop animation (the keys taken off) | 2.7 (1.9 – 3.4) | 576 (563 – 590) | 569 (561 – 577) | 1535 (1375 – 1694) | 1368 (1317 – 1419) | needs a progress line |
| a joint's slider, one step | 0.6 (0.5 – 0.8) | 30 (28 – 43) | 28 (27 – 33) | 70 (61 – 91) | 65 (63 – 91) | fine |
| a click on a joint's row | 1.9 (1.5 – 2.6) | 77 (69 – 95) | 77 (69 – 93) | 202 (170 – 228) | 207 (185 – 236) | noticed |
| terrain brush raise: one mouse point | 28 (28 – 28) | 9.6 (9.6 – 9.6) |  | 13 (13 – 13) |  | at once |
| terrain brush raise: the end of the stroke | 0.0 (0.0 – 0.0) | 132 (132 – 132) |  | 208 (208 – 208) |  | noticed |
| terrain brush paint: one mouse point | 8.3 (8.3 – 8.3) | 4.1 (4.1 – 4.1) |  | 3.3 (3.3 – 3.3) |  | at once |
| terrain brush paint: the end of the stroke | 54 (54 – 54) | 664 (664 – 664) |  | 1312 (1312 – 1312) |  | needs a progress line |
| a road's point dragged, one step | 178 (171 – 194) | 270 (265 – 284) |  | 388 (379 – 506) |  | noticed |
| a drive's point dragged, one mouse move (drawn) | 133 (10 – 147) | 171 (163 – 834) |  | 197 (186 – 948) |  | fine |
| a drive's point let go (drawn) | 269 (269 – 269) | 434 (434 – 434) |  | 621 (621 – 621) |  | noticed |
| a joint's slider, one step (Outdoor scene) | 0.8 (0.7 – 1.0) | 29 (28 – 36) |  | 62 (60 – 86) |  | fine |
| a click on a joint's row (Outdoor scene) | 2.4 (2.2 – 2.9) | 87 (79 – 96) |  | 193 (179 – 213) |  | fine |
| mouse moves over the model (one move) (Outdoor scene) | 0.3 (0.1 – 181) | 0.6 (0.3 – 823) |  | 0.6 (0.2 – 944) |  | at once |
| a click on a part (selected and drawn) (Outdoor scene) | 209 (5.5 – 221) | 923 (192 – 972) |  | 918 (378 – 958) |  | noticed |
| Hide selected (Outdoor scene) | 8.2 (8.1 – 11) | 882 (859 – 898) |  | 1928 (1927 – 2181) |  | needs a progress line |
| a project opened (file read, the app's own work) | 42 (41 – 42) | 1513 (1434 – 1592) |  | 3067 (2855 – 3279) |  | needs a progress line |
| a project opened until the first click selects | 1119 (520 – 1718) | 3080 (2857 – 3302) |  | 5712 (4663 – 6762) |  | needs a progress line |
| a window draw, nothing changed (3D view, panels) | 126 (122 – 132) | 166 (154 – 175) | 148 (136 – 152) | 208 (189 – 215) | 154 (147 – 180) | fine |
| the 3D view alone drawn | 130 (126 – 137) | 169 (156 – 178) | 150 (142 – 156) | 207 (203 – 216) | 155 (148 – 164) | fine |
| left panel: the app's own work in a redraw | 3.8 (3.3 – 4.8) | 11 (9.1 – 13) | 7.8 (7.1 – 9.4) | 17 (14 – 20) | 12 (12 – 24) | at once |
| the view's header and the view: the app's own work | 3.3 (3.2 – 4.4) | 9.2 (8.9 – 11) | 7.9 (7.2 – 9.6) | 16 (15 – 19) | 13 (12 – 15) | at once |
| side panel, all folded: the app's own work | 3.6 (3.2 – 3.8) | 8.9 (8.7 – 14) | 7.7 (7.3 – 8.0) | 17 (15 – 18) | 12 (12 – 18) | at once |
| side panel: 1 Import open | 4.4 (3.9 – 4.8) | 11 (11 – 12) | 9.0 (8.4 – 10) | 17 (17 – 20) | 13 (12 – 14) | at once |
| side panel: 1 Import, everything in it open | 4.0 (3.8 – 4.7) | 11 (10 – 12) | 9.3 (8.6 – 15) | 22 (21 – 27) | 13 (13 – 15) | at once |
| side panel: 2 Structure open | 4.7 (4.6 – 5.7) | 15 (14 – 19) | 12 (12 – 14) | 27 (24 – 32) | 24 (23 – 32) | at once |
| side panel: 2 Structure, everything in it open | 6.0 (6.0 – 12) | 38 (26 – 40) | 16 (15 – 17) | 66 (55 – 78) | 30 (28 – 36) | at once |
| side panel: 3 Looks open | 6.7 (6.2 – 7.1) | 15 (15 – 21) | 13 (12 – 16) | 24 (23 – 30) | 21 (19 – 30) | at once |
| side panel: 3 Looks, everything in it open | 8.6 (8.5 – 9.9) | 20 (17 – 31) | 18 (15 – 18) | 37 (29 – 71) | 24 (22 – 47) | at once |
| side panel: 4 Motion open | 5.9 (5.5 – 6.7) | 12 (11 – 16) | 10.0 (9.7 – 11) | 18 (17 – 19) | 16 (15 – 16) | at once |
| side panel: 4 Motion, everything in it open | 14 (12 – 15) | 25 (25 – 33) | 20 (19 – 21) | 42 (40 – 58) | 26 (26 – 27) | at once |
| side panel: 5 Scene & Render open | 6.3 (6.0 – 6.6) | 12 (12 – 16) | 11 (10 – 11) | 19 (18 – 25) | 21 (15 – 23) | at once |
| side panel: 5 Scene & Render, everything in it open | 9.5 (9.2 – 12) | 73 (72 – 74) | 17 (15 – 18) | 160 (151 – 201) | 23 (21 – 24) | at once |
| side panel: 6 Animation open | 6.7 (6.2 – 7.1) | 97 (95 – 101) | 12 (11 – 12) | 474 (455 – 529) | 21 (18 – 26) | at once |
| side panel: 6 Animation, everything in it open | 8.2 (7.8 – 8.3) | 99 (95 – 100) | 14 (13 – 15) | 495 (447 – 638) | 21 (19 – 28) | at once |
| side panel: 7 Render queue open | 4.1 (3.8 – 4.9) | 9.3 (8.8 – 12) | 8.0 (7.5 – 9.7) | 19 (16 – 20) | 13 (12 – 17) | at once |
| side panel: 7 Render queue, everything in it open | 3.7 (3.5 – 3.8) | 9.2 (8.6 – 11) | 8.1 (7.8 – 8.7) | 19 (16 – 21) | 13 (12 – 13) | at once |
| side panel: 8 Lifting plan open | 3.9 (3.4 – 4.2) | 10 (8.6 – 11) | 7.6 (7.2 – 7.6) | 16 (15 – 20) | 13 (12 – 14) | at once |
| side panel: 8 Lifting plan, everything in it open | 3.6 (3.2 – 4.5) | 10 (8.2 – 12) | 7.8 (7.4 – 10) | 15 (15 – 20) | 13 (12 – 14) | at once |
| 2 Structure redrawn, everything closed | 1.1 (1.0 – 1.6) | 4.8 (4.6 – 6.5) | 3.4 (3.2 – 4.0) | 12 (12 – 13) | 6.7 (6.2 – 7.9) | at once |
| a click on a row of 2 Structure | 1.0 (0.9 – 1.0) | 70 (64 – 76) | 68 (66 – 92) | 173 (168 – 213) | 157 (149 – 171) | fine |
| a letter typed in 2 Structure's search | 0.0 (0.0 – 0.0) | 0.0 (0.0 – 0.1) | 0.0 (0.0 – 0.0) | 0.0 (0.0 – 0.1) | 0.0 (0.0 – 0.1) | at once |
| 2 Structure redrawn, all rows open | 1.2 (1.2 – 1.7) | 5.3 (5.1 – 5.4) | 3.8 (3.6 – 4.3) | 15 (13 – 19) | 7.7 (7.5 – 9.1) | at once |
| 2 Structure redrawn while its search finds bolts | 0.6 (0.6 – 0.6) | 7.2 (6.7 – 9.7) | 5.4 (5.0 – 5.8) | 19 (18 – 29) | 13 (12 – 15) | at once |
| the side panel scrolled one wheel step, all rows open | 54 (33 – 192) | 103 (47 – 273) | 50 (39 – 238) | 272 (69 – 306) | 222 (51 – 258) | noticed |
| mouse moves over the model (one move) | 0.3 (0.1 – 143) | 0.3 (0.1 – 705) | 0.4 (0.1 – 810) | 0.3 (0.2 – 924) | 0.2 (0.1 – 671) | at once |
| a click on a part (selected and drawn) | 153 (3.1 – 168) | 827 (171 – 887) | 795 (173 – 860) | 932 (429 – 1090) | 835 (358 – 970) | noticed |
| Hide selected | 3.7 (3.1 – 4.5) | 908 (851 – 964) | 895 (885 – 924) | 1965 (1938 – 2340) | 1782 (1723 – 1793) | needs a progress line |
| Show all (after one Hide) | 2.9 (2.8 – 3.0) | 1048 (1003 – 1293) | 928 (903 – 1017) | 2464 (2152 – 2571) | 1925 (1879 – 1947) | needs a progress line |
| Show only selected | 3.5 (3.4 – 3.7) | 1022 (979 – 1514) | 911 (876 – 1318) | 2025 (1918 – 2036) | 1837 (1806 – 1894) | needs a progress line |
| Back to everything | 3.1 (2.9 – 3.7) | 1485 (1190 – 1533) | 1425 (1054 – 1664) | 3312 (2716 – 3367) | 2248 (2237 – 2293) | needs a progress line |
| Undo (Ctrl+Z) | 9.7 (9.7 – 10) | 864 (840 – 895) | 793 (780 – 826) | 1948 (1798 – 2318) | 1648 (1633 – 1664) | needs a progress line |
| Redo | 12 (9.2 – 23) | 1038 (861 – 1134) | 759 (752 – 968) | 2034 (1861 – 2335) | 1662 (1649 – 1698) | needs a progress line |
| Fresing Settings opened | 1064 (968 – 1069) | 2329 (2107 – 2367) |  | 2229 (2151 – 2358) |  | needs a progress line |
| Make: the Still window opened | 950 (944 – 955) | 2688 (2662 – 2722) |  | 2203 (2074 – 2300) |  | needs a progress line |
| Surroundings maker opened on Workshop | 1435 (1362 – 1438) | 2903 (2848 – 2952) |  | 2615 (2546 – 2661) |  | needs a progress line |
| Surroundings maker opened on Outdoor | 1406 (1346 – 1472) | 2668 (2373 – 2721) |  | 2863 (2711 – 3003) |  | needs a progress line |
| the maker's tab switched (drawn) | 155 (71 – 296) | 909 (83 – 1258) |  | 1041 (114 – 1475) |  | needs a progress line |
| the workspace switched | 2.2 (2.2 – 3.3) | 4.0 (3.8 – 5.1) |  | 5.6 (5.3 – 6.4) |  | at once |
| the film played: one frame, drawn | 148 (144 – 152) | – |  | – |  | – |
| Show all (after one Hide) (Outdoor scene) | 12 (7.4 – 12) | 1219 (1174 – 1251) |  | – |  | – |
| Show only selected (Outdoor scene) | 8.6 (8.5 – 8.7) | 903 (900 – 953) |  | – |  | – |
| Back to everything (Outdoor scene) | 8.3 (8.3 – 8.5) | 1328 (1086 – 1480) |  | – |  | – |
| Undo (Ctrl+Z) (Outdoor scene) | 52 (51 – 53) | 1032 (988 – 1360) |  | – |  | – |
| Redo (Outdoor scene) | 51 (51 – 53) | 1044 (1000 – 1338) |  | – |  | – |

## Against 0.2.523 (13 Dec), the same machine and projects

The same projects (saved by 0.2.662) opened in 0.2.523. Median ms.

| what | stress 0.2.523 | stress 0.2.662 | stress now | ship 0.2.523 | ship 0.2.662 | ship now |
| --- | --- | --- | --- | --- | --- | --- |
| the playhead dragged, one step | 26 | 27 | 26 | 62 | 90 | 65 |
| Build | 809 | 639 | 648 | 1633 | 1771 | 1528 |
| a step added (Pause) | 196 | 209 | 121 | 665 | 843 | 265 |
| a step's Start changed | 64 | 1.9 | 1.9 | 143 | 4.3 | 4.2 |
| a step moved down the list | 132 | 135 | 52 | 513 | 602 | 123 |
| a step removed | 153 | 158 | 78 | 576 | 714 | 180 |
| Stop animation (the keys taken off) | 533 | 576 | 569 | 1241 | 1535 | 1368 |
| a joint's slider, one step | 25 | 30 | 28 | 61 | 70 | 65 |
| a click on a joint's row | 71 | 77 | 77 | 184 | 202 | 207 |
| a window draw, nothing changed (3D view, panels) | 143 | 166 | 148 | 134 | 208 | 154 |
| the 3D view alone drawn | 142 | 169 | 150 | 135 | 207 | 155 |
| left panel: the app's own work in a redraw | 6.9 | 11 | 7.8 | 12 | 17 | 12 |
| the view's header and the view: the app's own work | 7.1 | 9.2 | 7.9 | 11 | 16 | 13 |
| side panel, all folded: the app's own work | 7.3 | 8.9 | 7.7 | 12 | 17 | 12 |
| side panel: 1 Import open | 8.8 | 11 | 9.0 | 15 | 17 | 13 |
| side panel: 1 Import, everything in it open | 8.8 | 11 | 9.3 | 14 | 22 | 13 |
| side panel: 2 Structure open | 12 | 15 | 12 | 23 | 27 | 24 |
| side panel: 2 Structure, everything in it open | 25 | 38 | 16 | 48 | 66 | 30 |
| side panel: 3 Looks open | 12 | 15 | 13 | 18 | 24 | 21 |
| side panel: 3 Looks, everything in it open | 17 | 20 | 18 | 27 | 37 | 24 |
| side panel: 4 Motion open | 9.0 | 12 | 10.0 | 14 | 18 | 16 |
| side panel: 4 Motion, everything in it open | 21 | 25 | 20 | 33 | 42 | 26 |
| side panel: 5 Scene & Render open | 9.9 | 12 | 11 | 15 | 19 | 21 |
| side panel: 5 Scene & Render, everything in it open | 72 | 73 | 17 | 133 | 160 | 23 |
| side panel: 6 Animation open | 91 | 97 | 12 | 430 | 474 | 21 |
| side panel: 6 Animation, everything in it open | 93 | 99 | 14 | 442 | 495 | 21 |
| side panel: 7 Render queue open | 7.6 | 9.3 | 8.0 | 13 | 19 | 13 |
| side panel: 7 Render queue, everything in it open | 7.7 | 9.2 | 8.1 | 12 | 19 | 13 |
| side panel: 8 Lifting plan open | 7.3 | 10 | 7.6 | 12 | 16 | 13 |
| side panel: 8 Lifting plan, everything in it open | 7.1 | 10 | 7.8 | 13 | 15 | 13 |
| 2 Structure redrawn, everything closed | 5.9 | 4.8 | 3.4 | 13 | 12 | 6.7 |
| a click on a row of 2 Structure | 66 | 70 | 68 | 152 | 173 | 157 |
| a letter typed in 2 Structure's search | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 | 0.0 |
| 2 Structure redrawn, all rows open | 6.5 | 5.3 | 3.8 | 14 | 15 | 7.7 |
| 2 Structure redrawn while its search finds bolts | 8.2 | 7.2 | 5.4 | 18 | 19 | 13 |
| the side panel scrolled one wheel step, all rows open | 196 | 103 | 50 | 63 | 272 | 222 |
