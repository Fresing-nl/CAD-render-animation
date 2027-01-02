# 1037a · Cost of one frame

Three wakes on the same patch took **63.02 ms** at cruising speed, down from 218.48 ms. Half was 109.24 ms. Half a second after shutting the throttle and coming to rest, three took **107.01 ms**, down from 232.50 ms. Both medians beat the target on this machine.

## What was timed

One Linux cloud machine, AMD EPYC 9V74, four CPUs available, Python 3.13.5, NumPy 2.5.4. One 320 × 200 patch of sea with six background waves. Public 9 m hull dimensions, 2.8 m beam, 21 m between tracks. Frame at 4 s. For each count, one warm frame then the median of seven. Boat paths, tables and maps are built before timing. Each column has its own median so the sum can differ from the last column.

These are CPU times in ms. Mesh means making the grid and sampling the sea. Read means reading the passage of each hull. Waves include the pressure ridge, hollow and released waves. Foam includes the other bands, masks and combining the hulls. Draw means shading from height differences and foam into an 8-bit image. The benchmark calls the app's water calculation once per boat. The app still has one wake carrier. These figures do not predict the cost of a rendered Blender frame, playback on a GPU or building the animation.

### Straight at 26 knots, mapped on both revisions

| Boats | Calculation | Mesh | Read | Waves | Foam and combine | Draw | Frame |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Before | 6.57 | 15.61 | 34.01 | 28.50 | 0.42 | 90.84 |
| 1 | After | 6.24 | 1.72 | 7.73 | 19.19 | 0.70 | 35.46 |
| 3 | Before | 6.78 | 44.84 | 92.18 | 74.60 | 0.61 | 218.48 |
| 3 | After | 7.10 | 1.74 | 15.43 | 35.85 | 0.55 | 63.02 |
| 8 | Before | 6.23 | 121.86 | 260.12 | 220.72 | 0.67 | 618.88 |
| 8 | After | 5.80 | 4.60 | 35.04 | 82.20 | 0.44 | 125.61 |

I measured this case before changing the code. A straight, steady track now uses its exact formula for the CPU lookup even if the film needs a picture. Only points inside the wave fan need the expensive wave roots. The largest change in combined water height was **0.025 / 0.032 / 0.040 mm** for 1 / 3 / 8 boats.

### Shut the throttle at 2 s, stop at 3.5 s

| Boats | Calculation | Mesh | Read | Waves | Foam and combine | Draw | Frame |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Before | 7.21 | 16.24 | 46.21 | 34.62 | 0.85 | 113.02 |
| 1 | After | 6.71 | 13.90 | 7.12 | 12.87 | 0.51 | 44.03 |
| 3 | Before | 5.70 | 46.75 | 104.66 | 78.50 | 0.61 | 232.50 |
| 3 | After | 6.99 | 31.79 | 20.39 | 45.85 | 0.53 | 107.01 |
| 8 | Before | 6.64 | 129.03 | 314.85 | 238.19 | 0.62 | 683.69 |
| 8 | After | 7.23 | 87.11 | 63.46 | 108.81 | 0.59 | 275.89 |

I repeated this second case with the old source. The old stop removed all the ridges. Restoring those waves changes the three-boat height by as much as 0.512 m. To isolate the cost of skipping water, I also ran the new waves with the full grid, all packets and map lookup. The maximum difference from that reference was below 0.000001 mm for all three counts. Each hull has one time table, with a ten-second moving window and a smooth fade at both ends. Each group uses only the part of a regular mesh within five envelope radii. After a long stop the core returns clear water without reading the map.

## Repeat

Run [bench.py](bench.py) from the repository root with this branch's script and the Python package of either this branch or `cef3fcd5c`. Put the package to test first on `PYTHONPATH`. Use a different output prefix each time. The files are NumPy arrays of the water height in metres. Compare the maximum absolute difference over all 64,000 points.

```sh
PYTHONPATH=. python3 tasks/1037/a/bench.py /tmp/cruise
PYTHONPATH=. python3 tasks/1037/a/bench.py /tmp/brake stop
PYTHONPATH=. python3 tasks/1037/a/bench.py /tmp/all stop reference
```
