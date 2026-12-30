# 1024b · Platforms on pontoons — follow the wire

## What cannot work, starting at the great cranes

**The hoists have no continuous purchase.** [Opened model] On either 7,000 t crane follow `CRANE WIRE` from the drum at x = 0.42R in `fresing_render/core/boats/ship_parts/offshore_crane.py` (O below, lines 336–342, 479–527). All four leads stop on top at 80% of boom length. All the falls start independently below. The third drum at 0.68R has no outgoing wire. The lower wheels get two straight legs each, both back to the same upper lane, no wrap, advance to the next wheel or secured end.

[Worked out] With lift 7000 (R = 10.6 m, k = 1), the open jump at the main station is **7,450 mm along the boom normal** (depth 5.75 + 0.50 + 1.20 m, lead end to upper axle plane before lateral offsets). There is no continuation to 92.5% or the nose. Count the hanging legs in Close-up and Normal, per crane — 14 + 14 main, 8 auxiliary and 4 tip. At Normal O:485 draws only four upper wheels above seven lower ones on each main. Changing the elevation or turning the complete assembly cannot reconnect these paths.

Scope — detached `claude/keen-cerf-d10wkl` at `682522201`, after both 0890c reports and all 45 entries in `tasks/0890_page/c/differences.json`. Findings only. Dimensions for a picture, never a rigging plan.

### What breaks on lifting and turning [opened model + worked out]

Repeat on the three standard lengths, in the crane's local frame (+x along the boom at rest, z above main deck). S = `semi_deck.py`, D = `drill_deck.py`, H = `semi_hull.py`, same folder as O. Numbers below are geometry from the parts and their declared `Move` limits (`boats/model.py:8`). Distinguish **building a fresh pose** (plan recomputes vertical drops) from **moving the built nodes** (rigid rotation). No test run or assumption about a future panel.

- **Great cranes, both hands.** O:513–527, 563–564. Raise only `crane_boom`. All 20 stay legs at Close-up (six at Normal) and four short feed spans stay with `crane_slew`. Wheels, long leads, falls, hooks and even the suspended module (O:61–75) rotate with the boom. A hook tilts with its head. One drum line parts at the heel and the entire luffing purchase stays behind. The tabulated gaps apply to each corresponding end.
- **Every post crane.** S:39–117. Six stays start over the A-frame and stop at 93%, all on slew. No matching moving block or pendant sockets, no visible drum leads. Both hooks reuse O:479,509's method. Count 6 legs at 90% and 4 at the nose. No drive from inside the solid house to either bank. The inboard bank hangs below the chords without cheeks to the boom. Its axle is 350k mm below the boom underside, where k = (lift/70)^0.4. No separate tugger line is modelled on either crane type.
- **Continuous travel.** A point at lever radius r left on the wrong node misses its mate by 2r sin(|change|/2). A block hung a distance h under its axle shifts h sin(change) horizontally relative to plumb. Both grow monotonically away from the build angle in these intervals. A common slew preserves the errors for every bearing through the outward half turn, including reversed posts (`heads = −1`). The table gives end-to-intended-end offsets in metres, not penetration into steel.

|Ship, station and build angle|At intermediate angles|At limits|
|---|---|---|
|201.6, both great, 135.072 boom, rest 11.021°, upper stay at .765, r ≈ 103.47|19.80 at 22°, 60.47 at 45°|0 in rest, **117.18** at 80°. Heel (.085, height 2.85) **13.40**, main block 4.20 out of plumb|
|201.6, forward post, 44 boom, 62°|12.10 at 45°|39.68 at 4°, 12.80 at 80°|
|112 drill, both posts, 25 boom, horizontal|17.80 at 45°|0 at rest, 29.90 at 80°|
|106 living, both posts, 24 boom, 62°|6.60 at 45°|21.65 at 4°, 6.99 at 80°|

For a raised great crane built at angle a, apply the same chord over 22°–80° (O:563–564). This also catches the reverse trip. Slew alone carries the leads with the drums, but **do not slew in the saddle**. O:204–229, 419–428. At the .66 lower outboard chord of the port crane at rest, slew +1°. Its centre is now 483 mm forward of tower centre, y = 7,277 mm, 543 mm above the pad level. The solid side plate spans x ±2,900, y 6,648–7,788, z −2,400 to +3,550 mm relative to that level. Centreline **511 mm inside** the outer face, before adding the chord radius. Mirror for starboard. Lift clear before allowing turn, return aligned before lowering.

### Additional fixed faults [opened model + worked out]

|Trace and repeat|What the sections show, mm|
|---|---|
|O:485–491, 507–510, main pair at 7000|Centres ±2,315, wheel half spread 2,457. Each bank reaches 142 across the middle. Both inner cheek plates sit **inside the opposite bank**. The first opposite lower wheel centred at 142 and its neighbour's inner plate centred at 412 are distinct. The apparent crossing is a reversed order of plates, not proof their flat faces touch.|
|O:524–527, look down on boom from .74 to .80|Four leads become just two. Both +y lanes finish at +2,544 and both −y lanes at −2,544. **110 diameter fully coincident** over 8,104 axial length. At .40, landing underside at half depth +520, rope centre +500 with radius 55 (O:468–471), nominal 35 intrusion near midspan.|
|O:253–257,340–341,414,526, second drum|Build at 7000. Coil top 1,485 + 1,080 = 2,565 above floor. Feed starts at 2,600, centre 35 above coil, radius 55. The 20 overlap hides a radial start. No tangent roll-off.|
|O:160–175,269, slewing ring|36 visible radial rollers. Each axle runs from .96R to 1.03R through the .99R solid ring, **318** of axial run nominally buried. At z = H + 620, radius 420 leaves **200 below, 260 above** to the flange and bed. No races there for the exposed tread. This is separate from round 2's known simplified motors.|
|D:116,152–157, 206–211, full/half and empty stands|12 drill legs in six planes on seven crown and **five** travelling wheels. At x = ±220 the nearest lower wheel centre is 220 away along the shaft. Less 50 half face and 22 wire radius leaves **148 air**. At x = ±660 the nearest upper wheel at ±733 misses by 73 centre to centre. No fast line to the drum or deadline to the floor. Moving the block between .30 and .62 tower height cannot cure the lane mismatch.|
|D:154,165,186–193,207–209, pipe down|Bottom of travelling case z = zb +250, drive top zb −100, **350 air** with no link. Pipe starts 200 above floor, 20 inside solid table cap. Riser/diverter stop 400 below floor top. **600 axial break** across a solid 350 floor and table. The moonpool through the deck box itself is open as reported.|
|D:190–193, 9.5 m floor|Each of six tension lines finishes on the axis **240 inside** a closed cylinder, 600 below its top. No wheel, rod end or dead end. Both small lines at radius 516 plus 70 lie inside each solid float of radius 600, outer surfaces buried about **14** radially.|
|S:238–286, 106 living, bridge out, reach 32|Outer ends at 20,000, inner starts 17,000. Overlap = 3,000 − slide, through −7,500…+7,500. Zero at +3,000, **4,500 gap** at maximum, for every turn and pitch. In stowed build fixed 19,840, inner starts 7,680, slide 0…9,160 leaves 3,000 minimum.|
|Same hinge, both rams and upper wires|Rams and stays belong to turn, bridge to lift. Use the same chord with radii √(5.2² + .05²) and √((.72 fixed)² + 2.45²) m. Out at −10° change misses by **906 / 2,546** respectively, zero at build, **1,806 / 5,073** at +20°. Stowed +20° gives **1,806 / 5,033**. Slide cannot fix either attachment.|
|H:298–302,402–417, any fitted corner|Follow the last point of `ANCHOR WIRE` relative to `ANCHOR SHEAVE`. It is 550 out and 600 above centre. √(550² + 600²) − 620 wheel − 75 wire = **119 minimum air to that wheel**. This checks wheel contact separately from the reported rack/end fix. At the top the port is a dark plate. No inboard continuation to a winding drum.|

These are local sections and kinematic bounds, not a clearance certificate for every load, rail or hull choice. The two great cranes and the five standard post positions above cover both hands and every crane design in the three layouts. The spare block on deck (S:179) is stored gear.
