# 1020g – What makes the far land believable?

**First finding for h and i.** Follow the road across the join first. More triangles on the horizon cannot carry a lane, ditch or tree row across the last metre of the square.

## What 0863d already does

Read in detached `9d21d357b`, [report](../0863d-the-far-land.md) and [layout](../layout/0863d.md). Line numbers below refer to that revision of [core/place_far.py](https://github.com/Fresing-nl/CAD-render-animation/blob/9d21d357b/fresing_render/core/place_far.py).

- **Shape** (432–455, 475–510, 533–554, 640–702). Rings already spread out from the square. Its border hands over heights, colour and water levels. The height correction spreads further for a larger edit. A matched height can still leave a kink in the slope. Keep the shared edge and refresh after sculpting.
- **Pattern** (627–637, 819–862). The edge colour is averaged along the rim and fades from 5 to 130 m. A line painted into that average loses its width and direction. The fields outside come from a different parcel rule. The optional photo can replace the dry colour, including any old lighting in it.
- **Scale** (881–918, 1001–1052). Woods already have a raised surface and individual trees. A house already has gables and roof faces. What is missing is the street plan. Town cover admits jittered points with a 26 m starting pitch. A quay district and a suburb can therefore get the same little pitched roofs.

**Budget.** The 0863d report measured 148,988 / 148,516 / 149,990 triangles for hills / polder / coast. That last case has room for **ten** more under 150,000. Even one 14-triangle house needs something else to give way. Reassign the existing allowance before adding detail. Keep the 3 MB height ceiling and measure the 5% turning limit again on the Heavy scene.

## Six small trials with the actual maker

One call to `work_out` each, Linux CPU (4 core quota), no files fetched, no suite run. Invented height and cover functions supplied through `Invented`, 1 km square, 5 m edge samples, 30 km reach, sea at −2 m for coast and port, photo off. Fixed noise seeds 13, 14 and 18, with 8 for the hills and 46 and 28 for the peaks. The invented surface adds 12 m over wood to allow for the canopy correction at line 663. These are elapsed seconds for those inputs, including sampling, excluding display. MB counts the returned NumPy arrays by size, excluding scratch space, Python, Blender and GPU copies.

| Scene | Seconds | MB | Ground | Wood surface | Single trees | Town | Total triangles |
|---|---:|---:|---:|---:|---:|---:|---:|
| Hills | 4.45 | 15.06 | 85,728 | 8,372 | 19,240 | 5,390 | 118,730 |
| Polder | 2.47 | 15.06 | 85,728 | 0 | 0 | 36,400 | 122,128 |
| Coast | 3.01 | 14.81 | 85,728 | 12,418 | 17,394 | 0 | 115,540 |
| Town edge | 2.17 | 16.70 | 85,728 | 13,512 | 19,474 | 31,276 | 149,990 |
| Port | 1.57 | 15.06 | 85,728 | 0 | 0 | 36,400 | 122,128 |
| Mountains | 5.02 | 15.00 | 85,728 | 7,048 | 19,240 | 5,390 | 117,406 |

Here the **town** runs out first. The port and polder both reach the same 2,600-house ceiling. Swapping the models without first distinguishing the use of the land would still leave houses along a working quay. An empty sea and a port need different skylines even when the water material is identical.
