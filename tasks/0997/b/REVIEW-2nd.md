# 0997b · Panels, search and picking · 29 Dec 2026

**Follow-up needed.** Type P in Find in the tree. At 25,000 parts one filter pass took 7.15 seconds. The same list took 55 ms for P000111.

edfe1b831, Linux, AMD EPYC 9V74, four CPUs allowed, 16 GiB. Blender 5.2.3 bpy, Fresing registered, All functions. Reopen the four 0997a files, one root, 100 uniquely named cubes per assembly. Median of five per operation. Times cover Python and the Blender data calls it makes.


| Action in ms | 2,000 | 10,000 | 25,000 | 100,000 |
|---|---:|---:|---:|---:|
| Rebuild from cold tree | 42.20 | 288.27 | 520.40 | – |
| Expand all | 0.99 | 32.80 | 96.14 | – |
| Show open rows | 0.86 | 21.13 | 65.76 | – |
| Search P000111 | 1.08 | 19.98 | 55.27 | – |
| Search P | 38.77 | 1512.16 | 7153.40 | – |
| Rebuild guide index | 52.62 | 142.56 | 65.59 | – |
| Search joint after clearing | 1.15 | 1.31 | 1.48 | – |
| Build hover boxes | 12.66 | 84.05 | 216.99 | – |
| Hover | 0.23 | 0.33 | 3.04 | – |
| First click, cold tree and row map | 57.43 | 414.41 | 947.14 | – |
| Repeat click on adjacent part | 43.32 | 341.10 | 597.05 | – |
| Select whole root from one part | 48.13 | 231.09 | 705.48 | – |
| Looks search P | 14.72 | 35.25 | 89.39 | 748.38 |
| Trial with parent column, P | 3.49 | 19.72 | 53.75 | 402.01 |

In blender/tree.py:248–260, visible_rows follows every matching row back through Blender's collection by index. The panel asks for the count (ui.py:570), and its list filter asks again (ui.py:535). In a scratch process, reading parent_index once with foreach_get and following the resulting list cut the broad query to 54 ms at 25k. All rows were visible and the rare query still matched the original mask. Share one result between count and filter for the same redraw.

