# 1042e · Measurements for the first two machines

[Sources, drawings and photographs](REF.md) · [Inspection](LOOK.md) · [Review pictures](../../1042_page/e/README.md)

## Drawing checks

Dimensions in millimetres. The loader uses the proportions of the L120H with the standard bucket and linkage targets of the WA380. The blade is the dozer's inside-frame version. Settings refer to the unmodified starting sizes.

| Item | Source target | Model | Basis |
| --- | ---: | ---: | --- |
| Loader wheelbase | 3,200 | 3,200 | [L120H](../../0891/REF-wheel-loader.md), axle centres |
| Loader width across tyres | 2,670 | 2,670 | Same drawing, outside to outside |
| Loader cab roof | 3,380 | 3,358 | Same drawing, excludes beacon |
| Steering articulation | ±40° | ±40° | Same drawing, stops |
| Dump clearance, full lift and 45° dump | 2,950 | 2,961 | [Standard bucket](../../1037/REF-loader.md), lip underside |
| Reach ahead of tyre at dump | 1,150 | 1,153 | Same pose |
| Dozer roller centres, front to rear | 3,165 | 3,165 | [D61EX, F](REF.md), straight track contact length |
| Dozer gauge / width over shoes | 1,900 / 2,500 | 1,900 / 2,500 | [D61EX, J and L](REF.md), 600 shoes |
| Dozer clearance | 390 | 390 | [D61EX](REF.md), allowance for belly guard and head of 19 mm fixing |
| Dozer cab roof | 3,340 | 3,318 | [D61EX, H](REF.md), excludes beacon |
| Blade width / height | 3,250 / 1,195 | 3,234 / 1,213 | [D61EX, A and C](REF.md), painted blade mesh in carry pose |
| Blade lift / drop | 1,025 / 580 | 1,025 / 580 | [D61EX, D and E](REF.md), commanded cutting edge |
| Blade turn / corner difference | ±24° / 435 | ±24° / 435.5 | [D61EX, B](REF.md), 3250 × sin 7.7° |
| Ripper tip above / below ground | 560 / 665 | 560 / 665 | [Application table](REF.md), lower arm centre minus shank drop |

The target dimensions above refer to the rated size or a specified pose. The two loader references have different oscillation stops. The loader's **rear axle is limited to ±8°** in Parts, as on the previous branch. The WA380 references show 13°. At that angle the tyre meets this hood. This remains an exception. See [the earlier clearance tests](../../1037/REF-loader.md). The drawings do not give all the service parts or the centres of mass. Those dimensions remain estimates.

## Static balance

These are estimates on rigid level ground for checking the model's proportions. The reactions below are vertical forces expressed in tonnes-force. Only the nominal machine classes and spacing come from the references. Component masses, centres and test loads are **assumptions**. No rated payload, side slope, acceleration, tyre rating or soil resistance follows from them.

For the loader take 13 t on the rear half with its centre 1.04 m behind the articulation and 7 t on the front half including the empty bucket with its centre 0.84 m ahead of the front axle. Take a centred 5 t load 2.40 m ahead of that axle. At articulation angle a, the rear axle's moment arm is 1.60(1 + cos a). The unloaded restoring moment about the front wheels is 13(1.60 + 1.04 cos a) − 7 × 0.84. Subtract load × 2.40 and divide by the moment arm for the rear reaction. The front carries the balance.

| Position | Load | Front | Rear | Forward tipping load at this reach |
| --- | ---: | ---: | ---: | ---: |
| Straight | 0 | 11.11 | 8.89 | 11.85 |
| Straight | 5 | 19.86 | 5.14 | 11.85 |
| At either 40° stop | 0 | 11.06 | 8.94 | 10.53 |
| At either 40° stop | 5 | 20.30 | 4.70 | 10.53 |

For the dozer assume a 19 t machine with the ripper fitted and mass centre 1.60 m behind the front contact. A 2 t downward force 1.70 m in front represents material on the blade. The end reactions describe an equivalent beam across the 3.165 m contact length. Individual roller loads vary with ground pressure. The rear reaction is (19 × 1.60 − load × 1.70) / 3.165.

| Blade | Front equivalent | Rear equivalent | Each track | Restoring moment about front, t·m |
| --- | ---: | ---: | ---: | ---: |
| Empty | 9.39 | 9.61 | 9.50 | 30.40 |
| 2 t centred | 12.47 | 8.53 | 10.50 | 27.00 |

Both examples retain positive rear reaction. For the dozer, a side load, an angled cut and ripping through hard ground need soil forces that are unknown here.

## Pin travel

Run `python tasks/1042/e/travel.py` from the repository root with the project's Python. For every pair of work controls the script samples a 25 × 25 grid and measures the centres in the same coordinate system. The first and last columns of dimensions are cylinder stops. The loader's strokes come from [the hydraulic table](../../1037/REF-loader.md). Dozer stops are inferred from the linkage with a nominal 4 mm reserve at each end. These are geometry checks, with no pressure or buckling calculation.

| Cylinder, both sides where paired | Closed stop | Shortest | Longest | Open stop | Stages |
| --- | ---: | ---: | ---: | ---: | ---: |
| Loader lift | 1138 | 1144.93 | 1848.88 | 1851 | 1 |
| Loader steer | 831 | 836.98 | 1267.93 | 1273 | 1 |
| Loader bucket | 1385 | 1389.84 | 1916.48 | 1920 | 1 |
| Dozer ripper | 908.75 | 912.75 | 1779.90 | 1783.90 | 2 |
| Dozer lift | 1235.53 | 1239.53 | 2056.98 | 2060.98 | 1 |
| Dozer angle | 1106.42 | 1110.36 | 1636.34 | 1640.34 | 1 |
| Dozer tilt | 753.92 | 757.92 | 919 | 923 | 1 |

The smallest measured reserve is 2.12 mm on the loader at the long end of the lift stroke. All twelve cylinders stayed inside their stops over 5,625 work poses.

## Build cost

Compared the inherited machines at a34e3d2af with the review models. Each row is a single build on the same core with one BLAS thread. Timed the frame's piece and axle generation and assembly with the machine budget, excluding layout and rendering. The machine was shared with tests. CPU seconds give a better comparison of the work than elapsed seconds here.

| Machine | Detail | Triangles before → after | CPU s before → after | Elapsed s before → after |
| --- | --- | ---: | ---: | ---: |
| Loader | Light | 2,832 → 2,832 | 0.239 → 0.186 | 0.903 → 0.697 |
| Loader | Normal | 30,044 → 29,378 | 1.956 → 1.236 | 7.309 → 4.629 |
| Loader | Close-up | 171,781 → 171,781 | 3.659 → 3.982 | 13.764 → 14.871 |
| Loader | Full | 171,781 → 242,831 | 3.204 → 4.772 | 12.080 → 17.803 |
| Dozer | Light | 2,356 → 2,396 | 0.180 → 0.309 | 0.656 → 1.161 |
| Dozer | Normal | 29,121 → 29,864 | 1.062 → 1.311 | 3.992 → 4.922 |
| Dozer | Close-up | 117,110 → 119,132 | 2.839 → 2.953 | 10.599 → 10.949 |
| Dozer | Full | 117,110 → 227,416 | 2.799 → 3.611 | 10.479 → 13.479 |

The previous Full output matched Close-up. The new bays, opening gear and cab detail require Full. The revised dozer stance and blade affect the smaller models too. Far was not timed separately.

## Motion and clearance

The [reproduction script](travel.py) also runs the detailed 1023g inspection. For each pair it takes 25 equally spaced positions of the first control and advances seven stations at a time through the second. The checker reported no faults at the 450 sampled poses. No new exception was added.

- Loader, six pairs. All combinations of steering, lift and bucket, then both service covers, door with fan guard and seat runner with seat lift.
- Dozer, twelve pairs. All combinations of lift, tilt, angle and ripper, the same three access and seat pairs, both locker lids, both doors and fan guard with ripper.

The clearance check samples each pair along one path. The full 25 × 25 grids above measure cylinder length only. Other combinations, all seat adjustments, flexible line behaviour and motion under load are unproved.
