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

