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
