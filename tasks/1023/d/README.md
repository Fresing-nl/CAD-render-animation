# 1023d · Crane rope checks

## AT-40 before the change

Repeated on the finished 1023a branch at `ccce9b7a8`. At rest the checker returned exactly 15 findings on the 291 parts including the drawn rope. The numbers are the checker's zero-based indices.

| Parts | Count | Measured | M5 minimum for 16 mm rope |
| --- | ---: | --- | --- |
| #234, #236, #244 guide rollers | 3 | 128 mm pitch diameter | 320 mm |
| #250–254 head sheaves | 5 | 311.8 mm | 320 mm |
| #266–270 block sheaves | 5 | 311.8 mm | 320 mm |
| #216 winch drum | 1 | Departure 12.8° off tangent | |
| #234 foot roller | 1 | Arrival 28.2° off tangent | |

With Luff 61.5°, Hoist 19,359.6 mm and the other joints at zero, five falls cross #2 CARRIER DECK at x = 4,187 mm and five cross #159 OUTRIGGER BEAM FR at x = 4,499 mm. The hook saddle is 8,149 mm below ground. This reproduces the travel finding but excludes that pose from the working sample. Reducing the hoist to 11,209.425 mm leaves the saddle 1 mm above ground and still gives all ten crossings.

Run from the root with the project's Python, using a separate output directory per pose.

```sh
python tools/build_check.py mobile --out /tmp/at-rest
python tools/build_check.py mobile --pose '{"Luff":61.5,"Hoist":19359.6}' --out /tmp/at-below
python tools/build_check.py mobile --pose '{"Luff":61.5,"Hoist":11209.425}' --out /tmp/at-above
```

## Where the hook itself stands

![Two AT-40 hoist positions with the hook and falls against a section of the carrier](AT-40-section.png)

Both views use Luff 61.5°, zero telescope and zero slew. The white dot marks the hook saddle. Yellow marks the falls. The blue shapes show the centre section of the chassis, deck and front beam. Other parts are omitted.

- **Hoist 9,900 mm.** The saddle is at (4,343.315, 0, 1,310.425) mm. At this point #2 spans 1,280 to 1,340 mm in Z. Rays along all three axes place the point inside the plate.
- **Hoist 11,000 mm.** The saddle is 210.425 mm above the ground. The axle is at 891.225 mm. All five block sheaves intersect both #0 CHASSIS FRAME and #159 OUTRIGGER BEAM FR. Five falls cross #2 and five cross #159. At x = 4,343.3, y = 1 mm, the chassis occupies z = 820–1,280 mm and the centre sheave #268 occupies z = 916–1,040 mm on its upper half. This is a shared volume. Changing a guide on top of the boom cannot clear it.

To repeat with the unmodified maker and the checker's triangle trees, run this from the repository root in the project environment.

```python
from tools.build_check import _mobile, check
from fresing_render.lifting_model import classes as C

layout = C.layout("AT-40")
limits, state = _mobile("AT-40")
for h in (9900, 11000):
    pose = dict(Luff=61.5, Hoist=h)
    parts, ropes = state(pose)
    saddle = C.hook_point(layout, pose) / 1000
    placed = [check._Part(i, p) for i, p in enumerate(parts)]
    if h == 9900:
        print(saddle, [placed[2].spans(saddle, axis) for axis in range(3)])
    else:
        for i in range(266, 271):
            print(i, [len(placed[i].tree.overlap(placed[k].tree)) for k in (0, 159)])
        print([f.parts for f in check.inspect(parts, detailed=True, ropes=ropes)
               if f.kind == "through steel"])
```

## All 12 drawings before the change

The contact check covered 1,037 distinct crane and pose combinations. For each model I used its own reeved block and the maker's joint limits. The four KB fixed hooks have zero falls and no hoist rope to check. I used the zero pose and five stations per control, singly and in pairs with the other controls at zero. Controls were slew, hoist and the applicable boom movements (luff, telescope, jib, main boom, knuckle and extension). I removed duplicates and positions with negative saddle height, and added the 11,000 mm example above.

The table counts M5 size findings **at rest**, per rope as reported. Two ropes can share a roller. The checker can count the lead sheave twice when the two arc frames round to different positions. Angles are the largest reported deviations over the samples. A dash means no report above the checker's thresholds of 10° for tangency and 2° for fleet angle. It does not prove exact tangency. These are `tools.build_check._reeve` and `core.build_check._rope_checks` results on the drawn paths. Only the AT-40 examples above include checks against the complete steelwork.

| Crane | Falls | Poses | Size flags | Drum | Foot | Boom head | Jib foot | Fleet |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AT-40 | 10 | 64 | 13 | 12.8° | 28.2° | – | – | – |
| AT-100 | 14 | 61 | 17 | 15.4° | 25.9° | – | – | – |
| AT-250 | 26 | 61 | 29 | 17.6° | 24.0° | – | – | – |
| AT-500 | 52 | 61 | 58 | 24.4° | 22.0° | – | – | 11.2° |
| CC-100 | 10 | 57 | 13 | 18.6° | 13.2° | – | – | – |
| CC-300 | 22 | 57 | 24 | 18.6° | 13.5° | – | – | – |
| CC-750 | 52 | 118 | 62 | 19.2° | 14.3° | 19.5° | 13.9° | 4.1° |
| CC-1600 | 52 | 118 | 62 | 19.3° | 14.4° | 19.5° | 13.7° | 4.1° |
| KB-20 | 2 | 133 | 4 | – | – | – | – | – |
| KB-50 | 2 | 111 | 4 | – | – | – | – | – |
| KB-100 | 4 | 103 | 6 | – | – | – | – | – |
| KB-200 | 4 | 93 | 6 | – | – | – | – | – |

## Before and after with the steelwork

Each crane name opens its low and raised views. The paired drawings project the actual rope centreline and pitch circles in the plane of the boom. A red dot marks the drum departure. The scale is shared within each pair. The falls and the two lines of a twin winch overlap in this projection. Blue at the drum represents the wound layer for the pose, including in the old drawing where the line started at the first layer.

The table counts **poses**, once per column even on a twin winch. Drum through jib foot count deviations above 10° before the repair. Fleet counts departures over 2° before. Every old pose also failed the wheel size check. After counts poses with a wheel, wrap, tangent, fleet, order, anchor or fall-count fault. The last two columns are the separate block obstructions. They occurred at precisely the same settings before and after.

| Crane | Poses | Drum | Boom foot | Boom head | Jib foot | Fleet | After | Block touches truck | Under bed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [AT-40](AT-40.png) | 126 | 53 | 99 | 0 | 0 | 0 | 0 | 14 | 0 |
| [AT-100](AT-100.png) | 121 | 64 | 88 | 0 | 0 | 0 | 0 | 10 | 0 |
| [AT-250](AT-250.png) | 121 | 73 | 88 | 0 | 0 | 0 | 0 | 11 | 0 |
| [AT-500](AT-500.png) | 121 | 94 | 88 | 0 | 0 | 121 | 0 | 7 | 0 |
| [CC-100](CC-100.png) | 75 | 22 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| [CC-300](CC-300.png) | 75 | 22 | 12 | 0 | 0 | 0 | 0 | 0 | 0 |
| [CC-750](CC-750.png) | 244 | 106 | 68 | 109 | 49 | 244 | 0 | 0 | 0 |
| [CC-1600](CC-1600.png) | 244 | 106 | 68 | 109 | 49 | 244 | 0 | 0 | 0 |
| [KB-20](KB-20.png) | 335 | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 20 |
| [KB-50](KB-50.png) | 293 | 0 | 0 | 0 | 0 | 0 | 0 | 14 | 12 |
| [KB-100](KB-100.png) | 279 | 0 | 0 | 0 | 0 | 0 | 0 | 12 | 8 |
| [KB-200](KB-200.png) | 263 | 0 | 0 | 0 | 0 | 0 | 0 | 19 | 0 |

**Scope.** 2,297 distinct poses on each revision. Used the joint grid above and the full products in `lifting_model.rope_way.poses`. For each such product I used half the available lowering distance at 53° slew and full lowering at zero slew, capped at hoist travel. Included all three above-ground AT-40 cases at 61.5°. Skipped negative hook heights and duplicate settings. Each crane has one specified number of reeved falls. The four loader fixed hooks have no line. This samples travel, with no claim of continuous collision clearance.

**Checks.** Used the mobile adapter's separate CAD parts, poses and contacts with the 1023a rope checks. Cached triangles per joint and transformed the rays back into each part's frame, including the cylinder halves aimed at their pins. Checked the centre and four points around the skin of every nonzero segment against the steel, omitting rope hardware, the block and the hidden fixed hook. Also checked the full assembled models at rest with `build_check.inspect` in detailed mode. The AT-40 went from 15 rows to zero. All four ATs and four KBs now have empty lists at rest. The crawler adapter previously picked the nearest auxiliary winch as the drum. Blender supplies the hoist drum on those cranes. The adapter now checks its working radius and matches only a named hoist drum to CAD.

**Remaining rows.** Each CC has one unrelated unsupported pin at rest. CC-750 has JIB FOOT PIN, the others BOOM FOOT PIN. These are through pins on the pivot axes in bored lugs with running clearance (`lifting_model/crawler.py`, boom and jib foot assemblies). The support test misses that fit. No pin was changed. The new guide stands, wheels and extension parts also passed the maker's solid overlap check.

**Blocked poses.** [The separate list](obstructed.csv) gives degrees, millimetres and the parts cut by the line. In 101 poses the triangulated hook assembly intersects the vehicle at the recorded position. In another 40 the assembly is already under the bed. The witness column gives the upward translation of the block alone that proves it intersects the load bed floor at the same horizontal position, sampled every 50 mm. Four folded poses would need more lift than the hoist has left to reach that witness. These offsets are geometric checks, not proposed joint settings. No falls or limits have been moved to conceal an obstruction.

**Sizing.** The project's `core/flex_kinds.py` cites ISO 4308-1 / FEM 1.001, M5 (now ISO 16625). Minimum pitch diameter is 20 rope diameters on a roller or sheave and 18 on the drum. No exception was needed. The numerical tests measure the dot product at both ends of each span and the sense of each bend, including the new reverse bends.

## AT-40 motion beside 600 parts

Used Blender 5.2 as a Python module on four logical CPUs. Placed the AT-40 at (2, 3, 1) m with a 0.31 rad turn and added 600 separate 250 mm cubes in a 20 × 30 grid. Kept the same imported scene for both timings. Alternated the 1023a rope module and its original reeving table with the new module and table, reversing the order every pair. Excluded placement, reeving and five warm-up moves. Each batch timed 40 calls to `lifting.set_values` including the scene update. For step i = 0…19 twice, Hoist = 2,000 + 100i mm. Combined movement also set Luff = 39 + i degrees, Telescope = 1,000 + 100i mm, Slew = 70 + i degrees.

| Wall time per move, median of 12 batches | 1023a | 1023d |
| --- | ---: | ---: |
| Combined | 6.93 ms | 6.90 ms |
| Hoist only | 5.53 ms | 5.61 ms |

The two overall medians for combined movement were within 0.04 ms. Individual batches varied by several milliseconds. The median of the paired differences was +0.17 ms combined and +0.43 ms for hoist alone. The extra calculation still consumes CPU time. These measurements do not establish that every move is as fast as before.

A repeat after restoring the original hook sizes measured 2.96 → 3.22 ms combined and 2.77 → 2.88 ms hoist only. The median paired increase was 0.16 ms for each.

A separate comparison used the whole of 1023a and the finished 1023d code, with their own AT-40 files. Two Blender processes took turns on the same four CPUs, before / after / after / before six times. Both used the same grid and movement sequence, with five warm-up moves and 80 timed moves per batch.

| Median time per move | 1023a | 1023d | Median of paired changes |
| --- | ---: | ---: | ---: |
| Combined | 3.03 ms | 3.11 ms | +0.11 ms |
| Hoist only | 2.74 ms | 2.92 ms | +0.12 ms |

The live tangent calculation adds a small measurable cost. The strict target of no extra time was missed.
