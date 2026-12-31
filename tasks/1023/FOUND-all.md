# 1023b – Every machine gone through

**Fix first** the legacy telehandler build failure. Then look at the knuckle cylinder cutting through the boom in all four KB classes, the platform and wind installer booms passing through their cabs, and the ramp and dredger wires missing their hardware.

30 December 2026 · Second AI review. The checker’s 17 focused tests passed on Linux.

**234 Close-up checks completed.** 29 vehicle kinds including machines and trains, seven boat and ship kinds, 12 lifting classes. One default plus three random draws each gives 192 drawings, including four replacement telehandler drawings. A further 42 checks held the usual trailer or wagon body. Four failed legacy builds are separate. Of the 234 completed drawings, 117 raised no flags. The other 117 produced 3,817 raw flags. Repeated parts, poses and false alarms make that a poor measure of the number of repairs.

Close-up, detached `origin/task/1023a-a-built-thing-checks-itself` at `ccce9b7a8`. Public makers only. Reproduce with `tools/build_check.py` at that revision, no allowances. A zero means the detailed checker raised nothing in that drawing. Small fits, joined parts and unlabelled ropes can escape it.

The scan included kinds hidden from the picker. Use `new(kind)` then `random_spec(seed, {"kind": kind, "design": [d.id for d in designs_of(kind, False)]})` with seeds 10231, 10232, 10233 in that order. Pass the whole spec to `machine` for MachineFrame, `vehicle` for the other road and rail models and `ship` for ShipFrame, including repeated units. Check each resulting pose once.

Use the checker’s `maker` and `inspect(..., detailed=True)` with its ropes and opened controls, or pass the spec as JSON in `--options`. The table gives raw counts for comparison. Findings below group repetitions by cause. Part numbers start at zero before joining. Coordinates are metres, gaps are distances to the nearest other face less line radius, and overlap depths are sampled estimates. **Visible** means at least one of six axis directions is clear for 3 m ignoring the named parts. It is a proxy for visibility. Paths start at `fresing_render/core/` unless stated.

**Scope.** This is a sample of every registered kind in this snapshot. No other task branches were mixed in. It does not cover every individual design, every position of the controls, or final renders. Only the lifting classes have the full reeving tables. See [the checker note](https://github.com/Fresing-nl/CAD-render-animation/blob/ccce9b7a8fb94012a3761ad30dbc99e4f02afb45/tasks/layout/1023a.md). Model requested in the brief was GPT-6.3 Astra · High. The session identifies itself as Codex, GPT-6. Exact picker and effort are unavailable. High was appropriate for the geometry checks.

## Machines

- **Close-up build stops.** Run `vehicle` on `vehicles.new("telehandler")`. At `vehicles/designs/telehandler_site.py:99` the local test for “near” passes zero tyre lugs at Close-up. `vehicles/machines.py:25,237–255` treats Close-up as detailed, so it tries to join the empty list. `vehicles/kit.py:238` raises `IndexError` before inspection. This is the legacy design in the checker. A crash in the app has not been established.
- **Telehandler.** Seeds 10231–33 stopped in the same tyre call at `vehicles/designs/telehandler_site.py:99`, `telehandler_compact.py:86` and `telehandler_rotating.py:121` respectively. To get usable Close-up geometry I also checked `new("telehandler", design="machine_telehandler")` and restricted the random picker to the two rig designs `machine_telehandler`, `machine_telehandler_turning` for the same three seeds. These gave 198, 373, 314 and 386 parts with zero flags.
- **Rope crawler.** All four drawings flag the same pair. Default `machine_rope_crawler`, #261 and #262. Both boom pendants end 243 mm clear of the nearest chord at (7.822, 0.068 or −0.616, 16.778). Both visible. `vehicles/machine_parts/lattices.py:25–26` places the ends inboard of the chords with no terminal there.
- **Diesel forklift.** Default `forklift_diesel_cab`, lowered mast. Fork bar #102 occupies 60 mm of each front fender (#9 and #3). One clear sight line at (0.410, −0.567, 0.544). See `vehicles/designs/forklift_diesel_cab.py:44,85–87` and `vehicles/machines.py:288`.
- **Wheel loader.** Seed 10231, pipe grab. Valve hoses #176/177 stop 45 mm clear at (1.454, ±0.032, 0.871), both visible. The parts move with the bucket. See `vehicles/machine_tools/clamps.py:266` and `vehicles/machine_tools/_kit.py:134–143`.
- **Transporter.** SPMT seeds 10232 and 10233, 12 END HOSE gaps per drawing, six visible in each. #1419 at (−16.910, 1.175, 1.390) is 29 mm clear on 10232. The quick couplings have stubs that stop inside the bed, `vehicles/heavy_parts/beds.py:286`.

## Built-in cranes

For each class run `mobile` with `--options '{"class":"KB-20"}'` (substitute the class) at rest, then three poses. Start Python `random.Random(seed)` afresh per class and draw uniformly in the maker’s control order, rounded to two decimals. Leave Outriggers, Jacks and Travel at rest. Draw Hoist last from zero to the smaller of its limit and hook height minus 500 mm, redrawing the other values if the upper bound is nonpositive. This checks drawings with positive hook height. It does not assess stability, permitted lifts or charts.

- **All four KB classes.** Seed 10232, visible knuckle cylinder rod penetration into the outer boom, 69, 76, 103 and 129 mm in increasing class order. On KB-20, #228/326 at (0.334, 1.478, 5.763). Main boom 39.80°, Knuckle −45.97°, Slew 77.49°, Extension 65.08, Stabilisers 12.04, Legs 114.97, Hoist 1906.81 mm. See `lifting_model/classes.py:873–885` and `knuckle.py:495,833` under `fresing_render/`.
  - Repeat KB-20 at Main boom 39.80° with the other controls at rest except Knuckle. At −50° the rod and outer boom share 72 mm at (1.541, 0, 5.750), 561 mm from the rod pin. Hook height 3,469 mm. The grid did not flag −45.97° in this second orientation. Use the complete seeded pose to repeat the first witness.
- **For 1023d.** All classes trigger the project’s M5 size screen in `flex_kinds.py` (ISO 4308-1 / FEM 1.001, pitch diameter divided by rope diameter, minimum 18 on drums and 20 on sheaves). KB-20 at rest has D/d 8 on the boom tip roller and 18.20 on the lead and block against 20. AT-500 reports 4.7° fleet against 2° on both lines at rest and 21° off tangent at the drum and boom foot. These are drawing checks. Across 48 states, 1,192 size, 50 tangent and 24 fleet flags. No fall-count or anchor flags. The minimum hook height was 501 mm. AT-40 is already in [the first list](FOUND-first.md).
- **For 1023c.** All 393 “crossed lines” points on lifting models are within one rope diameter of the first head wheel’s pitch circle and in its lane, on the same line. Its two intentional arcs pass the 1 mm centre test in `build_check.py:428` but can fail the five-decimal comparison in `_routing`. On CC-100 at rest the centres differ by 0.0448 mm. Six crossings are reported. Do not book these as independent crossings. The pin flags also need care. The boom foot lug is bored 1 mm oversize radially by design (`fresing_render/lifting_model/crawler.py:447–448`).

## Ships

- **Crane platform.** Default `crane_platform`, the 4,090-part drawing on this revision. Boom member #182 runs through cab glass #175 by about 805 mm at (−9.047, −27.666, 57.241) and through cab #174 by 738 mm. Four wire ends #259/260/262/263 are at least 295–357 mm clear, e.g. (−95.028, −31.951, 74.717). All these witnesses are visible. See `boats/ship_parts/cranes.py:148–168`. The detailed branch in 1023a has different parts.
- **Wind installer.** Offshore 10232, the same crane as the platform. Boom #327 and glass #320 share 707 mm at (−8.207, 27.418, 30.646). Wire #399 ends 370 mm clear at (−75.799, 23.538, 44.001). Both visible.
- **Hopper dredger.** Offshore 10231. Two FRAME ROPE ends, e.g. #1253 at (−8.307, 13.117, 6.770), ≥468 mm clear. Four HOIST ROPE ends, e.g. #1171 misses a sheave by 100 mm at (47.813, −12.496, 19.471). Fourteen frame hose ends up to ≥465 mm clear and five pump hose ends up to 203 mm clear. All visible. See `boats/dredge_gear.py:204–212,317,398` and `boats/ship_parts/dredge_pipe.py:78`.
- **Car carrier.** Default `car_carrier`. Ramp wire #112 crosses beam #124 at x = −21.811 and −26.189, y = −17.188, z = 20.112. Wire diameter 40 mm. Another end in #112 misses the winch flange by 312 mm at (−95.728, −5.328, 27.451). Both bridge doors #194/199 intersect lamp arm #279 by 45 mm at (65.915, ±20.193, 31.347). Six deck pipe ends stand 170–350 mm clear, e.g. #314 at (38.398, −0.300, 26.621). All visible. See `boats/car_ramps.py:237`, `boats/ship_parts/car_house.py:75` and `car_top.py:111`.
- **Bulk carrier.** Default `bulk_carrier`, four cargo cranes. 24 visible wire ends clear of hardware, e.g. #397 at (−48.891, −0.111, 16.411), 232 mm to the boom. Look at the offset ends in `boats/ship_parts/cargo_crane.py:67,74`. Also 40 visible hatch pipe ends, e.g. #368 at (−50.282, −7.097, 5.568), 160 mm to the coaming, and 12 deck pipe ends, e.g. #376 at (−54.332, −12.375, 5.006), 100 mm clear. See `cargo_hatches.py:162,170`.
- **Service ship.** Default `service_ship`, all three crane hoses #286–288 stop in air at both ends. At (−19.072, −8.320, 13.852) the nearest other hose is 126 mm clear. At (−15.911, −8.320, 8.377) the nearest boom is 67 mm clear. All six visible. See `boats/fit.py:304`.
- **Heavy transport.** Seed 10232, 100 mm cable #1332 intersects deck beam #1216 twice, e.g. (101.385, −23.340, 27.234). Eight door warnings. At #3433 (121.912, −25.030, 27.874) vertical probes 0.16 and 0.45 m to either side along Y found no floor within 2 m. The strip beneath the frame is a rain strip. Visible. See `boats/ship_parts/heavy_house.py:61–71,170`.
- **Foremast fittings.** Bulk carrier #112 bell at (83.620, 0, 10.101) and heavy transport 10232 #1165 have ≥50 mm of air to the mast. Default car carrier #144 whistle at (88.835, −0.750, 35.241) is ≥84 mm from any support. All visible. See `boats/ship_parts/heavy_gear.py:201` and `car_hull.py:431`.
- **Crew boat.** Default `ctv_long_foredeck_2` #595. Four visible wall pipe ends at x = −7.200 and −7.050, y = ±4.220, z = 3.950 stand 34 and 26 mm clear. `boats/ship_parts/boat_crew_foredeck.py:318` draws the pipes straight up beside the wall. Their purpose at the top is unclear.

## Road vehicles and trailers

- **Large van.** Default `van_large`, floor #356 penetrates both front tyres #448/456 by 40 mm near (−0.093, 0.842, 0.670). Both visible. Handbrake hose #437 stops 36 mm clear at (−3.580, 0.300, 0.416), hidden. See `vehicles/van_kit.py:1357,1425`.
- **Bus.** Default city bus #1349 wheelchair backrest at (−3.960, 0.850, 1.220) is ≥96 mm from even the nearest pillar box. Hidden. The maker draws a plate and a pad without a mount in `vehicles/bus_inside/plain.py:78–79`. Seed 10231, both ends of #936 GAS PIPE are 29 mm clear at (−0.940, ±0.900, 3.148), visible. See `vehicles/bus_parts/rooms.py:356`.
- **Truck.** Seed 10231, `truck_site`. Both inner tyres #1296/1312 overlap damper bodies #1154/1166 by 67 mm at (−4.842, ±0.484, 0.728), hidden. See `vehicles/chassis/axle.py:239` and `vehicles/chassis/_steel.py:207`. The brake, steering and lamp gaps also recur away from the loader example. Already covered by [the first list](FOUND-first.md) and 1019a.
- **Town truck.** Seed 10233, 9 mm sensor cables #1107/1127 run into rear axle beam #1085 near (−4.967, ±0.897, 0.357), hidden. Air intake #185 stops 39 mm clear at (−0.671, −0.680, 0.979), visible. See `vehicles/chassis/axle.py:136` and `vehicles/cab_kit.py:1804`.
- **Trailers.** Default `semi_tipper_round`, both flaps #98/99 at (−3.247, ±1.020, 0.440) float. Even the bounding boxes leave 91 mm to a tyre and 113 mm to a guard. Default `trailer_car_flat` #48/49 have at least 90 mm of air. All four visible. `vehicles/trailer_space.py:923–930` places the flap even when the guard is omitted. `vehicles/trailer_chassis/axles.py:133–137` draws the sheet alone.
- **Silo.** The random picker can change the body. `semi_tank` seed 10231 selects `semi_tank_silo` with a curtain body. I repeated all 13 trailer kinds and the goods wagon with the same seeds and the selected design’s usual body held as well (42 extra checks). Set `hold["body"] = new(kind, design=first_draw["design"])["body"]`. For the silo with that body, #200 AIR PIPE misses at both ends, about 129 mm at (5.630, 0.970, 1.420) and 125 mm at (−3.300, 0.800, 1.120). Both visible. Repeats on 10232. See `vehicles/trailer_bodies/tanks.py:75`.

## Rail

- **Goods.** Default `rail_container_60`. Four bogie brake rods end 65 mm clear, e.g. #805 at (7.320, 0.110, 0.400). Two long rods end 53 mm short of levers, e.g. #344 at (6.700, 0, 0.740). Both marking plates #374/382 have ≥68 mm of air to the nearest beam. All visible. See `vehicles/trains/gear_goods.py:87` and `vehicles/trains/body_wagon.py:143,190`.
- **Passenger.** Default `rail_coach`. Both bogies, both sides, #926/927 and #1151/1152. The top of each roll bar link ends 76 mm clear at (±9.190, ±0.870, 0.970), visible. See `vehicles/trains/gear_coach.py:107–108`.
- **Diesel.** Seed 10231, `rail_diesel_hood`, unsupported white lamps #54/168 at (±6.730, 0, 2.600), visible. They have at least 347 mm of air to the nearest handrail box. The shunter repeats this on 10233. See `vehicles/trains_plain/heads.py:63` and `vehicles/trains/_kit.py:44`.
- **Tank body on a wagon.** Seed 10232, `rail_container_40` drew a tank. #20 FIXED BAR is ≥140 mm from the nearest beam at (8.325, 0, 0.800). The two ladder sides #18/19 stand at x = 1.30 and 1.75, but the walkway stops at 1.20. Both sides miss its end. All visible. See `vehicles/trains_plain/ends.py:44` and `wagons.py:193–197`.
- **Rail pipes.** Seed 10233, shunter #64 and open wagon #67. The back ends of the automatic coupler air pipes miss the body by up to 41 mm, e.g. (6.780, 0.055, 1.200). Coach seed 10231 has six free pipe ends below the floor, e.g. #388 at (−6.090, −0.460, 1.000), 60 mm clear. Visible. See `vehicles/trains/end_auto.py:42` and `body_car.py:563`.

## Warnings to keep out of the fix count

- Default long round truck, both “no floor” flags. At x = 0.554 the probe starts at z = 1.474, **below** #172 FLOOR at 1.595–1.635. A ray from 1.9 at y = 0.980 hits it at 1.635. See `build_check.py:205–231`.
- Default work boat `work_boat_2`, 663 crossings come from six ropes against themselves (#446,449,450,452,456,458). These are stored coils, including hanging coils (`boats/ship_parts/boat_steel_work.py:326–358`). The default tractor’s 36 cable crossings likewise come from two spiral leads against themselves (`vehicles/bodies/fifth_wheel.py:102–107`). Do not file hundreds of routing jobs. Check turn spacing separately.
- CC-100 seed 10231 reports a drum 1,171 mm out of place against #347 AUXILIARY WINCH DRUM. The main drum is drawn separately (`fresing_render/lifting_model/crawler.py:18,519`). `tools/build_check.py:126` picks the nearest named wheel. This comparison cannot establish a misplaced hoist drum.
- Walker FOOT ROD warnings are at the tops of sliding rods. The sleeve ends at 0.84 of the scale unit, the rod at 0.99 (`vehicles/machine_parts/walker_legs.py:140,156`). A rod can project through its guide.
- The bulk carrier’s “short” lifeboat ladder #90 reaches z = 12.380, a metre **above** deck #87, as drawn in `boats/ship_parts/cargo_gear.py:173`. Door #649 at (69.970, −5.009, 5.056) has deck 330 mm below the leaf on the −X side, just beyond the probe. Do not count it as proof of a missing deck.
- The wagon pull wire returns to itself by design (`vehicles/trains/body_wagon.py:153`). The two “through steel” points at (0.180, 1.059, 0.851) and (−1.620, −1.059, 0.851) may need an opening in the beam.

## What remains unproved

- The tanker (cargo 10231) also has 24 exposed deck pipe ends, e.g. #401 at (0.541, −17.125, 6.309), 164 mm clear. Confirm the intended joins in `boats/ship_parts/cargo_tanks.py:175`. On hopper 10231 check the 16 girder pipe ends in `boats/ship_parts/dredge_hopper.py:110`, e.g. #1369 at (−21.829, −5.710, 8.228), 53 mm clear.
- The other overlap flags include boom beds, jib pivots, rams and levers, the wagon tank saddle against a bridge beam, and a hidden cab beam against the engine tunnel. Joint fits need section views before calling them clashes. The three hidden rail coach door flags on 10232/33 need a floor check inside the coach.
- Small work boat #824 cable ends 46 mm clear of a mast lamp. A spare lead is possible. Its loose hose, coiled lines and apparent deck penetrations may be stowage or deliberate feeds. The crew boat pipes, loose rail returns, clipped wall pipes, lifeboat sprays, downpipes, roof gas manifold ends and other cable entries need the maker’s intended termination. I did not grade every individual hit or infer a precision rate.
- Running and waiting tasks below may already have different parts. The cutter dredger and the compact rig of [1023a](FOUND-first.md) were on other branches. Neither was a separate registered kind on this revision.

## Coverage by family

Each cell gives **visible / all** raw flags. A single 0 means no flags. Repeated parts, poses, intentional fits and doubtful calls remain in these counts so a rerun can be compared directly. The last column gives the extra three body-held totals in seed order.

| Family | Kind or class | Default | 10231 | 10232 | 10233 | Body held |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Machines | digger | 0 | 0 | 0 | 0 | – |
| Machines | walker | 2/2 | 2/2 | 2/2 | 2/2 | – |
| Machines | wheel_loader | 0 | 2/2 | 0 | 0 | – |
| Machines | forklift | 1/2 | 0 | 0 | 0 | – |
| Machines | telehandler (rigs) | 0 | 0 | 0 | 0 | – |
| Machines | rope_crawler | 2/2 | 2/2 | 2/2 | 2/2 | – |
| Machines | scissor | 0 | 0 | 0 | 0 | – |
| Machines | spmt | 0 | 0 | 6/12 | 6/12 | – |
| Road | bus | 0/1 | 2/2 | 0 | 0 | – |
| Road | truck | 44/48 | 9/16 | 6/10 | 8/15 | – |
| Road | van | 2/3 | 2/3 | 0 | 0 | – |
| Trailers | semi_curtain | 0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_box | 0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_reefer | 0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_flat | 1/1 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_container | 1/1 | 0 | 0 | 0 | 0 · 1/1 · 1/1 |
| Trailers | semi_tipper | 2/2 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_tank | 0 | 0 | 0 | 0 | 2/2 · 2/2 · 0 |
| Trailers | semi_low | 0 | 0 | 2/2 | 0 | 0 · 2/2 · 0 |
| Trailers | semi_long | 0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | semi_heavy | 0 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | trailer_drawbar | 2/2 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | trailer_car | 2/2 | 0 | 0 | 0 | 0 · 0 · 0 |
| Trailers | trailer_link | 2/2 | 0 | 0 | 2/2 | 0 · 0 · 0 |
| Rail | rail_loco | 0 | 2/2 | 0 | 4/4 | – |
| Rail | rail_wagon | 14/14 | 8/8 | 7/9 | 2/2 | 12/12 · 4/4 · 2/2 |
| Rail | rail_coach | 4/4 | 12/14 | 0/2 | 0/1 | – |
| Rail | rail_metro | 0 | 0 | 0 | 0 | – |
| Rail | rail_tram | 0 | 0 | 0 | 0 | – |
| Water | ctv | 5/9 | 1/1 | 5/9 | 1/1 | – |
| Water | small | 417/681 | 1/1 | 425/681 | 1/1 | – |
| Water | heavy | 0 | 0 | 39/40 | 0 | – |
| Water | cargo | 111/111 | 57/58 | 22/22 | 22/22 | – |
| Water | carrier | 25/25 | 19/19 | 0 | 0 | – |
| Water | offshore | 7/7 | 76/76 | 10/12 | 7/8 | – |
| Water | platform | 10/12 | 20/24 | 20/24 | 20/24 | – |
| Lifting | AT-40 | 14/15 | 15/15 | 15/15 | 13/13 | – |
| Lifting | AT-100 | 19/19 | 19/19 | 19/19 | 17/17 | – |
| Lifting | AT-250 | 31/31 | 31/31 | 31/31 | 29/29 | – |
| Lifting | AT-500 | 64/64 | 64/64 | 64/64 | 60/60 | – |
| Lifting | CC-100 | 21/21 | 30/30 | 30/30 | 24/24 | – |
| Lifting | CC-300 | 26/26 | 27/27 | 27/27 | 26/26 | – |
| Lifting | CC-750 | 93/93 | 101/101 | 100/100 | 89/89 | – |
| Lifting | CC-1600 | 91/91 | 101/101 | 98/98 | 89/89 | – |
| Lifting | KB-20 | 12/12 | 17/17 | 12/13 | 18/18 | – |
| Lifting | KB-50 | 10/10 | 15/15 | 10/11 | 16/16 | – |
| Lifting | KB-100 | 9/11 | 17/17 | 10/11 | 19/19 | – |
| Lifting | KB-200 | 9/11 | 17/17 | 11/11 | 19/19 | – |

## Tell that task

Use the task status on `main` at `07c419716`. Recheck on the task’s own drawings before starting duplicate work.

- **Running** — 0891d legacy telehandler tyre failure, 0888e wheelchair rest, 0905c1 unsupported top lamps, 0890f ramp wires. For 0884g/h check the low and car trailer flaps with 0884d.
- **In another round or waiting for review** — 0890c platform boom and wire ends, 0890e1 wind installer and service hoses, 0891c forklift bar, 0891f grab hoses, 0905c2 wagon gear, 0884d/f/i flap mounts and silo pipe. 0908b can confirm the walker rod projection.
- **Already assigned or planned** — 1019a truck lines, 1023d lifting rope geometry, 1023c checker filtering. Keep the KB cylinder interference separate from the rope work.

## Fix rows

Sizes are estimates. S is a local placement, M is a shared part or moving fit, L involves several connected systems. Visibility is from the sampled witnesses. Files without a directory share the preceding file’s directory.

| Work | Files | Size | How much is seen |
| --- | --- | --- | --- |
| Make legacy telehandler tyres build at Close-up | `vehicles/machines.py`, `vehicles/designs/telehandler_{site,compact,rotating}.py` | S | Stops all four original builds |
| Clear the knuckle ram throughout folding | `fresing_render/lifting_model/classes.py`, `knuckle.py` | L | Outer boom hit visible in all four KB classes at 10232 |
| Move the big crane cab clear and seat both wire pairs | `boats/ship_parts/cranes.py` | M | All four platforms and both wind installers |
| Route ramp wires and clear bridge doors | `boats/car_ramps.py`, `boats/ship_parts/car_house.py` | M | Ramp on default carrier, doors on both car carriers |
| Meet hopper sheaves, frame and pump connections | `boats/dredge_gear.py`, `boats/ship_parts/dredge_pipe.py`, `dredge_hopper.py` | L | Visible on both sides, 10231 |
| Connect boom pendants and service hoses | `vehicles/machine_parts/lattices.py`, `boats/fit.py` | M | Both crawler pendants in 4/4, all six service hose ends |
| Seat cargo crane wires and connect deck pipes | `boats/ship_parts/cargo_crane.py`, `cargo_hatches.py`, `cargo_tanks.py`, `car_top.py` | L | Four bulk cranes, hatch lines and long exposed runs on three ship types |
| Check door landings and route cable through a real opening | `boats/ship_parts/heavy_house.py`, `units.py` | M | Eight door flags and two beam crossings on heavy 10232 |
| Mount the bell and whistle | `boats/ship_parts/heavy_gear.py`, `car_hull.py` | S | Exposed foremast fittings on bulk, tanker, heavy and car carrier |
| Clear front fenders, attach grab feeds | `vehicles/designs/forklift_diesel_cab.py`, `vehicles/machine_tools/_kit.py`, `clamps.py` | M | One visible fender, two visible hose ends |
| Give the van tyres clearance and land the brake hose | `vehicles/van_kit.py` | M | Both front tyres on two large vans, hose hidden |
| Separate damper and tyre, route sensor and intake | `vehicles/chassis/axle.py`, `_steel.py`, `vehicles/cab_kit.py` | M | Damper and sensor hidden, intake visible |
| Mount the bus backrest and check the bottle connections | `vehicles/bus_inside/plain.py`, `vehicles/bus_parts/rooms.py` | S | Inside by wheelchair space, two visible roof ends |
| Hang flaps from guards or frame, join silo air line | `vehicles/trailer_space.py`, `vehicles/trailer_chassis/axles.py`, `vehicles/trailer_bodies/tanks.py` | M | Seven trailer kinds with flap flags, both silo draws |
| Finish SPMT coupling hoses | `vehicles/heavy_parts/beds.py` | S | Six visible ends per affected draw |
| Seat wagon brake rods, plates, coupling bar and ladder | `vehicles/trains/gear_goods.py`, `body_wagon.py`, `vehicles/trains_plain/ends.py`, `wagons.py` | M | Both bogies, both sides and exposed tank walkway |
| Mount the high lamps and land coupler pipes | `vehicles/trains_plain/heads.py`, `vehicles/trains/end_auto.py` | S | Both ends of hood loco and shunter, open wagon pipes |
| Attach roll links and underfloor lines | `vehicles/trains/gear_coach.py`, `body_car.py` | M | Four visible links on default, six visible on 10231 |
| Continue 1023d wheel sizing and lead geometry | `fresing_render/lifting_model/classes.py`, `equipment.py`, `rope_way.py` | L | Size flags on 12/12 classes, tangents on AT and CC |
| Filter intentional arcs, coils and pin fits, identify the correct drum and floor | `fresing_render/core/build_check.py` and `tools/build_check.py` from the repository root | M | Report noise, including 393 head-wheel hits and 663 self-crossings per detailed work boat |
