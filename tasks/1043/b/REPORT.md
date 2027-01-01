# 1043b · Paths and mountain roads

[Owner page](../../1043_page/b/README.md) · [Progress](PROGRESS.md) · [Thirty-six photos and sections](REF.md) · [First comparison](COMPARE.md) · [Interface](API.md)

Built from 9f42aee40 on task/1043b-paths-and-roads. Owner review pending. Every push carries `[skip ci]`. Zero full runs. No queue or merge. At the final check of main (7731cb609), 1041f was still running. No change to the shared task list on main.

## What changed

* The centre, worn sides and fine bank share the same sections. Both toes sample the ground. A height and a grass mask give the transition at the edge. Grass, grit, dampness, ruts, root forks and puddle hollows follow the section. The water surface is level. The close views show ten surfaces, including boardwalk, pasture, cobbles and split stone stairs. Joints, bevels and broken corners vary with country and seed.
* Existing Real place choices pick up the materials and ground samples. An unjoined unpaved track can use the fitted road line. Its old road drawing is skipped only after a replacement was built. Paved tracks and junctions stay with the street fitter. A farm track tagged directly on a map is distinct from a cycle track beside a road.
* The pass keeps its mapped alignment, grade checks, station names, edit groups, widening and turnouts. The new defaults distinguish older Italian and Austrian construction, French timber, Japanese panels, Norwegian rock cuts and Swiss baskets. Map facts and explicit edits still win. The missing country data are road renewal dates, local wall construction, stone size, snow exposure and kerb stock lengths. Those are scenery estimates.
* Work includes headwalls and wings, drain grates, snow slats, anchored wire, rock relief, separate stones behind basket wire, chipped guard blocks, jointed courses and asphalt repairs. Existing bays still allow passing places and viewpoints. No new saved fields or buttons.
* One independent reviewer compared ten pairs and ranked twenty faults before construction. The same reviewer checked pictures twice afterwards. The first pass led to changes to the stone courses, wet edges, patch spacing and lighting of the scene. The second caught a second landscape in the picture script, sharp rut edges, aligned step joints and root ends. The corrected road views use only the invented slope under the app sky. All code and tests were written by the builder.

## One square kilometre

The 1,000 m test square has four 800 m paths and an 800 m mountain road. It uses the actual Real place build, one metre ground samples and the same camera. Linux CPU, four-core quota, Blender 5.2.3, Cycles 640 × 360, three samples. Fresh processes in succession. Memory is process peak RSS in MiB. The time of a picture is the median of three consecutive stills with persistent data off.

| Measurement | 1035z | 1043b | Ratio |
|---|---:|---:|---:|
| Make, seconds | 13.245 | 13.397 | 1.01 |
| Peak through Make | 1556.4 | 1619.0 | 1.04 |
| Peak through rendering | 2118.4 | 2198.5 | 1.04 |
| Picture, seconds | 5.394 | 6.311 | 1.17 |

Before, the picture times were 6.390, 5.394 and 5.308 seconds. After, 6.646, 6.311 and 6.290. An early single comparison was 5.81 vs 7.77 seconds, outside the limit. The final normal mesh reuses stations already sampled by the map fitter. The margin on render time is small. This is one CPU example, with no Windows or GPU measurement. The measurement was at 9dc3f365b, before the final bend wear, missing-height and cobble changes. The example has no sharp path bends, missing heights or cobbles.

## How straight and how sharp

Worst of left and right, in 3D along the actual strips at near detail. Each cell gives the longest segment between consecutive stations and the largest change of direction. The tread is the nominal walking or road boundary, the outer edge is where the fine bank returns to the terrain. Figures include the widening at bays. Masonry corners, stone chips, blades and tread risers are intentional construction edges and excluded. These measurements describe the example routes, not an upper bound on any input line.

| View | Tread | Outer edge |
|---|---|---|
| forest | 0.154 m · 10.1° | 0.165 m · 10.6° |
| sand | 0.154 m · 4.0° | 0.165 m · 1.0° |
| gravel | 0.154 m · 4.0° | 0.165 m · 1.0° |
| track | 0.165 m · 4.0° | 0.178 m · 1.0° |
| chalk | 0.154 m · 4.0° | 0.165 m · 1.0° |
| clay | 0.154 m · 5.3° | 0.165 m · 1.0° |
| boardwalk | 0.153 m · 0.9° | 0.165 m · 1.0° |
| cobblestone | 0.153 m · 0.9° | 0.165 m · 1.0° |
| pasture | 0.154 m · 4.0° | 0.165 m · 1.0° |
| steps | 0.143 m · 0.0° | 0.145 m · 0.3° |
| kerb | 0.153 m · 0.9° | 0.165 m · 1.0° |
| IT | 0.649 m · 9.2° | 0.669 m · 10.9° |
| AT | 0.649 m · 9.2° | 0.669 m · 10.9° |
| FR | 0.649 m · 9.2° | 0.670 m · 10.9° |
| JP | 0.649 m · 9.2° | 0.670 m · 10.9° |
| NO | 0.649 m · 9.2° | 0.670 m · 10.9° |
| CH | 0.649 m · 9.2° | 0.670 m · 10.9° |

## Local checks

148 distinct tests passed across the focused runs. 85 walking and track, 47 pass, 6 joined Real place, 10 guide source. Rebuilt and read the guide. Blender warned about the planned removal of Material.use_nodes in 6.0. No new test files.

* The tests include twenty random maps each for fitted ways and pass furniture with the world checker. The 0863a placement script tested 28 samples on each of ten difficult maps, zero wrong findings for the additions. Its deliberately misplaced control was detected. These are sample checks, not a proof of clearance for every triangle.
* Red before the work or its corrections were the missing ground sampler, a track treated as a cycle lane, missing stair joints, missing pass hardware and gabion fill, a flat farm track absent from the paths pass, cobbles clear of their sloping bed, invalid bank heights, corner wear and excessive space between stones.
* The app tests cover making a place, changing and remaking it, height and ground openings, and save and reopen. Street junctions, bridges and tunnels keep their existing fitters.

### Repeat from the repository root

Use the project venv with Blender 5.2.3. To compare versions, use the same scripts from this branch with the working directory set to each checkout. The old pictures are the five named examples from 1035z.

```sh
python -m pytest -q tests/test_ways_small.py tests/test_road_mountain.py tests/test_joined_place.py tests/test_guide_source.py
python tasks/1035_page/c/check.py
python tasks/1043_page/b/edges.py
python tasks/1043_page/b/check.py /tmp/square.jpg
python tasks/1043_page/b/views.py /tmp/paths
python tasks/1043_page/b/views.py /tmp/old forest AT NO steps clay
```

## For the world

* The eye views exercise the real mesh and finish builder at near detail under the app sky, with invented surroundings. Whole places request normal detail. The world still needs camera-based selection for individual chips, grass blades, stair flags, stones and kerb joints. The paths option is due to start off in 1041f. This branch leaves that choice to the lead.
* Wet spots, roots and water crossings use supplied events. The map pass does not discover unmapped roots or recent rain. Small features are part of the parent path. A separately named event can be moved or removed. Very steep cross slopes may still show some original terrain through the strip. Sharp junctions, complex crossings and fitting neighbouring ground tiles remain world work.
* The automatic pass still uses a common minimum turn radius and can look repetitive on a uniform slope. The comparison uses one mapped bend, so the construction differences can be seen. The distant slope is scenery. No geology, snow loading, drainage capacity or real route design is implied.
* The measurements use the joined branch and the local CPU. The lead has the owner decision, full run, integration and queue. No release or private material.

The brief requested GPT-6.3 Astra · High. The builder is Codex, GPT-6 family. The exact model picker label and effort setting are unavailable in this session. High effort suits the ground geometry and repeated picture checks.
