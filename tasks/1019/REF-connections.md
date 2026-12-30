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

