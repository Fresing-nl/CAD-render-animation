# What it costs to make and play a place

[Pictures](PAGE.md) · [Raw timings and counts](results.csv) · [Checks at the joins](SEAMS.md)

**Across the 24 survey runs** the checker examined 697,329 solid entries, counting repeated views of the same place once per setting. It found no feet more than 25 cm clear of support or buried beyond that limit, and two overlap warnings involving vegetation. It separately found the warehouse across the road in both rail runs. The [seam notes](SEAMS.md) explain the 1,290 parking contacts and why a visible problem can pass a solid check.

**The ground costs most in the larger airfield.** At 25 km² it accounts for 47.2 of 91.3 s on defaults (52%) and 44.2 of 94.8 s with all details (47%). Sky, sea and cameras come second. On this sparse map, going from 1 to 25 km² adds 58 s of Make and about 3.4 GiB of peak memory. Going from defaults to all at 25 km² adds 3.5 s of Make. These are single runs. The fluctuations in the short playback samples are too large to infer that a larger place plays faster.

## Matched airfield views

The centre of the square and all three cameras stay fixed. Select a view for the full picture.

| km² | Details | Eye | Drone | Far |
|---:|---|---|---|---|
| 1 | defaults | [![1 km² defaults eye](after-airport-1-defaults-eye.jpg)](after-airport-1-defaults-eye.jpg) | [![1 km² defaults drone](after-airport-1-defaults-drone.jpg)](after-airport-1-defaults-drone.jpg) | [![1 km² defaults far](after-airport-1-defaults-far.jpg)](after-airport-1-defaults-far.jpg) |
| 1 | all | [![1 km² all eye](after-airport-1-all-eye.jpg)](after-airport-1-all-eye.jpg) | [![1 km² all drone](after-airport-1-all-drone.jpg)](after-airport-1-all-drone.jpg) | [![1 km² all far](after-airport-1-all-far.jpg)](after-airport-1-all-far.jpg) |
| 4 | defaults | [![4 km² defaults eye](after-airport-2-defaults-eye.jpg)](after-airport-2-defaults-eye.jpg) | [![4 km² defaults drone](after-airport-2-defaults-drone.jpg)](after-airport-2-defaults-drone.jpg) | [![4 km² defaults far](after-airport-2-defaults-far.jpg)](after-airport-2-defaults-far.jpg) |
| 4 | all | [![4 km² all eye](after-airport-2-all-eye.jpg)](after-airport-2-all-eye.jpg) | [![4 km² all drone](after-airport-2-all-drone.jpg)](after-airport-2-all-drone.jpg) | [![4 km² all far](after-airport-2-all-far.jpg)](after-airport-2-all-far.jpg) |
| 25 | defaults | [![25 km² defaults eye](after-airport-5-defaults-eye.jpg)](after-airport-5-defaults-eye.jpg) | [![25 km² defaults drone](after-airport-5-defaults-drone.jpg)](after-airport-5-defaults-drone.jpg) | [![25 km² defaults far](after-airport-5-defaults-far.jpg)](after-airport-5-defaults-far.jpg) |
| 25 | all | [![25 km² all eye](after-airport-5-all-eye.jpg)](after-airport-5-all-eye.jpg) | [![25 km² all drone](after-airport-5-all-drone.jpg)](after-airport-5-all-drone.jpg) | [![25 km² all far](after-airport-5-all-far.jpg)](after-airport-5-all-far.jpg) |

## Reading the numbers

* One cold Make per row, in a fresh Blender 5.2.3 Python process on Linux, Intel Xeon Platinum 8573C, four CPU cores of quota, 16 GiB limit. CPU Cycles at 640 × 360, three samples, denoised. Timed picture is the first drone view, including scene preparation. The eye and distance views reuse scene data and are timed separately in the CSV.
* A fresh scene with the add-on enabled, invented map and heights already in hand. The same Make job as the Real place button, through the last scene update. No download, aerial photograph or wait for a click. Defaults leave the three optional details for footpaths, moor brooks and river geometry off. All turns on all 16 detail switches, detailed land and Many street things. Gardens and the invented distant landscape are on in both.
* Peak is the process high-water resident memory through Make, including Blender. File is an actual saved project including the camera and sun. 1 MiB = 1,048,576 bytes. Stages are the app's recorded fitting and scene construction times. Gaps such as waiting for distant land are included in Make and may fall outside these stages.
* Steps/s measures the speed of advancing an animated camera with scene updates, without drawing a viewport. The scale runs use 12 successive frames. A 1 m terrain grid is used through 4 km² and a 2 m grid at 25 km². The first survey runs used 100, recorded in the CSV. This measures the CPU work playback needs. A displayed frame rate also depends on the graphics card and shading mode.
* Compare sizes within the airport series. The same 11 hangars, fence, apron and strips stay put while the square grows from 1 to 2 to 5 km on a side. Terrain snaps to complete tiles. The view stays fixed. This isolates the cost of more land around one place. A dense city growing with the square is a separate question for 1050b.
* The 12-place survey uses 1 km² each. Some survey runs shared the machine with other renders and tests. Use the times to locate expensive stages within a job. Do not rank small differences between survey rows. The matched airfield runs were isolated from the other Blender jobs. Two small unit tests ran during the first 1 km² repeat.

## Repeating a row

From the repository root, create a directory called `survey` and run `~/venv/bin/python tasks/1050/a/run.py rail 1 defaults survey`. Replace rail with any key in the script's VIEWS table. The next argument is side length in km. Use `all` for the second pass. For the original survey set PLACE_ROOT to a checkout of the joined world at `3c7e87b13`. Town and suburb with all details require the split-street repair. Run the six airport repeats on this branch into `repeat`. Then `python3 tasks/1050/a/measure.py survey repeat` rebuilds both tables and the CSV.

## What was counted

The check runs on the fitted place used for each picture. It reads roads, buildings and their entries, plus the plants and loose street pieces. It tests support, intersections, blocked entries and streets with the world checker's limits. Solid overlap allows 8 cm. A foot must miss support by more than 25 cm to count as floating or buried. An outlined building can bear at a corner. Loose pieces and trunks use 12 cm core radii. A warning names the two kinds when both are known. A dash means no warning, or no fitted path or drive in the range column.

These are fit checks. They cannot clear individual roof triangles, every blade of grass, water edges or a whole deck. The signed range compares all fitted way vertices and the main drive, door path, ramp and yard meshes to terrain height. It skips accessories like bins and pipes. Skirts below grade and raised walks are included, so those extrema alone do not prove a fault. See the [seam notes](SEAMS.md) for what could be confirmed.

## One airfield, three sizes

| Place | km² | Details | Make s | Peak MiB | File MiB | Drone s | Steps/s | Two slowest timed stages in seconds |
|---|---:|---|---:|---:|---:|---:|---:|---|
| Airport | 1 | defaults | 33.4 | 1,838 | 9.0 | 9.9 | 58.34 | ground 8.8 · Sky, sea and cameras 6.2 |
| Airport | 1 | all | 36.9 | 1,907 | 9.3 | 8.7 | 93.58 | ground 8.2 · Sky, sea and cameras 8.0 |
| Airport | 4 | defaults | 65.8 | 3,919 | 15.3 | 14.3 | 241.24 | ground 28.4 · Sky, sea and cameras 14.8 |
| Airport | 4 | all | 64.8 | 3,924 | 15.6 | 15.1 | 232.22 | ground 27.3 · Sky, sea and cameras 11.6 |
| Airport | 25 | defaults | 91.3 | 5,300 | 19.2 | 20.3 | 103.02 | ground 47.2 · Sky, sea and cameras 17.9 |
| Airport | 25 | all | 94.8 | 5,330 | 19.5 | 21.5 | 128.18 | ground 44.2 · Sky, sea and cameras 19.5 |

## Twelve one-kilometre squares

| Place | km² | Details | Make s | Peak MiB | File MiB | Drone s | Steps/s | Two slowest timed stages in seconds |
|---|---:|---|---:|---:|---:|---:|---:|---|
| Village | 1 | defaults | 151.6 | 4,350 | 14.4 | 24.1 | 3.73 | plants 18.4 · Fit streets 18.1 |
| Village | 1 | all | 164.4 | 4,410 | 15.4 | 20.4 | 4.29 | Fit streets 25.0 · plants 14.2 |
| Town | 1 | defaults | 90.6 | 2,053 | 9.9 | 25.2 | 12.66 | Sky, sea and cameras 22.9 · ground 14.1 |
| Town | 1 | all | 116.0 | 2,229 | 15.9 | 25.8 | 7.53 | Sky, sea and cameras 20.6 · ground 16.1 |
| Harbour | 1 | defaults | 150.2 | 1,803 | 8.5 | 19.1 | 70.87 | ground 34.5 · Sky, sea and cameras 18.7 |
| Harbour | 1 | all | 87.5 | 1,897 | 9.4 | 26.7 | 31.66 | Sky, sea and cameras 28.2 · ground 15.0 |
| Bridge | 1 | defaults | 88.9 | 2,054 | 7.5 | 27.8 | 44.45 | ground 28.1 · plants 9.4 |
| Bridge | 1 | all | 69.5 | 1,937 | 8.2 | 51.2 | 24.88 | Sky, sea and cameras 15.4 · plants 9.7 |
| Mountain | 1 | defaults | 88.0 | 1,920 | 8.8 | 23.8 | 61.65 | plants 17.9 · ground 16.4 |
| Mountain | 1 | all | 52.5 | 1,934 | 8.8 | 9.9 | 95.08 | ground 7.6 · plants 6.6 |
| Rail yard | 1 | defaults | 69.0 | 1,596 | 8.9 | 20.7 | 1.54 | ground 16.2 · Sky, sea and cameras 11.5 |
| Rail yard | 1 | all | 78.8 | 1,648 | 9.2 | 30.3 | 3.49 | ground 14.2 · Sky, sea and cameras 11.1 |
| Beach | 1 | defaults | 148.1 | 2,902 | 9.5 | 33.1 | 34.68 | Sky, sea and cameras 48.8 · ground 17.0 |
| Beach | 1 | all | 143.1 | 3,237 | 10.2 | 38.0 | 14.56 | Sky, sea and cameras 43.6 · plants 13.2 |
| Estate | 1 | defaults | 176.6 | 4,306 | 11.4 | 40.7 | 13.05 | Sky, sea and cameras 48.0 · plants 38.6 |
| Estate | 1 | all | 172.8 | 4,190 | 12.3 | 41.1 | 10.57 | Sky, sea and cameras 31.8 · plants 31.6 |
| Polder | 1 | defaults | 131.3 | 5,148 | 12.5 | 35.2 | 0.91 | Sky, sea and cameras 37.0 · ground 16.4 |
| Polder | 1 | all | 184.9 | 5,603 | 13.4 | 41.2 | 7.88 | Sky, sea and cameras 37.8 · Fit streets 19.6 |
| Suburb | 1 | defaults | 115.9 | 2,769 | 9.9 | 27.2 | 3.51 | plants 24.6 · ground 13.4 |
| Suburb | 1 | all | 115.9 | 2,945 | 15.8 | 24.9 | 4.56 | plants 20.0 · ground 13.9 |
| Airport | 1 | defaults | 39.0 | 1,951 | 9.0 | 10.6 | 149.07 | ground 9.2 · Sky, sea and cameras 8.3 |
| Airport | 1 | all | 62.5 | 1,855 | 9.2 | 21.6 | 53.98 | ground 16.8 · Sky, sea and cameras 9.9 |
| Wood | 1 | defaults | 37.5 | 2,308 | 9.2 | 15.7 | 2.47 | plants 8.1 · ground 7.6 |
| Wood | 1 | all | 39.7 | 2,229 | 9.2 | 13.6 | 3.42 | ground 8.1 · Sky, sea and cameras 7.4 |

## What the checker found

All warning kinds are in the last column, including the three totals.

| Series | Place | km² | Details | Solids | Overlap | In air | Buried | Path and drive range m | All flags by kind |
|---|---|---:|---|---:|---:|---:|---:|---|---|
| survey | Village | 1 | defaults | 29,348 | 0 | 0 | 0 | +0.03 to +0.53 | — |
| survey | Village | 1 | all | 29,971 | 0 | 0 | 0 | -0.19 to +0.53 | street/car+road × 87 |
| survey | Town | 1 | defaults | 81 | 0 | 0 | 0 | +0.14 to +0.22 | — |
| survey | Town | 1 | all | 1,463 | 0 | 0 | 0 | -0.32 to +0.22 | street/car+road × 325 · street/road+street × 3 |
| survey | Harbour | 1 | defaults | 18 | 0 | 0 | 0 | +0.03 to +0.22 | — |
| survey | Harbour | 1 | all | 880 | 0 | 0 | 0 | +0.03 to +0.22 | street/car+road × 269 · street/road+street × 8 |
| survey | Bridge | 1 | defaults | 9,124 | 0 | 0 | 0 | -0.12 to +0.18 | — |
| survey | Bridge | 1 | all | 9,124 | 0 | 0 | 0 | -0.12 to +0.18 | — |
| survey | Mountain | 1 | defaults | 4,795 | 0 | 0 | 0 | — | — |
| survey | Mountain | 1 | all | 4,795 | 0 | 0 | 0 | — | — |
| survey | Rail yard | 1 | defaults | 29 | 0 | 0 | 0 | — | street/building+road × 1 |
| survey | Rail yard | 1 | all | 139 | 0 | 0 | 0 | — | street/building+road × 1 |
| survey | Beach | 1 | defaults | 29,536 | 0 | 0 | 0 | +0.03 to +0.38 | — |
| survey | Beach | 1 | all | 29,652 | 0 | 0 | 0 | -0.15 to +0.38 | street/car+road × 25 |
| survey | Estate | 1 | defaults | 78,332 | 0 | 0 | 0 | +0.03 to +0.47 | — |
| survey | Estate | 1 | all | 79,347 | 2 | 0 | 0 | +0.03 to +0.47 | overlap/bush+plant × 2 · street/car+road × 268 · street/road+street × 4 |
| survey | Polder | 1 | defaults | 161,886 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| survey | Polder | 1 | all | 162,250 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| survey | Suburb | 1 | defaults | 986 | 0 | 0 | 0 | +0.12 to +0.27 | — |
| survey | Suburb | 1 | all | 2,338 | 0 | 0 | 0 | -0.32 to +0.27 | street/car+road × 298 · street/road+street × 3 |
| survey | Airport | 1 | defaults | 11 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| survey | Airport | 1 | all | 54 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| survey | Wood | 1 | defaults | 31,585 | 0 | 0 | 0 | — | — |
| survey | Wood | 1 | all | 31,585 | 0 | 0 | 0 | -0.10 to +0.08 | — |
| scale | Airport | 1 | defaults | 11 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| scale | Airport | 1 | all | 54 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| scale | Airport | 4 | defaults | 11 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| scale | Airport | 4 | all | 57 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| scale | Airport | 25 | defaults | 11 | 0 | 0 | 0 | +0.03 to +0.17 | — |
| scale | Airport | 25 | all | 57 | 0 | 0 | 0 | +0.03 to +0.17 | — |
