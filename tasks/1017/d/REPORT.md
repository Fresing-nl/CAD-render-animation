# 1017d · On and under the frame

2 January 2027 · [Pictures for the owner](README.md) · [Work in pictures](PROGRESS.md) · [References](REF.md)

Built on `task/1017d-under-the-frame` from `origin/task/1041d-one-truck` at `c7b0dc416`. The brief and rules on main were unchanged when checked again at `3c63a3075`. The base branch had not moved. No merge, queue or CI request. Awaiting the owner's answer.

The brief calls for GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6. The specific picker name and effort are unavailable here, so I cannot confirm that setting. High was appropriate for the geometry and travel checks. The independent reviewer was the read-only engineer agent. I made the changes.

## What changed

* The installed Full frame now carries a map in rail coordinates. Axle positions, shaft bearings, crossmembers, cab and body fittings, equipment on both sides and crane legs determine the free runs. Bundles dip under fixings. Their supports go on the straight portions. The installed map is part of the mesh key.
* Full already assembled the whole power unit, gearbox, clutch, propeller shafts, support bearings and joints. I kept those shapes and motion points. The additions include a supported exhaust box where there is no separate exhaust, service lines for the selected packs, a gas regulator, reservoirs, protection valves, dryers and clipped feeds. They reach the brake valves, sensors, tail lift, lamp harness and trailer sockets.
* The disc turns with the hub. Its fixed carrier has two pads, slide pins, a chamber with internal slack adjustment and a speed pickup facing the rotating teeth. The small wheel takes a smaller disc and narrower pads. The drop arm solves both ends of a rigid drag link. A second steering axle has a powered track rod and a flexible lead. Both driving positions use the same parts.
* The 10.8 second suspension film (216 frames, 1024 × 672, H.264, 2,706,545 bytes) uses the split Full meshes and the 1019a joint plan. It samples steering and opposite wheel travel, with the left and right movements shown in millimetres. Each frame recalculates the flexible lines with the same length and fitting directions. No changes to saved fields, UI, undo or the other detail settings.

## Two independent looks and repairs

The engineer compared the work with the photographs and circuit drawing linked in the references. The source images and truck film stayed outside the repository.

1. The first look found a silencer without convincing supports, a feed into the removable cartridge, insufficient separation between air, fuel and battery circuits, missing coupling support and possible contact with transmission, stays, dampers and steering rods. I changed the hangers, downpipe, valve entry, crossover, pack feeds, panel and the routes by the suspension. The dryer comes off downwards. The first axle uses a riser between the high fitting and the brake valve.
2. The second look picked out the rotating teeth against steering arms, the town truck's sensor cable across its drag link and a power feed by a shackle. It also caught missing context in two close-ups. I moved the disc into the wheel dish, changed the yoke, pad and pickup clearances, moved the feed inward, adjusted the loop and restored the gearbox and steering joint in the pictures. The town lift cylinders now run inboard of the services. Mesh overlap checks on the town truck and tipper verified the repairs at rest.
3. An extra check of public random truck 299 found only 60 mm for a bottle ahead of a pusher. The small pair still met the lifting gear and the first rear location put the dryers against the stabiliser. The revised 290 mm bottles and dryers sit between the bags behind the drive axle. The mesh check there showed the straps, hangers, drains and connections touching as intended, with no tank or dryer contact with the springs, shaft or stabiliser.

## Measurements

Linux x86-64 cloud worker, Intel Xeon Platinum 8573C, four CPU quota, 16 GiB, Python 3.13 and bpy 5.2.3. Single OpenBLAS thread. Timings are wall seconds for assembling and counting the split Full pieces including the cab slots, before painting. Other checks were running concurrently. These are measurements from the picture builds, not interactive frame rates.

| Complete public truck | Triangles | Seconds |
| --- | ---: | ---: |
| Road tractor | 791,752 | 80.93 |
| Site tipper | 756,317 | 112.13 |
| Electric drive axle | 686,006 | 62.28 |
| Town box with lift | 691,046 | 72.84 |
| Gas tractor | 752,167 | 36.02 |
| Bonnet tractor | 656,459 | 63.95 |
| Loader crane and bed | 770,905 | 32.82 |

Largest measured build was 708,248 triangles below the 1,500,000 limit. Counts were taken as the pictures were built. Some overview pictures predate the final small fitting and clearance changes. All JPEGs are under 300 kB each. The compact pusher is an additional detail view.

## Checks and boundaries

* The initial test failed on the missing installation. All 12 tests in `tests/test_truck_frame_full.py` passed in 80.13 seconds. They cover the map and cache key, both steering positions and their pivots, static and posed services, brake and lift mesh contacts, road clearance and the short tractor.
* Existing truck line, motion, stop and clearance files passed locally (31 tests, 718.99 seconds). The selected integration checks passed (11 tests, 477.63 seconds) for the rooms and sixty trucks, electric drive choices and six saved Normal trucks. Normal compared part names, geometry and triangle counts against the stored results.
* Separate installation and motion checks used the seven examples, 15 axle arrangements and 19 cab sizes in both driving positions. The motion check used both steering locks and all four left/right stop combinations. Also checked routes on 23 shortest rigid and tractor layouts. These sweeps were during development. After the last changes, the route and bottle space checks passed on seeds 0 through 299 of the public random truck generator and the seven pictured builds.
* To reproduce the pictures, compile `tasks/1019/a/paint.cpp` as a shared library called `paint.so` in an empty scratch directory. Set `REVIEW_DIR` to it and `PYTHONPATH=.:tasks/1019/a`. Run `tasks/1017/d/pictures_d.py` from the root with the project's bpy Python and ffmpeg on PATH. The review movie is `suspension.mp4` in scratch, published here as `springs.mp4`.

This is visual plumbing. Pack supplies meet distribution blocks. Internal galleries, fluid or pressure simulation and game conversion are outside this work. Flexible lines and the drag linkage were exercised through 1019a's sampled poses. I did not verify every possible attachment combination in continuous Blender playback. The line checks cover lengths, bend radii, end directions and the declared obstacles. The separate mesh checks cover selected contacts. They cannot rule out every rub throughout travel. No hosted full run before the owner answers.
