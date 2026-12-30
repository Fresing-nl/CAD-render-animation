# 1023b – Every machine gone through

Close-up, detached `origin/task/1023a-a-built-thing-checks-itself` at `ccce9b7a8`. Public makers only. Reproduce with `tools/build_check.py` at that revision, no allowances. A zero means the detailed checker raised nothing in that drawing. Small fits, joined parts and unlabelled ropes can escape it.

Count every registered kind, including those hidden from the picker. Use `new(kind)` then `random_spec(seed, {"kind": kind, "design": [d.id for d in designs_of(kind, False)]})` with seeds 10231, 10232, 10233 in that order. Pass the whole spec to `machine` for MachineFrame, `vehicle` for the other road and rail models and `ship` for ShipFrame, including repeated units. Check each resulting pose once.

Scan in progress. Indices start at zero. Coordinates in metres. Visible means at least one of the checker’s six sight lines is clear for 3 m, ignoring the highlighted pieces. Paths start at `fresing_render/core/`.

## Machines on wheels and tracks

- **Close-up build stops.** Run `vehicle` on `vehicles.new("telehandler")`. At `vehicles/designs/telehandler_site.py:99` the local test for “near” passes zero tyre lugs at Close-up. `vehicles/machines.py:25,237–255` treats Close-up as detailed, so it tries to join the empty list. `vehicles/kit.py:238` raises `IndexError` before inspection. This is the legacy design in the checker. A crash in the app has not been established.
- **Rope crawler.** Default `machine_rope_crawler`, #261 and #262. Both boom pendants end 243 mm clear of the nearest chord at (7.822, 0.068 or −0.616, 16.778). Both visible. `vehicles/machine_parts/lattices.py:25–26` places the ends inboard of the chords with no terminal there.
- **Diesel forklift.** Default `forklift_diesel_cab`, lowered mast. Fork bar #102 occupies 60 mm of each front fender (#9 and #3). One clear sight line at (0.410, −0.567, 0.544). See `vehicles/designs/forklift_diesel_cab.py:44,85–87` and `vehicles/machines.py:288`.

## To separate from real faults

The walker’s two visible FOOT ROD warnings are at the tops of sliding rods. The sleeve ends at 0.84 of the scale unit, the rod at 0.99 (`vehicles/machine_parts/walker_legs.py:140,156`). A rod can project through its guide. Do not treat this as two missing feet.

Default digger (296 parts), scissor lift (127), wheel loader (206), SPMT (1,221) and box semi (288) raised no flags.

## Road vehicles and trailers

- **Large van.** Default `van_large`, floor #356 penetrates both front tyres #448/456 by 40 mm near (−0.093, 0.842, 0.670). Both visible. Handbrake hose #437 stops 36 mm clear at (−3.580, 0.300, 0.416), hidden. See `vehicles/van_kit.py:1357,1425`.
- **Truck.** Seed 10231, `truck_site`. Both inner tyres #1296/1312 overlap damper bodies #1154/1166 by 67 mm at (−4.842, ±0.484, 0.728), hidden. See `vehicles/chassis/axle.py:239` and `chassis/_steel.py:207`. The brake, steering and lamp gaps also recur away from the loader example. Already covered by [the first list](FOUND-first.md) and 1019a.
- **Trailers.** Default `semi_tipper_round`, both flaps #98/99 at (−3.247, ±1.020, 0.440) float. Even the bounding boxes leave 91 mm to a tyre and 113 mm to a guard. Default `trailer_car_flat` #48/49 have at least 90 mm of air. All four visible. `vehicles/trailer_space.py:923–930` places the flap even when the guard is omitted. `trailer_chassis/axles.py:133–137` draws the sheet alone.

## Rail

- **Goods.** Default `rail_container_60`. Four bogie brake rods end 65 mm clear, e.g. #805 at (7.320, 0.110, 0.400). Two long rods end 53 mm short of levers, e.g. #344 at (6.700, 0, 0.740). Both marking plates #374/382 have ≥68 mm of air to the nearest beam. All visible. See `vehicles/trains/gear_goods.py:87` and `trains/body_wagon.py:143,190`.
- **Passenger.** Default `rail_coach`. Both bogies, both sides, #926/927 and #1151/1152. The top of each roll bar link ends 76 mm clear at (±9.190, ±0.870, 0.970), visible. See `vehicles/trains/gear_coach.py:107–108`.
- **Diesel.** Seed 10231, `rail_diesel_hood`, unsupported white lamps #54/168 at (±6.730, 0, 2.600), visible. See `vehicles/trains_plain/heads.py:63` and `trains/_kit.py:44`.

## Ships

- **Crane platform.** Default `crane_platform`, the 4,090-part drawing on this revision. Boom member #182 runs through cab glass #175 by about 805 mm at (−9.047, −27.666, 57.241) and through cab #174 by 738 mm. Four wire ends #259/260/262/263 are at least 295–357 mm clear, e.g. (−95.028, −31.951, 74.717). All these witnesses are visible. See `boats/ship_parts/cranes.py:148–168`. The detailed branch in 1023a has different parts.
- **Car carrier.** Default `car_carrier`. Ramp wire #112 crosses beam #124 at x = −21.811 and −26.189, y = −17.188, z = 20.112. Wire diameter 40 mm. Another end in #112 misses the winch flange by 312 mm at (−95.728, −5.328, 27.451). Both bridge doors #194/199 intersect lamp arm #279 by 45 mm at (65.915, ±20.193, 31.347). Six deck pipe ends stand 170–350 mm clear, e.g. #314 at (38.398, −0.300, 26.621). All visible. See `boats/car_ramps.py:237`, `boats/ship_parts/car_house.py:75` and `car_top.py:111`.
- **Bulk carrier.** Default `bulk_carrier`, four cargo cranes. 24 visible wire ends clear of hardware, e.g. #397 at (−48.891, −0.111, 16.411), 232 mm to the boom. Look at the offset ends in `boats/ship_parts/cargo_crane.py:67,74`. Also 40 visible hatch pipe ends, e.g. #368 at (−50.282, −7.097, 5.568), 160 mm to the coaming, and 12 deck pipe ends, e.g. #376 at (−54.332, −12.375, 5.006), 100 mm clear. See `cargo_hatches.py:162,170`.
- **Service ship.** Default `service_ship`, all three crane hoses #286–288 stop in air at both ends. At (−19.072, −8.320, 13.852) the nearest other hose is 126 mm clear. At (−15.911, −8.320, 8.377) the nearest boom is 67 mm clear. All six visible. See `boats/fit.py:304`.

## Warnings to keep out of the fix count

- Default long round truck, both “no floor” flags. At x = 0.554 the probe starts at z = 1.474, **below** #172 FLOOR at 1.595–1.635. A ray from 1.9 at y = 0.980 hits it at 1.635. See `build_check.py:205–231`.
- Default work boat `work_boat_2`, 663 crossings come from six ropes against themselves (#446,449,450,452,456,458). These are stored coils, including hanging coils (`boats/ship_parts/boat_steel_work.py:326–358`). The default tractor’s 36 cable crossings likewise come from two spiral leads against themselves (`vehicles/bodies/fifth_wheel.py:102–107`). Do not file hundreds of routing jobs. Check turn spacing separately.
- CC-100 seed 10231 reports a drum 1,171 mm out of place against #347 AUXILIARY WINCH DRUM. The main drum is drawn separately (`fresing_render/lifting_model/crawler.py:18,519`). `tools/build_check.py:126` picks the nearest named wheel. This comparison cannot establish a misplaced hoist drum.

## Tell that task · first handoffs

- 0888e – default city bus #1349 wheelchair backrest at (−3.960, 0.850, 1.220) is ≥96 mm from even the nearest pillar box. Hidden from the six directions. The maker draws a plate and a pad without a mount in `vehicles/bus_inside/plain.py:78–79`.
- 0891f – wheel loader seed 10231, #176/177 hose ends are visible and 45 mm clear at (1.454, ±0.032, 0.871). Check the arm connections in `vehicles/machine_parts/loader_arms.py:57`.
- 0890c, 0890e1 and 0890f – recheck platform, service crane and carrier ramp on the live drawings. 0905c1 and 0905c2 – repeat the hood lamps and wagon brake gear. 0884d – check the flap supports.
