
#### stress – 206.3 MB, 11,228 placed parts, 1,995 unique, 1.15 M unique triangles, 11,542 objects

| Stage (s) | 1core | 2cores | 4cores |
|---|---|---|---|
| reader starts | 0.8 | 0.8 | 0.8 |
| parse (one core) | 14.6 | 14.4 | 14.2 |
| transfer: shapes, names, colours (one core) | 27.6 | 27.0 | 26.2 |
| names, tree, part keys (one core) | 0.8 | 0.6 | 0.8 |
| meshing (helpers) | 51.9 | 48.9 | 18.0 |
| write cache | 0.4 | 0.8 | 0.6 |
| reader ends, cache in place | 2.1 | 2.2 | 2.1 |
| Blender: cache read, meshes, objects | 3.1 | 3.1 | 3.1 |
| Blender: sorting | 1.8 | 1.8 | 1.7 |
| Blender: welds | 1.6 | 1.4 | 1.1 |
| Blender: surroundings | 0.7 | 0.6 | 0.6 |
| Blender: other (lock, structure, bounds, camera …) | 1.7 | 1.5 | 1.5 |
| **whole import** | **107.2** | **103.0** | **70.8** |
| helpers used | 0 | 0 | 3 |
| part-seconds of meshing / biggest part | 52 / 1.37 | 49 / 1.44 | 53 / 1.44 |
| joints-ready: click boxes + first ray | 0.16 + 0.001 | 0.14 + 0.000 | 0.15 + 0.000 |

Memory peak per stage, 4cores (MB: Blender alone / with reader + helpers):

| Stage | Blender | with reader + helpers | programs |
|---|---|---|---|
| reader starts | 401 | 1,212 | 4 |
| parse (one core) | 401 | 2,799 | 4 |
| transfer: shapes, names, colours (one core) | 401 | 2,854 | 4 |
| names, tree, part keys (one core) | 401 | 2,743 | 4 |
| meshing (helpers) | 401 | 2,851 | 4 |
| write cache | 401 | 2,846 | 4 |
| reader ends, cache in place | 401 | 2,892 | 4 |
| Blender: cache read, meshes, objects | 490 | 490 | 0 |
| Blender: sorting | 586 | 586 | 0 |
| Blender: welds | 1,059 | 1,059 | 0 |
| Blender: surroundings | 1,371 | 1,371 | 0 |
| **whole import** | **1,371** | **2,892** | |

#### ship25k – 132.4 MB, 23,840 placed parts, 3,227 unique, 0.93 M unique triangles, 24,913 objects

| Stage (s) | 1core | 2cores | 4cores |
|---|---|---|---|
| reader starts | 0.8 | 0.8 | 1.0 |
| parse (one core) | 9.6 | 9.4 | 9.2 |
| transfer: shapes, names, colours (one core) | 19.2 | 20.2 | 19.4 |
| names, tree, part keys (one core) | 0.8 | 0.8 | 0.8 |
| meshing (helpers) | 23.0 | 23.6 | 9.4 |
| write cache | 1.0 | 1.2 | 1.0 |
| reader ends, cache in place | 1.7 | 1.9 | 1.7 |
| Blender: cache read, meshes, objects | 7.6 | 8.2 | 8.2 |
| Blender: sorting | 3.1 | 3.2 | 3.1 |
| Blender: welds | 14.6 | 15.0 | 14.2 |
| Blender: surroundings | 0.7 | 0.7 | 0.7 |
| Blender: other (lock, structure, bounds, camera …) | 3.5 | 3.6 | 3.3 |
| **whole import** | **85.7** | **88.8** | **72.2** |
| helpers used | 0 | 0 | 3 |
| part-seconds of meshing / biggest part | 23 / 0.90 | 24 / 0.94 | 26 / 0.93 |
| joints-ready: click boxes + first ray | 0.22 + 0.004 | 0.23 + 0.001 | 0.21 + 0.001 |

Memory peak per stage, 4cores (MB: Blender alone / with reader + helpers):

| Stage | Blender | with reader + helpers | programs |
|---|---|---|---|
| reader starts | 404 | 1,392 | 4 |
| parse (one core) | 404 | 2,314 | 4 |
| transfer: shapes, names, colours (one core) | 404 | 2,377 | 4 |
| names, tree, part keys (one core) | 404 | 2,351 | 4 |
| meshing (helpers) | 404 | 2,422 | 4 |
| write cache | 404 | 2,425 | 4 |
| reader ends, cache in place | 416 | 2,442 | 4 |
| Blender: cache read, meshes, objects | 626 | 626 | 0 |
| Blender: sorting | 699 | 699 | 0 |
| Blender: welds | 1,933 | 1,933 | 0 |
| Blender: surroundings | 2,238 | 2,238 | 0 |
| **whole import** | **2,238** | **2,442** | |

#### ship100k – 379.2 MB, 98,933 placed parts, 7,635 unique, 2.05 M unique triangles, 101,782 objects

| Stage (s) | 1core | 2cores | 4cores |
|---|---|---|---|
| reader starts | 1.0 | 1.0 | 0.8 |
| parse (one core) | 26.8 | 29.1 | 25.0 |
| transfer: shapes, names, colours (one core) | 96.1 | 98.8 | 94.9 |
| names, tree, part keys (one core) | 1.8 | 1.8 | 2.0 |
| meshing (helpers) | 79.1 | 75.0 | 28.0 |
| write cache | 3.8 | 3.6 | 3.2 |
| reader ends, cache in place | 5.3 | 5.2 | 5.2 |
| Blender: cache read, meshes, objects | 75.5 | 76.8 | 74.4 |
| Blender: sorting | 12.6 | 10.3 | 11.3 |
| Blender: welds | 38.5 | 27.0 | 26.6 |
| Blender: surroundings | 0.9 | 0.8 | 0.9 |
| Blender: other (lock, structure, bounds, camera …) | 17.5 | 14.6 | 15.5 |
| **whole import** | **359.0** | **343.9** | **287.9** |
| helpers used | 0 | 0 | 3 |
| part-seconds of meshing / biggest part | 79 / 1.08 | 75 / 0.99 | 79 / 1.00 |
| joints-ready: click boxes + first ray | 0.75 + 0.003 | 0.71 + 0.003 | 0.82 + 0.003 |

Memory peak per stage, 4cores (MB: Blender alone / with reader + helpers):

| Stage | Blender | with reader + helpers | programs |
|---|---|---|---|
| reader starts | 401 | 1,236 | 4 |
| parse (one core) | 401 | 3,886 | 4 |
| transfer: shapes, names, colours (one core) | 401 | 4,029 | 4 |
| names, tree, part keys (one core) | 401 | 3,920 | 4 |
| meshing (helpers) | 401 | 4,062 | 4 |
| write cache | 401 | 4,071 | 4 |
| reader ends, cache in place | 445 | 4,129 | 4 |
| Blender: cache read, meshes, objects | 1,427 | 1,427 | 0 |
| Blender: sorting | 1,397 | 1,397 | 0 |
| Blender: welds | 6,086 | 6,086 | 0 |
| Blender: surroundings | 6,062 | 6,062 | 0 |
| **whole import** | **6,086** | **6,086** | |

#### nurbs200 – 194.7 MB, 11,968 placed parts, 2,400 unique, 12.73 M unique triangles, 12,081 objects

| Stage (s) | 1core | 2cores | 4cores |
|---|---|---|---|
| reader starts | 0.8 | 0.8 | 1.0 |
| parse (one core) | 12.0 | 11.4 | 12.4 |
| transfer: shapes, names, colours (one core) | 24.8 | 24.4 | 26.4 |
| names, tree, part keys (one core) | 0.8 | 0.8 | 1.0 |
| meshing (helpers) | 143.5 | 112.9 | 47.5 |
| write cache | 0.8 | 0.8 | 1.0 |
| reader ends, cache in place | 1.8 | 2.0 | 2.2 |
| Blender: cache read, meshes, objects | 6.6 | 6.2 | 6.3 |
| Blender: sorting | 2.0 | 2.1 | 2.2 |
| Blender: welds | 1.2 | 1.1 | 1.0 |
| Blender: surroundings | 0.6 | 0.6 | 0.7 |
| Blender: other (lock, structure, bounds, camera …) | 1.7 | 1.7 | 1.7 |
| **whole import** | **196.7** | **165.0** | **103.5** |
| helpers used | 0 | 0 | 3 |
| part-seconds of meshing / biggest part | 143 / 0.26 | 113 / 0.15 | 139 / 0.25 |
| joints-ready: click boxes + first ray | 0.77 + 0.001 | 0.80 + 0.001 | 0.77 + 0.000 |

Memory peak per stage, 4cores (MB: Blender alone / with reader + helpers):

| Stage | Blender | with reader + helpers | programs |
|---|---|---|---|
| reader starts | 404 | 1,352 | 4 |
| parse (one core) | 404 | 2,626 | 4 |
| transfer: shapes, names, colours (one core) | 404 | 2,630 | 4 |
| names, tree, part keys (one core) | 404 | 2,549 | 4 |
| meshing (helpers) | 404 | 2,927 | 4 |
| write cache | 404 | 2,921 | 4 |
| reader ends, cache in place | 404 | 2,975 | 4 |
| Blender: cache read, meshes, objects | 1,175 | 1,175 | 0 |
| Blender: sorting | 1,266 | 1,266 | 0 |
| Blender: welds | 1,622 | 1,622 | 0 |
| Blender: surroundings | 2,103 | 2,103 | 0 |
| **whole import** | **2,103** | **2,975** | |
