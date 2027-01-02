# 1020e · The ground for approval

**Left** is main when 1020e started, **right** is the new ground. Every pair uses the same camera and light. These are renders of invented places. The first four comparisons show what to judge up close. The table below has all 120 views, including the ones where little changes.

## Close up

**Does the amount of wear look right?** On gravel the two wheels cut into the bend. The grass beside paving has a small rim of soil. The rim rises up to 23 mm in the render. It does not lift a wheel.

![A bend in gravel, before and after](dry0.jpg)
![Where paving meets the grass](dry1.jpg)

**Does the hollow read as wet ground?** Look for cracks in the dry clay and a reflection of the coloured wall after rain. The wall in this test is a row of coloured blocks to make the reflection easy to see. Both wet pictures have **Wet** at 0.95.

![Dry clay](dry2.jpg)
![The same hollow after rain](wet2.jpg)

Also compare [wet gravel](wet0.jpg), [wet paving](wet1.jpg), and the meeting of sand and mud [dry](dry3.jpg) and [wet](wet3.jpg).

**Where does damp ground start?** Two extra views on a dry day show the green edge beside water and the dark foot of a wall. These use a pond and a building footprint on the same small test ground.

![The damp bank](bank0.jpg)
![Ground below the wall](bank1.jpg)

## The twelve places

Start with **Hills, Eye 6**. The black triangles beside the road have given way to gravel. On **Coast, Eye 4** the dark teeth have gone but the pale shoulder still has a few points. At the **Port, Eyes 1 and 2** compare the dark patches beside the service road with the gravel on the concrete apron. Tiny details fall away from the higher cameras. The lost paths already restored on main by 1020j are present on both sides.

| Place | At eye height | Last eye view, then two at 30 m and two at 150 m |
| --- | --- | --- |
| Dutch village | [Eye 1–5](village-1.jpg) | [Eye 6 and higher](village-2.jpg) |
| Terrace suburb | [Eye 1–5](terrace-1.jpg) | [Eye 6 and higher](terrace-2.jpg) |
| Old town centre | [Eye 1–5](centre-1.jpg) | [Eye 6 and higher](centre-2.jpg) |
| Port with quay | [Eye 1–5](port-1.jpg) | [Eye 6 and higher](port-2.jpg) |
| Industrial area | [Eye 1–5](industrial-1.jpg) | [Eye 6 and higher](industrial-2.jpg) |
| Farmland with ditches | [Eye 1–5](farmland-1.jpg) | [Eye 6 and higher](farmland-2.jpg) |
| River bend | [Eye 1–5](river-1.jpg) | [Eye 6 and higher](river-2.jpg) |
| Coast with dunes | [Eye 1–5](coast-1.jpg) | [Eye 6 and higher](coast-2.jpg) |
| Motorway junction | [Eye 1–5](junction-1.jpg) | [Eye 6 and higher](junction-2.jpg) |
| Station | [Eye 1–5](station-1.jpg) | [Eye 6 and higher](station-2.jpg) |
| Hills with wood | [Eye 1–5](hills-1.jpg) | [Eye 6 and higher](hills-2.jpg) |
| Building site | [Eye 1–5](site-1.jpg) | [Eye 6 and higher](site-2.jpg) |

See [1020p for the photographs, maps, camera positions and original judgements](../REF-judged.md). The 55 views mentioned in the brief set the priorities. They have not been independently rescored. The [progress page](PROGRESS.md) shows the work in order, newest first.

## Time and ground images

For the eight close views together the same machine spent **693.25 s before and 744.03 s after** in the render calls (1.073× elapsed). Both took place alongside other work, with each process pinned to a different core. Process CPU time was 258.04 s and 270.84 s (1.050×). All eight pairs held **16 ground images** on either side. Individual frames vary. This measures the test scene, not a guarantee about every view or computer. The twelve larger maps ran in batches with changing loads and are for comparing the pictures.

## Repeating the pictures

Run from the task checkout with the test Python that has Blender 5.2.3 and Pillow. Use separate clean output directories. Give the last argument as the checkout to draw, first at `ceeb3dde2` and then on this branch. Use a fresh process for each place. The example uses a second checkout at `../main-at-start`.

```bash
places="village terrace centre port industrial farmland river coast junction station hills site"
for place in $places
do
  python tasks/1020/e/repeat.py /tmp/before "$place" ../main-at-start
  python tasks/1020/e/repeat.py /tmp/after "$place" .
done
python tasks/1020/e/sheets.py /tmp/before /tmp/after $places
python tasks/1020/e/close.py /tmp/old-close ../main-at-start
python tasks/1020/e/close.py /tmp/new-close .
python tasks/1020/e/close.py /tmp/old-close ../main-at-start bank
python tasks/1020/e/close.py /tmp/new-close . bank
python tasks/1020/e/sheets.py /tmp/old-close /tmp/new-close close bank
```

The twelve places follow 1020p's direct Cycles renders at 352 × 198, three samples, denoised. The close test adds the app's small ground pieces, four cameras, 640 × 360, six samples, one render thread. The two extra views use four samples and are outside the timed set. The log gives Wet, camera number, CPU seconds, elapsed seconds, loaded ground images and all images for each render. The sheets put the original frames beside one another with labels and JPEG compression only.
