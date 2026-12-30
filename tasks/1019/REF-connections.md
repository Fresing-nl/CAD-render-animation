# 1019p – Under the truck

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

## The cab moves the clips but creates hose

**Opened** M `cab_kit.py` 881–937, 980–1006, 1430–1473. There is no separate `cab_springs` file at M. This is the link model behind the cab. **Worked out** with `cab_kit.cab`, first size, Close-up, no nod/lean/lift. The hinge turns about +y. For each link, rotate the head about the pivot as in `posed`. Sum the line through the five points with the same five spline steps per interval as `kit.tube`. Each cell lists rest / half / full length. The two clip centres in x and z are offset from the line ends by 10 mm along x at the frame and 10 mm vertically at the cab. Each endpoint lies **inside** its 30 mm thick clip, 5 mm from its nearest face in those directions, also after tilt. The clips have no onward connections.

|M cab_kit.py 1466–69, frame y → floor y|long_round 60°|site 55°|electric 45°|Likely real path (guess, no service IDs)|Result|
|---|---|---|---|---|---|
|Black Ø34, 100 → 120|582 / 1369 / 2285|578 / 1140 / 1821|582 / 988 / 1500|frame harness → cab bulkhead|stretches|
|Black Ø26, 145 → 165|609 / 1375 / 2286|605 / 1149 / 1823|609 / 1000 / 1504|heater supply → cab|stretches|
|Dark Ø20, 180 → 200|636 / 1382 / 2287|633 / 1159 / 1825|636 / 1013 / 1508|heater return → chassis|stretches|
|Red Ø18, 210 → 230|665 / 1389 / 2288|661 / 1169 / 1828|665 / 1028 / 1513|air supply → cab valve|stretches|
|Yellow Ø18, 235 → 255|694 / 1397 / 2290|690 / 1181 / 1830|694 / 1043 / 1518|control line → frame|stretches|

**Worked out.** At long_round's 60° tilt the first hose would need another **1703 mm**. The sag point simply follows half the displacement. A real loom needs a fixed developed length, clamps near the hinge and room for the bend. The cylinder eyes stay on their prescribed pins (0/0 by construction). Pin spacing goes **605 → 1112**, site **602 → 984**, electric **605 → 892**. A fixed barrel at 62% of rest length is only 375 mm on long_round, yet stroke is 507 mm. The chrome part grows. Show a suitable telescopic ram or move the mounts. Its hydraulic lines are missing.

Both rear locks release on any tilt. Above 5% tilt all spring links and rear dampers revert to rest. At exactly 5% on long_round, rear spring length is 376 and rear damper 587, then they snap to 265 and 470. The front spring goes 329 → 305 at the same threshold. Front damper stays connected and grows **396 → 998** over full tilt. Keep suspension on its cradle and release the cab at the locks. For ordinary heave the vertical springs follow both anchors, e.g. long_round rear 265 becomes 245–315 over −20/+50. The 3D cab link function and the separate workshop picture are different paths. A `tools/driveline_sheet.py` 45–56 rotates selected pieces as a whole about a different pivot.

## Steering and braking on the road

**Worked out** on B with the same axle positions as T/S/E. Reproduce from `truck_space.py` 718–729 axle centres and tyre radii, `truck_rig.py` 14–46, 62–71 points and parts, `core/vehicle_rig.py` 153–244, 463–486, 758–778, 801–836. Set a left curve of 0.1/m at the turning line, then use `steer_of`, `wheel_turn`, `plan`, `place` and `roll_step` for one metre. L/R = inside/outside. Error is distance between the same tie point carried once by its knuckle and once by the track rod. It should stay zero.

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

The different angles and reversed trailing steer make sense for rolling about one centre. The rig imposes them independently. A real fixed rod constrains the pair. The rig follows their midpoint and yaw only. S's two fixed rear axles each scrub sideways by 68.5 mm per metre in opposite senses (685 mm from turning line × 0.1/m). Wheel spin covers only the longitudinal component.

**Opened and worked out** B `chassis/axle.py` 133–152. The first drag link shares `track_rod`, the drop arm stays on the frame. Track the link datum (505,675,frame−385). It moves (+22,−76,0) on T, (+43,−116,0) on S and (+23,−79,0) on E while the drop arm moves zero. The second steer axle has no relay link. A real box swings the drop arm, its ball drives a separate drag link, then a knuckle and cross rod. Give the second axle a relay or separate controlled actuator. A driven steering joint must accommodate both steer and roll.

B `chassis/wheel.py` 258–265, `axle.py` 95–129 and `vehicle_rig.py` 547–593 give the disc the wheel's rotation, the caliper and chamber zero wheel spin and the correct carrier. There is no pressure, pad stroke or wheel lock response. The flexible lines are body parts. On a nominal 80 mm bump they still move **0** with the chamber. They also miss the steering sweep. A wheel speed lead belongs on a fixed pickup beside a rotating tone ring.


## Pipe, hose, wiring and arm measurements

**Opened → worked out.** One row per run, including repeated cylinders, sides and phases. Read the file stem, line and occurrence in drawing order, e.g. `inline 274#3` means A `drivelines/inline.py` line 274, third pipe. Engine, gear, electric, cooling and exhaust files are under `drivelines/`, frame and axle files under `chassis/`, fifth wheel under `bodies/`. F's cooling is `chassis/cooling.py`. Other tables cover shafts, belts, pinned rods and cab links. Fasteners, internal fins/core texture, tread, decorative strips and door furniture are outside the service runs.

The two xyz triples are **actual cap centres**, road coordinates rounded to mm, in drawing order, which can oppose flow. In `kit.py` 792–830 take the centre shared by each fan of cap triangles, after all part moves and reflections. For each end I measured the shortest 3D distance to a triangle of the named target family on that truck, excluding the line itself. These are **centre to skin**, not edge clearance. Minus means behind the nearest face by its normal, often inserted. Winding, an open bore or the back of a plate can reverse the sign. Use the magnitude for distance. A bore can give the radius even when coaxial. Surface distances to a curved line include its sides. A cable ending against the side of another cable is still open. Explicit centre matches in the text take precedence.

**Real paths are worked out** from the part functions. Where ports or service names are absent, matching to a particular loom, gallery, stud, return, rail line or control box is a **guess**. The named part is the nearest candidate in that family, sometimes the next visible component beyond a missing valve or connector. ∅ means that target is absent in the pieces measured, so no finite gap exists. A cap, hand grip or atmospheric outlet can end freely. Straight rail lines have no service identities. Distances to valves there give scale only.

**Result key.** Right = plausible local joint. Near = plausible overlap or fitting within 12 mm, still unproved. Air = end left loose on that route. Air? = suspected, over 12 mm to a proposed mate, inspect the fitting. Wrong = wrong neighbour or branch. Ring, blade, rail and cross member name intersections. Missing names the absent link. The 12 mm screen is a judgement for triage, never a manufacturing tolerance. See the crossing table even for a properly seated end. Each charge cooler sleeve at line 94 ends 54 mm outboard of the added tank boss centre in y, 11.5 beyond its nominal half-width before rounding. Its radius can overlap the corner. It needs a centred neck.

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

