# 1019p – Under the truck

**Second AI · 30 December 2026 · Findings only.** The 4×2 tractor, 8×4 site truck and electric tractor all have connections that fail at rest or during travel. Start with the space needed by the moving parts. On B all three tyres sampled at the first driven axle cross their guards by 40 mm of bump. On A the fan already cuts hoses on the tractor and site truck. A route can also appear joined and still be open. The pipe to the low exhaust box misses the free end by 209 mm.

|For the build|Where to find the evidence|
|---|---|
|Choose the work|[21 faults by visibility and effort](#build-priorities) · [missing circuits in viewing order](#where-to-look-first) · [limits of the reading](#evidence-and-limits)|
|Trace one run|[1,081 pipe, wire and related component rows](#pipe-hose-wiring-and-arm-measurements) · [rods and spring units](#rods-and-spring-units-at-rest) · [earlier mounts](#earlier-axle-and-frame-connections) · [treatment unit](#side-connections-that-look-finished)|
|Check clearance|[Fan and frame crossings](#actual-crossings-before-anything-turns) · [tyres at 30, 40, 50 and full bump](#tyre-clearance-under-bump) · [20 dimensions against sheets](#twenty-largest-dimensional-differences)|
|Follow power|[Shaft ends and slide](#shaft-ends-and-plunge) · [15 axle sets](#all-b-axle-sets) · [ratios and signs](#drive-direction-and-belt-contact) · [belts](#belts)|
|Follow movement|[Springs and load](#suspension-from-empty-to-loaded) · [steering and brakes](#steering-and-braking-on-the-road) · [steering angles by axle set](#steering-across-the-axle-sets) · [tilt](#cab-tilt-and-hose-length) · [cab supports](#cab-supports-and-other-frame-connections)|

A, B and M are separate revisions. The 1,081 rows include repeated sides, cylinders and installations, not 1,081 distinct faults. Within a section, search for the filename stem, space and line number. For example, `cooling 73#1` is the expansion hose. Findings below give the actual support or the first missing connection. Proposed onward destinations need a matching port before a distance can be treated as a fit.

## Electric drive – the frame motor fits E, misses H

**Correction after measuring placed parts.** The motor is lowered by 115 mm at the very end of drawing it. The earlier reading missed this transform. Follow the orange pair to x = −620, y = 285 mm. On E the power and motor ends both land at z = 940.2 and 905.2, **0 and 0 mm** apart. On H the fuel cell leads land at 850.2 and 815.2. Both miss their corresponding motor leads by **90 mm**. Even the nearest cross-pair misses by 55 mm. The cable radius is only 13.5 mm. There is no jumper. No polarity markings establish which is positive. The separate battery pack feeds still stop by the rails.

**Opened** [placement, lines 214–221](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/truck_drive.py#L214-L221) · [motor 18, 86–94, 106–108, power unit 164–166, fuel cell 214](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/electric.py#L86-L89).

The axle version has a second fault. Selecting `electric_axle` keeps the 235 mm radius fan but **drops both radiators and their hoses**. The axle motor return at line 219 skips the cooler at 234–237. Compare [engine choices 22–24](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/engines.py#L22-L24) and [fan 131–139](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/electric.py#L131-L139). The power unit still needs heat rejection.

## Reading key

Opened in detached checkout M = main `497ed1621`, with A = 0896a `7e86ea74f` and B = 0896b `45445612d` read separately. No merge or test run. Dimensions below in mm. Forward +x, left +y, up +z. File names relative to `fresing_render/core/vehicles/`. [Drive notes](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/tasks/0896/DRIVE-API.md) · [Axle notes](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/tasks/0896/AXLE-API.md).

## Where to look first

**Opened and worked out** from A `truck_drive.py` 144–166, 197–238 and the placed pieces. Choose a truck design with `engine_seen=whole`, Close-up, otherwise defaults except as listed. The numbers are from the geometry before reducing triangles. Heights are road to frame top. B's axle alternatives are separate readings. Do not count the two sets of shafts as a fault in one assembled truck.

|Key|Design and choices|Result|
|---|---|---|
|T|long_round, 4x2|tractor, wheelbase 3500, height 1015.2, six_13, auto_12, two tanks and a battery|
|S|site, 8x4|tipper, 5100, height 1046, six_13, auto_12_retarder, pump, battery, toolbox and tank|
|E|electric|tractor, 3650, height 1015.2, electric + motor, traction packs both sides|
|X|E with electric_axle|same wheelbase, motors at x −3650|
|H|long_round, sides empty, hydrogen behind|fuel_cell + motor|
|G|long_round, gas on both sides|gas_13 + auto_12|
|V|long_square, v8_16, stack behind|auto_12|
|O|long_round, old_12, manual, intake behind|six pump lines, raised intake|
|5|long_round, four_5, tank and adblue left, silencer right|automatic|
|9, 11, 16|long_round, six_9 + automatic, six_11 + auto_12_retarder or six_16 + auto_12, silencer right|three more exhaust runs|
|P|site, 6x6, pump, auto_12_retarder|six_11 and transfer|

**Missing routes in likely order of visibility** (order is a guess for a view under the frame or with the cab raised). Locations are opened. The functional paths are engineering deductions for these generic trucks. Branches and exact port positions depend on the supplier.

1. **Orange pair and cooling.** Pack outlets → protection/contactors and DC distribution → traction inverter → three phases per motor. Charge inlet → charger/DC bus as applicable. X needs flexible DC and coolant runs over the moving axle. H needs isolated hydrogen supply from rack via regulator and shut-offs to stack, stack DC/DC and buffer battery. E/H show local leads. Only E completes the pair above. A `drivelines/electric.py` 83–93, 150–167, 202–214, 245–260, M `chassis/on_frame.py` 163–164.
2. **Large black ducts and exhaust.** T and S both return no exhaust run. The right item is a tank and there is no stack. A 197–210 only accepts a stack or the first right item. Even a box farther back is ignored. Route manifold → turbine → flex → emissions box (oxidation catalyst, particulate filter, dosing/mixer, SCR as fitted) → low outlet or stack. A stack already has a silencer, but there is no separate treatment route or identified dosing point. Filter/snorkel → compressor inlet is missing even with O's snorkel. M `chassis/behind_cab.py` 35–45, 66–85.
3. **Radiator and charge air.** A `drivelines/cooling.py` 39–43, 69–95 has both water legs and both charge legs for a whole diesel. Follow the actual joins below. Keep pump inlet from radiator bottom and thermostat outlet to top, vent/fill to expansion tank, hot compressor discharge to cooler and cold return to engine. Under a closed cab the upper circuit is suppressed by design. A/C has one stub, no compressor–condenser–dryer–expansion valve–evaporator–return loop. The A/C dryer cannot serve the brakes.
4. **Brake air and ABS.** Compressor → discharge cooler/dryer and protection valves → separate reservoirs → treadle/EBS control and axle modulators → flexible runs to each chamber. Add spring brake release/park circuit, trailer supply and control where fitted, wheel speed pickups to controller, branches for air springs, locks and gear actuation. M `chassis/rails.py` 157–187 draws eight straight lines, rear valves and tanks with drains. B `chassis/axle.py` 128–129 leaves both wheel hoses on the body. The valve drop ends at (−20,220,−360) relative to rear axle x and frame top. The hose tails at (−220,±360,−200) miss it by **292 and 634 mm** [worked out by Euclidean distance, rounded]. No front drop in this rail bundle.
5. **Working hydraulics and steering.** S needs reservoir → suction → PTO pump → valve → tipping ram and filtered return, with relief and lowering path. Steering reservoir → pump → box or rack → return, column with sliding joint, link to second steering axle or its own actuator. The auxiliary front hydraulic drive needs pressure, return and case drains with steering loops. A `drivelines/gears.py` 246–247, B `chassis/driven.py` 185–204, `axle.py` 133–152.
6. **Fuel and dosing.** Pickup → water separator/filter → lift and high-pressure stages → rail → injectors, leak-off/return to tank. Gas bottles need isolation and pressure reduction before the gas rail. Urea tank → heated pump/filter → dosing valve, purge/return as fitted. The loose treatment exhibit in A `drivelines/cooling.py` 114–124 is separate from the truck's M `chassis/on_frame.py` 76–77, 142, 196–218, 315.
7. **Low voltage.** Battery positive via isolation/distribution to starter, alternator B+ and fused consumers, battery negative to frame and engine bond. Include start control, engine/gearbox data and sensors, lamps, trailer sockets and cab connections. The five cab loops stop at clips. Tilt ram also needs pump, valve and hoses. M `chassis/on_frame.py` 114, `at_rear.py` 28, `cab_kit.py` 1464–1473.

## Actual crossings, before anything turns

**Worked out.** On A, take each piece's Close-up parts in place (`module.make`, `modular.placed`), compare the two named meshes with triangle trees (`BVHTree.FromPolygons`, all triangles, `overlap`, zero added clearance). Numbers below are intersecting triangle pairs against an individual part, not penetration depths or a count of blades. A contact at rest is enough to reject fan clearance. No rotating sweep assumed.

|A drivelines/cooling.py line|Contact with a fan blade at rest|Other crossing|
|---|---|---|
|73 expansion tank|T 24, S 40, G 24, V 14, O 34, 11 and P 4 and 30, 16 40|The branch stops short of the hot hose too|
|83 top water|O 16, 16 52|Check the swept disc after changing the route|
|86 bottom water|T 6, S 6, G 6, V 10|Shroud ring on **every** combustion example, including 5 and 9|
|93 right charge pipe|V 16|Ring on T, S, G, V, 16. V's left pipe, right first sleeve and vee.py 167 also cross the ring|
|80 both electric water hoses|None found at rest|E and H cross ring with both hoses. H electric.py 202 crosses it too|

A `chassis/rails.py` 109 (M 167), all eight straight runs cut a cross member in T, S and E. Lines 2, 3, 5–8 also cross a transverse tube. At T's left front wheel A `chassis/axle.py` 135, 136 and 329 have **6, 22 and 34** triangle pairs respectively against the rail for brake, sensor and first steering hose. Both sides and the rear show rail crossings too. Look for an actual hole or bulkhead fitting before allowing such a crossing. P reproduces the already documented A sump/front housing interference (140 pairs). B changes the ride height and housing. P alone cannot prove clearance after combining them.

## Cab tilt and hose length

**Opened** M `cab_kit.py` 881–937, 980–1006, 1430–1473. There is no separate `cab_springs` file at M. This is the link model behind the cab. **Worked out** with `cab_kit.cab`, first size, Close-up, no nod/lean/lift. The hinge turns about +y. For each link, rotate the head about the pivot as in `posed`. Sum the line through the five points with the same five spline steps per interval as `kit.tube`. Each cell lists rest / half / full length. The two clip centres in x and z are offset from the line ends by 10 mm along x at the frame and 10 mm vertically at the cab. Each endpoint lies **inside** its 30 mm thick clip, 5 mm from its nearest face in those directions, also after tilt. The clips have no onward connections.

|M cab_kit.py 1466–69, frame y → floor y|long_round 60°|site 55°|electric 45°|Likely real path (guess, no service IDs)|Result|
|---|---|---|---|---|---|
|Black Ø34, 100 → 120|582 / 1369 / 2285|578 / 1140 / 1821|582 / 988 / 1500|frame harness → cab bulkhead|stretches|
|Black Ø26, 145 → 165|609 / 1375 / 2286|605 / 1149 / 1823|609 / 1000 / 1504|heater supply → cab|stretches|
|Dark Ø20, 180 → 200|636 / 1382 / 2287|633 / 1159 / 1825|636 / 1013 / 1508|heater return → chassis|stretches|
|Red Ø18, 210 → 230|665 / 1389 / 2288|661 / 1169 / 1828|665 / 1028 / 1513|air supply → cab valve|stretches|
|Yellow Ø18, 235 → 255|694 / 1397 / 2290|690 / 1181 / 1830|694 / 1043 / 1518|control line → frame|stretches|

**Worked out.** At long_round's 60° tilt the first hose would need another **1703 mm**. The sag point simply follows half the displacement. A real loom needs a fixed developed length, clamps near the hinge and room for the bend. The cylinder eyes follow their declared points (0/0 by construction). See the separate support measurements below for the missing mounts. Pin spacing goes **605 → 1112**, site **602 → 984**, electric **605 → 892**. A fixed barrel at 62% of rest length is only 375 mm on long_round, yet stroke is 507 mm. The chrome part grows. Show a suitable telescopic ram or move the mounts. Its hydraulic lines are missing.

Both rear locks release on any tilt. Above 5% tilt all spring links and rear dampers revert to rest. At exactly 5% on long_round, rear spring length is 376 and rear damper 587, then they snap to 265 and 470. The front spring goes 329 → 305 at the same threshold. Front damper stays connected and grows **396 → 998** over full tilt. Keep suspension on its cradle and release the cab at the locks. For ordinary heave the vertical springs follow both anchors, e.g. long_round rear 265 becomes 245–315 over −20/+50. The 3D cab link function and the separate workshop picture are different paths. A `tools/driveline_sheet.py` 45–56 rotates selected pieces as a whole about a different pivot.

## Steering and braking on the road

**Worked out** on B with the same axle positions as T/S/E. Here E is explicitly 4×2 with wheelbase 3650. The separate B electric 6×2 with a tag in the rod table has a turning line at −4335 and gives 25.31° / 21.81° at the front on that curve. Reproduce from `truck_space.py` 718–729 axle centres and tyre radii, `truck_rig.py` 14–46, 62–71 points and parts, `core/vehicle_rig.py` 153–244, 463–486, 758–778, 801–836. Set a left curve of 0.1/m at the turning line, then use `steer_of`, `wheel_turn`, `plan`, `place` and `roll_step` for one metre. L/R = inside/outside. Error is distance between the same tie point carried once by its knuckle and once by the track rod. It should stay zero.

|Axle|Road headings L/R °|Wheel radians L/R per metre|Rod error L/R mm|
|---|---|---|---|
|T front|20.90 / 17.90|1.8971 / 2.2895|5.2 / 4.9|
|T driven|0 / 0|1.7954 / 2.1548|no rod|
|S first|32.26 / 28.10|1.9770 / 2.3221|6.5 / 6.2|
|S second|22.47 / 19.28|1.8059 / 2.1726|5.5 / 5.1|
|S third|0 / 0|1.6902 / 2.0286|no rod|
|S fourth|0 / 0|1.6902 / 2.0286|no rod|
|E front|21.71 / 18.62|1.9079 / 2.2988|5.4 / 5.0|
|E driven|0 / 0|1.7954 / 2.1548|no rod|
|long_round 6x2_steered tag, x −4370, turning line −3000|−8.52 / −7.19|1.7815 / 2.2059|3.1 / 3.0|

The different angles and reversed trailing steer make sense for rolling about one centre. The rig imposes them independently. A real fixed rod constrains the pair. The cross rod follows their midpoint and yaw only. S's two fixed rear axles each scrub sideways by 68.5 mm per metre in opposite senses (685 mm from turning line × 0.1/m). Wheel spin covers only the longitudinal component.

**Opened and worked out** B `chassis/axle.py` 133–152. The first drag link shares `track_rod`, the drop arm stays on the frame. Track the link datum (505,675,frame−385). It moves (+22,−76,0) on T, (+43,−116,0) on S and (+23,−79,0) on E while the drop arm moves zero. The second steer axle has no relay link. A real box swings the drop arm, its ball drives a separate drag link, then a knuckle and cross rod. Give the second axle a relay or separate controlled actuator. A driven steering joint must accommodate both steer and roll.

B `chassis/wheel.py` 258–265, `axle.py` 95–129 and `vehicle_rig.py` 547–593 give the disc the wheel's rotation, the caliper and chamber zero wheel spin and the correct carrier. There is no pressure, pad stroke or wheel lock response. The flexible lines are body parts. On a nominal 80 mm bump they still move **0** with the chamber. They also miss the steering sweep. A wheel speed lead belongs on a fixed pickup beside a rotating tone ring.

## Pipe, hose, wiring and arm measurements

**Opened → worked out.** One row per run, including repeated cylinders, sides and phases. Read the file stem, line and occurrence in drawing order, e.g. `inline 274#3` means A `drivelines/inline.py` line 274, third pipe. Engine, gear, electric, cooling and exhaust files are under `drivelines/`, frame and axle files under `chassis/`, fifth wheel under `bodies/`. F's cooling is `chassis/cooling.py`. Other tables cover shafts, belts, pinned rods and cab links. Fasteners, internal fins/core texture, tread, decorative strips and door furniture are outside the service runs.

The two xyz triples are **actual cap centres**, road coordinates rounded to mm, in drawing order, which can oppose flow. In `kit.py` 792–830 take the centre shared by each fan of cap triangles, after all part moves and reflections. For each end I measured the shortest 3D distance to a triangle of the named target family on that truck, excluding the line itself. These are **centre to skin**, not edge clearance. Minus means behind the nearest face by its normal, often inserted. Winding, an open bore or the back of a plate can reverse the sign. Use the magnitude for distance. A bore can give the radius even when coaxial. Surface distances to a curved line include its sides. A cable ending against the side of another cable is still open. Explicit centre matches in the text take precedence.

**Real paths are worked out** from the part functions. Where ports or service names are absent, matching to a particular loom, gallery, stud, return, rail line or control box is a **guess**. The named part is the nearest candidate in that family, sometimes the next visible component beyond a missing valve or connector. ∅ means that target is absent in the pieces measured, so no finite gap exists. A cap, hand grip or atmospheric outlet can end freely. Straight rail lines have no service identities. Distances to valves there give scale only.

**Result key.** Right = plausible local joint. Near = plausible overlap or fitting within 12 mm, still unproved. Air = end left loose on that route. Air? = suspected, over 12 mm to a proposed mate, inspect the fitting. Wrong = wrong neighbour or branch. Ring, blade, rail and cross member name intersections. Missing names the absent link. The 12 mm screen is a judgement for triage, never a manufacturing tolerance. A known missing connector can still leave a smaller gap marked air. See the crossing table even for a properly seated end. On the diesel examples each charge cooler sleeve at line 94 ends 54 mm outboard of the added tank boss centre in y, 11.5 beyond its nominal half-width before rounding. Its radius can overlap the corner. It needs a centred neck.

T, S, E include the chassis runs. The other A tables repeat the complete drive and fitted service boxes, leaving unchanged chassis patterns to those three. B shows its own axle alternatives. M shows the earlier rail engine and frame extras. These are independent snapshots. Within a table references to other runs use their line and occurrence.

### A · T · 4×2 tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 109#1 pipe|-950,402,955 → -4260,402,955|brake valve 2208 → brake valve 981|header → valve or harness → loads|cross member, open|
|rails 109#2 pipe|-950,402,937 → -4260,402,937|brake valve 2207 → brake valve 980|header → valve or harness → loads|cross member, open|
|rails 109#3 pipe|-950,402,919 → -4260,402,919|brake valve 2207 → brake valve 979|header → valve or harness → loads|cross member, open|
|rails 109#4 pipe|-950,387,946 → -4260,387,946|brake valve 2207 → brake valve 979|header → valve or harness → loads|cross member, open|
|rails 109#5 pipe|-950,385,923 → -4260,385,923|brake valve 2206 → brake valve 978|header → valve or harness → loads|cross member, open|
|rails 109#6 pipe|-950,-398,945 → -4260,-398,945|brake valve 2301 → brake valve 1173|header → valve or harness → loads|cross member, open|
|rails 109#7 pipe|-950,-402,915 → -4260,-402,915|brake valve 2301 → brake valve 1174|header → valve or harness → loads|cross member, open|
|rails 109#8 pipe|-950,-383,921 → -4260,-383,921|brake valve 2296 → brake valve 1164|header → valve or harness → loads|cross member, open|
|rails 115#1 brake hose|-3220,240,845 → -3520,220,655|brake valve 0 → axle 135#3 178|valve to paired brake feeds|air|
|inline 252#1 charge air pipe|426,259,1307 → 582,271,1495|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-436,224,1348 → 416,224,1392|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|404,224,1404 → 377,178,1386|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|249,224,1396 → 222,178,1378|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|95,224,1387 → 68,178,1370|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-60,224,1379 → -87,178,1362|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-215,224,1371 → -242,178,1354|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-370,224,1363 → -397,178,1346|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|432,190,1458 → -431,259,1162|plug 41 → control unit 505|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-272,209,1019 → 393,209,933|filter head 83 → fuel pump 806|filter to pump|wrong|
|inline 330#1 water pipe|-260,240,784 → 534,178,931|water gallery 309 → water pump 243|block waterway to pump|air|
|inline 316#1 compressor pipe|-340,264,1178 → -586,299,902|compressor head 3 → air tank 1321|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-227,274,929 → -314,224,666|steering pump −48 → steering gear 739|pump to steering gear|air|
|inline 348#1 loom|245,271,842 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|242,271,893 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|240,271,945 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|284,221,1208 → -245,271,1261|inline 348#1 −7 → inline 277#1 181|loom junction to injector harness|air|
|inline 350#1 loom|255,212,1182 → -196,217,1088|inline 348#1 23 → plug 302|ECU loom to side sensors|air|
|inline 352#1 loom|298,223,928 → 571,191,793|control unit 43 → alternator post 230|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-86,260,998 → -198,230,1223|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-404,249,1246 → -414,224,1377|fuel pump 5 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-415,-250,1245 → 406,-250,1288|inline 384#6 8 → inline 384#1 8|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|382,-180,1297 → 362,-250,1286|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|227,-180,1289 → 208,-250,1278|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|72,-180,1281 → 53,-250,1270|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-83,-180,1273 → -62,-250,1264|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-237,-180,1264 → -217,-250,1255|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-392,-180,1256 → -372,-250,1247|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|2,-391,1209 → 28,-261,1372|turbo bearing 0 → cylinder head 78|bearing to oil gallery|air|
|_draw 415#1 oil pipe|8,-391,1103 → 25,-261,858|turbo bearing −3 → engine block 67|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-7,-526,1269 → -129,-512,1215|wastegate 0 → turbo turbine 28|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-17,-250,1266 → -102,-311,1071|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-181,-391,1145 → -535,-560,885|turbo turbine 44 (bore) → exhaust bellows −60|turbine bore to flex|right|
|inline 409#1 air intake pipe|200,-391,1165 → 287,-371,1420|turbo compressor 61 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|98,-435,1261 → 591,-437,1372|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-337,-192,1105 → 575,-188,1103|water gallery 336 → inline 471#1 4|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-252,853 → 482,-184,958|starter solenoid 35 → plug 491|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-297,893 → 424,-232,925|starter post 43 → alternator post 464|starter to charging stud|air|
|inline 422#1 loom|-395,-196,1067 → 374,-192,1108|control unit 604 → plug 478|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-439,-268,965 → 199,-199,1013|inline 382#1 248 → intake manifold 484|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|60,-232,616 → 44,-230,1105|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-268,938 → -217,-242,741|starter post 0 → on_frame 114#1 2342|starter to battery feed|air|
|inline 438#1 breather hose|455,-225,1089 → 398,-164,1409|oil separator −3 → valve cover −13|separator to top cover|right|
|inline 471#1 water pipe|593,-165,1129 → 699,-285,1025|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-794,-55,945 → -1222,-170,809|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-794,55,945 → -983,196,833|plug 0 → plug 0|controller to side plug|right|
|cooling 65#1 air conditioning pipe|1070,255,1283 → 742,350,1485|condenser −2 → cooling compressor 357|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1565 → 663,-217,1438|water tank −10 → cooling 83#1 43|header to hot branch|air + blade|
|cooling 83#1 water hose|613,-157,1418 → 900,-310,1415|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|699,-285,1025 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring + blade|
|cooling 92#1 charge air hose|567,271,1495 → 632,271,1495|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|627,271,1495 → 960,390,1367|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1367 → 990,384,1367|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|576,-437,1372 → 641,-437,1372|inline 410#1 −15 → cooling 93#2 −4|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|636,-437,1372 → 960,-390,1367|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|ring|
|cooling 94#2 charge air hose|940,-390,1367 → 990,-384,1367|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|at_rear 28#1 lamp cable|-4390,800,700 → -4370,385,895|rear lamp housing 42 → rails 109#5 111|rear light to chassis loom|air|
|at_rear 28#2 lamp cable|-4390,-800,700 → -4370,-385,895|rear lamp housing 42 → rails 109#7 111|rear light to chassis loom|air|
|axle 121#1 steering arm|-30,891,410 → -200,810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#1 brake hose|-115,730,641 → -220,360,815|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#1 sensor cable|-40,825,465 → -130,360,775|hub carrier 5 → rails 109#3 832|hub pickup to ABS loom|through rail|
|axle 121#2 steering arm|-30,-891,410 → -200,-810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#2 brake hose|-115,-730,641 → -220,-360,815|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#2 sensor cable|-40,-825,465 → -130,-360,775|hub carrier 5 → rails 109#7 831|hub pickup to ABS loom|through rail|
|axle 329#1 steering hose|600,485,915 → 0,300,915|steering gear 22 → inline 319#1 205|box to steering circuit|through rail|
|axle 329#2 steering hose|600,525,915 → -50,300,875|steering gear 20 → steering pump 129|box return to reservoir|through rail|
|axle 201#1 stabiliser|-60,-520,475 → -60,520,475|front axle 41 → front axle 41|axle clamp to axle clamp via links|air?|
|axle 135#3 brake hose|-3615,768,641 → -3720,360,815|brake cylinder 1 → brake valve 437|chamber to valve|through rail|
|axle 136#3 sensor cable|-3540,862,465 → -3630,360,775|hub carrier −36 → rails 109#5 139|hub pickup to ABS loom|through rail|
|axle 135#4 brake hose|-3615,-768,641 → -3720,-360,815|brake cylinder 1 → brake valve 747|chamber to valve|through rail|
|axle 136#4 sensor cable|-3540,-862,465 → -3630,-360,775|hub carrier −36 → rails 109#7 137|hub pickup to ABS loom|through rail|
|axle 201#2 stabiliser|-3560,-535,475 → -3560,535,475|axle housing −11 → axle housing −11|axle clamp to axle clamp via links|near|
|guards 53#1 mudguard stay|-3184,425,825 → -3184,1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#2 mudguard stay|-3816,425,825 → -3816,1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#3 mudguard stay|-3184,-425,825 → -3184,-1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#4 mudguard stay|-3816,-425,825 → -3816,-1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1719|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → inline 270#1 1607|tank return to spill circuit|air|
|on_frame 32#2 tank cap chain|-1242,-994,973 → -1317,-974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#2 fuel hose|-1724,-760,957 → -1836,-440,915|level sender −2 → filter head 1755|pickup to filtration|air|
|on_frame 77#2 fuel hose|-1748,-760,957 → -1896,-440,895|level sender −2 → inline 270#1 1659|tank return to spill circuit|air|
|on_frame 114#1 battery cable|-2559,-580,675 → -2619,-450,855|battery box −15 → starter post 2321|battery to starter|air|
|on_frame 114#2 battery cable|-2619,-580,675 → -2699,-450,835|battery box −15 → engine block 2242|negative to earth via frame|missing bond|

### A · S · 8×4 site tipper

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 109#1 pipe|-950,402,986 → -7070,402,986|brake valve 3806 → brake valve 822|header → valve or harness → loads|cross member, open|
|rails 109#2 pipe|-950,402,968 → -7070,402,968|brake valve 3806 → brake valve 820|header → valve or harness → loads|cross member, open|
|rails 109#3 pipe|-950,402,950 → -7070,402,950|brake valve 3806 → brake valve 819|header → valve or harness → loads|cross member, open|
|rails 109#4 pipe|-950,387,977 → -7070,387,977|brake valve 3806 → brake valve 820|header → valve or harness → loads|cross member, open|
|rails 109#5 pipe|-950,385,954 → -7070,385,954|brake valve 3806 → brake valve 818|header → valve or harness → loads|cross member, open|
|rails 109#6 pipe|-950,-398,976 → -7070,-398,976|brake valve 3861 → brake valve 1043|header → valve or harness → loads|cross member, open|
|rails 109#7 pipe|-950,-402,946 → -7070,-402,946|brake valve 3861 → brake valve 1044|header → valve or harness → loads|cross member, open|
|rails 109#8 pipe|-950,-383,952 → -7070,-383,952|brake valve 3858 → brake valve 1033|header → valve or harness → loads|cross member, open|
|rails 115#1 brake hose|-4820,240,876 → -5120,220,686|brake valve 0 → axle 135#5 178|valve to paired brake feeds|air|
|rails 115#2 brake hose|-6190,240,876 → -6490,220,686|brake valve 0 → axle 135#7 178|valve to paired brake feeds|air|
|inline 252#1 charge air pipe|506,259,1337 → 662,271,1526|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-356,224,1378 → 496,224,1423|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|484,224,1434 → 457,178,1417|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|329,224,1426 → 302,178,1409|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|175,224,1418 → 148,178,1401|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|20,224,1410 → -7,178,1393|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-135,224,1402 → -162,178,1385|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-290,224,1394 → -317,178,1376|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|512,190,1489 → -351,259,1192|plug 41 → control unit 505|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-192,209,1050 → 473,209,964|filter head 83 → fuel pump 806|filter to pump|wrong|
|inline 330#1 water pipe|-180,240,815 → 614,178,962|water gallery 309 → water pump 243|block waterway to pump|air|
|inline 316#1 compressor pipe|-260,264,1209 → -506,299,933|compressor head 3 → air tank 2989|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-147,274,959 → -234,224,697|steering pump −48 → steering gear 665|pump to steering gear|air|
|inline 348#1 loom|325,271,872 → 365,219,1249|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|322,271,924 → 365,219,1249|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|320,271,976 → 365,219,1249|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|364,221,1239 → -165,271,1291|inline 348#1 −7 → inline 277#1 181|loom junction to injector harness|air|
|inline 350#1 loom|335,212,1212 → -116,217,1119|inline 348#1 23 → plug 302|ECU loom to side sensors|air|
|inline 352#1 loom|378,223,959 → 651,191,823|control unit 43 → alternator post 230|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-6,260,1029 → -118,230,1254|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-324,249,1276 → -334,224,1408|fuel pump 5 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-335,-250,1276 → 486,-250,1319|inline 384#6 8 → inline 384#1 8|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|462,-180,1328 → 442,-250,1317|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|307,-180,1320 → 288,-250,1308|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|152,-180,1311 → 133,-250,1300|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-3,-180,1303 → 18,-250,1294|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-157,-180,1295 → -137,-250,1286|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-312,-180,1287 → -292,-250,1278|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|82,-391,1239 → 108,-261,1403|turbo bearing 0 → cylinder head 78|bearing to oil gallery|air|
|_draw 415#1 oil pipe|88,-391,1134 → 105,-261,889|turbo bearing −3 → engine block 67|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|73,-526,1300 → -49,-512,1246|wastegate 0 → turbo turbine 28|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|63,-250,1297 → -22,-311,1102|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-101,-391,1176 → -455,-560,916|turbo turbine 44 (bore) → exhaust bellows −60|turbine bore to flex|right|
|inline 409#1 air intake pipe|280,-391,1196 → 367,-371,1451|turbo compressor 61 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|178,-435,1292 → 671,-437,1403|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-257,-192,1136 → 655,-188,1134|water gallery 336 → inline 471#1 4|water gallery to pump elbow|air?|
|inline 418#1 loom|-303,-252,883 → 562,-184,989|starter solenoid 35 → plug 491|starter control to engine harness|air|
|inline 419#1 starter cable|-205,-297,924 → 504,-232,956|starter post 43 → alternator post 464|starter to charging stud|air|
|inline 422#1 loom|-315,-196,1098 → 454,-192,1138|control unit 604 → plug 478|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-359,-268,996 → 279,-199,1044|inline 382#1 248 → intake manifold 484|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|140,-232,647 → 124,-230,1136|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-208,-268,969 → -137,-242,772|starter post 0 → on_frame 114#1 2755|starter to battery feed|air|
|inline 438#1 breather hose|535,-225,1120 → 478,-164,1440|oil separator −3 → valve cover −13|separator to top cover|right|
|inline 471#1 water pipe|673,-165,1160 → 779,-285,1055|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-714,-55,976 → -1142,-170,840|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-714,55,976 → -903,196,864|plug 0 → plug 0|controller to side plug|right|
|gears 144#1 water hose|-1145,215,789 → -584,315,879|retarder cooler −8 → radiator tank 1533|retarder to coolant circuit|air|
|gears 144#2 water hose|-1140,215,694 → -579,315,784|retarder cooler −8 → radiator tank 1528|retarder to coolant circuit|air|
|gears 246#1 hydraulic hose|-1356,-235,613 → -1719,-345,664|hydraulic pump −6 → hydraulic tank ∅|large suction to tank|missing tank|
|gears 247#1 hydraulic hose|-1411,-185,610 → -1719,-290,674|hydraulic pump −4 → tip valve ∅|pressure to tip valve|missing valve|
|cooling 65#1 air conditioning pipe|1127,255,1314 → 822,350,1516|condenser −2 → cooling compressor 357|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|937,-270,1596 → 743,-217,1468|water tank −10 → cooling 83#1 43|header to hot branch|air + blade|
|cooling 83#1 water hose|693,-157,1448 → 957,-310,1446|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|779,-285,1055 → 957,-310,856|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring + blade|
|cooling 92#1 charge air hose|647,271,1526 → 712,271,1526|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|707,271,1526 → 1017,390,1398|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|997,390,1398 → 1047,384,1398|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|656,-437,1403 → 721,-437,1403|inline 410#1 −15 → cooling 93#2 −4|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|716,-437,1403 → 1017,-390,1398|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|ring|
|cooling 94#2 charge air hose|997,-390,1398 → 1047,-384,1398|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|at_rear 28#1 lamp cable|-7200,800,700 → -7180,385,926|rear lamp housing 42 → rails 109#5 111|rear light to chassis loom|air|
|at_rear 28#2 lamp cable|-7200,-800,700 → -7180,-385,926|rear lamp housing 42 → rails 109#7 111|rear light to chassis loom|air|
|axle 121#1 steering arm|-30,891,441 → -200,810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#1 brake hose|-115,730,672 → -220,360,846|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#1 sensor cable|-40,825,496 → -130,360,806|hub carrier 5 → rails 109#3 832|hub pickup to ABS loom|through rail|
|axle 121#2 steering arm|-30,-891,441 → -200,-810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#2 brake hose|-115,-730,672 → -220,-360,846|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#2 sensor cable|-40,-825,496 → -130,-360,806|hub carrier 5 → rails 109#7 831|hub pickup to ABS loom|through rail|
|axle 329#1 steering hose|600,485,946 → 0,300,946|steering gear 22 → inline 319#1 125|box to steering circuit|through rail|
|axle 329#2 steering hose|600,525,946 → -50,300,906|steering gear 20 → steering pump 52|box return to reservoir|through rail|
|axle 201#1 stabiliser|-60,-525,506 → -60,525,506|front axle 39 → front axle 39|axle clamp to axle clamp via links|air?|
|axle 121#3 steering arm|-2025,891,441 → -2195,810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#3 brake hose|-2110,730,672 → -2215,360,846|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#3 sensor cable|-2035,825,496 → -2125,360,806|hub carrier 5 → rails 109#5 139|hub pickup to ABS loom|through rail|
|axle 121#4 steering arm|-2025,-891,441 → -2195,-810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#4 brake hose|-2110,-730,672 → -2215,-360,846|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#4 sensor cable|-2035,-825,496 → -2125,-360,806|hub carrier 5 → rails 109#7 137|hub pickup to ABS loom|through rail|
|axle 201#2 stabiliser|-2055,-525,506 → -2055,525,506|front axle 39 → front axle 39|axle clamp to axle clamp via links|air?|
|guards 53#1 mudguard stay|-1662,425,856 → -1662,1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#2 mudguard stay|-2328,425,856 → -2328,1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#3 mudguard stay|-1662,-425,856 → -1662,-1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#4 mudguard stay|-2328,-425,856 → -2328,-1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|axle 135#5 brake hose|-5215,768,672 → -5320,360,846|brake cylinder 1 → brake valve 437|chamber to valve|through rail|
|axle 136#5 sensor cable|-5140,862,496 → -5230,360,806|hub carrier −36 → rails 109#5 139|hub pickup to ABS loom|through rail|
|axle 135#6 brake hose|-5215,-768,672 → -5320,-360,846|brake cylinder 1 → brake valve 747|chamber to valve|through rail|
|axle 136#6 sensor cable|-5140,-862,496 → -5230,-360,806|hub carrier −36 → rails 109#7 137|hub pickup to ABS loom|through rail|
|guards 53#5 mudguard stay|-4767,425,856 → -4767,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#6 mudguard stay|-5433,425,856 → -5433,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#7 mudguard stay|-4767,-425,856 → -4767,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#8 mudguard stay|-5433,-425,856 → -5433,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|axle 135#7 brake hose|-6585,768,672 → -6690,360,846|brake cylinder 1 → brake valve 437|chamber to valve|through rail|
|axle 136#7 sensor cable|-6510,862,496 → -6600,360,806|hub carrier −36 → rails 109#5 139|hub pickup to ABS loom|through rail|
|axle 135#8 brake hose|-6585,-768,672 → -6690,-360,846|brake cylinder 1 → brake valve 747|chamber to valve|through rail|
|axle 136#8 sensor cable|-6510,-862,496 → -6600,-360,806|hub carrier −36 → rails 109#7 137|hub pickup to ABS loom|through rail|
|guards 53#9 mudguard stay|-6137,425,856 → -6137,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#10 mudguard stay|-6803,425,856 → -6803,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#11 mudguard stay|-6137,-425,856 → -6137,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#12 mudguard stay|-6803,-425,856 → -6803,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|on_frame 114#1 battery cable|-2803,580,706 → -2863,450,886|battery box −15 → starter post 2733|battery to starter|air|
|on_frame 114#2 battery cable|-2863,580,706 → -2943,450,866|battery box −15 → engine block 2563|negative to earth via frame|missing bond|
|on_frame 32#1 tank cap chain|-2955,-994,1004 → -3030,-974,986|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-3508,-760,988 → -3620,-440,946|level sender −2 → filter head 3558|pickup to filtration|air|
|on_frame 77#1 fuel hose|-3532,-760,988 → -3680,-440,926|level sender −2 → inline 270#1 3416|tank return to spill circuit|air|

### A · E · electric tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 109#1 pipe|-950,402,955 → -4410,402,955|brake valve 2357 → brake valve 981|header → valve or harness → loads|cross member, open|
|rails 109#2 pipe|-950,402,937 → -4410,402,937|brake valve 2357 → brake valve 980|header → valve or harness → loads|cross member, open|
|rails 109#3 pipe|-950,402,919 → -4410,402,919|brake valve 2357 → brake valve 979|header → valve or harness → loads|cross member, open|
|rails 109#4 pipe|-950,387,946 → -4410,387,946|brake valve 2357 → brake valve 979|header → valve or harness → loads|cross member, open|
|rails 109#5 pipe|-950,385,923 → -4410,385,923|brake valve 2356 → brake valve 978|header → valve or harness → loads|cross member, open|
|rails 109#6 pipe|-950,-398,945 → -4410,-398,945|brake valve 2445 → brake valve 1173|header → valve or harness → loads|cross member, open|
|rails 109#7 pipe|-950,-402,915 → -4410,-402,915|brake valve 2445 → brake valve 1174|header → valve or harness → loads|cross member, open|
|rails 109#8 pipe|-950,-383,921 → -4410,-383,921|brake valve 2440 → brake valve 1164|header → valve or harness → loads|cross member, open|
|rails 115#1 brake hose|-3370,240,845 → -3670,220,655|brake valve 0 → axle 135#3 178|valve to paired brake feeds|air|
|electric 159#1 coolant hose|80,-200,930 → 500,-250,930|cooling pump −6 → cooling 80#1 34|pump to cooling manifold|missing manifold|
|electric 159#2 coolant hose|220,-200,930 → 500,-238,880|cooling pump −6 → cooling 80#1 4|pump to cooling manifold|missing manifold|
|electric 159#3 coolant hose|360,-200,930 → 500,-226,830|cooling pump −6 → cooling 80#1 27|pump to cooling manifold|missing manifold|
|electric 163#1 high-voltage cable|0,20,920 → -150,36,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#2 high-voltage cable|0,80,920 → -150,84,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#3 high-voltage cable|0,160,920 → -150,148,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#4 high-voltage cable|0,220,920 → -150,196,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 165#1 high-voltage cable|475,200,730 → -620,285,940|current box 5 → electric 87#1 0|distribution to motor DC|right|
|electric 165#2 high-voltage cable|475,140,730 → -620,285,905|current box 5 → electric 87#2 0|distribution to motor DC|right|
|electric 167#1 high-voltage cable|-80,-180,970 → 40,-40,940|compressor motor −12 → inverter −40|compressor motor to supply|right|
|electric 171#1 loom|-20,-262,810 → -500,-262,780|electric 173#1 0 → charger 21|LV harness to charger|air|
|electric 173#1 loom|240,-283,730 → -20,-264,810|plug −2 → electric 171#1 0|sensor plug to loom|right|
|electric 173#2 loom|380,-283,730 → -20,-264,810|plug −2 → electric 171#1 0|sensor plug to loom|right|
|electric 135#1 fan motor arm|575,43,880 → 595,227,986|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 135#2 fan motor arm|575,-43,880 → 595,-227,986|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 135#3 fan motor arm|575,0,805 → 595,0,593|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 84#1 high-voltage cable|-722,-70,942 → -676,-70,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 84#2 high-voltage cable|-722,0,942 → -676,0,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 84#3 high-voltage cable|-722,70,942 → -676,70,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 87#1 high-voltage cable|-1190,100,947 → -620,285,940|inverter 0 → electric 165#1 0|inverter DC to distribution|right|
|electric 87#2 high-voltage cable|-1190,50,947 → -620,285,905|inverter 0 → electric 165#2 0|inverter DC to distribution|right|
|electric 91#1 coolant hose|-1070,-196,950 → -630,-261,940|inverter −19 → electric 159#1 697|inverter to coolant loop|air|
|electric 91#2 coolant hose|-1070,-196,915 → -630,-261,905|inverter −19 → electric 159#1 698|inverter to coolant loop|air|
|electric 93#1 loom|-1180,-120,957 → -1260,-190,765|inverter −10 → reduction gear 20|drive control to sensor|air|
|cooling 65#1 air conditioning pipe|1055,255,1108 → 670,350,1235|condenser −2 → cooling compressor ∅|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1315 → 560,-285,900|water tank −10 → cooling 80#1 18|header to hot branch|air|
|cooling 80#1 water hose|510,-225,880 → 900,-275,1145|electric 159#3 6 → radiator 2|pump circuit to radiator|ring|
|cooling 80#2 water hose|510,-205,700 → 900,-275,895|electric 159#3 131 → radiator 2|pump circuit to radiator|ring|
|at_rear 28#1 lamp cable|-4540,800,700 → -4520,385,895|rear lamp housing 42 → rails 109#5 111|rear light to chassis loom|air|
|at_rear 28#2 lamp cable|-4540,-800,700 → -4520,-385,895|rear lamp housing 42 → rails 109#7 111|rear light to chassis loom|air|
|axle 121#1 steering arm|-30,891,410 → -200,810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#1 brake hose|-115,730,641 → -220,360,815|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#1 sensor cable|-40,825,465 → -130,360,775|hub carrier 5 → rails 109#3 832|hub pickup to ABS loom|through rail|
|axle 121#2 steering arm|-30,-891,410 → -200,-810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 135#2 brake hose|-115,-730,641 → -220,-360,815|brake cylinder 1 → front valve ∅|chamber to valve|rail, missing valve|
|axle 136#2 sensor cable|-40,-825,465 → -130,-360,775|hub carrier 5 → rails 109#7 831|hub pickup to ABS loom|through rail|
|axle 329#1 steering hose|600,485,915 → 0,300,915|steering gear 22 → inline319 ∅|box to steering circuit|through rail|
|axle 329#2 steering hose|600,525,915 → -50,300,875|steering gear 20 → steering pump ∅|box return to reservoir|through rail|
|axle 201#1 stabiliser|-60,-520,475 → -60,520,475|front axle 41 → front axle 41|axle clamp to axle clamp via links|air?|
|axle 135#3 brake hose|-3765,768,641 → -3870,360,815|brake cylinder 1 → brake valve 437|chamber to valve|through rail|
|axle 136#3 sensor cable|-3690,862,465 → -3780,360,775|hub carrier −36 → rails 109#5 139|hub pickup to ABS loom|through rail|
|axle 135#4 brake hose|-3765,-768,641 → -3870,-360,815|brake cylinder 1 → brake valve 747|chamber to valve|through rail|
|axle 136#4 sensor cable|-3690,-862,465 → -3780,-360,775|hub carrier −36 → rails 109#7 137|hub pickup to ABS loom|through rail|
|axle 201#2 stabiliser|-3710,-535,475 → -3710,535,475|axle housing −11 → axle housing −11|axle clamp to axle clamp via links|near|
|guards 53#1 mudguard stay|-3334,425,825 → -3334,1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#2 mudguard stay|-3966,425,825 → -3966,1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#3 mudguard stay|-3334,-425,825 → -3334,-1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#4 mudguard stay|-3966,-425,825 → -3966,-1205,928|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|on_frame 163#1 high-voltage cable|-1307,590,985 → -1567,440,925|plug −15 → current box 1555|pack to DC distribution|air|
|on_frame 164#1 coolant hose|-1467,610,945 → -1587,455,885|battery pack −10 → cooling pump 1743|pack to thermal circuit|air|
|on_frame 164#2 coolant hose|-1517,610,945 → -1647,455,845|battery pack −10 → cooling pump 1800|pack to thermal circuit|air|
|on_frame 163#2 high-voltage cable|-1940,590,985 → -2200,440,925|plug −15 → current box 2183|pack to DC distribution|air|
|on_frame 164#3 coolant hose|-2100,610,945 → -2220,455,885|battery pack −10 → cooling pump 2344|pack to thermal circuit|air|
|on_frame 164#4 coolant hose|-2150,610,945 → -2280,455,845|battery pack −10 → cooling pump 2402|pack to thermal circuit|air|
|on_frame 163#3 high-voltage cable|-2573,590,985 → -2833,440,925|plug −15 → current box 2813|pack to DC distribution|air|
|on_frame 164#5 coolant hose|-2733,610,945 → -2853,455,885|battery pack −10 → cooling pump 2958|pack to thermal circuit|air|
|on_frame 164#6 coolant hose|-2783,610,945 → -2913,455,845|battery pack −10 → cooling pump 3017|pack to thermal circuit|air|
|on_frame 163#4 high-voltage cable|-1307,-590,985 → -1567,-440,925|plug −15 → current box 1555|pack to DC distribution|air|
|on_frame 164#7 coolant hose|-1467,-610,945 → -1587,-455,885|battery pack −10 → cooling pump 1638|pack to thermal circuit|air|
|on_frame 164#8 coolant hose|-1517,-610,945 → -1647,-455,845|battery pack −10 → cooling pump 1698|pack to thermal circuit|air|
|on_frame 163#5 high-voltage cable|-1940,-590,985 → -2200,-440,925|plug −15 → current box 2183|pack to DC distribution|air|
|on_frame 164#9 coolant hose|-2100,-610,945 → -2220,-455,885|battery pack −10 → cooling pump 2266|pack to thermal circuit|air|
|on_frame 164#10 coolant hose|-2150,-610,945 → -2280,-455,845|battery pack −10 → cooling pump 2327|pack to thermal circuit|air|
|on_frame 163#6 high-voltage cable|-2573,-590,985 → -2833,-440,925|plug −15 → current box 2813|pack to DC distribution|air|
|on_frame 164#11 coolant hose|-2733,-610,945 → -2853,-455,885|battery pack −10 → cooling pump 2897|pack to thermal circuit|air|
|on_frame 164#12 coolant hose|-2783,-610,945 → -2913,-455,845|battery pack −10 → cooling pump 2957|pack to thermal circuit|air|

### A · X · axle motor tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|electric 159#1 coolant hose|80,-200,930 → 500,-250,930|cooling pump −6 → cooling80 ∅|pump to cooling manifold|missing cooler|
|electric 159#2 coolant hose|220,-200,930 → 500,-238,880|cooling pump −6 → cooling80 ∅|pump to cooling manifold|missing cooler|
|electric 159#3 coolant hose|360,-200,930 → 500,-226,830|cooling pump −6 → cooling80 ∅|pump to cooling manifold|missing cooler|
|electric 163#1 high-voltage cable|0,20,920 → -150,36,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#2 high-voltage cable|0,80,920 → -150,84,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#3 high-voltage cable|0,160,920 → -150,148,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 163#4 high-voltage cable|0,220,920 → -150,196,930|inverter 0 → converter 10|power electronics interconnect|near|
|electric 165#1 high-voltage cable|475,200,730 → -620,285,940|current box 5 → electric 260#1 2234|distribution to motor DC|air|
|electric 165#2 high-voltage cable|475,140,730 → -620,285,905|current box 5 → electric 260#2 2232|distribution to motor DC|air|
|electric 167#1 high-voltage cable|-80,-180,970 → 40,-40,940|compressor motor −12 → inverter −40|compressor motor to supply|right|
|electric 171#1 loom|-20,-262,810 → -500,-262,780|electric 173#1 0 → charger 21|LV harness to charger|air|
|electric 173#1 loom|240,-283,730 → -20,-264,810|plug −2 → electric 171#1 0|sensor plug to loom|right|
|electric 173#2 loom|380,-283,730 → -20,-264,810|plug −2 → electric 171#1 0|sensor plug to loom|right|
|electric 135#1 fan motor arm|575,43,880 → 595,227,986|fan motor −10 → fan shroud ring ∅|fan support to ring|missing ring|
|electric 135#2 fan motor arm|575,-43,880 → 595,-227,986|fan motor −10 → fan shroud ring ∅|fan support to ring|missing ring|
|electric 135#3 fan motor arm|575,0,805 → 595,0,593|fan motor −10 → fan shroud ring ∅|fan support to ring|missing ring|
|electric 247#1 high-voltage cable|-3350,-100,700 → -3430,200,660|e-motor box 1 → inverter 299|front motor phases to inverter|wrong|
|electric 247#2 high-voltage cable|-3350,-60,700 → -3422,200,660|e-motor box 1 → inverter 306|front motor phases to inverter|wrong|
|electric 247#3 high-voltage cable|-3350,-20,700 → -3414,200,660|e-motor box 1 → inverter 314|front motor phases to inverter|wrong|
|electric 251#1 coolant hose|-3250,-120,535 → -3470,-235,755|e-motor −27 → electric 159#1 3540|axle drive to coolant loop|air|
|electric 251#2 coolant hose|-3250,-120,475 → -3470,-235,755|e-motor −27 → electric 159#1 3540|axle drive to coolant loop|air|
|electric 249#1 high-voltage cable|-4000,-100,695 → -4005,-100,795|e-motor box −4 → inverter 0|rear motor phases to inverter|right|
|electric 249#2 high-voltage cable|-4000,-60,695 → -4005,-60,795|e-motor box −4 → inverter 0|rear motor phases to inverter|right|
|electric 249#3 high-voltage cable|-4000,-20,695 → -4005,-20,795|e-motor box −4 → inverter 0|rear motor phases to inverter|right|
|electric 251#3 coolant hose|-4050,-120,535 → -3830,-235,755|e-motor −27 → electric 159#1 3900|axle drive to coolant loop|air|
|electric 251#4 coolant hose|-4050,-120,475 → -3830,-235,755|e-motor −27 → electric 159#1 3900|axle drive to coolant loop|air|
|electric 260#1 high-voltage cable|-3890,150,795 → -2850,260,790|inverter 0 → electric 165#1 2234|axle inverter to DC pair|air|
|electric 260#2 high-voltage cable|-3840,150,795 → -2850,285,790|inverter 0 → electric 165#2 2232|axle inverter to DC pair|air|
|on_frame 163#1 high-voltage cable|-1307,590,985 → -1567,440,925|plug −15 → current box 1555|pack to DC distribution|air|
|on_frame 164#1 coolant hose|-1467,610,945 → -1587,455,885|battery pack −10 → cooling pump 1743|pack to thermal circuit|air|
|on_frame 164#2 coolant hose|-1517,610,945 → -1647,455,845|battery pack −10 → cooling pump 1800|pack to thermal circuit|air|
|on_frame 163#2 high-voltage cable|-1940,590,985 → -2200,440,925|plug −15 → current box 2183|pack to DC distribution|air|
|on_frame 164#3 coolant hose|-2100,610,945 → -2220,455,885|battery pack −10 → cooling pump 2344|pack to thermal circuit|air|
|on_frame 164#4 coolant hose|-2150,610,945 → -2280,455,845|battery pack −10 → cooling pump 2402|pack to thermal circuit|air|
|on_frame 163#3 high-voltage cable|-2573,590,985 → -2833,440,925|plug −15 → current box 2813|pack to DC distribution|air|
|on_frame 164#5 coolant hose|-2733,610,945 → -2853,455,885|battery pack −10 → cooling pump 2958|pack to thermal circuit|air|
|on_frame 164#6 coolant hose|-2783,610,945 → -2913,455,845|battery pack −10 → cooling pump 3017|pack to thermal circuit|air|
|on_frame 163#4 high-voltage cable|-1307,-590,985 → -1567,-440,925|plug −15 → current box 1555|pack to DC distribution|air|
|on_frame 164#7 coolant hose|-1467,-610,945 → -1587,-455,885|battery pack −10 → cooling pump 1638|pack to thermal circuit|air|
|on_frame 164#8 coolant hose|-1517,-610,945 → -1647,-455,845|battery pack −10 → cooling pump 1698|pack to thermal circuit|air|
|on_frame 163#5 high-voltage cable|-1940,-590,985 → -2200,-440,925|plug −15 → current box 2183|pack to DC distribution|air|
|on_frame 164#9 coolant hose|-2100,-610,945 → -2220,-455,885|battery pack −10 → cooling pump 2266|pack to thermal circuit|air|
|on_frame 164#10 coolant hose|-2150,-610,945 → -2280,-455,845|battery pack −10 → cooling pump 2327|pack to thermal circuit|air|
|on_frame 163#6 high-voltage cable|-2573,-590,985 → -2833,-440,925|plug −15 → current box 2813|pack to DC distribution|air|
|on_frame 164#11 coolant hose|-2733,-610,945 → -2853,-455,885|battery pack −10 → cooling pump 2897|pack to thermal circuit|air|
|on_frame 164#12 coolant hose|-2783,-610,945 → -2913,-455,845|battery pack −10 → cooling pump 2957|pack to thermal circuit|air|

### A · H · hydrogen tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|electric 202#1 air pipe|480,130,1005 → 440,-120,1160|air compressor −10 → air filter ∅|compressor intake to filter|missing filter + ring|
|electric 203#1 air pipe|410,205,980 → 365,-160,1005|air compressor −18 → humidifier 5|compressor to humidifier|near|
|electric 208#1 hydrogen pipe|435,-190,730 → 495,-190,840|fuel cell end 15 → hydrogen valve −20|stack to gas valve|air|
|electric 208#2 hydrogen pipe|435,-130,730 → 495,-130,840|fuel cell end 15 → hydrogen valve −20|stack to gas valve|air|
|electric 209#1 hydrogen pipe|495,-130,800 → -620,275,780|electric 208#2 −7 → gas valve box 1022|hydrogen branch to regulated bottles|air|
|electric 211#1 coolant hose|435,60,690 → 590,40,740|fuel cell end 15 → cooling 80#2 237|stack to coolant legs|air|
|electric 211#2 coolant hose|435,160,690 → 590,140,740|fuel cell end 15 → cooling 80#2 333|stack to coolant legs|air|
|electric 213#1 high-voltage cable|-175,20,970 → -335,20,860|converter −5 → current box −10|DC converter to bus|near|
|electric 213#2 high-voltage cable|-175,100,970 → -335,100,860|converter −5 → current box −10|DC converter to bus|near|
|electric 213#3 high-voltage cable|-175,200,970 → -335,200,860|converter −5 → current box −10|DC converter to bus|near|
|electric 214#1 high-voltage cable|-490,160,760 → -620,285,850|current box 0 → electric 87#1 77|fuel cell bus to inverter|air 90 centres|
|electric 214#2 high-voltage cable|-490,100,760 → -620,285,815|current box 0 → electric 87#2 −77|fuel cell bus to inverter|air 90 centres|
|electric 216#1 loom|-400,-235,910 → 180,-268,830|plug −1 → control unit 442|sensor to control unit|air?|
|electric 216#2 loom|-300,-235,910 → 180,-268,830|plug −1 → control unit 442|sensor to control unit|air?|
|electric 135#1 fan motor arm|575,43,880 → 595,227,986|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 135#2 fan motor arm|575,-43,880 → 595,-227,986|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 135#3 fan motor arm|575,0,805 → 595,0,593|fan motor −10 → fan shroud ring 31|fan support to ring|air|
|electric 84#1 high-voltage cable|-722,-70,942 → -676,-70,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 84#2 high-voltage cable|-722,0,942 → -676,0,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 84#3 high-voltage cable|-722,70,942 → -676,70,849|inverter −2 → connection box 2|inverter phases to stator box|near|
|electric 87#1 high-voltage cable|-1190,100,947 → -620,285,940|inverter 0 → electric 214#1 81|inverter DC to distribution|air 90 centres|
|electric 87#2 high-voltage cable|-1190,50,947 → -620,285,905|inverter 0 → electric 214#2 82|inverter DC to distribution|air 90 centres|
|electric 91#1 coolant hose|-1070,-196,950 → -630,-261,940|inverter −19 → electric 211#1 1132|inverter to coolant loop|air|
|electric 91#2 coolant hose|-1070,-196,915 → -630,-261,905|inverter −19 → electric 211#1 1125|inverter to coolant loop|air|
|electric 93#1 loom|-1180,-120,957 → -1260,-190,765|inverter −10 → reduction gear 20|drive control to sensor|air|
|cooling 65#1 air conditioning pipe|1055,255,1108 → 670,350,1235|condenser −2 → cooling compressor ∅|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1315 → 560,-285,900|water tank −10 → cooling 80#1 18|header to hot branch|air|
|cooling 80#1 water hose|510,-225,880 → 900,-275,1145|electric 211#1 285 → radiator 2|pump circuit to radiator|ring|
|cooling 80#2 water hose|510,-205,700 → 900,-275,895|electric 211#1 230 → radiator 2|pump circuit to radiator|ring|
|behind_cab 147#1 gas pipe|-1230,1140,1320 → -960,1165,1290|gas bottle valve −15 → behind_cab 157#1 −6|bottle valve to manifold|right|
|behind_cab 147#2 gas pipe|-1230,1140,1765 → -960,1165,1735|gas bottle valve −15 → behind_cab 157#1 −6|bottle valve to manifold|right|
|behind_cab 147#3 gas pipe|-1230,1140,2210 → -960,1165,2180|gas bottle valve −15 → behind_cab 157#1 −6|bottle valve to manifold|right|
|behind_cab 147#4 gas pipe|-1230,1140,2655 → -960,1165,2625|gas bottle valve −15 → behind_cab 157#1 −6|bottle valve to manifold|right|
|behind_cab 157#1 gas pipe|-960,1165,1155 → -960,1165,2865|cap → cap|common header, lateral outlet to regulator|missing outlet|

### A · G · gas tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 183#1 coil lead|370,34,1528 → 370,80,1518|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 183#2 coil lead|215,34,1520 → 215,80,1510|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 183#3 coil lead|60,34,1512 → 61,80,1502|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 183#4 coil lead|-95,34,1504 → -94,80,1494|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 183#5 coil lead|-249,34,1496 → -249,80,1486|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 183#6 coil lead|-404,34,1487 → -404,80,1477|ignition coil −6 → coil lead channel 0|coil to harness|right|
|inline 252#1 charge air pipe|426,259,1307 → 582,271,1495|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 281#1 gas rail|-436,222,1354 → 415,222,1398|gas regulator 2 → cap|regulator to capped rail|missing|
|inline 284#1 gas pipe|-492,254,1275 → -485,284,847|gas regulator −5 → gas valve box 672|regulator to bottle manifold|air|
|inline 287#1 loom|417,284,1362 → -449,284,1217|gas valve 38 → control unit 545|gas valves to ECU|air|
|inline 329#1 fuel pipe|-272,209,1019 → 393,209,933|filter head 83 → fuel pump 806|filter to pump|wrong|
|inline 330#1 water pipe|-260,240,784 → 534,178,931|water gallery 309 → water pump 243|block waterway to pump|air|
|inline 316#1 compressor pipe|-340,264,1178 → -586,299,902|compressor head 3 → air tank 1321|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-227,274,929 → -314,224,666|steering pump −48 → steering gear 739|pump to steering gear|air|
|inline 348#1 loom|245,271,842 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|242,271,893 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|240,271,945 → 285,219,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|284,221,1208 → -245,271,1261|inline 348#1 −7 → inline 287#1 66|loom junction to injector harness|air|
|inline 350#1 loom|255,212,1182 → -196,217,1088|inline 348#1 23 → plug 189|ECU loom to side sensors|air|
|inline 352#1 loom|298,223,928 → 571,191,793|control unit 43 → alternator post 230|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-86,260,998 → -198,230,1223|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-404,249,1246 → -414,224,1377|fuel pump 5 → inline 281#1 −1|pilot fuel only if specified|wrong fuel system|
|inline 382#1 exhaust manifold|-415,-250,1245 → 406,-250,1288|inline 384#6 8 → inline 384#1 8|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|382,-180,1297 → 362,-250,1286|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|227,-180,1289 → 208,-250,1278|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|72,-180,1281 → 53,-250,1270|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-83,-180,1273 → -62,-250,1264|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-237,-180,1264 → -217,-250,1255|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-392,-180,1256 → -372,-250,1247|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|3,-372,1198 → 29,-242,1343|turbo bearing 0 → cylinder head 58|bearing to oil gallery|air|
|_draw 415#1 oil pipe|8,-372,1104 → 23,-242,886|turbo bearing −2 → engine block 61|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-6,-492,1251 → -114,-480,1203|wastegate 0 → turbo turbine 25|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-17,-250,1266 → -89,-301,1075|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-158,-372,1141 → -535,-560,885|turbo turbine 38 (bore) → exhaust bellows −56|turbine bore to flex|right|
|inline 409#1 air intake pipe|179,-372,1159 → 266,-352,1414|turbo compressor 54 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|88,-411,1244 → 592,-413,1356|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-337,-192,1105 → 575,-188,1103|water gallery 336 → inline 471#1 4|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-252,853 → 482,-184,958|starter solenoid 35 → plug 491|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-297,893 → 424,-232,925|starter post 43 → alternator post 464|starter to charging stud|air|
|inline 422#1 loom|-395,-196,1067 → 374,-192,1108|control unit 604 → plug 479|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-439,-268,965 → 199,-199,1013|inline 382#1 248 → intake manifold 484|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|60,-232,616 → 44,-230,1105|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-268,938 → -217,-242,741|starter post 0 → on_frame 114#1 ∅|starter to battery feed|air|
|inline 438#1 breather hose|455,-225,1089 → 398,-164,1409|oil separator −3 → valve cover −14|separator to top cover|right|
|inline 471#1 water pipe|593,-165,1129 → 699,-285,1025|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-794,-55,945 → -1222,-170,809|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-794,55,945 → -983,196,833|plug 0 → plug 0|controller to side plug|right|
|cooling 65#1 air conditioning pipe|1070,255,1283 → 742,350,1485|condenser −2 → cooling compressor 357|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1565 → 663,-217,1438|water tank −10 → cooling 83#1 43|header to hot branch|air + blade|
|cooling 83#1 water hose|613,-157,1418 → 900,-310,1415|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|699,-285,1025 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring + blade|
|cooling 92#1 charge air hose|567,271,1495 → 632,271,1495|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|627,271,1495 → 960,390,1367|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1367 → 990,384,1367|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|577,-413,1356 → 642,-413,1356|inline 410#1 −15 → cooling 93#2 −5|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|636,-413,1356 → 960,-390,1367|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|ring|
|cooling 94#2 charge air hose|940,-390,1367 → 990,-384,1367|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 315#1 gas pipe|-962,685,830 → -946,840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#2 gas pipe|-962,685,515 → -946,840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#3 gas pipe|-962,1000,830 → -946,840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#4 gas pipe|-962,1000,515 → -946,840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#5 gas pipe|-962,-685,830 → -946,-840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#6 gas pipe|-962,-685,515 → -946,-840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#7 gas pipe|-962,-1000,830 → -946,-840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|
|on_frame 315#8 gas pipe|-962,-1000,515 → -946,-840,673|gas bottle valve −17 → gas valve box −6|bottle to valve box|right|

### A · 5 · four and automatic

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 252#1 charge air pipe|53,229,1199 → 208,241,1388|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-435,194,1243 → 46,194,1268|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|36,194,1279 → 12,148,1262|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|-102,194,1272 → -125,148,1255|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|-239,194,1265 → -263,148,1248|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-376,194,1258 → -400,148,1240|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|63,160,1334 → -431,229,1074|plug 38 → control unit 118|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-272,180,1019 → 14,180,914|filter head 173 → fuel pump 429|filter to pump|wrong|
|inline 330#1 water pipe|-260,203,784 → 154,148,911|water gallery 232 → water pump 183|block waterway to pump|air|
|inline 316#1 compressor pipe|-339,237,1151 → -586,272,902|compressor head 3 → air tank 1320|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-226,247,902 → -314,197,666|steering pump −48 → steering gear 748|pump to steering gear|air|
|inline 348#1 loom|-208,242,818 → -164,190,1120|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|-211,242,870 → -164,190,1120|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|-214,242,922 → -164,190,1120|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|-165,192,1109 → -241,242,1186|inline 348#1 −7 → inline 277#1 153|loom junction to injector harness|air|
|inline 350#1 loom|-194,193,1083 → -192,198,1013|inline 348#1 22 → plug 81|ECU loom to side sensors|air|
|inline 352#1 loom|-155,194,905 → 192,162,773|control unit 43 → alternator post 208|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-449,232,979 → -557,202,1129|filter head 0 → fuel pump 69|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-400,220,1162 → -415,194,1272|fuel pump 4 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-417,-220,1161 → 37,-220,1185|inline 384#4 6 → inline 384#1 6|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|15,-150,1194 → -4,-220,1182|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|-122,-150,1186 → -141,-220,1175|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|-259,-150,1179 → -239,-220,1170|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-396,-150,1172 → -376,-220,1163|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|-207,-310,1157 → -179,-180,1279|turbo bearing 0 → cylinder head 40|bearing to oil gallery|air|
|_draw 415#1 oil pipe|-203,-310,1079 → -189,-180,898|turbo bearing −2 → engine block 37|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-215,-410,1202 → -303,-400,1162|wastegate 0 → turbo turbine 21|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-224,-220,1171 → -283,-251,1055|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-339,-310,1110 → -535,-560,885|turbo turbine 30 (bore) → exhaust bellows −51|turbine bore to flex|right|
|inline 409#1 air intake pipe|-59,-310,1125 → 28,-290,1380|turbo compressor 45 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|-135,-342,1196 → 214,-344,1300|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-333,-173,1031 → 199,-169,1008|water gallery 298 → inline 471#1 33|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-215,853 → 103,-157,938|starter solenoid 35 → plug 473|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-260,893 → 44,-195,905|starter post 43 → alternator post 387|starter to charging stud|air|
|inline 422#1 loom|-391,-176,992 → -1,-172,1013|control unit 359 → plug 422|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-435,-231,890 → -177,-170,919|inline 382#1 238 → intake manifold 427|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|-322,-195,629 → -332,-211,1011|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-231,938 → -217,-205,741|starter post 0 → on_frame 114#1 ∅|starter to battery feed|air|
|inline 438#1 breather hose|76,-196,1069 → 24,-134,1285|oil separator −3 → valve cover −15|separator to top cover|right|
|inline 471#1 water pipe|216,-144,1066 → 322,-264,962|water pump −12 → cooling 86#1 0|water pump to radiator return|ring|
|gears 186#1 oil filler|-911,-150,595 → -834,-235,1049|gearbox 9 → oil filler cap 0|oil fill port to cap|near|
|gears 187#1 loom|-1107,150,905 → -712,160,1016|gear control 107 → control unit 306|gear controller to network|air|
|gears 190#1 oil hose|-1138,186,723 → -650,305,779|gearbox −3 → radiator 1553|AT oil to heat exchanger|missing exchanger|
|gears 190#2 oil hose|-1134,186,653 → -646,305,709|gearbox 3 → radiator 1549|AT oil to heat exchanger|missing exchanger|
|exhaust_run 21#1 exhaust pipe|-530,-560,795 → -955,-655,793|exhaust bellows −52 → on_frame 213#1 −46|flex to treatment inlet|wrong join|
|cooling 65#1 air conditioning pipe|1070,255,1185 → 366,350,1345|condenser −2 → cooling compressor 323|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1425 → 288,-196,1343|water tank −10 → cooling 83#1 27|header to hot branch|air|
|cooling 83#1 water hose|238,-136,1323 → 900,-310,1275|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|322,-264,962 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|193,241,1388 → 258,241,1388|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|253,241,1388 → 960,390,1255|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1255 → 990,384,1255|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|199,-344,1300 → 264,-344,1300|inline 410#1 −15 → cooling 93#2 −4|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|259,-344,1300 → 960,-390,1255|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|right|
|cooling 94#2 charge air hose|940,-390,1255 → 990,-384,1255|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1364|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → inline 270#1 1587|tank return to spill circuit|air|
|on_frame 142#1 adblue hose|-2728,730,1005 → -2808,450,935|level sender −2 → silencer 1617|urea tank to dosing system|missing doser|
|on_frame 142#2 adblue hose|-2758,730,1005 → -2828,450,915|level sender −2 → silencer 1632|urea tank to dosing system|missing doser|
|on_frame 212#1 exhaust|-1250,-1020,455 → -1410,-1200,270|silencer −35 → exhaust end 1|treatment to atmosphere|right|
|on_frame 213#1 exhaust|-980,-720,775 → -1050,-470,815|silencer 2 → exhaust_run 21#1 161|treatment inlet to flex line|wrong join|
|on_frame 218#1 probe cable|-1130,-800,1015 → -1230,-440,925|probe −3 → control unit 1029|exhaust sensor to controller|air|
|on_frame 218#2 probe cable|-1260,-800,1015 → -1360,-440,925|probe −3 → control unit 1135|exhaust sensor to controller|air|
|on_frame 218#3 probe cable|-1400,-800,1015 → -1500,-440,925|probe −3 → control unit 1254|exhaust sensor to controller|air|

### A · 9 · small six and automatic

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 252#1 charge air pipe|291,241,1246 → 447,253,1434|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-438,206,1282 → 285,206,1320|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|275,206,1332 → 252,160,1315|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|144,206,1325 → 121,160,1308|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|12,206,1318 → -11,160,1301|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-119,206,1311 → -142,160,1294|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-251,206,1304 → -274,160,1287|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-382,206,1297 → -405,160,1280|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|302,172,1386 → -434,241,1108|plug 36 → control unit 388|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-272,192,1019 → 254,192,926|filter head 85 → fuel pump 658|filter to pump|wrong|
|inline 330#1 water pipe|-260,218,784 → 394,160,923|water gallery 263 → water pump 206|block waterway to pump|air|
|inline 316#1 compressor pipe|-340,248,1162 → -586,283,902|compressor head 3 → air tank 1320|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-226,258,912 → -314,208,666|steering pump −48 → steering gear 744|pump to steering gear|air|
|inline 348#1 loom|135,254,836 → 178,202,1167|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|132,254,888 → 178,202,1167|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|130,254,940 → 178,202,1167|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|176,204,1157 → -242,254,1216|inline 348#1 −7 → inline 277#1 163|loom junction to injector harness|air|
|inline 350#1 loom|148,201,1131 → -193,206,1043|inline 348#1 22 → plug 287|ECU loom to side sensors|air|
|inline 352#1 loom|189,206,923 → 431,174,785|control unit 43 → alternator post 217|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-86,244,998 → -195,214,1178|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-401,232,1195 → -420,206,1311|fuel pump 4 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-420,-232,1194 → 277,-232,1230|inline 384#6 5 → inline 384#1 5|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|256,-162,1239 → 237,-232,1228|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|125,-162,1232 → 105,-232,1221|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|-7,-162,1225 → -26,-232,1214|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-138,-162,1219 → -118,-232,1210|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-270,-162,1212 → -249,-232,1203|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-401,-162,1205 → -381,-232,1196|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|-68,-344,1182 → -41,-214,1321|turbo bearing 0 → cylinder head 55|bearing to oil gallery|air|
|_draw 415#1 oil pipe|-63,-344,1092 → -48,-214,884|turbo bearing −2 → engine block 52|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-76,-459,1233 → -179,-447,1188|wastegate 0 → turbo turbine 24|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-85,-232,1211 → -155,-276,1065|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-221,-344,1128 → -535,-560,885|turbo turbine 36 (bore) → exhaust bellows −55|turbine bore to flex|right|
|inline 409#1 air intake pipe|102,-344,1145 → 189,-324,1400|turbo compressor 52 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|15,-381,1227 → 452,-383,1335|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-334,-180,1061 → 437,-176,1051|water gallery 314 → inline 471#1 21|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-230,853 → 342,-168,951|starter solenoid 35 → plug 447|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-275,893 → 284,-210,918|starter post 43 → alternator post 418|starter to charging stud|air|
|inline 422#1 loom|-392,-183,1022 → 237,-179,1055|control unit 501 → plug 430|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-437,-246,920 → 61,-182,961|inline 382#1 240 → intake manifold 450|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|-81,-210,628 → -94,-218,1053|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-246,938 → -217,-220,741|starter post 0 → on_frame 114#1 ∅|starter to battery feed|air|
|inline 438#1 breather hose|316,-208,1082 → 262,-146,1337|oil separator −3 → valve cover −15|separator to top cover|right|
|inline 471#1 water pipe|455,-152,1096 → 561,-272,991|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 186#1 oil filler|-911,-150,595 → -834,-235,1049|gearbox 9 → oil filler cap 0|oil fill port to cap|near|
|gears 187#1 loom|-1107,150,905 → -712,160,1016|gear control 107 → control unit 644|gear controller to network|air|
|gears 190#1 oil hose|-1138,186,723 → -650,305,779|gearbox −3 → radiator 1553|AT oil to heat exchanger|missing exchanger|
|gears 190#2 oil hose|-1134,186,653 → -646,305,709|gearbox 3 → radiator 1549|AT oil to heat exchanger|missing exchanger|
|exhaust_run 21#1 exhaust pipe|-530,-560,795 → -955,-655,793|exhaust bellows −55 → on_frame 213#1 −46|flex to treatment inlet|wrong join|
|cooling 65#1 air conditioning pipe|1070,255,1241 → 604,350,1425|condenser −2 → cooling compressor 350|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1505 → 526,-204,1385|water tank −10 → cooling 83#1 39|header to hot branch|air|
|cooling 83#1 water hose|476,-144,1365 → 900,-310,1355|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|561,-272,992 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|432,253,1434 → 497,253,1434|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|492,253,1434 → 960,390,1319|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1319 → 990,384,1319|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|438,-383,1335 → 503,-383,1335|inline 410#1 −15 → cooling 93#2 −5|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|497,-383,1335 → 960,-390,1319|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|right|
|cooling 94#2 charge air hose|940,-390,1319 → 990,-384,1319|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1723|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → inline 270#1 1590|tank return to spill circuit|air|
|on_frame 212#1 exhaust|-1250,-1020,455 → -1410,-1200,270|silencer −35 → exhaust end 1|treatment to atmosphere|right|
|on_frame 213#1 exhaust|-980,-720,775 → -1050,-470,815|silencer 2 → exhaust_run 21#1 161|treatment inlet to flex line|wrong join|
|on_frame 218#1 probe cable|-1130,-800,1015 → -1230,-440,925|probe −3 → control unit 1324|exhaust sensor to controller|air|
|on_frame 218#2 probe cable|-1260,-800,1015 → -1360,-440,925|probe −3 → control unit 1439|exhaust sensor to controller|air|
|on_frame 218#3 probe cable|-1400,-800,1015 → -1500,-440,925|probe −3 → control unit 1566|exhaust sensor to controller|air|

### A · 11 · medium six and retarder

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 252#1 charge air pipe|349,249,1273 → 505,261,1462|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-437,214,1312 → 341,214,1353|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|330,214,1365 → 306,168,1347|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|189,214,1357 → 164,168,1340|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|47,214,1350 → 23,168,1333|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-94,214,1342 → -119,168,1325|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-236,214,1335 → -260,168,1318|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-377,214,1328 → -402,168,1310|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|357,180,1419 → -433,249,1132|plug 38 → control unit 396|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-272,199,1019 → 313,199,929|filter head 85 → fuel pump 722|filter to pump|wrong|
|inline 330#1 water pipe|-260,228,784 → 454,168,927|water gallery 283 → water pump 222|block waterway to pump|air|
|inline 316#1 compressor pipe|-340,255,1169 → -586,290,902|compressor head 3 → air tank 1321|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-227,265,920 → -314,215,666|steering pump −48 → steering gear 742|pump to steering gear|air|
|inline 348#1 loom|135,261,836 → 177,209,1187|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|132,261,888 → 177,209,1187|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|130,261,940 → 177,209,1187|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|175,211,1177 → -243,261,1236|inline 348#1 −7 → inline 277#1 172|loom junction to injector harness|air|
|inline 350#1 loom|147,206,1151 → -194,211,1063|inline 348#2 22 → plug 295|ECU loom to side sensors|air|
|inline 352#1 loom|189,213,923 → 491,181,788|control unit 43 → alternator post 223|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-86,251,998 → -196,221,1198|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-403,239,1218 → -417,214,1342|fuel pump 4 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-418,-240,1217 → 332,-240,1256|inline 384#6 7 → inline 384#1 7|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|310,-170,1265 → 291,-240,1254|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|169,-170,1258 → 149,-240,1247|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|27,-170,1250 → 8,-240,1239|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-114,-170,1243 → -94,-240,1234|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-256,-170,1235 → -235,-240,1226|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-397,-170,1228 → -377,-240,1219|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|-38,-366,1195 → -12,-236,1347|turbo bearing 0 → cylinder head 67|bearing to oil gallery|air|
|_draw 415#1 oil pipe|-33,-366,1098 → -17,-236,871|turbo bearing −2 → engine block 60|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-47,-491,1251 → -159,-479,1201|wastegate 0 → turbo turbine 26|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-56,-240,1236 → -134,-292,1067|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-206,-366,1136 → -535,-560,885|turbo turbine 40 (bore) → exhaust bellows −57|turbine bore to flex|right|
|inline 409#1 air intake pipe|146,-366,1155 → 233,-346,1409|turbo compressor 57 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|51,-407,1244 → 512,-409,1353|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-335,-185,1081 → 496,-181,1074|water gallery 324 → inline 471#1 13|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-240,853 → 402,-175,954|starter solenoid 35 → plug 492|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-285,893 → 344,-220,921|starter post 43 → alternator post 439|starter to charging stud|air|
|inline 422#1 loom|-393,-189,1042 → 296,-185,1079|control unit 514 → plug 459|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-438,-256,940 → 120,-189,984|inline 382#1 244 → intake manifold 465|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|-21,-220,622 → -35,-223,1076|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-256,938 → -217,-230,741|starter post 0 → on_frame 114#1 ∅|starter to battery feed|air|
|inline 438#1 breather hose|375,-215,1085 → 320,-154,1370|oil separator −3 → valve cover −13|separator to top cover|right|
|inline 471#1 water pipe|514,-158,1111 → 620,-278,1006|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-794,-55,945 → -1222,-170,809|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-794,55,945 → -983,196,833|plug 0 → plug 0|controller to side plug|right|
|gears 144#1 water hose|-1225,215,759 → -664,315,848|retarder cooler −8 → radiator tank 1556|retarder to coolant circuit|air|
|gears 144#2 water hose|-1220,215,664 → -659,315,753|retarder cooler −7 → radiator tank 1551|retarder to coolant circuit|air|
|exhaust_run 21#1 exhaust pipe|-530,-560,795 → -955,-655,793|exhaust bellows −58 → on_frame 213#1 −46|flex to treatment inlet|wrong join|
|cooling 65#1 air conditioning pipe|1070,255,1255 → 663,350,1445|condenser −2 → cooling compressor 348|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1525 → 585,-210,1408|water tank −10 → cooling 83#1 41|header to hot branch|air + blade|
|cooling 83#1 water hose|535,-150,1388 → 900,-310,1375|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|620,-278,1006 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|490,261,1462 → 555,261,1462|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|550,261,1462 → 960,390,1335|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1335 → 990,384,1335|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|497,-409,1353 → 562,-409,1353|inline 410#1 −15 → cooling 93#2 −5|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|557,-409,1353 → 960,-390,1335|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|right|
|cooling 94#2 charge air hose|940,-390,1335 → 990,-384,1335|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1722|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → inline 270#1 1598|tank return to spill circuit|air|
|on_frame 212#1 exhaust|-1250,-1020,455 → -1410,-1200,270|silencer −35 → exhaust end 1|treatment to atmosphere|right|
|on_frame 213#1 exhaust|-980,-720,775 → -1050,-470,815|silencer 2 → exhaust_run 21#1 161|treatment inlet to flex line|wrong join|
|on_frame 218#1 probe cable|-1130,-800,1015 → -1230,-440,925|probe −3 → control unit 1328|exhaust sensor to controller|air|
|on_frame 218#2 probe cable|-1260,-800,1015 → -1360,-440,925|probe −3 → control unit 1443|exhaust sensor to controller|air|
|on_frame 218#3 probe cable|-1400,-800,1015 → -1500,-440,925|probe −3 → control unit 1570|exhaust sensor to controller|air|

### A · 16 · large six

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 252#1 charge air pipe|523,269,1346 → 679,281,1534|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-434,234,1388 → 509,234,1437|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|497,234,1449 → 467,188,1431|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|325,234,1440 → 295,188,1422|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|154,234,1431 → 124,188,1413|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-18,234,1422 → -48,188,1404|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-189,234,1413 → -219,188,1395|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-361,234,1404 → -391,188,1386|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|526,200,1503 → -429,269,1196|plug 44 → control unit 516|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-272,218,1019 → 493,218,939|filter head 83 → fuel pump 910|filter to pump|wrong|
|inline 330#1 water pipe|-260,253,784 → 634,188,936|water gallery 340 → water pump 266|block waterway to pump|air|
|inline 316#1 compressor pipe|-341,274,1189 → -586,309,902|compressor head 3 → air tank 1322|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-228,284,939 → -314,234,666|steering pump −48 → steering gear 736|pump to steering gear|air|
|inline 348#1 loom|245,281,842 → 284,229,1248|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|242,281,893 → 284,229,1248|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|240,281,945 → 284,229,1248|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|282,231,1238 → -246,281,1290|inline 348#1 −7 → inline 277#1 184|loom junction to injector harness|air|
|inline 350#1 loom|254,218,1212 → -197,223,1118|inline 348#1 24 → plug 311|ECU loom to side sensors|air|
|inline 352#1 loom|298,233,928 → 671,201,798|control unit 42 → alternator post 239|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-86,270,998 → -199,240,1253|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-406,258,1279 → -409,234,1417|fuel pump 5 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-411,-260,1278 → 498,-260,1326|inline 384#6 11 → inline 384#1 11|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|472,-190,1335 → 452,-260,1324|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|300,-190,1326 → 281,-260,1315|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|129,-190,1317 → 109,-260,1306|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-43,-190,1308 → -22,-260,1299|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-214,-190,1299 → -194,-260,1290|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-386,-190,1290 → -365,-260,1281|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|52,-416,1235 → 77,-286,1410|turbo bearing 0 → cylinder head 93|bearing to oil gallery|air|
|_draw 415#1 oil pipe|58,-416,1122 → 75,-286,859|turbo bearing −3 → engine block 79|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|42,-561,1300 → -90,-547,1242|wastegate 0 → turbo turbine 30|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|32,-260,1302 → -60,-331,1087|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-146,-416,1166 → -535,-560,885|turbo turbine 48 (bore) → exhaust bellows −62|turbine bore to flex|right|
|inline 409#1 air intake pipe|264,-416,1188 → 351,-396,1443|turbo compressor 66 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|154,-463,1291 → 689,-465,1404|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-338,-199,1135 → 673,-195,1138|water gallery 350 → inline 471#1 −5|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-265,853 → 582,-194,963|starter solenoid 35 → plug 564|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-310,893 → 524,-245,930|starter post 43 → alternator post 493|starter to charging stud|air|
|inline 422#1 loom|-396,-206,1097 → 473,-202,1143|control unit 625 → plug 500|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-441,-281,995 → 297,-208,1049|inline 382#1 252 → intake manifold 503|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|160,-245,609 → 142,-237,1141|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-281,938 → -217,-255,741|starter post 0 → on_frame 114#1 ∅|starter to battery feed|air|
|inline 438#1 breather hose|555,-234,1094 → 496,-174,1455|oil separator −3 → valve cover −12|separator to top cover|right|
|inline 471#1 water pipe|692,-173,1152 → 798,-293,1047|water pump −12 → cooling 86#1 0|water pump to radiator return|ring|
|gears 133#1 loom|-794,-55,945 → -1222,-170,809|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-794,55,945 → -983,196,833|plug 0 → plug 0|controller to side plug|right|
|exhaust_run 21#1 exhaust pipe|-530,-560,795 → -955,-655,793|exhaust bellows −62 → on_frame 213#1 −46|flex to treatment inlet|wrong join|
|cooling 65#1 air conditioning pipe|1145,255,1262 → 840,350,1455|condenser −2 → cooling compressor 306|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|955,-270,1535 → 762,-225,1473|water tank −10 → cooling 83#1 42|header to hot branch|air + blade|
|cooling 83#1 water hose|712,-165,1453 → 975,-310,1385|thermostat 22 → radiator tank −7|thermostat to radiator top|short + blade|
|cooling 86#1 water hose|798,-293,1047 → 975,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|664,281,1534 → 729,281,1534|inline 252#1 −14 → cooling 93#1 −3|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|724,281,1534 → 1035,390,1343|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|1015,390,1343 → 1066,384,1343|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|674,-465,1404 → 739,-465,1404|inline 410#1 −15 → cooling 93#2 −3|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|734,-465,1404 → 1035,-390,1343|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|ring|
|cooling 94#2 charge air hose|1015,-390,1343 → 1066,-384,1343|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1718|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → inline 270#1 1619|tank return to spill circuit|air|
|on_frame 212#1 exhaust|-1250,-1020,455 → -1410,-1200,270|silencer −35 → exhaust end 1|treatment to atmosphere|right|
|on_frame 213#1 exhaust|-980,-720,775 → -1050,-470,815|silencer 2 → exhaust_run 21#1 161|treatment inlet to flex line|wrong join|
|on_frame 218#1 probe cable|-1130,-800,1015 → -1230,-440,925|probe −3 → control unit 1434|exhaust sensor to controller|air|
|on_frame 218#2 probe cable|-1260,-800,1015 → -1360,-440,925|probe −3 → control unit 1551|exhaust sensor to controller|air|
|on_frame 218#3 probe cable|-1400,-800,1015 → -1500,-440,925|probe −3 → control unit 1678|exhaust sensor to controller|air|

### A · V · V8 and stack

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|vee 51#1 exhaust manifold|-371,474,1100 → 338,474,1137|vee 117#1 −7 → vee 52#1 58|collector to outer branch, capped end|air?|
|vee 52#1 exhaust branch|273,327,1070 → 250,468,1130|cylinder head −8 → vee 51#1 −28|bank to manifold|right|
|vee 52#2 exhaust branch|86,327,1060 → 63,468,1120|cylinder head −8 → vee 51#1 −28|bank to manifold|right|
|vee 52#3 exhaust branch|-102,327,1050 → -125,468,1110|cylinder head −8 → vee 51#1 −28|bank to manifold|right|
|vee 52#4 exhaust branch|-290,327,1040 → -313,468,1100|cylinder head −8 → vee 51#1 −28|bank to manifold|right|
|vee 60#1 fuel pipe|296,189,1215 → 288,81,1167|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#2 fuel pipe|108,189,1205 → 101,81,1157|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#3 fuel pipe|-80,189,1196 → -87,81,1147|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#4 fuel pipe|-267,189,1186 → -275,81,1137|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 51#2 exhaust manifold|-405,-474,1098 → 304,-474,1136|vee 117#2 −31 → vee 52#5 58|collector to outer branch, capped end|air?|
|vee 52#5 exhaust branch|239,-327,1068 → 216,-468,1128|cylinder head −8 → vee 51#2 −28|bank to manifold|right|
|vee 52#6 exhaust branch|52,-327,1058 → 29,-468,1118|cylinder head −8 → vee 51#2 −28|bank to manifold|right|
|vee 52#7 exhaust branch|-136,-327,1048 → -159,-468,1109|cylinder head −8 → vee 51#2 −28|bank to manifold|right|
|vee 52#8 exhaust branch|-324,-327,1038 → -347,-468,1099|cylinder head −8 → vee 51#2 −28|bank to manifold|right|
|vee 60#5 fuel pipe|262,-189,1213 → 254,-81,1165|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#6 fuel pipe|74,-189,1204 → 67,-81,1155|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#7 fuel pipe|-114,-189,1194 → -121,-81,1145|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|vee 60#8 fuel pipe|-301,-189,1184 → -309,-81,1135|cylinder head 8 → fuel rail ∅|injector to bank rail|missing rail|
|inline 311#1 compressor pipe|-456,285,937 → -591,296,837|compressor head 12 → air tank 1655|compressor to dryer then tank|missing dryer|
|vee 117#1 exhaust pipe|-364,470,1097 → -526,140,1231|vee 51#1 −7 → vee 156#1 −10|bank collector to turbo Y|right|
|vee 117#2 exhaust pipe|-364,-470,1097 → -526,-140,1231|vee 51#2 −29 → vee 156#2 −9|bank collector to turbo Y|right|
|vee 123#1 water pipe|187,-274,805 → 415,165,804|oil cooler −10 → water pump 257|cooler to water circuit|air?|
|vee 130#1 loom|9,304,864 → 337,256,905|plug 0 → vee 148#1 421|ECU to bank harness|air|
|vee 130#2 loom|7,304,904 → 337,256,905|plug 0 → vee 148#1 421|ECU to bank harness|air|
|vee 130#3 loom|5,304,944 → 337,256,905|plug 0 → vee 148#1 421|ECU to bank harness|air|
|vee 131#1 starter cable|-285,-298,925 → 257,-248,911|starter post 19 → alternator post 427|starter to charging stud|air|
|vee 132#1 oil dipstick|-140,-248,650 → -161,-288,899|engine block 10 → oil dipstick grip 0|sump guide to handle|check guide|
|vee 148#1 loom|-364,165,1284 → 236,150,1311|vee 151#4 15 → control unit 420|branch harness to ECU|air|
|vee 151#1 loom|190,172,1330 → 214,218,1294|vee 148#1 −6 → plug 72|harness to injector plug|air|
|vee 151#2 loom|2,172,1320 → 26,218,1285|vee 148#1 −9 → plug 72|harness to injector plug|air|
|vee 151#3 loom|-186,172,1311 → -162,218,1275|vee 148#1 −9 → plug 72|harness to injector plug|air|
|vee 151#4 loom|-374,172,1301 → -350,218,1265|vee 148#1 11 → plug 72|harness to injector plug|air|
|vee 148#2 loom|-364,-165,1284 → 236,-150,1311|vee 151#8 15 → control unit 572|branch harness to ECU|air|
|vee 151#5 loom|190,-172,1330 → 214,-218,1294|vee 148#2 −6 → plug 72|harness to injector plug|air|
|vee 151#6 loom|2,-172,1320 → 26,-218,1285|vee 148#2 −9 → plug 72|harness to injector plug|air|
|vee 151#7 loom|-186,-172,1311 → -162,-218,1275|vee 148#2 −9 → plug 72|harness to injector plug|air|
|vee 151#8 loom|-374,-172,1301 → -350,-218,1265|vee 148#2 11 → plug 72|harness to injector plug|air|
|_draw 415#1 oil pipe|-506,0,1240 → -490,-130,1019|turbo bearing −2 → engine block 28|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|-519,122,1390 → -629,110,1341|wastegate 0 → turbo turbine 37|actuator to wastegate lever|missing lever|
|vee 156#1 exhaust manifold|-526,150,1226 → -603,72,1201|vee 117#1 −11 → turbo turbine −1|Y to turbine|near|
|vee 156#2 exhaust manifold|-526,-150,1226 → -603,42,1196|vee 117#2 −11 → turbo turbine 5|Y to turbine|near|
|vee 158#1 exhaust pipe|-684,0,1277 → -786,-500,917|turbo turbine 49 (bore) → exhaust bellows −57|turbine bore to flex|right|
|vee 165#1 charge air pipe|209,0,1254 → 426,240,1210|intake manifold −10 → cooling 92#1 −15|manifold to cold sleeve|right|
|vee 166#1 air intake pipe|-331,0,1296 → -368,180,1429|turbo compressor 55 (bore) → behind_cab85 ∅|turbo bore to cleaner|air|
|vee 167#1 charge air pipe|-424,-40,1383 → 482,-365,1203|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|ring|
|inline 471#1 water pipe|407,-134,1101 → 513,-254,997|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-794,-55,990 → -1222,-170,854|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-794,55,990 → -983,196,878|plug 0 → plug 0|controller to side plug|right|
|exhaust_run 21#1 exhaust pipe|-780,-500,827 → -1027,-535,844|exhaust bellows −58 → behind_cab 44#1 −51|flex to treatment inlet|wrong join|
|cooling 65#1 air conditioning pipe|1070,255,1248 → 556,350,1435|condenser −2 → cooling compressor 375|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1515 → 479,-186,1363|water tank −10 → cooling 83#1 42|header to hot branch|air + blade|
|cooling 83#1 water hose|429,-126,1343 → 900,-310,1365|thermostat 21 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|513,-254,997 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring + blade|
|cooling 92#1 charge air hose|411,240,1211 → 476,240,1211|vee 165#1 −2 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|471,240,1211 → 960,390,1327|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|ring|
|cooling 94#1 charge air hose|940,390,1327 → 990,384,1327|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|467,-365,1203 → 532,-365,1203|vee 167#1 −7 → cooling 93#2 −5|engine pipe to charge pipe|ring|
|cooling 93#2 charge air pipe|527,-365,1203 → 960,-390,1327|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|ring + blade|
|cooling 94#2 charge air hose|940,-390,1327 → 990,-384,1327|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 114#1 battery cable|-1090,580,675 → -1150,450,855|battery box −15 → starter post 1112|battery to starter|air|
|on_frame 114#2 battery cable|-1150,580,675 → -1230,450,835|battery box −15 → engine block 777|negative to earth via frame|missing bond|
|on_frame 32#1 tank cap chain|-1832,999,953 → -1907,979,935|tank cap −3 → fuel tank 4|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-2370,760,970 → -2482,440,915|level sender −2 → filter head 2838|pickup to filtration|air|
|on_frame 77#1 fuel hose|-2394,760,970 → -2542,440,895|level sender −2 → inline270 ∅|tank return to spill circuit|air|
|on_frame 114#3 battery cable|-1090,-580,675 → -1150,-450,855|battery box −15 → starter post 867|battery to starter|air|
|on_frame 114#4 battery cable|-1150,-580,675 → -1230,-450,835|battery box −15 → engine block 777|negative to earth via frame|missing bond|
|on_frame 32#2 tank cap chain|-1832,-994,973 → -1907,-974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#2 fuel hose|-2385,-760,957 → -2497,-440,915|level sender −2 → filter head 2922|pickup to filtration|air|
|on_frame 77#2 fuel hose|-2409,-760,957 → -2557,-440,895|level sender −2 → inline270 ∅|tank return to spill circuit|air|
|behind_cab 44#1 exhaust|-1045,-860,1115 → -1025,-450,835|silencer −40 → exhaust_run 21#1 30|upright can to exhaust run|wrong join|
|behind_cab 45#1 exhaust|-1045,-860,1755 → -1205,-860,3245|silencer −20 → exhaust end 1|can to outlet|right|

### A · O · old diesel and manual

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 259#1 charge air pipe|448,253,1282 → 603,265,1471|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 297#1 fuel pipe|228,255,1105 → 398,174,1345|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 297#2 fuel pipe|164,255,1102 → 240,174,1337|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 297#3 fuel pipe|101,255,1098 → 81,174,1329|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 297#4 fuel pipe|37,255,1095 → -77,174,1320|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 297#5 fuel pipe|-27,255,1092 → -235,174,1312|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 297#6 fuel pipe|-91,255,1088 → -393,174,1304|pump outlet −5 → cylinder head −2|pump to injector in head|right|
|inline 329#1 fuel pipe|-272,203,1019 → 413,203,934|filter head 101 → injection pump 122|filter to pump|wrong|
|inline 330#1 water pipe|-260,233,784 → 554,172,932|water gallery 294 → water pump 231|block waterway to pump|air|
|inline 316#1 compressor pipe|-340,259,1173 → -586,294,902|compressor head 3 → air tank 1617|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-227,269,923 → -314,219,666|steering pump −48 → steering gear 741|pump to steering gear|air|
|inline 382#1 exhaust manifold|-412,-244,1223 → 426,-244,1267|inline 384#6 9 → inline 384#1 9|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|401,-174,1275 → 382,-244,1264|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|243,-174,1267 → 224,-244,1256|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|85,-174,1259 → 66,-244,1248|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-73,-174,1250 → -53,-244,1242|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-231,-174,1242 → -211,-244,1233|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-389,-174,1234 → -369,-244,1225|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|13,-365,1192 → 40,-235,1337|turbo bearing 0 → cylinder head 59|bearing to oil gallery|air|
|_draw 415#1 oil pipe|18,-365,1098 → 34,-235,881|turbo bearing −2 → engine block 57|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|4,-485,1246 → -103,-473,1198|wastegate 0 → turbo turbine 25|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|-6,-244,1244 → -78,-294,1070|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-148,-365,1135 → -535,-560,885|turbo turbine 38 (bore) → exhaust bellows −56|turbine bore to flex|right|
|inline 409#1 air intake pipe|190,-365,1153 → 277,-345,1408|turbo compressor 54 (bore) → behind_cab 85#1 1352|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|99,-404,1238 → 612,-406,1350|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-336,-188,1090 → 595,-184,1089|water gallery 329 → inline 471#1 10|water gallery to pump elbow|air?|
|inline 418#1 loom|-383,-245,853 → 502,-179,959|starter solenoid 35 → plug ∅|starter control to engine harness|air|
|inline 419#1 starter cable|-285,-290,893 → 444,-225,926|starter post 43 → alternator post 449|starter to charging stud|air|
|inline 422#1 loom|-394,-191,1052 → 395,-187,1094|control unit ∅ → plug ∅|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-439,-261,950 → 220,-193,999|inline 382#1 241 → intake manifold 469|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|79,-225,623 → 65,-226,1091|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-288,-261,938 → -217,-235,741|starter post 0 → on_frame 114#1 2471|starter to battery feed|air|
|inline 438#1 breather hose|475,-219,1090 → 421,-158,1370|oil separator −3 → valve cover 15|separator to top cover|check|
|inline 471#1 water pipe|614,-161,1122 → 719,-281,1017|water pump −12 → cooling 86#1 0|water pump to radiator return|ring|
|gears 219#1 shifting rod|-960,0,970 → -730,-300,962|shifting tower −19 → gear lever ∅|selector to cab linkage|missing linkage|
|gears 228#1 air pipe|-1293,-185,820 → -1010,-90,965|range valve 0 → shifting housing 14|range valve to pilot control|air|
|gears 228#2 air pipe|-1333,-185,818 → -991,-90,976|range valve 0 → shifting housing 24|range valve to pilot control|air|
|cooling 65#1 air conditioning pipe|1070,255,1241 → 763,350,1425|condenser −2 → cooling compressor 321|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1505 → 684,-213,1424|water tank −10 → cooling 83#1 39|header to hot branch|air + blade|
|cooling 83#1 water hose|634,-153,1404 → 900,-310,1355|thermostat 22 → radiator tank −7|thermostat to radiator top|short + blade|
|cooling 86#1 water hose|719,-281,1017 → 900,-310,825|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|588,265,1470 → 653,265,1470|inline 259#1 −7 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|648,265,1470 → 960,390,1319|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1319 → 990,384,1319|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|597,-406,1350 → 662,-406,1350|inline 410#1 −15 → cooling 93#2 −5|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|657,-406,1350 → 960,-390,1319|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|right|
|cooling 94#2 charge air hose|940,-390,1319 → 990,-384,1319|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 32#1 tank cap chain|-1242,994,973 → -1317,974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1795,760,957 → -1907,440,915|level sender −2 → filter head 1727|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1819,760,957 → -1967,440,895|level sender −2 → injection pump 1803|tank return to spill circuit|air|
|on_frame 32#2 tank cap chain|-1242,-994,973 → -1317,-974,955|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#2 fuel hose|-1795,-760,957 → -1907,-440,915|level sender −2 → filter head 1835|pickup to filtration|air|
|on_frame 77#2 fuel hose|-1819,-760,957 → -1967,-440,895|level sender −2 → injection pump 1916|tank return to spill circuit|air|
|on_frame 114#1 battery cable|-2688,-580,675 → -2748,-450,855|battery box −15 → starter post 2451|battery to starter|air|
|on_frame 114#2 battery cable|-2748,-580,675 → -2828,-450,835|battery box −15 → engine block 2370|negative to earth via frame|missing bond|
|behind_cab 85#1 intake hose|-995,820,1115 → -910,300,1015|air intake −50 → inline 409#1 1260|snorkel to turbo via cleaner|air|

### A · P · 6×6 with transfer

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|inline 252#1 charge air pipe|429,249,1304 → 585,261,1492|intake manifold −20 → cooling 92#1 −15|manifold to cold sleeve|right|
|inline 270#1 fuel rail|-357,214,1343 → 421,214,1384|rail sensor 0 → cap|rail sensor to blind end|right|
|inline 274#1 fuel pipe|410,214,1396 → 386,168,1378|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#2 fuel pipe|269,214,1388 → 244,168,1371|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#3 fuel pipe|127,214,1381 → 103,168,1363|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#4 fuel pipe|-14,214,1373 → -39,168,1356|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#5 fuel pipe|-156,214,1366 → -180,168,1349|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 274#6 fuel pipe|-297,214,1358 → -322,168,1341|inline 270#1 −4 → cylinder head −1|rail to injector in head|right|
|inline 277#1 loom|437,180,1450 → -353,249,1163|plug 38 → control unit 396|injector plugs to ECU|air|
|inline 329#1 fuel pipe|-192,199,1050 → 393,199,960|filter head 85 → fuel pump 722|filter to pump|wrong|
|inline 330#1 water pipe|-180,228,815 → 534,168,957|water gallery 283 → water pump 222|block waterway to pump|air|
|inline 316#1 compressor pipe|-260,255,1200 → -506,290,933|compressor head 3 → air tank 1498|compressor to dryer then tank|missing dryer|
|inline 319#1 steering pipe|-147,265,950 → -234,215,697|steering pump −48 → steering gear 668|pump to steering gear|air|
|inline 348#1 loom|215,261,867 → 257,209,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#2 loom|212,261,919 → 257,209,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 348#3 loom|210,261,970 → 257,209,1218|plug 0 → inline 349#1 3|ECU plugs to common loom|near|
|inline 349#1 loom|255,211,1208 → -163,261,1266|inline 348#1 −7 → inline 277#1 172|loom junction to injector harness|air|
|inline 350#1 loom|227,206,1182 → -114,211,1094|inline 348#2 22 → plug 295|ECU loom to side sensors|air|
|inline 352#1 loom|269,213,954 → 571,181,819|control unit 43 → alternator post 223|ECU to front accessory harness|air|
|inline 367#1 fuel hose|-6,251,1029 → -116,221,1229|filter head 0 → fuel pump 175|filter to fuel pump|wrong|
|inline 369#1 fuel pipe|-323,239,1248 → -337,214,1372|fuel pump 4 → inline 270#1 12|high pressure pump to rail|air|
|inline 382#1 exhaust manifold|-338,-240,1248 → 412,-240,1287|inline 384#6 7 → inline 384#1 7|outer branches to common exhaust log|capped log|
|inline 384#1 exhaust branch|390,-170,1296 → 371,-240,1285|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#2 exhaust branch|249,-170,1288 → 229,-240,1277|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#3 exhaust branch|107,-170,1281 → 88,-240,1270|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#4 exhaust branch|-34,-170,1274 → -14,-240,1265|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#5 exhaust branch|-176,-170,1266 → -155,-240,1257|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|inline 384#6 exhaust branch|-317,-170,1259 → -297,-240,1250|cylinder head −4 → inline 382#1 −35|head to manifold|right|
|_draw 414#1 oil pipe|42,-366,1226 → 68,-236,1377|turbo bearing 0 → cylinder head 67|bearing to oil gallery|air|
|_draw 415#1 oil pipe|47,-366,1128 → 63,-236,901|turbo bearing −2 → engine block 60|bearing drain to crankcase|air?|
|_draw 417#1 wastegate|33,-491,1282 → -79,-479,1232|wastegate 0 → turbo turbine 26|actuator to wastegate lever|missing lever|
|inline 394#1 exhaust manifold|24,-240,1267 → -54,-292,1098|inline 382#1 −35 → turbo turbine 0|manifold to turbine|right|
|inline 400#1 exhaust pipe|-126,-366,1167 → -455,-560,916|turbo turbine 40 (bore) → exhaust bellows −57|turbine bore to flex|right|
|inline 409#1 air intake pipe|226,-366,1185 → 313,-346,1440|turbo compressor 57 (bore) → behind_cab85 ∅|turbo bore to air cleaner via duct|air|
|inline 410#1 charge air pipe|131,-407,1274 → 592,-409,1384|turbo compressor 0 → cooling 92#2 −15|compressor to hot sleeve|right|
|inline 413#1 water pipe|-255,-185,1111 → 576,-181,1105|water gallery 324 → inline 471#1 13|water gallery to pump elbow|air?|
|inline 418#1 loom|-303,-240,883 → 482,-175,985|starter solenoid 35 → plug 492|starter control to engine harness|air|
|inline 419#1 starter cable|-205,-285,924 → 424,-220,952|starter post 43 → alternator post 439|starter to charging stud|air|
|inline 422#1 loom|-313,-189,1073 → 376,-185,1109|control unit 514 → plug 459|engine harness to sensors|air|
|inline 423#1 exhaust gas pipe|-358,-256,971 → 200,-189,1015|inline 382#1 244 → intake manifold 465|exhaust via EGR cooler to intake|wrong route|
|inline 433#1 oil dipstick|59,-220,653 → 45,-223,1107|engine block 0 → oil dipstick grip 0|sump guide to handle|check guide|
|inline 435#1 starter cable|-208,-256,969 → -137,-230,772|starter post 0 → on_frame 114#1 1174|starter to battery feed|air|
|inline 438#1 breather hose|455,-215,1116 → 400,-154,1401|oil separator −3 → valve cover −13|separator to top cover|right|
|inline 471#1 water pipe|594,-158,1141 → 700,-278,1037|water pump −12 → cooling 86#1 0|water pump to radiator return|right|
|gears 133#1 loom|-714,-55,976 → -1142,-170,840|plug 0 → range gears 14|controller to range sensor|air|
|gears 134#1 loom|-714,55,976 → -903,196,864|plug 0 → plug 0|controller to side plug|right|
|gears 144#1 water hose|-1145,215,789 → -584,315,879|retarder cooler −8 → radiator tank 1476|retarder to coolant circuit|air|
|gears 144#2 water hose|-1140,215,694 → -579,315,784|retarder cooler −8 → radiator tank 1471|retarder to coolant circuit|air|
|gears 246#1 hydraulic hose|-1356,235,613 → -1719,345,664|hydraulic pump −6 → hydraulic tank ∅|large suction to tank|missing tank|
|gears 247#1 hydraulic hose|-1411,185,610 → -1719,290,674|hydraulic pump −4 → tip valve ∅|pressure to tip valve|missing valve|
|cooling 65#1 air conditioning pipe|1070,255,1286 → 743,350,1476|condenser −2 → cooling compressor 348|condenser to refrigerant circuit|air|
|cooling 73#1 water hose|880,-270,1556 → 665,-210,1439|water tank −10 → cooling 83#1 41|header to hot branch|air + blade|
|cooling 83#1 water hose|615,-150,1419 → 900,-310,1406|thermostat 22 → radiator tank −7|thermostat to radiator top|short|
|cooling 86#1 water hose|700,-278,1037 → 900,-310,856|inline 471#1 0 → radiator tank −7|pump elbow to radiator bottom|ring|
|cooling 92#1 charge air hose|570,261,1493 → 635,261,1493|inline 252#1 −14 → cooling 93#1 −2|engine pipe to charge pipe|right|
|cooling 93#1 charge air pipe|630,261,1493 → 960,390,1366|cooling 92#1 −5 → cooling 94#1 −20|between sleeves|right|
|cooling 94#1 charge air hose|940,390,1366 → 990,384,1366|cooling 93#1 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|cooling 92#2 charge air hose|577,-409,1384 → 642,-409,1384|inline 410#1 −15 → cooling 93#2 −5|engine pipe to charge pipe|right|
|cooling 93#2 charge air pipe|637,-409,1384 → 960,-390,1366|cooling 92#2 −5 → cooling 94#2 −20|between sleeves|right|
|cooling 94#2 charge air hose|940,-390,1366 → 990,-384,1366|cooling 93#2 −20 → charge air cooler tank 13|pipe to charge cooler|offset sleeve*|
|on_frame 114#1 battery cable|-1070,580,706 → -1130,450,886|battery box −15 → starter post 1146|battery to starter|air|
|on_frame 114#2 battery cable|-1130,580,706 → -1210,450,866|battery box −15 → engine block 860|negative to earth via frame|missing bond|
|on_frame 32#1 tank cap chain|-1222,-994,1004 → -1297,-974,986|tank cap −3 → fuel tank 14|cap tether to neck anchor|air|
|on_frame 76#1 fuel hose|-1775,-760,988 → -1887,-440,946|level sender −2 → filter head 1877|pickup to filtration|air|
|on_frame 77#1 fuel hose|-1799,-760,988 → -1947,-440,926|level sender −2 → inline 270#1 1762|tank return to spill circuit|air|

### B · site 8×4

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 167#1 pipe|-950,402,986 → -7040,402,986|brake valve 3806.5 → brake valve 792.1|header → valve or harness → loads|open|
|rails 167#2 pipe|-950,402,968 → -7040,402,968|brake valve 3806.2 → brake valve 790.6|header → valve or harness → loads|open|
|rails 167#3 pipe|-950,402,950 → -7040,402,950|brake valve 3806 → brake valve 789.6|header → valve or harness → loads|open|
|rails 167#4 pipe|-950,387,977 → -7040,387,977|brake valve 3806 → brake valve 790|header → valve or harness → loads|open|
|rails 167#5 pipe|-950,385,954 → -7040,385,954|brake valve 3805.7 → brake valve 788.3|header → valve or harness → loads|open|
|rails 167#6 pipe|-950,-398,976 → -7040,-398,976|brake valve 3861.1 → brake valve 1019.7|header → valve or harness → loads|open|
|rails 167#7 pipe|-950,-402,946 → -7040,-402,946|brake valve 3861.4 → brake valve 1020.8|header → valve or harness → loads|open|
|rails 167#8 pipe|-950,-383,952 → -7040,-383,952|brake valve 3858.3 → brake valve 1009.1|header → valve or harness → loads|open|
|rails 173#1 brake hose|-4820,240,876 → -5120,220,686|brake valve 0 → axle 128#5 178|valve to paired brake feeds|air|
|rails 173#2 brake hose|-6190,240,876 → -6490,220,686|brake valve 0 → axle 128#7 178|valve to paired brake feeds|air|
|axle 114#1 steering arm|-30,891,441 → -200,810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#1 brake hose|-115,730,672 → -220,360,846|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#1 sensor cable|-40,825,496 → -130,360,806|hub carrier 5 → rails 167#5 831.7|hub pickup to ABS loom|missing pickup|
|axle 114#2 steering arm|-30,-891,441 → -200,-810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#2 brake hose|-115,-730,672 → -220,-360,846|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#2 sensor cable|-40,-825,496 → -130,-360,806|hub carrier 5 → rails 167#7 831.4|hub pickup to ABS loom|missing pickup|
|axle 152#1 steering hose|600,485,946 → 0,300,946|steering gear 22.4 → steering pump ∅|box to pressure and return|air|
|axle 152#2 steering hose|600,525,946 → -50,300,906|steering gear 19.8 → steering pump ∅|box to pressure and return|air|
|springs 164#1 stabiliser|-420,-455,456 → -420,455,456|springs 166#2 −10 → springs 166#1 −10|torsion bar to arms|right|
|springs 166#1 stabiliser|-420,445,456 → -60,525,506|springs 164#1 −10 → front axle 38.9|arm to axle clamp|check anchor|
|springs 166#2 stabiliser|-420,-445,456 → -60,-525,506|springs 164#1 −10 → front axle 38.9|arm to axle clamp|check anchor|
|axle 114#3 steering arm|-2025,891,441 → -2195,810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#3 brake hose|-2110,730,672 → -2215,360,846|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#3 sensor cable|-2035,825,496 → -2125,360,806|hub carrier 5 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 114#4 steering arm|-2025,-891,441 → -2195,-810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#4 brake hose|-2110,-730,672 → -2215,-360,846|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#4 sensor cable|-2035,-825,496 → -2125,-360,806|hub carrier 5 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|springs 164#2 stabiliser|-2415,-455,456 → -2415,455,456|springs 166#4 −10 → springs 166#3 −10|torsion bar to arms|right|
|springs 166#3 stabiliser|-2415,445,456 → -2055,525,506|springs 164#2 −10 → axle housing 2933.1|arm to axle clamp|check anchor|
|springs 166#4 stabiliser|-2415,-445,456 → -2055,-525,506|springs 164#2 −10 → axle housing 2933.1|arm to axle clamp|check anchor|
|guards 53#1 mudguard stay|-1662,425,856 → -1662,1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#2 mudguard stay|-2328,425,856 → -2328,1183,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|
|guards 53#3 mudguard stay|-1662,-425,856 → -1662,-1183,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#4 mudguard stay|-2328,-425,856 → -2328,-1183,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|
|driven 99#1 lock hose|-4967,165,678 → -5100,215,843|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|driven 99#2 lock hose|-4802,102,711 → -5100,152,876|lock cylinder −8.7 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#5 brake hose|-5215,768,672 → -5320,360,846|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#5 sensor cable|-5140,862,496 → -5230,360,806|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#6 brake hose|-5215,-768,672 → -5320,-360,846|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#6 sensor cable|-5140,-862,496 → -5230,-360,806|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|guards 53#5 mudguard stay|-4767,425,856 → -4767,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#6 mudguard stay|-5433,425,856 → -5433,1205,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|
|guards 53#7 mudguard stay|-4767,-425,856 → -4767,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#8 mudguard stay|-5433,-425,856 → -5433,-1205,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|
|driven 99#3 lock hose|-6337,165,678 → -6470,215,843|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#7 brake hose|-6585,768,672 → -6690,360,846|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#7 sensor cable|-6510,862,496 → -6600,360,806|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#8 brake hose|-6585,-768,672 → -6690,-360,846|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#8 sensor cable|-6510,-862,496 → -6600,-360,806|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|guards 53#9 mudguard stay|-6137,425,856 → -6137,1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#10 mudguard stay|-6803,425,856 → -6803,1205,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|
|guards 53#11 mudguard stay|-6137,-425,856 → -6137,-1205,985|mudguard stay foot 0 → mudguard 25|foot to clamped stay, free tip|free tip|
|guards 53#12 mudguard stay|-6803,-425,856 → -6803,-1205,985|mudguard stay foot 0 → mudguard 24.8|foot to clamped stay, free tip|free tip|

### B · Z · electric with final_drive electric

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|axle 114#1 steering arm|-30,891,410 → -200,810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#1 brake hose|-115,730,641 → -220,360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#1 sensor cable|-40,825,465 → -130,360,775|hub carrier 5 → rails 167#5 831.7|hub pickup to ABS loom|missing pickup|
|axle 114#2 steering arm|-30,-891,410 → -200,-810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#2 brake hose|-115,-730,641 → -220,-360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#2 sensor cable|-40,-825,465 → -130,-360,775|hub carrier 5 → rails 167#7 831.4|hub pickup to ABS loom|missing pickup|
|axle 152#1 steering hose|600,485,915 → 0,300,915|steering gear 22.4 → steering pump ∅|box to pressure and return|air|
|axle 152#2 steering hose|600,525,915 → -50,300,875|steering gear 19.8 → steering pump ∅|box to pressure and return|air|
|springs 164#1 stabiliser|-360,-450,425 → -360,450,425|springs 166#2 −10 → springs 166#1 −10|torsion bar to arms|right|
|springs 166#1 stabiliser|-360,440,425 → -60,520,475|springs 164#1 −10 → front axle 41.4|arm to axle clamp|check anchor|
|springs 166#2 stabiliser|-360,-440,425 → -60,-520,475|springs 164#1 −10 → front axle 41.4|arm to axle clamp|check anchor|
|driven 141#1 high-voltage cable|-2775,-100,675 → -2400,-335,815|motor terminal 5 → inverter ∅|motor phases to inverter|missing inverter|
|driven 141#2 high-voltage cable|-2775,-145,675 → -2400,-351,815|motor terminal 50 → inverter ∅|motor phases to inverter|missing inverter|
|driven 141#3 high-voltage cable|-2775,-190,675 → -2400,-367,815|motor terminal 95 → inverter ∅|motor phases to inverter|missing inverter|
|driven 141#4 high-voltage cable|-3225,-100,675 → -2400,-335,815|motor terminal 5 → inverter ∅|motor phases to inverter|missing inverter|
|driven 141#5 high-voltage cable|-3225,-145,675 → -2400,-351,815|motor terminal 50 → inverter ∅|motor phases to inverter|missing inverter|
|driven 141#6 high-voltage cable|-3225,-190,675 → -2400,-367,815|motor terminal 95 → inverter ∅|motor phases to inverter|missing inverter|
|axle 128#3 brake hose|-3115,768,641 → -3220,360,815|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#3 sensor cable|-3040,862,465 → -3130,360,775|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#4 brake hose|-3115,-768,641 → -3220,-360,815|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#4 sensor cable|-3040,-862,465 → -3130,-360,775|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|springs 164#2 stabiliser|-3640,-465,425 → -3640,465,425|springs 166#4 −10 → springs 166#3 −10|torsion bar to arms|right|
|springs 166#3 stabiliser|-3640,455,425 → -3060,535,475|springs 164#2 −10 → axle housing −11.1|arm to axle clamp|check anchor|
|springs 166#4 stabiliser|-3640,-455,425 → -3060,-535,475|springs 164#2 −10 → axle housing −11.1|arm to axle clamp|check anchor|
|axle 128#5 brake hose|-4485,772,641 → -4590,360,815|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#5 sensor cable|-4410,867,465 → -4500,360,775|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#6 brake hose|-4485,-772,641 → -4590,-360,815|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#6 sensor cable|-4410,-867,465 → -4500,-360,775|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|springs 164#3 stabiliser|-5010,-465,425 → -5010,465,425|springs 166#6 −10 → springs 166#5 −10|torsion bar to arms|right|
|springs 166#5 stabiliser|-5010,455,425 → -4430,535,475|springs 164#3 −10 → spring beam 133.6|arm to axle clamp|check anchor|
|springs 166#6 stabiliser|-5010,-455,425 → -4430,-535,475|springs 164#3 −10 → spring beam 133.6|arm to axle clamp|check anchor|

### B · D · long_round hydraulic front assist and hydraulic suspension both ends

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|axle 114#1 steering arm|-30,891,410 → -200,810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#1 brake hose|-115,730,641 → -220,360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#1 sensor cable|-40,825,465 → -130,360,775|hub carrier 5 → rails 167#5 831.7|hub pickup to ABS loom|missing pickup|
|axle 114#2 steering arm|-30,-891,410 → -200,-810,405|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#2 brake hose|-115,-730,641 → -220,-360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#2 sensor cable|-40,-825,465 → -130,-360,775|hub carrier 5 → rails 167#7 831.4|hub pickup to ABS loom|missing pickup|
|axle 152#1 steering hose|600,485,915 → 0,300,915|steering gear 22.4 → steering pump ∅|box to pressure and return|air|
|axle 152#2 steering hose|600,525,915 → -50,300,875|steering gear 19.8 → steering pump ∅|box to pressure and return|air|
|driven 197#1 drive hose|-55,958,640 → -868,335,885|hub motor port −0.5 → drive valve block 2|hub to valve block|near|
|driven 197#2 drive hose|-10,958,640 → -868,335,850|hub motor port −0.5 → drive valve block 2|hub to valve block|near|
|driven 197#3 drive hose|35,958,640 → -868,335,815|hub motor port 7.5 → drive valve block 2|hub to valve block|near|
|driven 202#1 drive pipe|-1150,340,820 → -1420,60,715|drive valve block 0 → gearbox 20|valve block to gearbox pump|missing pump|
|driven 202#2 drive pipe|-1150,340,880 → -1420,60,775|drive valve block 0 → gearbox 20|valve block to gearbox pump|missing pump|
|driven 197#4 drive hose|-55,-958,640 → -868,-335,885|hub motor port −0.5 → drive valve block 2|hub to valve block|near|
|driven 197#5 drive hose|-10,-958,640 → -868,-335,850|hub motor port −0.5 → drive valve block 2|hub to valve block|near|
|driven 197#6 drive hose|35,-958,640 → -868,-335,815|hub motor port 7.5 → drive valve block 2|hub to valve block|near|
|driven 202#3 drive pipe|-1150,-340,820 → -1420,-60,715|drive valve block 0 → gearbox 20|valve block to gearbox pump|missing pump|
|driven 202#4 drive pipe|-1150,-340,880 → -1420,-60,775|drive valve block 0 → gearbox 20|valve block to gearbox pump|missing pump|
|springs 485#1 suspension hose|10,510,819 → -200,538,550|accumulator 2 → suspension cylinder −4.9|sphere to strut|near|
|springs 486#1 suspension pipe|30,510,949 → 110,410,935|accumulator 0 → level valve 512.4|sphere to levelling circuit|air|
|springs 485#2 suspension hose|10,-510,819 → -200,-538,550|accumulator 2 → suspension cylinder −4.9|sphere to strut|near|
|springs 486#2 suspension pipe|30,-510,949 → 110,-410,935|accumulator 0 → level valve 854.8|sphere to levelling circuit|air|
|springs 164#1 stabiliser|-360,-450,425 → -360,450,425|springs 166#2 −10 → springs 166#1 −10|torsion bar to arms|right|
|springs 166#1 stabiliser|-360,440,425 → -60,520,475|springs 164#1 −10 → front axle 41.4|arm to axle clamp|check anchor|
|springs 166#2 stabiliser|-360,-440,425 → -60,-520,475|springs 164#1 −10 → front axle 41.4|arm to axle clamp|check anchor|
|springs 503#1 level lever|-420,330,800 → -290,330,780|level valve 7.5 → springs 504#1 0|valve to height rod|air|
|springs 504#1 level rod|-290,330,780 → -260,330,555|springs 503#1 0 → cylinder bracket 71.7|height lever to axle tab|missing tab|
|driven 99#1 lock hose|-3567,165,648 → -3700,215,813|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#3 brake hose|-3815,768,641 → -3920,360,815|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#3 sensor cable|-3740,862,465 → -3830,360,775|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#4 brake hose|-3815,-768,641 → -3920,-360,815|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#4 sensor cable|-3740,-862,465 → -3830,-360,775|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|springs 485#3 suspension hose|-3720,510,819 → -3500,538,550|accumulator 2 → suspension cylinder −4.9|sphere to strut|near|
|springs 486#3 suspension pipe|-3700,510,949 → -3620,410,935|accumulator 0 → level valve 238.5|sphere to levelling circuit|air|
|springs 485#4 suspension hose|-3720,-510,819 → -3500,-538,550|accumulator 2 → suspension cylinder −4.9|sphere to strut|near|
|springs 486#4 suspension pipe|-3700,-510,949 → -3620,-410,935|accumulator 0 → level valve 701.7|sphere to levelling circuit|air|
|springs 164#2 stabiliser|-4340,-465,425 → -4340,465,425|springs 166#4 −10 → springs 166#3 −10|torsion bar to arms|right|
|springs 166#3 stabiliser|-4340,455,425 → -3760,535,475|springs 164#2 −10 → axle housing −11.1|arm to axle clamp|check anchor|
|springs 166#4 stabiliser|-4340,-455,425 → -3760,-535,475|springs 164#2 −10 → axle housing −11.1|arm to axle clamp|check anchor|
|springs 503#2 level lever|-3400,310,800 → -3530,310,780|level valve 7.5 → springs 504#2 0|valve to height rod|air|
|springs 504#2 level rod|-3530,310,780 → -3560,310,555|springs 503#2 0 → axle housing 57.6|height lever to axle tab|missing tab|

### B · I · long_round independent front

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|springs 568#1 steering arm|70,851,460 → 335,795,350|knuckle −18 → track rod end 17|upright to tie rod|air?|
|axle 128#1 brake hose|-115,730,641 → -220,360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#1 sensor cable|-40,825,465 → -130,360,775|hub carrier 5 → rails 167#5 831.7|hub pickup to ABS loom|missing pickup|
|springs 568#2 steering arm|70,-851,460 → 335,-795,350|knuckle −18 → track rod end 17|upright to tie rod|air?|
|axle 128#2 brake hose|-115,-730,641 → -220,-360,815|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#2 sensor cable|-40,-825,465 → -130,-360,775|hub carrier 5 → rails 167#7 831.4|hub pickup to ABS loom|missing pickup|
|springs 524#1 lower arm|250,340,330 → 12,780,330|lower arm eye pin −4.4 → ball joint −6.1|wishbone pin to ball|near|
|springs 524#2 lower arm|-250,340,330 → -12,780,330|lower arm eye pin −4.4 → ball joint −6.1|wishbone pin to ball|near|
|springs 524#3 upper arm|170,420,665 → 12,780,665|upper arm eye pin 1.5 → ball joint −17.4|wishbone pin to ball|near|
|springs 524#4 upper arm|-170,420,665 → -12,780,665|upper arm eye pin 1.5 → ball joint −17.4|wishbone pin to ball|near|
|springs 524#5 lower arm|250,-340,330 → 12,-780,330|lower arm eye pin −4.4 → ball joint −6.1|wishbone pin to ball|near|
|springs 524#6 lower arm|-250,-340,330 → -12,-780,330|lower arm eye pin −4.4 → ball joint −6.1|wishbone pin to ball|near|
|springs 524#7 upper arm|170,-420,665 → 12,-780,665|upper arm eye pin 1.5 → ball joint −17.4|wishbone pin to ball|near|
|springs 524#8 upper arm|-170,-420,665 → -12,-780,665|upper arm eye pin 1.5 → ball joint −17.4|wishbone pin to ball|near|
|springs 555#1 steering shaft|355,200,440 → 600,330,955|steering rack −10.5 → steering column ∅|rack to steering shaft|missing column joint|
|driven 99#1 lock hose|-3567,165,648 → -3700,215,813|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#3 brake hose|-3815,768,641 → -3920,360,815|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#3 sensor cable|-3740,862,465 → -3830,360,775|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#4 brake hose|-3815,-768,641 → -3920,-360,815|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#4 sensor cable|-3740,-862,465 → -3830,-360,775|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|springs 164#1 stabiliser|-4340,-465,425 → -4340,465,425|springs 166#2 −10 → springs 166#1 −10|torsion bar to arms|right|
|springs 166#1 stabiliser|-4340,455,425 → -3760,535,475|springs 164#1 −10 → axle housing −11.1|arm to axle clamp|check anchor|
|springs 166#2 stabiliser|-4340,-455,425 → -3760,-535,475|springs 164#1 −10 → axle housing −11.1|arm to axle clamp|check anchor|

### B · L · site 6×6 all locks

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|driven 99#1 lock hose|-133,-35,644 → 0,-85,808|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|axle 114#1 steering arm|-30,891,441 → -200,810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#1 brake hose|-115,730,672 → -220,360,966|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#1 sensor cable|-40,825,496 → -130,360,926|hub carrier 5 → rails 167#5 831.7|hub pickup to ABS loom|missing pickup|
|axle 114#2 steering arm|-30,-891,441 → -200,-810,436|knuckle 8 → track rod end −4|knuckle to cross rod|near|
|axle 128#2 brake hose|-115,-730,672 → -220,-360,966|brake cylinder 0.9 → front valve ∅|chamber to valve|missing valve|
|axle 129#2 sensor cable|-40,-825,496 → -130,-360,926|hub carrier 5 → rails 167#7 831.4|hub pickup to ABS loom|missing pickup|
|axle 152#1 steering hose|600,485,1066 → 0,300,1066|steering gear 22.4 → steering pump ∅|box to pressure and return|air|
|axle 152#2 steering hose|600,525,1066 → -50,300,1026|steering gear 19.8 → steering pump ∅|box to pressure and return|air|
|springs 164#1 stabiliser|-420,-455,456 → -420,455,456|springs 166#2 −10 → springs 166#1 −10|torsion bar to arms|right|
|springs 166#1 stabiliser|-420,445,456 → -60,525,506|springs 164#1 −10 → front axle ∅|arm to axle clamp|check anchor|
|springs 166#2 stabiliser|-420,-445,456 → -60,-525,506|springs 164#1 −10 → front axle ∅|arm to axle clamp|check anchor|
|driven 99#2 lock hose|-3467,165,644 → -3600,215,808|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|driven 99#3 lock hose|-3327,74,711 → -3600,124,876|lock cylinder −8.7 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#3 brake hose|-3715,768,672 → -3820,360,966|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#3 sensor cable|-3640,862,496 → -3730,360,926|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#4 brake hose|-3715,-768,672 → -3820,-360,966|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#4 sensor cable|-3640,-862,496 → -3730,-360,926|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|
|driven 99#4 lock hose|-4837,165,644 → -4970,215,808|lock cylinder −8.6 → lock valve ∅|lock actuator to solenoid|air|
|axle 128#5 brake hose|-5085,768,672 → -5190,360,966|brake cylinder 0.9 → brake valve 436.6|chamber to valve|air|
|axle 129#5 sensor cable|-5010,862,496 → -5100,360,926|hub carrier −35.8 → rails 167#5 138.9|hub pickup to ABS loom|missing pickup|
|axle 128#6 brake hose|-5085,-768,672 → -5190,-360,966|brake cylinder 0.9 → brake valve 747.3|chamber to valve|air|
|axle 129#6 sensor cable|-5010,-862,496 → -5100,-360,926|hub carrier −35.8 → rails 167#7 137.4|hub pickup to ABS loom|missing pickup|

### M · F · long_round reefer, side cooler, air tanks and tail lift

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|tail_lift 71#1 lift ram|-7717,475,434 → -7964,475,697|tail_lift 75#1 4 → tail_lift 71#2 −7|base eye to rod|near|
|tail_lift 71#2 lift ram|-7960,475,693 → -8126,475,870|tail_lift 71#1 −7 → tail_lift 75#2 −2|barrel to outer eye|near|
|tail_lift 71#3 lift ram|-7757,375,482 → -8106,375,782|tail_lift 75#3 10 → tail_lift 71#4 −8|base eye to rod|near|
|tail_lift 71#4 lift ram|-8100,375,776 → -8335,375,978|tail_lift 71#3 −8 → tail_lift 75#4 2|barrel to outer eye|near|
|tail_lift 71#5 lift ram|-7717,-475,434 → -7964,-475,697|tail_lift 75#5 4 → tail_lift 71#6 −7|base eye to rod|near|
|tail_lift 71#6 lift ram|-7960,-475,693 → -8126,-475,870|tail_lift 71#5 −7 → tail_lift 75#6 −2|barrel to outer eye|near|
|tail_lift 71#7 lift ram|-7757,-375,482 → -8106,-375,782|tail_lift 75#7 10 → tail_lift 71#8 −8|base eye to rod|near|
|tail_lift 71#8 lift ram|-8100,-375,776 → -8335,-375,978|tail_lift 71#7 −8 → tail_lift 75#8 2|barrel to outer eye|near|
|tail_lift 131#1 lift hose|-7575,550,615 → -7705,-420,515|lift pump 0 → tail_lift 71#7 41|pump to lifting ram|air|
|tail_lift 131#2 lift hose|-7575,526,615 → -7705,-396,515|lift pump 0 → tail_lift 71#7 30|pump to lifting ram|air|
|tail_lift 134#1 lift switch|-8310,-1100,995 → -8310,-1080,775|lift switch 67 → lift switch 83|switch guard to mounts|air|
|cooling 29#1 cooler pipe|-1150,720,855 → -1150,620,1135|cooler −60 → body floor 30|cooling unit to evaporator via floor|missing evaporator|
|cooling 29#2 cooler pipe|-1150,760,855 → -1150,660,1135|cooler −60 → body floor 30|cooling unit to evaporator via floor|missing evaporator|
|on_frame 287#1 air hose|-1048,-545,993 → -1126,-444,1010|air fitting −7 → brake valve 4437|reservoir to air distribution|air|
|on_frame 287#2 air hose|-1048,-545,733 → -1126,-444,750|air fitting −7 → brake valve 4435|reservoir to air distribution|air|

### M · J · default long_round tractor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 119#1 charge air pipe|400,262,1075 → 640,200,915|intake −35 → charge air cooler ∅|intake to cooler|missing cooler|
|rails 124#1 engine loom|450,150,1130 → -340,235,965|engine head 23 → control unit 10|head harness to ECU|air|
|rails 126#1 exhaust manifold|400,-235,1035 → -360,-235,1035|engine head 108 → turbo 235|head branches to turbo|air|
|fifth_wheel 50#1 release lever|-3220,100,1140 → -3180,660,1127|fifth wheel jaw 83 → hand|jaw release to handle|missing linkage|
|fifth_wheel 52#1 lock spring|-3140,110,1125 → -3255,225,1117|fifth wheel jaw 29 → fifth_wheel 50#1 26|jaw return spring to lever|air|
|fifth_wheel 52#2 grease line|-2760,50,1127 → -2670,300,1045|fifth wheel 48 → grease nipple ∅|plate drillway to grease point|missing nipple|
|fifth_wheel 107#1 air hose|-1135,-300,1735 → -2150,-293,1615|coupling head 6 → hose end −8|air coupling to parked head|near|
|fifth_wheel 107#2 air hose|-1135,-150,1735 → -2150,-143,1615|coupling head 6 → hose end −8|air coupling to parked head|near|
|fifth_wheel 107#3 trailer cable|-1135,10,1735 → -2150,17,1615|socket 2 → hose end −8|socket to parked plug|near|
|fifth_wheel 107#4 trailer cable|-1135,170,1735 → -2150,177,1615|socket 2 → hose end −8|socket to parked plug|near|

### M · default electric rail motor

|Source and run|Drawn start → end|Targets and distances|Real path|Result|
|---|---|---|---|---|
|rails 152#1 high-voltage cable|-200,-100,1045 → -950,-60,980|inverter −10 → e-motor 24|inverter to motor terminals|air|
|rails 152#2 high-voltage cable|-200,0,1045 → -950,0,980|inverter −10 → e-motor 15|inverter to motor terminals|air|
|rails 152#3 high-voltage cable|-200,100,1045 → -950,60,980|inverter −10 → e-motor 24|inverter to motor terminals|air|

## Suspension from empty to loaded

**Opened and worked out** on B. [Springs, travel and attachment points](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicles/chassis/springs.py#L15-L130) · [ride height](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicles/truck_space.py#L169-L182) and 219–230 · [rig](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicles/truck_rig.py#L14-L71) · [placement](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicle_rig.py#L547-L569), 649–686, 801–812.

B uses the **rear** kind and the fraction of rated payload (rated mass less kerb, capped at one). Maximum frame sink is 50 steel, 40 leaves, 15 rubber, zero for the others. Leaves on an air cab start 40 higher, front drive asks for 120 extra. Cab limits clip these changes. Up travel loses the sink down to a minimum 30. Down travel stays unchanged. On S the frame goes 1046 → 1037 with five tonnes, leaving 71 up at the front and 91 at the rear. A real levelling valve can hold air height, but a passive front spring still responds to its own axle load.

**How to read the errors.** B long_round flat 4×2 except as shown. Load column gives frame top empty → with 5 t and remaining bump at 5 t. Other pairs are droop / bump at the two **empty** limits. Using the suspension plan and placed node matrices, move both wheels of the indicated axle together, others still. For a hung link, compare its far point carried by the link with the same point carried by the axle. For a through shaft start on the other axle. Report left side, or centre for a single node. The fixed pivot stays put (0). For dampers compare the lower tube at 60% of rest length to the upper tube axis, perpendicular distance. Numbers are mm. Zero is the goal for a pinned joint or shared axis. A spring slide is allowed to slide.

|Kind and axle|Down/up|Frame, up left|Arm, pack or half leaf error|Other rod error|Stabiliser arm error|Shaft error|Damper axis error|
|---|---:|---|---|---|---|---|---|
|Air front|100/80|1015→1015, 80|49.2/28|—|2.6/24|—|21.1/16.7|
|Air rear, four bags|100/80|1015→1015, 80|50.6/23.2|V 20.5/6.1|2.8/12.5|19.8/10.5|21.1/16.7|
|air_two rear|110/80|1015→1015, 80|40.5/16.5|V 23.3/6.1|3.5/12.5|22.2/10.5|23.3/16.7|
|Air tag 6×2|100/80|1015→1015, 80|50.5/23.1|Panhard 41.5/20.1|2.3/12.5|—|21.1/16.6|
|Leaves front, air rear|70/70|1015→1015, 70|19.1/13|—|3.1/16.5|—|14.7/14.6|
|Leaves rear|70/70|1055→1041, 56|13.1/6.6|—|3.2/16.6|15.1/11.5|13.6/13.5|
|Steel front and rear, front measured|90/80|1055→1038, 63|30.2/18.4|—|2.4/20|—|17.5/15.4|
|Steel rear|90/80|1055→1038, 63|18.1/7|—|2.6/20|20.1/12.9|17.6/15.4|
|Rubber 6×4 last|100/80|1015→1012, 76|7.8/5|Upper 4.7/9|—|7.3/4.7|—|
|Paired steel 6×4 last|120/100|1055→1043, 88|11.2/7.8|Low 16.3/5.7, upper 7.7/13|—|10.5/7.3|—|
|Paired leaves 6×4 last|110/90|1055→1046, 80|9.4/6.3|Low 14/4.3, upper 6.1/10.9|—|8.8/5.9|—|
|Hydraulic front|130/110|1015→1015, 110|67.1/35.9|—|7.9/38.4|—|Strut 5.4/1.1|
|Hydraulic rear|130/110|1015→1015, 110|50.1/20|V 29.5/6.5|5.8/20.2|27.4/13.5|Strut 5.9/1.5|
|Independent front|100/90|1015→1015, 90|wishbones|Tie 0/0 straight|—|—|0/0|

**Why the ends move** (worked out). M `truck_rig.py` 8–27 and `chassis/axle.py` 151–175, 205–226, 297 put whole links on the beam, carrying even their frame ends with it. B rotates each hung piece from its pivot according to rise over the main horizontal span. The far point describes an arc. The axle does not follow all these arcs. On paired packs the ends should slide against the saddles, the two halves should share a rocker or bend about the central pin. Single leaves should flatten and take up length at the shackle. Radius rods, torque rods and stays need constant eye distances, with axle pitch, fore/aft and lateral motion solved together. The transverse stabiliser and links stay on the frame, its end arms turn separately. The tag lift bags push ahead of the pivots, with no separate air or lift sequence. B `chassis/springs.py` 157–212, 325–455, 572–577.

- **Air.** B `chassis/axle.py` 67–78 puts the front seat top at axle −67.5. The bag foot is at −10, leaving **57.5** clear on T (`springs.py` 240). Behind, the four feet meet their seats. In `chassis/_steel.py` 166–181 the rigid piston reaches 0.80 of rest height, the bag comes down to 0.30. Front / rear four / rear two stand 270 / 262 / 282 high. Even at full droop their vertical overlaps are 35 / 31 / 31. At full bump the piston passes the nominal bag top by **26 / 27.6 / 23.6**. The rubber should roll and change shape. On independent suspension the foot follows the lower arm while the upper plate stays level. The drawn inboard wishbone eye is 15 outboard of the nominal pivot along its axis (`springs.py` 509–536).
- **Dampers.** Eyes stay at the designated low and high pivots on the beam example. The two axes separate because the rotation about x ignores the 100 fore/aft offset. T rear rest length √(100² + 10² + 470²) = 480.6. Lower reach 0.60 and upper reach 0.58 give at most 567.2 together. Droop needs 578.8, leaving at least **11.6** daylight even if aligned. Nominal radial room at the lip is just 0.12 × 34 = 4.1. B `_steel.py` 207–215. Hydraulic struts have more overlap (rod begins at 0.20, barrel ends at 0.60 plus 28). Their hoses and levelling lever do not solve the stroke with them (`springs.py` 471–504).

## Rods and spring units at rest

**Opened and worked out** B `chassis/`, same units and coordinates as the pipe ledger. From/to here are **joint centres** or bag foot and top. For the drag link they are the actual tube caps. Last two distances are unsigned centre to nearest candidate **support surface** on rails or axles, excluding the rod's own eyes. Targets without defined mates are guesses. A pin inside an eye can give its radius, fork cheeks give half their spacing. Thus 43 to an ear with a 75 wide bush means 5.5 each side, a reasonable fork, not a 43 gap. Compare `_steel.py` 198–225 and `springs.py` 176–184. For travel use the table above.

B-T is the 3500 tractor. B-S is site steel. B-E here is B's electric **6×2**, driven at −3650 with an extra tag at −5020, electric final drive. Other keys are long_round flat with the indicated change. Repeated installations with identical endpoints and clearances in the supplemental cases are listed once. For example the second steer on an 8×2 repeats the single beam pattern translated by −1995. Near and distant simplified copies of a run are counted with their Close-up original.

|B case|File and line, part|From|To|First support, mm|Second support, mm|Real path and finding|
|---|---|---|---|---|---|---|
|T|springs 240 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, foot in air|
|T|springs 248 suspension arm|660,385,625|30,385,365|spring hanger pin 16|front axle 10|frame pin → beam, eye drifts|
|T|springs 240 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, foot in air|
|T|springs 248 suspension arm|660,-385,625|30,-385,365|spring hanger pin 16|front axle 10|frame pin → beam, eye drifts|
|T|springs 170 stabiliser link|-360,370,425|-360,370,700|stabiliser 11|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|T|springs 170 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 11|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|T|springs 209 damper|-200,490,475|-300,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|T|springs 209 damper|-200,-490,475|-300,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|T|springs 263 bellows|-3060,405,471|-3060,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|T|springs 263 bellows|-3940,405,471|-3940,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|T|springs 268 radius rod|-2815,405,525|-3230,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|T|springs 263 bellows|-3060,-405,471|-3060,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|T|springs 263 bellows|-3940,-405,471|-3940,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|T|springs 268 radius rod|-2815,-405,525|-3230,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|T|springs 192 v-stay|-2780,330,860|-3470,35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|T|springs 192 v-stay|-2780,-330,860|-3470,-35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|T|springs 170 stabiliser link|-4140,370,425|-4140,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|T|springs 170 stabiliser link|-4140,-370,425|-4140,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|T|springs 209 damper|-3300,490,475|-3200,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|T|springs 209 damper|-3300,-490,475|-3200,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|T|axle 139 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|T|axle 149 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|drop arm → knuckle, open at box|
|S|springs 170 stabiliser link|-420,370,456|-420,370,731|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|S|springs 170 stabiliser link|-420,-370,456|-420,-370,731|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|S|springs 209 damper|-200,490,506|-300,480,976|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|S|springs 209 damper|-200,-490,506|-300,-480,976|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|S|springs 170 stabiliser link|-2415,370,456|-2415,370,731|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|S|springs 170 stabiliser link|-2415,-370,456|-2415,-370,731|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|S|springs 209 damper|-2195,490,506|-2295,480,976|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|S|springs 209 damper|-2195,-490,506|-2295,-480,976|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|S|springs 393 torque rod|-5685,492,346|-5080,492,326|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|S|springs 411 torque rod|-5685,160,769|-5080,160,796|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|S|springs 393 torque rod|-5685,-492,346|-5080,-492,326|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|S|springs 411 torque rod|-5685,-160,769|-5080,-160,796|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|S|springs 393 torque rod|-5885,492,346|-6490,492,326|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|S|springs 411 torque rod|-5885,160,769|-6490,160,796|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|S|springs 393 torque rod|-5885,-492,346|-6490,-492,326|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|S|springs 411 torque rod|-5885,-160,769|-6490,-160,796|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|S|axle 139 track rod|-200,-810,436|-200,810,436|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|S|axle 149 drag link|486,681,660|-36,853,637|drop arm 31|knuckle arm 9|drop arm → knuckle, open at box|
|S|axle 139 track rod|-2195,-810,436|-2195,810,436|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|E|springs 240 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, foot in air|
|E|springs 248 suspension arm|660,385,625|30,385,365|spring hanger pin 16|front axle 10|frame pin → beam, eye drifts|
|E|springs 240 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, foot in air|
|E|springs 248 suspension arm|660,-385,625|30,-385,365|spring hanger pin 16|front axle 10|frame pin → beam, eye drifts|
|E|springs 170 stabiliser link|-360,370,425|-360,370,700|stabiliser 11|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 170 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 11|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 209 damper|-200,490,475|-300,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 209 damper|-200,-490,475|-300,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 263 bellows|-3210,405,471|-3210,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 263 bellows|-4090,405,471|-4090,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 268 radius rod|-2965,405,525|-3380,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|E|springs 263 bellows|-3210,-405,471|-3210,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 263 bellows|-4090,-405,471|-4090,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 268 radius rod|-2965,-405,525|-3380,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|E|springs 192 v-stay|-2930,330,860|-3620,35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|E|springs 192 v-stay|-2930,-330,860|-3620,-35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|E|springs 170 stabiliser link|-4290,370,425|-4290,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 170 stabiliser link|-4290,-370,425|-4290,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 209 damper|-3450,490,475|-3350,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 209 damper|-3450,-490,475|-3350,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 263 bellows|-4580,405,471|-4580,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 263 bellows|-5460,405,471|-5460,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 268 radius rod|-4335,405,525|-4750,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|E|springs 263 bellows|-4580,-405,471|-4580,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 263 bellows|-5460,-405,471|-5460,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|E|springs 268 radius rod|-4335,-405,525|-4750,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|E|springs 200 panhard rod|-5140,-400,525|-5140,340,765|rear axle beam 56|chassis rail 13|tag beam → rail, missing forks|
|E|springs 170 stabiliser link|-5660,370,425|-5660,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 170 stabiliser link|-5660,-370,425|-5660,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|E|springs 209 damper|-4820,490,475|-4720,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 209 damper|-4820,-490,475|-4720,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|E|springs 577 bellows|-4495,405,560|-4495,405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|E|springs 577 bellows|-4495,-405,560|-4495,-405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|E|axle 139 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|E|axle 149 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|drop arm → knuckle, open at box|
|air_two|springs 306 bellows|-5590,405,451|-5590,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|air_two|springs 306 bellows|-5590,-405,451|-5590,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|air_two|springs 192 v-stay|-4430,330,860|-5120,35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|air_two|springs 192 v-stay|-4430,-330,860|-5120,-35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|air_two|springs 170 stabiliser link|-5790,370,425|-5790,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|air_two|springs 170 stabiliser link|-5790,-370,425|-5790,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|air_two|springs 209 damper|-4950,490,475|-4850,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|air_two|springs 209 damper|-4950,-490,475|-4850,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|air_two|springs 300 spring arm|-4465,405,525|-5050,405,365|spring hanger pin 16|spring arm 22|hanger → clamped half, split opens|
|air_two|springs 300 spring arm|-4465,-405,525|-5050,-405,365|spring hanger pin 16|spring arm 22|hanger → clamped half, split opens|
|6×4 leaves|springs 170 stabiliser link|-420,370,425|-420,370,740|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|6×4 leaves|springs 170 stabiliser link|-420,-370,425|-420,-370,740|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|6×4 leaves|springs 209 damper|-200,490,475|-300,480,985|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|6×4 leaves|springs 209 damper|-200,-490,475|-300,-480,985|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|6×4 leaves|springs 393 torque rod|-4785,492,315|-4180,492,295|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|6×4 leaves|springs 411 torque rod|-4785,160,738|-4180,160,765|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|6×4 leaves|springs 393 torque rod|-4785,-492,315|-4180,-492,295|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|6×4 leaves|springs 411 torque rod|-4785,-160,738|-4180,-160,765|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|6×4 leaves|springs 393 torque rod|-4985,492,315|-5590,492,295|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|6×4 leaves|springs 411 torque rod|-4985,160,738|-5590,160,765|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|6×4 leaves|springs 393 torque rod|-4985,-492,315|-5590,-492,295|bogie bracket 43|rod bracket 43|centre bracket → axle fork, eye drifts|
|6×4 leaves|springs 411 torque rod|-4985,-160,738|-5590,-160,765|bogie member 35|rod bracket 43|member → axle fork, eye drifts|
|6×4 leaves|axle 149 drag link|486,681,668|-33,852,608|drop arm 31|knuckle arm 11|drop arm → knuckle, open at box|
|6×4 rubber|springs 170 stabiliser link|-420,370,425|-420,370,700|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|6×4 rubber|springs 170 stabiliser link|-420,-370,425|-420,-370,700|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|hydraulic|springs 491 radius rod|-4465,405,525|-5050,405,365|spring hanger pin 16|spring beam 40|hanger → beam, eye drifts|
|hydraulic|springs 491 radius rod|-4465,-405,525|-5050,-405,365|spring hanger pin 16|spring beam 40|hanger → beam, eye drifts|
|hydraulic|springs 471 strut|-200,490,475|-200,480,945|cylinder bracket 15|damper pin 12|beam → frame, pins follow, axes skew|
|hydraulic|springs 471 strut|-200,-490,475|-200,-480,945|cylinder bracket 15|damper pin 12|beam → frame, pins follow, axes skew|
|hydraulic|springs 471 strut|-4950,490,475|-4950,480,945|cylinder bracket 15|damper pin 12|beam → frame, pins follow, axes skew|
|hydraulic|springs 471 strut|-4950,-490,475|-4950,-480,945|cylinder bracket 15|damper pin 12|beam → frame, pins follow, axes skew|
|independent|springs 535 bellows|-205,575,550|-205,575,850|spring foot 5|air spring bracket 9|lower arm → bracket, plates follow separately|
|independent|springs 535 bellows|-205,-575,550|-205,-575,850|spring foot 5|air spring bracket 9|lower arm → bracket, plates follow separately|
|independent|springs 209 damper|70,530,375|70,490,965|lower arm web 37|damper pin 12|lower arm → tower, aligned straight|
|independent|springs 209 damper|70,-530,375|70,-490,965|lower arm web 37|damper pin 12|lower arm → tower, aligned straight|
|independent|springs 263 bellows|-4710,405,471|-4710,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|independent|springs 263 bellows|-5590,405,471|-5590,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|independent|springs 268 radius rod|-4465,405,525|-4880,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|independent|springs 263 bellows|-4710,-405,471|-4710,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|independent|springs 263 bellows|-5590,-405,471|-5590,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|independent|springs 268 radius rod|-4465,-405,525|-4880,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|independent|springs 546 tie rod|335,330,390|335,795,390|rack boot 28|steering arm 17|rack → upright, follows straight stroke|
|independent|springs 546 tie rod|335,-330,390|335,-795,390|rack boot 28|steering arm 17|rack → upright, follows straight stroke|
|steered tag|springs 263 bellows|-3760,405,471|-3760,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 263 bellows|-4640,405,471|-4640,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 268 radius rod|-3515,405,525|-3930,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|steered tag|springs 263 bellows|-3760,-405,471|-3760,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 263 bellows|-4640,-405,471|-4640,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 268 radius rod|-3515,-405,525|-3930,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|steered tag|springs 192 v-stay|-3480,330,860|-4170,35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|steered tag|springs 192 v-stay|-3480,-330,860|-4170,-35,770|cross member 48|v-stay seat 10|frame ears → crown, frame fork missing|
|steered tag|springs 170 stabiliser link|-4840,370,425|-4840,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steered tag|springs 170 stabiliser link|-4840,-370,425|-4840,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steered tag|springs 209 damper|-4000,490,475|-3900,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|steered tag|springs 209 damper|-4000,-490,475|-3900,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|steered tag|springs 263 bellows|-5130,405,471|-5130,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 263 bellows|-6010,405,471|-6010,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 268 radius rod|-4885,405,525|-5300,405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|steered tag|springs 263 bellows|-5130,-405,471|-5130,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 263 bellows|-6010,-405,471|-6010,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|steered tag|springs 268 radius rod|-4885,-405,525|-5300,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, eye drifts|
|steered tag|springs 200 panhard rod|-5690,-400,525|-5690,340,765|rear axle beam 56|chassis rail 13|tag beam → rail, missing forks|
|steered tag|springs 170 stabiliser link|-6210,370,425|-6210,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steered tag|springs 170 stabiliser link|-6210,-370,425|-6210,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steered tag|springs 209 damper|-5370,490,475|-5270,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|steered tag|springs 209 damper|-5370,-490,475|-5270,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|steered tag|springs 577 bellows|-5045,405,560|-5045,405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|steered tag|springs 577 bellows|-5045,-405,560|-5045,-405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|steered tag|axle 139 track rod|-5770,-832,405|-5770,832,405|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|pusher|springs 263 bellows|-3340,405,471|-3340,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|pusher|springs 263 bellows|-4220,405,471|-4220,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|pusher|springs 268 radius rod|-3095,405,525|-3510,405,430|spring hanger pin 16|spring beam 6|hanger → beam, eye drifts|
|pusher|springs 263 bellows|-3340,-405,471|-3340,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|pusher|springs 263 bellows|-4220,-405,471|-4220,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, seated, overtravels|
|pusher|springs 268 radius rod|-3095,-405,525|-3510,-405,430|spring hanger pin 16|spring beam 6|hanger → beam, eye drifts|
|pusher|springs 200 panhard rod|-3900,-400,525|-3900,340,765|spring beam 80|chassis rail 13|tag beam → rail, missing forks|
|pusher|springs 170 stabiliser link|-4420,370,425|-4420,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|pusher|springs 170 stabiliser link|-4420,-370,425|-4420,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|pusher|springs 209 damper|-3580,490,475|-3480,480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|pusher|springs 209 damper|-3580,-490,475|-3480,-480,945|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|pusher|springs 577 bellows|-3255,405,560|-3255,405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|pusher|springs 577 bellows|-3255,-405,560|-3255,-405,733|lift arm 3|air spring bracket 0|lift lever → frame, no supply|
|pusher|springs 192 v-stay|-4430,330,860|-5120,35,770|cross member 8|v-stay seat 10|frame ears → crown, frame fork missing|
|pusher|springs 192 v-stay|-4430,-330,860|-5120,-35,770|cross member 8|v-stay seat 10|frame ears → crown, frame fork missing|
|pusher|axle 139 track rod|-3980,-832,405|-3980,832,405|steering arm 0|steering arm 0|right → left arm, meets straight, slips turning|
|steel|springs 170 stabiliser link|-5570,370,425|-5570,370,740|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steel|springs 170 stabiliser link|-5570,-370,425|-5570,-370,740|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|steel|springs 209 damper|-4950,490,475|-4850,480,985|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|steel|springs 209 damper|-4950,-490,475|-4850,-480,985|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|4×4 steel/leaves|springs 170 stabiliser link|-420,370,425|-420,370,825|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|4×4 steel/leaves|springs 170 stabiliser link|-420,-370,425|-420,-370,825|stabiliser 7|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|4×4 steel/leaves|springs 209 damper|-200,490,475|-300,480,1070|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|4×4 steel/leaves|springs 209 damper|-200,-490,475|-300,-480,1070|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|4×4 steel/leaves|springs 170 stabiliser link|-5320,370,425|-5320,370,825|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|4×4 steel/leaves|springs 170 stabiliser link|-5320,-370,425|-5320,-370,825|stabiliser 20|stabiliser pin 9|bar → hanger, seated, end arm drifts|
|4×4 steel/leaves|springs 209 damper|-4700,490,475|-4600,480,1070|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|4×4 steel/leaves|springs 209 damper|-4700,-490,475|-4600,-480,1070|damper bracket 5|damper pin 12|axle → tower, eyes follow, tube skews|
|4×4 steel/leaves|axle 149 drag link|487,681,750|-20,847,616|drop arm 31|knuckle arm 20|drop arm → knuckle, open at box|

B `axle.py` 139–149 puts the cross tube 45 below the arm ends and stops 30 inside each ball centre. Its two sockets rise from axle −156 to −86, reaching the arms. The drag link has no corresponding pair of articulated sockets. Its Ø48 cap is 31 from the drop arm. Independent ties stop 20 inside both nominal centres and use a boot and outer end (`springs.py` 545–552). The V's two inner eyes are at x +30, y ±35 relative to the axle centre. Their distance to the central boss axis is 46.1 against a 62 outer radius. The missing frame-side support matters even where the axle end overlaps the boss. The Panhard needs an axle ear too, e.g. B-E 56 to beam skin versus a 36 eye radius. These are geometry checks, not proof of load-bearing joints.

## Shaft ends and plunge

**Opened and worked out** from the placed layouts and the axial profiles. Coordinates here are **frame relative**, z = 0 at rail top, x = 0 at first axle, y = 0 unless shown. The two distances are from joint centre to the mating face at its axis, before inclination of the two faces. At a carrier they are to the other shaft end. A zero there says nothing about alignment or fork phasing. Length is centre to centre. All values rounded to mm.

A [shaft paths](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/fresing_render/core/vehicles/drivelines/shafts.py#L19-L59), `truck_drive.py` 187–196, 217–229, `drivelines/gears.py` 52–59, 250–271, `electric.py` 66–67, 106–108, `chassis/axle.py` 69–80. Gearbox face centre agrees with the specified start to rounding. The rear differential ends at 115 + 195 = 310, the front one at −310. Through drive needs a separate output. A's plain cover goes only 125 + 72 = 197 back, so the 315 start is **at least 118** from the cover, with no flange there. The S bearing sits about 137 ahead of the meeting point. A's 2600 split threshold and unequal spans allow pieces longer than the 1900 in the comment (S, H, V, O). Actual critical speed requires tube section, support and rpm.

|A|From x,z|To x,z|Length|From / to distance|Real route and finding|
|---|---|---|---:|---|---|
|T|−1459,−279|−3185,−505|1741|0 / 5|box → pinion, short|
|S|−1439,−282|−3435,−290|1996|0 / 0|retarder box → supported joint, centres meet|
|S|−3435,−290|−4785,−505|1367|0 / 5|joint → through axle input, short|
|S|−5415,−505|−6155,−505|740|∅ / 5|through output → last pinion, open|
|E|−1460,−350|−3335,−505|1881|0 / 5|motor reduction → pinion, short|
|X|—|—|—|—|motors → common axle gear, no propeller shaft needed|
|H|−1460,−350|−3635,−505|2181|0 / 5|motor reduction → pinion, short|
|G|−1459,−279|−3185,−505|1741|0 / 5|box → pinion, short|
|5|−1379,−275|−3185,−505|1821|0 / 5|automatic → pinion, short|
|9|−1379,−275|−3185,−505|1821|0 / 5|automatic → pinion, short|
|11|−1519,−282|−3185,−505|1681|0 / 5|retarder box → pinion, short|
|16|−1459,−279|−3185,−505|1741|0 / 5|box → pinion, short|
|V|−1459,−234|−3535,−505|2094|0 / 5|box → pinion, short|
|O|−1479,−280|−3485,−505|2019|0 / 5|manual → pinion, short|
|P|−1634,−292|−3285,−505|1665|0 / 5|transfer high → through axle, short|
|P|−3915,−505|−4655,−505|740|∅ / 5|through output → last pinion, open|
|P|−1387,−270,−505|−320,−200,−505|1069|0 / 10|transfer low → front, offset 70 across, short|

### All B axle sets

**Opened and worked out.** Start long_round, change axles then body to flat, clear left, right, behind and rear in turn, use resulting wheelbase. [Axle sets](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicles/chassis/axle_sets.py#L14-L32) · `truck_space.py` 763–785 · `chassis/axle.py` 52–60, 189–210 · [through drive and transfer](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/fresing_render/core/vehicles/chassis/driven.py#L60-L80) and 148–178 · `rails.py` 21, 112, 147. The stub on B's frame stops at −1450, 20 short of the start. Both single and hub noses stop at 310. The through flange reaches 315 exactly. The remote box's rear face is 318 behind its input, the shaft starts 305 behind it (13 inside). A carrier joins two pieces at their common centre. The front rig aims at −315, 5 off the drawn −320.

All have steer at 0. The two-front sets (8x2, 8x4, 10x4, 8x6, 8x8, 10x8) steer also at −1995. Each driven rear centre is 315 behind its input below. Unpowered tag on 6x2 and 8x2 is 1370 behind drive. Steered tag on 6x2_steered, 8x4_three, 10x4 and 10x8 is 1370 behind last drive. Steered pusher on 6x2_pusher and 8x4_pusher is 1370 ahead of first rear drive. No shaft belongs on these lifting axles.

|B set|From x,y,z|To x,y,z|Length|From / to distance|Real route and finding|
|---|---|---|---:|---|---|
|4x2|-1470,0,-270|-3485,0,-290|2015|20 / 0|box → carrier, short|
|4x2|-3485,0,-290|-4835,0,-505|1367|0 / 5|carrier → rear input, short|
|4x4|-1470,0,-270|-3235,0,-290|1765|20 / 0|box → carrier, short|
|4x4|-3235,0,-290|-4585,0,-625|1391|0 / 5|carrier → rear input, short|
|4x4|-1250,-200,-420|-320,-200,-625|952|0 / 10|transfer low → first front, short|
|6x2|-1470,0,-270|-3885,0,-505|2426|20 / 5|box → rear input, short|
|6x2_steered|-1470,0,-270|-3885,0,-505|2426|20 / 5|box → rear input, short|
|6x2_pusher|-1470,0,-270|-3485,0,-290|2015|20 / 0|box → carrier, short|
|6x2_pusher|-3485,0,-290|-4835,0,-505|1367|0 / 5|carrier → rear input, short|
|6x4|-1470,0,-270|-3885,0,-505|2426|20 / 5|box → rear input, short|
|6x4|-4515,0,-505|-5255,0,-505|740|0 / 5|through → last drive, short|
|6x6|-1470,0,-270|-3885,0,-625|2441|20 / 5|box → rear input, short|
|6x6|-4515,0,-625|-5255,0,-625|740|0 / 5|through → last drive, short|
|6x6|-1250,-200,-420|-320,-200,-625|952|0 / 10|transfer low → first front, short|
|8x2|-1470,0,-270|-3435,0,-290|1965|20 / 0|box → carrier, short|
|8x2|-3435,0,-290|-4785,0,-505|1367|0 / 5|carrier → rear input, short|
|8x4|-1470,0,-270|-3435,0,-290|1965|20 / 0|box → carrier, short|
|8x4|-3435,0,-290|-4785,0,-505|1367|0 / 5|carrier → rear input, short|
|8x4|-5415,0,-505|-6155,0,-505|740|0 / 5|through → last drive, short|
|8x4_three|-1470,0,-270|-3385,0,-505|1929|20 / 5|box → rear input, short|
|8x4_three|-4015,0,-505|-4755,0,-505|740|0 / 5|through → last drive, short|
|10x4|-1470,0,-270|-3985,0,-505|2526|20 / 5|box → rear input, short|
|10x4|-4615,0,-505|-5355,0,-505|740|0 / 5|through → last drive, short|
|8x4_pusher|-1470,0,-270|-3885,0,-505|2426|20 / 5|box → rear input, short|
|8x4_pusher|-4515,0,-505|-5255,0,-505|740|0 / 5|through → last drive, short|
|8x6|-1470,0,-270|-2795,0,-270|1325|20 / 0|box → transfer, short|
|8x6|-3100,0,-270|-4285,0,-625|1237|−13 / 5|transfer high → rear input, overlap then short|
|8x6|-4915,0,-625|-5655,0,-625|740|0 / 5|through → last drive, short|
|8x6|-2795,-200,-600|-2315,-200,-625|481|0 / 10|transfer low → second front, short|
|8x8|-1470,0,-270|-2795,0,-270|1325|20 / 0|box → transfer, short|
|8x8|-3100,0,-270|-4135,0,-625|1094|−13 / 5|transfer high → rear input, overlap then short|
|8x8|-4765,0,-625|-5505,0,-625|740|0 / 5|through → last drive, short|
|8x8|-2795,-200,-600|-2315,-200,-625|481|0 / 10|transfer low → second front, short|
|8x8|-1680,-200,-625|-320,-200,-625|1360|0 / 10|second → first front, short|
|10x8|-1470,0,-270|-2795,0,-270|1325|20 / 0|box → transfer, short|
|10x8|-3100,0,-270|-4135,0,-625|1094|−13 / 5|transfer high → rear input, overlap then short|
|10x8|-4765,0,-625|-5505,0,-625|740|0 / 5|through → last drive, short|
|10x8|-2795,-200,-600|-2315,-200,-625|481|0 / 10|transfer low → second front, short|
|10x8|-1680,-200,-625|-320,-200,-625|1360|0 / 10|second → first front, short|

**Integration risk, worked out.** B's 8×6 feeds only front axle 2. A `truck_drive.py` 222–229 supplies one front destination referenced to axle 1. Carrying that over unchanged would be **1995** out on 8×6 and omit the extra front leg on 8×8 and 10×8. Likewise X's axle motors must replace the axle drive, not add a second pair. B electric final drive suppresses the rear shaft (`axle.py` 55, `driven.py` 128–146).

**How much slide?** A dimensions with B travel, worked out as a requirement, not a merged build. Keep x fixed. For horizontal run d and vertical drop h, length = √(d² + h²), inclination = atan(h/d). Figures give rest → droop / bump. Angles are to horizontal, not the converter or pinion axis.

|Leg|d, h|Required length|Inclination °|Minimum length range|
|---|---|---|---|---|
|T|1726, 226|1741 → 1757 / 1732|7.5 → 10.7 / 4.8|24.4|
|S carrier to axle 3|1350, 215|1367 → 1391 / 1355|9.0 → 13.9 / 4.9|36.1|
|E|1875, 155|1881 → 1892 / 1876|4.7 → 7.7 / 2.3|15.8|
|S axle 3 up 100, axle 4 down 120|740, 0|740 → 772|0 → 16.6|32.0|

With both sides of each axle moved together B's placed last end on S misses by **33** in that opposite-travel pose. On paired leaves +90/−110 it needs 767 and misses by 27. On rubber +80/−100 it needs 762 and misses by 22. Same calculation and rig as the suspension table. In B `chassis/_steel.py` 267–282 and A 270 onward the narrow 100 long section, forks and crosses belong to one rigid piece. **Available animated slide is zero.** There is no rated spline stroke, engagement, stop or permitted joint angle to compare with the demand. A visible neck length cannot establish a safe stroke. The faces also tilt with the tube. Even with coincident centres a 9° angle across an 80 radius gives about 12.5 of rim mismatch. The flange should remain square to its own stub, the crosses articulate, and a sliding member take the change in span.

## Drive, direction and belt contact

**Opened** A [what turns](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/tasks/0896/DRIVE-API.md#what-turns-0847s-rig-0884j), `parts.py` 292–297, `drivelines/shafts.py` 44–53, `gears.py` 19–21, 52–59, 137–147, 231–290. The part helper applies requested turns × the stored multiplier about each declared axis. It does not derive engine rpm from road speed. A's shaft axes point generally toward +x, even for shafts drawn toward the rear. B has suspension motion for the last piece, no corresponding spin chain. M's rail engine, belt and axle shafts are static.

**Worked out.** A useful sign convention is +y wheel rotation for travel along +x (bottom surface velocity −x), and positive A spin input for a forward-running crank. Both road wheels use the same world sign, opposite apparent senses viewed from the two kerbs. Gear mesh handedness and the real transfer train are unspecified. The forward +x shaft convention below is a choice, not a measured crank direction.

|Path|What should follow, with numbers|What the drawing does|
|---|---|---|
|Diesel or gas → clutch → automated 12 or manual 16 → shaft|With clutch shut, engine rpm = shaft rpm × selected reduction. Using the drive note's approximate 2.6 road, 3.6 site and 1.0 top, 400 wheel rpm gives 1040 or 1440 shaft and crank rpm. A hypothetical 3:1 gear triples crank rpm at the same speed. Reverse changes output sign. Neutral permits 550–600 idle and 0 shaft.|Separate crank, output and each tube. Each output or tube takes 1 turn per supplied turn. No selected ratio or clutch constraint.|
|Automatic → shaft|Converter can slip, including engine running, output 0. Locked converter gives the geared relation above.|Case, no slip or lock state. No shift schedule for any box.|
|Single axle → both wheels|Symmetric open differential carrier = (L+R)/2. T at the bend above gives 1.9751 rad/m, pinion about 5.135 rad/m. At fixed carrier, holding one wheel gives the other twice carrier speed. Lock requires L=R, so 0.3594 rad/m of difference must disappear into scrub or compliance.|Independent wheel rolling. Lock cylinder and hose on B `chassis/driven.py` 94–110 have no speed effect.|
|Through axle → second axle, transfer → front|With equal tyres and identical final drives on a straight road, matched outputs have equal speed, not half speed. An open symmetric inter-axle differential permits different speeds about their mean. A locked one ties them. At S, each rear mean is 1.8594 rad/m, corresponding to 6.694 rad/m at 3.6. A front output needs its own ratio if rolling radii differ.|No centre lock constraint. B `driven.py` 113–125 puts the driven steering joint on the beam. It cannot turn and steer with the hub. Front oil assist at 185–204 has no mechanical shaft. Pump flow and motor displacement should set assist speed, with direction reversed for backing.|
|Hub reduction|[RTH2610F](https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RTH2610F_Eng_02_1875362.pdf) via B axle notes, four planets, 3.33. With fixed ring the sun runs in the carrier's sense at 1332 rpm for 400 wheel rpm. Multiply by bevel reduction to get total, count the hub once.|B `chassis/wheel.py` 193–205 turns the outer drum with the wheel. Four bosses, no separate sun drive.|
|Retarder and PTO|An output retarder resists rotation, has zero shaft braking power at zero speed and needs heat rejection. A live or engaged input PTO can pump with wheels stopped. At an illustrative 1:1, 900 input rpm gives 900 pump rpm. Actual PTO ratio and handedness unknown.|Retarder adds 60 length and 105 kg. No retarder rotor law, pump rotation, pressure or coupling. Two pump stubs, no ram circuit.|
|E/H and X|For a fixed reduction i, motor rpm = i × driven mean wheel rpm, e.g. 400i straight. In reverse motor speed changes sign. In regeneration torque opposes speed without changing the speed sign. X's two motors share a gear, not one electronic drive per wheel.|E/H spin the output independently. X has two drums per driven axle, no specified i or linked motor rotation. A `electric.py` 55–67, 227–260.|

### Belts

**Opened and worked out** A `drivelines/inline.py` 444–479, `vee.py` 99, `_draw.py` 22, 227–232, 248–290. One closed loop per engine. No free ends. Order is crank → alternator → cooling compressor → tensioner back → water pump → idler back → crank. Speed column gives p1 through p5 per +1 crank, sign by belt side, then the fan. Real no-slip pitch ratios are signed crank radius / pulley radius. Mesh column is number of intersecting triangle pairs with each pulley in that order starting at the crank. **Nearest skin distance is zero at all six** in every row. Contact with rims alone does not establish correct seating. At an ideal tangency the 3.2 offset less half the 6 thickness leaves 0.2 above nominal radius, 1.2 above the recessed land. The belt spans 2–28 across a pulley whose lips extend to 3 and from 27.

|Case and loop plane x from engine joint|p1, p2, p3, p4, p5 · fan|Crank and five pulley contacts|Finding|
|---|---|---|---|
|5 · 890|3, 3.176, −2.842, 1.612, −3.176 · 1.08|194,98,208,202,232,58|closed, rim interference|
|9 · 1130|3.556, 3.765, −3.368, 1.753, −3.765 · 1.28|200,98,208,194,232,66|same|
|11 / P · 1190|3.556, 3.765, −3.368, 1.662, −3.765 · 1.28|194,96,200,186,232,50|same|
|T / S · 1270|3.556, 3.765, −3.368, 1.561, −3.765 · 1.28|180,96,194,186,232,48|same|
|16 · 1370|3.556, 3.765, −3.368, 1.455, −3.765 · 1.28|176,96,194,176,218,440|**crosses itself**|
|V · 1080|3, 3.176, −2.842, 1.800, −3.176 · 1.08|224,98,210,208,248,88|closed, rim interference|
|G · 1270|3.556, 3.765, −3.368, 1.561, −3.765 · 1.28|180,96,194,186,232,48|same|
|O · 1290|3.556, 3.765, −3.368, 1.620, −3.765 · 1.28|194,96,200,186,232,50|same|
|M T · 597 from axle|four fixed pulleys, all 0|44,76,48,28 in file order|M `chassis/rails.py` 119, 132–134, also cuts charge pipe (32 pairs)|

Intersect the non-neighbouring segments of the closed `belt_path` centre line in y,z at Close-up (14° steps). Only 16 has a proper crossing, **(−171, 87)** from crank, by p5. None of the loops has a moving belt surface. The fan bearing is absent from the six-wheel path. It needs a drive and clutch or an independent motor. The four and V8 use 108/100, so the drive note's general 1.28 does not apply to them. E/X/H have no such belt, electric fan multiplier 1 per **fan motor** turn (`electric.py` 131–139).

## Earlier axle and frame connections

**Opened and worked out** M [axle](https://github.com/Fresing-nl/CAD-render-animation/blob/497ed1621/fresing_render/core/vehicles/chassis/axle.py#L143-L175), 180–246, 297–337, 369–396 and A same stem through 337. Same joint measurement as B, road xyz including shafts here. M-T and M-E use M defaults, 3700 and 3600 respectively. A uses 3500 and 3650. S rods coincide across A and M. At the front M and A set the hanger pin 100 below the rail underside but the arm eye only 60 below it, **40 off centre**. A 17 radius pin cannot fit a concentric bush there. B uses the same drop for hanger and eye. M's output stub and plain axle covers give the same 20 short start as B and missing through flange as A. A's own shaft rows are above.

|Case|axle.py line and part|From|To|First support, mm|Second support, mm|Real path and finding|
|---|---|---|---|---|---|---|
|M-T|150 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|M-T|151 suspension arm|660,385,685|30,385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|M-T|150 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|M-T|151 suspension arm|660,-385,685|30,-385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|M-T|205 stabiliser link|-360,370,425|-360,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-T|205 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-T|238 damper|-200,490,475|-300,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-T|238 damper|-200,-490,475|-300,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-T|316 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|arm → arm, meets straight|
|M-T|326 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|box → knuckle, open at box|
|M-T|163 bellows|-3260,405,471|-3260,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-T|163 bellows|-4140,405,471|-4140,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-T|170 radius rod|-3015,405,645|-3430,405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|M-T|163 bellows|-3260,-405,471|-3260,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-T|163 bellows|-4140,-405,471|-4140,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-T|170 radius rod|-3015,-405,645|-3430,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|M-T|226 v-stay|-2980,330,860|-3670,35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|M-T|226 v-stay|-2980,-330,860|-3670,-35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|M-T|205 stabiliser link|-4340,370,425|-4340,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-T|205 stabiliser link|-4340,-370,425|-4340,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-T|238 damper|-3500,490,475|-3400,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-T|238 damper|-3500,-490,475|-3400,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-T|384 shaft|-1470,0,745|-3385,0,510|gearbox 20|differential 5|box → pinion, short|
|A-T|150 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|A-T|151 suspension arm|660,385,685|30,385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|A-T|150 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|A-T|151 suspension arm|660,-385,685|30,-385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|A-T|205 stabiliser link|-360,370,425|-360,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-T|205 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-T|238 damper|-200,490,475|-300,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-T|238 damper|-200,-490,475|-300,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-T|316 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|arm → arm, meets straight|
|A-T|326 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|box → knuckle, open at box|
|A-T|163 bellows|-3060,405,471|-3060,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-T|163 bellows|-3940,405,471|-3940,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-T|170 radius rod|-2815,405,645|-3230,405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|A-T|163 bellows|-3060,-405,471|-3060,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-T|163 bellows|-3940,-405,471|-3940,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-T|170 radius rod|-2815,-405,645|-3230,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|A-T|226 v-stay|-2780,330,860|-3470,35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|A-T|226 v-stay|-2780,-330,860|-3470,-35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|A-T|205 stabiliser link|-4140,370,425|-4140,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-T|205 stabiliser link|-4140,-370,425|-4140,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-T|238 damper|-3300,490,475|-3200,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-T|238 damper|-3300,-490,475|-3200,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M/A-S|205 stabiliser link|-420,370,456|-420,370,731|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M/A-S|205 stabiliser link|-420,-370,456|-420,-370,731|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M/A-S|238 damper|-200,490,506|-300,480,976|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M/A-S|238 damper|-200,-490,506|-300,-480,976|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M/A-S|316 track rod|-200,-810,436|-200,810,436|steering arm 0|steering arm 0|arm → arm, meets straight|
|M/A-S|326 drag link|486,681,660|-36,853,637|drop arm 31|knuckle arm 9|box → knuckle, open at box|
|M/A-S|205 stabiliser link|-2415,370,456|-2415,370,731|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M/A-S|205 stabiliser link|-2415,-370,456|-2415,-370,731|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M/A-S|238 damper|-2195,490,506|-2295,480,976|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M/A-S|238 damper|-2195,-490,506|-2295,-480,976|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M/A-S|316 track rod|-2195,-810,436|-2195,810,436|steering arm 0|steering arm 0|arm → arm, meets straight|
|M/A-S|297 torque rod|-5685,470,346|-5080,470,326|bogie bracket 21|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5685,160,769|-5080,160,796|bogie member 35|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5685,-470,346|-5080,-470,326|bogie bracket 21|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5685,-160,769|-5080,-160,796|bogie member 35|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5885,470,346|-6490,470,326|bogie bracket 21|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5885,160,769|-6490,160,796|bogie member 35|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5885,-470,346|-6490,-470,326|bogie bracket 21|rod bracket 43|bogie → axle, bogie eye moves|
|M/A-S|297 torque rod|-5885,-160,769|-6490,-160,796|bogie member 35|rod bracket 43|bogie → axle, bogie eye moves|
|M-S|392 shaft|-1470,0,776|-3435,0,756|gearbox 20|joint 0|box → carrier, short|
|M-S|396 shaft|-3435,0,756|-4785,0,541|joint 0|differential 5|carrier → pinion, short|
|M-S|384 shaft|-5415,0,541|-6155,0,541|output ∅|differential 5|through drive → rear, open|
|M-E|150 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|M-E|151 suspension arm|660,385,685|30,385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|M-E|150 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|M-E|151 suspension arm|660,-385,685|30,-385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|M-E|205 stabiliser link|-360,370,425|-360,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-E|205 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-E|238 damper|-200,490,475|-300,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-E|238 damper|-200,-490,475|-300,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-E|316 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|arm → arm, meets straight|
|M-E|326 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|box → knuckle, open at box|
|M-E|163 bellows|-3160,405,471|-3160,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-E|163 bellows|-4040,405,471|-4040,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-E|170 radius rod|-2915,405,645|-3330,405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|M-E|163 bellows|-3160,-405,471|-3160,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-E|163 bellows|-4040,-405,471|-4040,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|M-E|170 radius rod|-2915,-405,645|-3330,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|M-E|226 v-stay|-2880,330,860|-3570,35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|M-E|226 v-stay|-2880,-330,860|-3570,-35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|M-E|205 stabiliser link|-4240,370,425|-4240,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-E|205 stabiliser link|-4240,-370,425|-4240,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|M-E|238 damper|-3400,490,475|-3300,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-E|238 damper|-3400,-490,475|-3300,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|M-E|384 shaft|-1470,0,745|-3285,0,510|gearbox 20|differential 5|box → pinion, short|
|A-E|150 bellows|0,385,485|0,385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|A-E|151 suspension arm|660,385,685|30,385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|A-E|150 bellows|0,-385,485|0,-385,755|spring seat 57|chassis rail 2|beam → rail, open foot|
|A-E|151 suspension arm|660,-385,685|30,-385,365|spring hanger pin 24|front axle 10|hanger → beam, wrong pin height|
|A-E|205 stabiliser link|-360,370,425|-360,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-E|205 stabiliser link|-360,-370,425|-360,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-E|238 damper|-200,490,475|-300,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-E|238 damper|-200,-490,475|-300,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-E|316 track rod|-200,-810,405|-200,810,405|steering arm 0|steering arm 0|arm → arm, meets straight|
|A-E|326 drag link|486,681,629|-36,853,606|drop arm 31|knuckle arm 8|box → knuckle, open at box|
|A-E|163 bellows|-3210,405,471|-3210,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-E|163 bellows|-4090,405,471|-4090,405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-E|170 radius rod|-2965,405,645|-3380,405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|A-E|163 bellows|-3210,-405,471|-3210,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-E|163 bellows|-4090,-405,471|-4090,-405,733|air spring seat 0|air spring bracket 0|seat → rail bracket, top rides beam|
|A-E|170 radius rod|-2965,-405,645|-3380,-405,365|spring hanger pin 16|spring beam 14|hanger → beam, frame eye moves|
|A-E|226 v-stay|-2930,330,860|-3620,35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|A-E|226 v-stay|-2930,-330,860|-3620,-35,770|cross member 48|v-stay seat 10|frame → crown, frame fork missing|
|A-E|205 stabiliser link|-4290,370,425|-4290,370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-E|205 stabiliser link|-4290,-370,425|-4290,-370,700|stabiliser 20|stabiliser pin 9|bar → hanger, top moves|
|A-E|238 damper|-3450,490,475|-3350,480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|
|A-E|238 damper|-3450,-490,475|-3350,-480,945|damper bracket 10|damper pin 12|axle → tower, eyes follow|

### Tyre clearance under bump

**Worked out** B `chassis/guards.py` 15–45, 59–65. The three-piece plastic guard stays on the body. The top path clamps at tyre radius +22, then the middle piece adds 12 and the moulding adds 10. That gives a nominal 44 above the tyre on the outside of its crown, about 40 inside the raised section and less at the shoulders. B Close-up, straight wheels, outermost left tyre at each listed station. Translate TYRE and TREAD up together against MUDGUARD, same triangle method as the fan. These are counts of touching or crossing triangle pairs. No extra roll or steering was needed.

|B case and rearward station|Rest|30 up|40 up|50 up|At full bump|
|---|---:|---:|---:|---:|---:|
|T 3500|0|0|124|652|1067 at 80|
|S 1995|0|0|16|162|331 at 80|
|S 5100|0|0|82|364|1343 at 100|
|S 6470|0|0|82|364|1343 at 100|
|E 3650|0|0|124|652|1067 at 80|
|B electric tag 5020|0|0|66|348|512 at 80|

Allow for the rolling and steered tyre envelope before placing the guard, its stays and the body floor. Simply moving a guard with the wheel would tear its frame stays loose.

## Twenty largest dimensional differences

**Opened here** the [engine record](https://github.com/Fresing-nl/CAD-render-animation/blob/7e86ea74f/tasks/0896/REF-engines.md), [axle record](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/tasks/0896/REF-axles.md) and [frame record](https://github.com/Fresing-nl/CAD-render-animation/blob/497ed1621/tasks/0883/REF-chassis.md). Those readings mark the sheets below as opened by their authors. I used the recorded dimensions, without independent access to the original PDFs. Links only.

- [Scania bodybuilder guide](https://bodybuilder.scania.com/content/dam/bodybuilder/tbb-files/uk/quick-reference-guides/Bodybuilder_Quick_Reference_Guide_-_Mechanical.pdf) · [FM](https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fm64r3a_gbr_eng.pdf) · [RET](https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RET-TH_Eng_06_1875330.pdf)
- [FST-PAR3](https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/FST-PAR3_Eng_04_338152563.pdf) · [RADD-TR2](https://stpi.it.volvo.com/STPIFiles/Volvo/FactSheet/RADD-TR2_Eng_02_1685312.pdf)
- [DC13](https://www.scania.com/content/dam/group/press-and-media/exhibitions---events/eurosatory-2026/dc13-engine-leaflet.pdf) · [Range](https://www.scania.com/content/dam/www/market/nl/power-solutions/23_Next_Generation_Engine_Range_PowerSolutions.pdf) · [DI16](https://www.scania.com/content/dam/group/press-and-media/exhibitions---events/eurosatory-2026/di16-engine-leaflet.pdf)

**Worked out.** Rank by absolute percentage of the sheet dimension among comparable lengths in these records. Signed change is drawing minus sheet. Use the nearest offered size or limit (guard 103–186, tank 560 or 710, rail 266 or 300). Use the same DC13 leaflet for all three axes. Count the two different tyre sizes once each. No mixing mass, capacity, part count or estimates from photographs into this ranking. Generic trucks differ from the examples. These are leads for checking fit, not twenty proven manufacturing errors.

|Rank|Dimension|Drawing mm|Sheet mm|Change mm|Change %|Source and file line|
|---:|---|---:|---:|---:|---:|---|
|1|T/E guard crown above frame|30|103|-73|-70.9|Scania guide · M guards 48–56, 73–79|
|2|Front parabolic travel, both directions combined|170|100|+70|+70.0|FST · B springs 44, 134–138, definition uncertain|
|3|Added length with retarder|60|100|-40|-40.0|RET · A gears 19, 137–147, approximate|
|4|S guard crown above frame|62|103|-41|-39.8|Scania guide · M guards 48–56, 73–79|
|5|13 l width|1010|880|+130|+14.8|DC13 · A inline 47|
|6|Toolbox preferred length|700|800|-100|-12.5|FM · M on_frame 398, selectable|
|7|Front parabolic eye spacing|1600|1800|-200|-11.1|FST · B springs 67, 335–347|
|8|Tank height|620|560|+60|+10.7|FM · M on_frame 17, 35–45|
|9|T/E guard inner radius at shoulder|560.3|625|-64.7|-10.4|Scania guide · M guards 15–35, 73–79|
|10|11 l height|1078|1171|-93|-7.9|Range · A inline 46|
|11|11 l width|1000|932|+68|+7.3|Range · A inline 46|
|12|13 l height|1148|1070|+78|+7.3|DC13 · A inline 47|
|13|Front parabolic width|85|90|-5|-5.6|FST · B springs 345|
|14|S guard inner radius at shoulder|591.8|625|-33.2|-5.3|Scania guide · M guards 15–35, 73–79|
|15|V8 height|995|955|+40|+4.2|DI16 · A vee 19|
|16|11 l length|1275|1235|+40|+3.2|Range · A inline 46|
|17|Tandem pack pitch|1370|1400|-30|-2.1|RADD · B axle_sets 14–23, springs 372–384|
|18|V8 width|1084|1106|-22|-2.0|DI16 · A vee 19|
|19|Rail depth|270|266|+4|+1.5|FM · M rails 19|
|20|13 l length|1355|1370|-15|-1.1|DC13 · A inline 47|

**Measurement limits.** Guard height is highest MUDGUARD vertex above frame. Shoulder radius uses the underside of the untopped side piece at the flat shoulder of the section, tyre radius 506.3 or 537.8 + 58 − 4. The central moulding differs. The real guide may use another tyre. The actual bump crossing above is independent of that comparison. FST has three leaves, the model two, which is also a real option. The sheet's 100 may describe only one direction. For bump alone B gives 80 (−20%). RADD offers 9 or 11 thin leaves, B draws 10. The toolbox can be set to 800.

For each engine take upright Close-up whole engine vertices, tilt 0, rail 417, lever off. Exclude names beginning FAN, CHARGE, AIR INTAKE, ENGINE FOOT, ENGINE MOUNT. Measure max minus min on each axis. T and 11 run from timing cover to water pipe, exhaust pipe to plug and drain plug to filler grip. V runs from exhaust bellows to water pipe, across to exhaust joint, drain plug to hose clamp. V's length 1392 vs 1405 (−0.9%) is below the cut. The narrower measurements in the engine record use other landmarks. The Range sheet's other 13 l package is 1397 × 920 × 1157. Against that one T differs by −42, +90, −9. Check supplier equipment and include clearance for the removable pipes before changing a block.

**Search only**, as identified in the engine record, excluded from the sheet ranking. Allison 3000 about 720–740 vs A automatic 760. The 1242 × 842 × 1119 nine-litre is a five. A's 1215 × 991 × 1013 is a six. No comparable outline there for the four, older six, gas engine, fuel cell, electric drives, manual, transfer or PTO. No sheet stroke for the cab ram, dampers or propeller shaft. [Cab reference](https://github.com/Fresing-nl/CAD-render-animation/blob/497ed1621/tasks/0883/REF-cabs.md) also flags the assumed cab travel and tilt angles.

## Cab supports and other frame connections

**Worked out** on M `cab_kit.py` 1430–1473 at rest, same three standalone cab models as the tilt table. These are **cab drawing coordinates** before fitting the cab to a chassis. For each of the two declared link ends, the nearest fixed and moving support skins respectively, excluding the link. Looked among the cab, frame, floor, beams, brackets, mounts, lugs, springs, hinge and clip parts in the cab module. Where no lug exists the nearest panel is a distance reference only. The 0/0 for the cylinder in the tilt calculation means following the defined points. **A defined point can lack a mounting bracket.** The 201 below is to the nearest fixed support in the cab module alone, not clearance to a complete truck's rail.

|Cab|Part|Frame end|Cab end|Fixed surface, mm|Moving surface, mm|Real path and finding|
|---|---|---|---|---|---|---|
|long_round|cab rear spring|-735,600,835|-735,600,1100|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|long_round|cab rear damper|-835,655,725|-835,655,1195|damper lug 5|cab 7.9|lower → upper lug, check release|
|long_round|cab lock|-820,315,1000|-820,315,1095|cab spring bracket 111.4|cab 6.5|frame catch → cab latch, no fixed catch at datum|
|long_round|cab rear spring|-735,-600,835|-735,-600,1100|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|long_round|cab rear damper|-835,-655,725|-835,-655,1195|damper lug 5|cab 7.9|lower → upper lug, check release|
|long_round|cab lock|-820,-315,1000|-820,-315,1095|cab spring bracket 111.4|cab 6.5|frame catch → cab latch, no fixed catch at datum|
|long_round|cab front spring|940,535,860|940,535,1165|cab front spring seat 3|cab front spring head 0|seat → head, near|
|long_round|cab front damper|750,525,850|730,525,1245|cab front spring seat 7|cab hinge arm 61.2|bracket → hinge carrier, no clear top eye|
|long_round|cab front spring|940,-535,860|940,-535,1165|cab front spring seat 3|cab front spring head 0|seat → head, near|
|long_round|cab front damper|750,-525,850|730,-525,1245|cab front spring seat 7|cab hinge arm 61.2|bracket → hinge carrier, no clear top eye|
|long_round|cab tilt cylinder|500,-495,820|940,-495,1235|cab front spring seat 200.6|cab hinge arm 13.2|frame clevis → cab arm, foot unsupported here|
|long_round|cab loom|-535,100,900|-755,120,1165|loom clip 5|loom clip 5|clip → clip, stretches|
|long_round|cab loom|-535,145,900|-755,165,1165|loom clip 5|loom clip 5|clip → clip, stretches|
|long_round|cab loom|-535,180,900|-755,200,1165|loom clip 5|loom clip 5|clip → clip, stretches|
|long_round|cab loom|-535,210,900|-755,230,1165|loom clip 5|loom clip 5|clip → clip, stretches|
|long_round|cab loom|-535,235,900|-755,255,1165|loom clip 5|loom clip 5|clip → clip, stretches|
|site|cab rear spring|-530,495,879|-530,495,1140|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|site|cab rear damper|-630,495,769|-630,495,1235|damper lug 5|damper lug 10|lower → upper lug, check release|
|site|cab lock|-615,315,1044|-615,315,1135|cab spring bracket 111.4|cab rear beam 20|frame catch → cab latch, no fixed catch at datum|
|site|cab rear spring|-530,-495,879|-530,-495,1140|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|site|cab rear damper|-630,-495,769|-630,-495,1235|damper lug 5|damper lug 10|lower → upper lug, check release|
|site|cab lock|-615,-315,1044|-615,-315,1135|cab spring bracket 111.4|cab rear beam 20|frame catch → cab latch, no fixed catch at datum|
|site|cab front spring|880,535,904|880,535,1205|cab front spring seat 3|cab front spring head 0|seat → head, near|
|site|cab front damper|690,525,894|670,525,1285|cab front spring seat 7|floor 25|bracket → hinge carrier, no clear top eye|
|site|cab front spring|880,-535,904|880,-535,1205|cab front spring seat 3|cab front spring head 0|seat → head, near|
|site|cab front damper|690,-525,894|670,-525,1285|cab front spring seat 7|floor 25|bracket → hinge carrier, no clear top eye|
|site|cab tilt cylinder|440,-495,864|880,-495,1275|cab front spring seat 200.6|cab hinge arm 14.1|frame clevis → cab arm, foot unsupported here|
|site|cab loom|-330,100,944|-550,120,1205|loom clip 5|loom clip 5|clip → clip, stretches|
|site|cab loom|-330,145,944|-550,165,1205|loom clip 5|loom clip 5|clip → clip, stretches|
|site|cab loom|-330,180,944|-550,200,1205|loom clip 5|loom clip 5|clip → clip, stretches|
|site|cab loom|-330,210,944|-550,230,1205|loom clip 5|loom clip 5|clip → clip, stretches|
|site|cab loom|-330,235,944|-550,255,1205|loom clip 5|loom clip 5|clip → clip, stretches|
|electric|cab rear spring|-520,495,800|-520,495,1065|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|electric|cab rear damper|-620,495,690|-620,495,1160|damper lug 5|damper lug 10|lower → upper lug, check release|
|electric|cab lock|-605,315,965|-605,315,1060|cab spring bracket 111.4|cab rear beam 20|frame catch → cab latch, no fixed catch at datum|
|electric|cab rear spring|-520,-495,800|-520,-495,1065|cab spring beam 0|cab spring arm 0.5|rear beam → cradle, seated|
|electric|cab rear damper|-620,-495,690|-620,-495,1160|damper lug 5|damper lug 10|lower → upper lug, check release|
|electric|cab lock|-605,-315,965|-605,-315,1060|cab spring bracket 111.4|cab rear beam 20|frame catch → cab latch, no fixed catch at datum|
|electric|cab front spring|820,535,825|820,535,1130|cab front spring seat 3|cab front spring head 0|seat → head, near|
|electric|cab front damper|630,525,815|610,525,1210|cab front spring seat 7|floor 5|bracket → hinge carrier, no clear top eye|
|electric|cab front spring|820,-535,825|820,-535,1130|cab front spring seat 3|cab front spring head 0|seat → head, near|
|electric|cab front damper|630,-525,815|610,-525,1210|cab front spring seat 7|floor 5|bracket → hinge carrier, no clear top eye|
|electric|cab tilt cylinder|380,-495,785|820,-495,1200|cab front spring seat 200.6|floor 5|frame clevis → cab arm, foot unsupported here|
|electric|cab loom|-320,100,865|-540,120,1130|loom clip 5|loom clip 5|clip → clip, stretches|
|electric|cab loom|-320,145,865|-540,165,1130|loom clip 5|loom clip 5|clip → clip, stretches|
|electric|cab loom|-320,180,865|-540,200,1130|loom clip 5|loom clip 5|clip → clip, stretches|
|electric|cab loom|-320,210,865|-540,230,1130|loom clip 5|loom clip 5|clip → clip, stretches|
|electric|cab loom|-320,235,865|-540,255,1130|loom clip 5|loom clip 5|clip → clip, stretches|

**Worked out** M long_round flat with each coupling in turn, `chassis/at_rear.py` 89–108. Road xyz. Lever sits in the head and grip, but there is no pin lift animation.

|Rod|From|To|Head / grip skin, mm|Real path|
|---|---|---|---|---|
|High drawbar release|−7480,30,1005|−7465,240,1100|16 / 14|spring head → handle, seated|
|Low drawbar release|−7480,30,730|−7465,240,825|16 / 14|spring head → handle, seated|

M `bodies/fifth_wheel.py` 50–52, 100–110 and B `truck_rig.py` 49–59. The fifth-wheel plate rocks ±0.122 rad (about 7°). Its release and grease line go with it. The release root is 83 from the jaw skin on J. No sliding lock linkage. The four parked lines each have 11 turns at Close-up, no mechanism to take up articulation with a trailer. The panel correctly stays on the frame as the cab tips. M `chassis/tail_lift.py` 106–134 builds the four rams for the chosen pose. The platform alone gets the −88.5° door rotation. Its tipping rams and two hoses do not follow that rotation. A real tilt ram needs a moving off-axis eye and a pressure feed to its control block.

### Side connections that look finished

**Worked out.** On A 5, 9, 11 and 16, compare `exhaust_run.py` 19–21 with `chassis/on_frame.py` 213. The incoming pipe finishes only √(5²+2²) = 5.4 from the **second bend** of the silencer stub. It misses the free cap by √(95²+185²+22²) = **209**. V ends **85.5** from the upright stub's open cap (`behind_cab.py` 44). The tube ends in the side of another tube. X's front phases finish **1.1, 1.4 and 1.8** from REDUCTION GEAR while their inverter is 299–314 away. Both water legs on each X motor end at the exact same point, zero separation between supply and return (`electric.py` 247–254). B `driven.py` 138–141 similarly sends both motors' leads to the same three points. Terminals ride the beam, cables ride the frame. The same issue affects the three front assist hoses per side (193–197) whenever the hub steers or rises.

**Separate A treatment unit** `drivelines/cooling.py` 104–128. Worked out at Close-up in module coordinates. The nominal drum skins are 15 apart vertically (305 centre spacing less 150 and 140 radii). Their raised 8 mm bands at the same stations use 16 of that space, a nominal 1 mm overlap. Inlet, crossover, outlet and controls below. A negative distance here indicates the cap centre lies inside a drum or box.

|Line|From|To|First / last target and distance|Real path and finding|
|---|---|---|---|---|
|114|400,−160,250|330,80,150|feed ∅ / upper drum −20|engine → first can, inlet open off truck|
|115|−330,100,150|−330,110,−155|upper drum −20 / lower drum −20|treated gas via doser → next can, seated|
|116|330,90,−160|420,120,−400|lower drum −20 / atmosphere|outlet, open as expected|
|123 first|170,95,345|51,−275,235|probe 3.8 / control case 10, plug 66.8|probe → controller, misses plug|
|123 second|−100,95,345|−30,−275,235|probe 3.8 / control case 10, plug 67.4|probe → controller, misses plug|
|124 loom|−450,−30,70|−120,−285,140|doser −5 / control case 25, plug 57.2|metering control → ECU, open|
|124 urea|−470,−30,40|−360,−270,−200|doser −5 / pump ∅|dosing supply, open|

The lower two probes at z −18 have no leads. Do not count this unit and the simple truck silencer as successive treatment stages. The installed model has the latter. The former shows the missing connections a truck installation would need.

## Steering across the axle sets

**Worked out** with the B flat trucks in the shaft table and the same 0.1/m left curve as the tractor example. B `core/vehicle_rig.py` 153–163 uses the mean station of the unsteered axles as the turning line. Steering is calculated at the wheel centre after it swings round the inclined pin, lines 228–241. Read each cell in degrees left wheel / right wheel, counting axles from the front. All omitted axles have 0/0. These are geometric demands, not certified lock limits.

|B set|Turning line x|First steering axle|Second front|Steered pusher or tag|
|---|---:|---|---|---|
|4x2|−5150|29.33/25.42|—|—|
|4x4|−4900|28.13/24.34|—|—|
|6x2|−4885|28.06/24.27|—|—|
|6x2_steered|−4200|24.62/21.19|—|3 · −8.52/−7.19|
|6x2_pusher|−5150|29.33/25.42|—|2 · 8.52/7.19|
|6x4|−4885|28.06/24.27|—|—|
|6x6|−4885|28.06/24.27|—|—|
|8x2|−5785|32.26/28.10|22.47/19.28|—|
|8x4|−5785|32.26/28.10|22.47/19.28|—|
|8x4_three|−4385|25.57/22.03|—|4 · −12.67/−10.72|
|8x4_pusher|−4885|28.06/24.27|—|2 · 12.67/10.72|
|10x4|−4985|28.54/24.71|18.07/15.43|5 · −12.67/−10.72|
|8x6|−5285|29.97/26.00|19.75/16.89|—|
|8x8|−5135|29.26/25.36|18.91/16.16|—|
|10x8|−5135|29.26/25.36|18.91/16.16|5 · −12.67/−10.72|
|4x2 independent|−5150|29.26/25.48|—|—|

B `truck_rig.py` 37–44, `core/vehicle_rig.py` 688–755. Include the rack parts in the plan. On the independent front, the **outer** balls stay on the uprights. The two **inner** tie centres want to move left 167 and 141, while the averaged rack slides 154. Distances from the corresponding moved rack points are 14.6 / 14.2 at normal height, 15.7 / 15.5 with both wheels down 100, 15.5 / 15.0 up 90. For a common rack, both inner balls should follow the same stroke. Solve the steering angles from that stroke with the upright position at the current ride height.

## Evidence and limits

- **Opened** means read in the linked repository revision. [M vehicle files](https://github.com/Fresing-nl/CAD-render-animation/tree/497ed1621/fresing_render/core/vehicles) · [A drive files](https://github.com/Fresing-nl/CAD-render-animation/tree/7e86ea74f/fresing_render/core/vehicles/drivelines) · [B chassis files](https://github.com/Fresing-nl/CAD-render-animation/tree/45445612d/fresing_render/core/vehicles/chassis). Same filenames can mean different parts. A is `claude/clever-cerf-oazsuk`, B is `claude/modest-gauss-jo8um1`. No combined truck was available at these revisions.
- **Worked out** covers measurements from drawings, geometry and joint arithmetic, plus the functional paths inferred from component names and engineering principles. **Search** figures have their own note under sizes. **Guess** covers unmarked service assignments, plausible missing fittings, visibility and effort. A line ending inside a casting cannot prove a drilled passage. A missing target means absent in the inspected assembly, not absent in every catalogue option.
- **Not proved.** No manufacturer-specific plumbing diagrams, allowable shaft angles, spline engagement, hose bend radii, pressure, torque capacity, complete swept clearances, loaded stress or film/export comparison. A motion sample can expose a collision and cannot certify clearance between samples. No tests run. Numerical readings use the existing drawing and placement functions in memory. Whole Close-up is the reference. Reduced levels intentionally omit parts. Individual ranges, mirrored or repeated installations and changed options are sampled as identified, without a Cartesian product of every possible build.
- **Task setting in the brief** · GPT-6.3 Astra · High. High effort was warranted for the placement and travel measurements. In particular, reading the leads before the final motor translation gave a false fault on E, corrected here using the placed parts.

## Build priorities

**Guess** for a visible underframe or tilted cab. H = obvious, M = visible when looking for it, L = usually hidden. Game assumes normal road camera and moving wheels, with the noted exceptions. Effort per item for one implementer including local verification, assuming shared attachment definitions. S ≈ half to one day, M ≈ 2–3 days, L ≈ 4–7 days, XL more than a week. Rows share work. File and line evidence is in the readings above.

|Fault to address|File and line|Arm's length|5 m|Game|Effort|
|---|---|:---:|:---:|:---:|:---:|
|Tyres through plastic guards from 40 up|B chassis/guards.py 31–45, 59–65|H|H|H|M|
|Fan blades and ring in hoses, including electric ring|A drivelines/cooling.py 73–94, electric.py 202|H|M|L|L|
|Shaft slide, fixed forks and tilted flange faces|A drivelines/shafts.py 44–56, B chassis/_steel.py 267–282, core/vehicle_rig.py 649–686|H|M|H|XL|
|Through output missing on A, transfer routing and 5–20 mm face errors|A truck_drive.py 217–229, B chassis/axle.py 52–60, 189–210, driven.py 74–79, 148–176|H|M|M|L|
|Rods lose their eyes, packs and rocker move separately|B chassis/springs.py 73–108, 186–200, 325–455, core/vehicle_rig.py 649–686|H|M|H|XL|
|Front bag above seat, rear pistons pass plates|B chassis/axle.py 67–78, springs.py 240–248, 263–306, _steel.py 166–181|H|M|M|M|
|Dampers pull apart, struts skew, height linkage fixed|B chassis/_steel.py 207–215, springs.py 203–218, 471–504|H|M|M|L|
|Fixed steering gear, drag and cross rod share motion, missing relay and rack errors|B chassis/axle.py 133–152, springs.py 543–555, core/vehicle_rig.py 688–778|H|M|H|XL|
|Cab lines stretch, spring mounts jump and cylinder lacks stroke|M cab_kit.py 903–933, 980–1006, 1438–1473|H|H|H tilted|L|
|Orange leads open or on gear case, axle cooling skipped|A truck_drive.py 217–237, drivelines/electric.py 87, 165, 214, 247–260, B chassis/driven.py 138–141|H|H|M|L|
|Traction packs, fuel cell rack and thermal circuits lack onward feeds|M chassis/on_frame.py 163–164, behind_cab.py 147–157, A drivelines/electric.py 150–167, 202–214|H|H|M|L|
|Exhaust absent or joined to bend, no complete treatment route|A truck_drive.py 197–210, drivelines/exhaust_run.py 19–21, M chassis/on_frame.py 212–218, behind_cab.py 44|H|H|M|L|
|Air cleaner duct, charge necks, thermostat, vent and retarder water|A drivelines/inline.py 409–413, 470–474, cooling.py 73–94, gears.py 144|H|M|L|L|
|Brake hoses and ABS wires cut steel or stay behind, no air distribution|M chassis/rails.py 157–187, B chassis/axle.py 95–129, driven.py 94–110|H|M|M|XL|
|No crank to road speed coupling, locks or retarder response|A parts.py 292–297, drivelines/gears.py 52–59, B core/vehicle_rig.py 813–836|H|M|H|L|
|16 belt crosses itself, fan drive missing, pulley lips rub|A drivelines/inline.py 444–479, _draw.py 227–232, 248–290|H|L|L|M|
|PTO pump hoses end free, steering and hub assist lack feeds|A drivelines/gears.py 236–247, B chassis/axle.py 152, driven.py 190–202|H|M|M|L|
|Fuel, gas, urea and leak-off lines do not form circuits|M chassis/on_frame.py 76–77, 142, 315, A drivelines/inline.py 329, 367–369|H|M|L|L|
|Starter, alternator, grounds, controller plugs and rear lights open|A drivelines/inline.py 418–435, M chassis/on_frame.py 114, at_rear.py 28|H|L|L|L|
|Tail lift and fifth wheel controls, grease and trailer jumpers|M chassis/tail_lift.py 106–134, bodies/fifth_wheel.py 50–52, 100–110|H|M|M|L|
|Review body space and sheet variants before resizing|M chassis/on_frame.py 17, 394–398, B chassis/springs.py 44, 67, 345, A drivelines/gears.py 19, inline.py 44–50|M|M|L|M|
