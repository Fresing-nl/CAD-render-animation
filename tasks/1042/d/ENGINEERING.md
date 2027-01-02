# What the two machines can reach

These are checks on an animation. **Do not use the figures to plan a lift.** The manufacturers publish capacities. Neither sheet gives a test at incipient tip. See [the drawings and tables](REF.md). Dimensions below are in metres, masses and equivalent axle reactions in tonnes.

Run `python3 tools/reach_checks.py --mesh` with Blender's Python. This measures the two stock rigs, prints the ram lengths and checks the moving assemblies with the project's build checker. The pair tests are in `tests/test_machine_reach_full.py`.

## Warehouse reach truck · 1.6 t

| Dimension | Drawing | Model |
| --- | ---: | ---: |
| Wheelbase | 1.453 | 1.453 |
| Chassis to fork face | 1.293 | 1.293 |
| Overall with forks | 2.443 | 2.465 including rear trim |
| Body / between legs | 1.270 / 0.920 | 1.270 / 0.920 |
| Drive / load wheel diameter | 0.360 / 0.285 | 0.360 / 0.285 |
| Guard | 2.110 | 2.110 |
| Mast down | 2.860 | 2.865 |
| Free lift | 2.198 | 2.218 |
| Fork travel | 6.995 | 7.000 |
| Mast travel / tilt | 0.577 / −2° to 4° | 0.577 / −2° to 4° |

The width over light fittings is 1.308. The 1.270 width describes the chassis. The steering wheel sits on the centre line at the rear. Its drive unit turns one for one in the opposite direction to the requested turn. The front axles are fixed.

The centre of the payload starts 0.219 ahead of the front axle, 0.600 from the fork face. For the sheet's reference mast the unloaded stabilising moment is 2.366 × 1.453. The two laden axle readings imply an effective moving mass of (2.125 − 1.035) × 1.453 / 0.577 − 1.6 = 1.145. Subtract its moment as the mast advances. This is a fit to the data, with no independent measurement of the weight of the taller mast.

| Position | Load | Front pair | Drive wheel | Static balance at this centre |
| --- | ---: | ---: | ---: | ---: |
| In | 0 | 1.504 | 2.366 | 15.70 |
| In | 1.6 | 3.345 | 2.125 | |
| Out | 0 | 1.959 | 1.911 | 3.49 |
| Out | 1.6 | 4.435 | 1.035 | |

The battery is a service move. It leaves on telescoping runners after the gate opens. The axle figures assume the tray is home and the truck stands on level ground. The model has no spring travel, side slope or tyre deflection.

## Port reach stacker · 45 t

| Dimension | Drawing | Model |
| --- | ---: | ---: |
| Wheelbase / tail | 6.200 / 1.300 | 6.200 / 1.300 |
| Length down | 12.290 | 12.433 |
| Width front / rear | 4.190 / 3.345 | 4.190 / 3.340 |
| Cab roof | 3.550 | 3.530 |
| Boom down | 4.640 | 4.670 |
| H1 at first row | 18.900 | 18.935 at the head reference point |
| H2 at first row | 15.710 | 15.781 under all four locks |
| Maximum angle | 65° | 65° |

H1 and H2 are at the first row, where the head stands 3.310 ahead of the axle. At the earlier 6.900 stroke the locks reached only 15.060. The new inner box starts 0.600 ahead of the foot. At 7.500 stroke and 58.412° its heel shoes finish 0.750 inside the mouth. The first row uses the tyre face plus D1. L3 is a different marked dimension on the drawing. A raised boom at its steepest angle stands closer to the machine.

The empty axle loads at 25° fix the moment at 35 × 6.200. The head centre then lies 2.896 ahead of the axle. I estimated a moving mass of 13 at the head to reproduce the second axle condition. At 45° with 45 on the unextended boom the model gives 87.14 / 30.86 against 87 / 31. This approximation moves the equivalent mass with the head on extension too.

At reach x ahead of the front axle the available moment is 217 − 13 × (x − 2.896). Dividing by x gives the load at which the calculated rear reaction reaches zero. The chart rating stays below that point in each row. The estimates ignore structural and hydraulic limits, dynamics and lateral stability.

| Row at 25° | D from tyre | x from axle | Stroke | Sheet rating | Calculated balance | Front / rear at rating |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 2.500 | 3.310 | 0.457 | 45 | 63.93 | 107.89 / 10.11 |
| 2 | 3.815 | 4.625 | 1.908 | 33 | 42.06 | 99.24 / 6.76 |
| 3 | 6.315 | 7.125 | 4.666 | 17 | 22.74 | 83.40 / 6.60 |

Rear kingpins are 245 mm inboard of the tyre centres. With an inner clearance of 1.20 and half the body width of 2.095 the nominal lock is atan(6.2 / 3.295) = 62.01°. The linkage reaches 71.12° and 52.95°. Both tie lengths and the balls on the steering arms agree at 25 positions. Both road wheels stay within 2° of the ideal rolling angles. Axles are rigid.

## Travel between pin centres

These are the model's design intervals, including 4 mm beyond each end. The rod and sleeve lengths must fit these intervals. None of the manufacturers supplied cylinder drawings.

| Truck | Short | Long | Stacker | Short | Long |
| --- | ---: | ---: | --- | ---: | ---: |
| Left and right lift | 2.681 | 5.080 | Left and right lift | 3.741 | 6.860 |
| Free lift | 1.411 | 2.528 | Head dampers | 1.618 | 2.068 |
| Left and right reach | 0.823 | 1.408 | Telescope | 8.486 | 15.994 |
| Shift | 0.180 | 0.288 | Frame shift | 1.316 | 2.924 |
| Tilt | 0.165 | 0.182 | Both spreader beams | 3.922 | 6.997 |
| | | | Cab | 0.906 | 1.464 |
| | | | Both cover stays | 0.632 | 1.075 |

Run `python3 tools/reach_sweep.py` to check the Full rigid parts. It evaluates every pair of controls over a 25 × 25 grid including the door. It takes the parts on each pair of joints, holds one group fixed and brings the other through all the distinct relative positions. It applies the same detailed candidate and mesh overlap checks as the project checker. Equal relative transforms count once, rounded to eight decimal places. The test uses the original matrix.

The first stacker sweep reported 35 combinations of joint and part names. Turning the 40 ft frame brought its corners through the cab. At a steep angle a corner could cross the box of the boom. A low frame could strike the front tyres. The rotator now stops at the available clearance. Its radius depends on the frame length and shift. The wheel, cab and boom clearances depend on the head position, cab travel, boom angle and the depth of the load. This is a conservative animation stop inferred from geometry. A separate test checks that the frame can still turn through its full range in free space.

| Stock machine | Positions checked | Remaining reported pairs |
| --- | ---: | ---: |
| Truck | 13,125 | 0 |
| Stacker with door | 28,125 | 0 |

A direct solid check picked up contact below the general checker's reporting threshold. At 4° tilt the top bar swung back into the cheeks. On a custom 1.14 m chassis the tilt cylinder also cut through a cheek. The front edges and bars now sit 17 mm farther back. The roller centres stay fixed. The foot of the cylinder moves inward on narrow masts, leaving at least 3 mm to the cheek. The revised cheeks passed 36 combinations of four widths (1.12, 1.14, 1.23 and 1.27 m), three shifts (−50, 0 and 50 mm) and three tilt angles (−2°, 0° and 4°). The two carriage rams and two drum hoses appear with their brackets at Full only.

Rams and flexible lines change shape. Separate pair tests follow the actual cylinder lengths, chain paths, guide travel, gate order, reel payout, cover symmetry and frame attitude. The complete Full checker also sampled four truck and six stacker poses, including both steering locks, openings at 50 and 100 percent, lift with reach, tilt and shift, and maximum boom with the long frame. It found no reported clashes. No exceptions were added. The grid does not run the complete checker on every flexible part, prove every routing, or cover every accessory combination. Small contacts and parts welded to a common moving group still need the visual check.

## Cost to make one machine

Blender 5.2.3 Python, same starting designs before and after the two changes. Triangles and process seconds, one pass from light to near to close to Full. Other jobs shared the computer. These times vary with the geometry cache and machine load. The earlier Full request reused Close. Far is the skin reduced from Near with a limit of 300.

| Machine | Level | Before | After | Seconds before / after |
| --- | --- | ---: | ---: | ---: |
| Truck | Far | 228 | 228 | no separate timing |
| | Light | 2,614 | 2,610 | 0.69 / 0.30 |
| | Near | 44,824 | 45,600 | 43.91 / 29.71 |
| | Close | 123,806 | 130,458 | 77.75 / 48.61 |
| | Full | 123,806 | 203,758 | 0.74 / 30.95 |
| Stacker | Far | 280 | 280 | no separate timing |
| | Light | 3,874 | 3,910 | 0.34 / 0.33 |
| | Near | 37,258 | 39,446 | 1.81 / 1.20 |
| | Close | 166,590 | 172,670 | 3.97 / 3.22 |
| | Full | 166,590 | 253,134 | 4.56 / 3.70 |
