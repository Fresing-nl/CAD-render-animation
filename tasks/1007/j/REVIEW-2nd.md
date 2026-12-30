# 1007j – A truck with everything new in it

**Hold the combined truck for integration.** In a detached worktree at main `224de922d`, merge 1017a `efa1d9dbf` then 0896a `7e86ea74f` with ordinary Git. The first merges cleanly. The second stops in 13 paths, including three deleted cabs. The [1019p reading](../../1019/REF-connections.md) is already on that main. Its two drive tips are exactly the ones under review.

**30 December 2026 · second AI · faults requiring follow-up.** 0896b also conflicts. 0903b merges but breaks measurements on both cabs it changes. The first draw fails on all 60 trucks. After the diagnostic bypasses below, two electric motor sets can occupy one axle, three axle layouts lack a correct front route, and the 6×6 differential hits the sump halfway through bump. Paths below start at `fresing_render/core/vehicles/` unless stated. A = 0896a, B = 0896b.

## Three stops after the text conflicts

1. **60/60 fail before a truck can be drawn.** Use `vehicles.random_spec(i, {"design": CABS})`, seeds 0–59, CABS the six `truck_` IDs in `truck_frame.modules("cab")` order, as in `tests/test_truck_frame.py:316`. Call `truck_frame.FRAME.layout(sp).pieces()`. All return the same exception, `TypeError: unhashable type: 'dict'`. 0896a `truck_drive.py:65–72,199,230` caches ports by frozen engine object. The inherited `Module.moving` on main (`modular.py:49`, present since `eaf2b9d6d`) is a dictionary even when empty. Hashing fails before the port function runs. This also blocks the lower levels. Cache by a stable engine identity with version and shelf invalidation, or measure without caching.
2. **The two cabs 0903b changes cannot supply Full's room.** After bypassing that cache, try seed 1 (site), or ask a long_round layout for `room` directly. 1017a `cab_room.py:147,302` and `cab_kit.py:1194–96` return a Survey for measurements. 0903b `cabs/site.py:274` and `cabs/long_round.py:263` pass it to `cab_kit.for_slots`, line 2034, which iterates its non-existent `parts`. Both files merge cleanly. Let the survey through unchanged and keep the renaming for actual meshes. This blocks b and c on their first cab.
3. **The 1023a command cannot even prepare a rest pose with the new shafts.** With the cache bypassed, seed 0, call `build_check.joints(truck_frame.make(sp, "full", True))`. The spin door from `drivelines/shafts.py:44–49` reaches `core/build_check.py:341`. Looking up "spin" in "xyz" raises `ValueError: substring not found`. Also `tools/build_check.py:142–145` fixes the cab and level to site and Close-up. Give it a design and level, and treat spin as turns × 360° around the supplied axis, including its sign. The static check below uses the unchanged inspector on placed parts directly.

## What gets through the choices check

The figures from here on describe a **diagnostic assembly**. I called the original unwrapped ports function in memory and passed a Survey straight through the exterior part renamer. Neither changes triangles. I used A's drive pieces and B's housings and suspension following the division of work in [AXLE-API](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/tasks/0896/AXLE-API.md#L16-L17). I left the two electric selectors independent to see what the two branches accept. No new attachment or drive logic was supplied. Line numbers below are in this combination or the cited branch. The two workarounds are needed even if Git reports a clean merge of 0903b. Direct room queries failed on all three long_round and all three site sizes, and returned a room on the other 13.

### The weight changes with which of two controls means "motors on the axle"

Start from the electric tractor, hold 4×2, 3.60 m wheelbase, load 0. Change only the two named fields in the specification and run `vehicles.problems` and `FRAME.layout`. **All four report no problem.** Empty and front loads are the program's values, in tonnes.

|engine / final_drive|Empty|On front|What is drawn|
|---|---:|---:|---|
|auto / auto|9.81|6.519|Frame motor, shaft, pinion|
|auto / electric|10.16|6.519|Frame motor and shaft, **no pinion** on the powered axle|
|electric_axle / auto|9.89|6.599|Motor pair on the body, standard pinion with no incoming shaft|
|electric_axle / electric|10.24|6.599|Two motor pairs on one driven axle|

A adds 80 kg at x=0 for the axle option. B adds 350 kg at the rear. The axle option alone thus puts all its increase on the front axle. Both together take 430 kg out of the available mass. The mass increments come from separate selectors. Real motor weights remain unknown. See `drivelines/engines.py:22–23`, `truck_drive.py:130,148–150,217–220`, `chassis/driven.py:22,48–54`, `truck_space.py:170–173,201–207,215–223,624–660`.

With load left automatic, `vehicles.change` took the last case to a legal 6×2, 3.0 m. In Full with the whole engine, the two E-MOTOR meshes ride **body** and both AXLE MOTOR meshes ride **axle2.beam**. They share **544 intersecting triangle pairs** at rest. The two motor centres per side differ by 55 mm along x and 20 mm vertically. A bump separates their motion. Only the fan remains in the cooling group. See `drivelines/electric.py:225–254`, `chassis/driven.py:126–141`. This is the consequence of the known overlap in B's report. The newly measured choice and weight errors remain even if one merely hides one drawing.

### A driven axle can receive no shaft at all

Use site, flat, each of the 15 axle IDs in turn. All 15 kept their ID and returned no problems. Inspect the shaft piece's `shaft_front`, the front entries of `layout.xs`, and the hung list from `truck_rig.suspension` using the drawn shaft nodes as IDs.

- **8×6** drives only the second front at x = −1,995 mm. A aims at x = −320 on the unpowered first axle. The driven nose is at −2,310. This misses by **1,990 mm** along x and puts the shaft on the wrong side of the transfer output at −1,237. **8×8 and 10×8** each drive both fronts but still get only one front shaft. The 4×4 and 6×6 have just the one driven front. See B `chassis/axle_sets.py:30–32`, A `truck_drive.py:222–229`, `drivelines/shafts.py:19–20,44–46`. A's own `tests/test_truck_drive.py:127–137` assumes the first front and a Boolean. Check each true entry of `pulls`.
- **0 of 15** attached any of A's shaft nodes to B's moving axles. B `truck_rig.py:22–34` asks for e.g. `axle2.shaft` and quietly skips missing IDs. A emits `shaft_1`, `shaft_2`, …, `shaft_front`. A turn about a fixed axis cannot follow bump. B's `chassis/axle.py:52–60,185–195` also places its own pivots. On the site 8×4 the rear hanger for a long shaft cannot be picked by renaming every section. Select the last span after the bearing, then the separate span between axles. Derive their pivots from the same path that draws them.

### Full still leaves out the upper circuits

Default long_round tractor, choose Full and inspect `pieces_at`. It includes `engine_below` and `cooling_below`. The latter omits the header tank, upper diesel hose and both charge runs. `truck_space.py:265–270` changes the cab only. `truck_drive.py:212–216` takes the outside flag independently of level and `drivelines/cooling.py:69–94` obeys it. Explicitly choosing the whole engine brings the missing runs back. Make this a Full-only choice at assembly time so the saved lower-level choice survives.

### The cab with the new parts and the whole engine

**The water tank comes through the floor.** Start with `vehicles.new("truck", design="truck_long_round")` (high, tractor). Use `vehicles.change` once per choice, in order, then `truck_frame.make(sp, "full", True)`.

`engine_seen=whole drive=right bumper=deep_lip headlamps=led_matrix hatch=hatch_folded grille=honeycomb visor=visor_lamps arches=arch_bolted steps=step_alu mirrors=painted_mirrors`

All ten choices held, no problems returned. Compare the same triangle trees as above against FLOOR and ENGINE TUNNEL respectively. WATER TANK gives **126 and 68** pairs, WATER HOSE 103 and 61, FAN SHROUD 26 and 10, FAN SHROUD RING 12 and 18. The tank cap also cuts the tunnel (24). Of these the checker reports only tank against tunnel. A single height above the rails cannot promise room under a shaped cab. Check the actual envelopes against `cab_kit.py:1666`, `cab_room.py:62–63` and `drivelines/cooling.py:47–49,69–86` **before** drawing the new dashboard or mounting more equipment there. This case establishes interference with the whole engine. It does not isolate a particular swapped part as the cause.

The result has 408,282 triangles, 36 lamps, 12 exterior pieces, five inside, none behind. Driver and wheel are both at y = −640 mm, passenger at +640. Each mirror follows its own door. **The hatch stays on body.** Compare `cabs/long_round.py:127,243–248,263–264` with `cab_kit.py:1097–1104,1197–98` and the joined model's `doors`. The source cab has 100° hatch and 60° tilt. The joined keys include both side doors and nine spins, neither hatch nor tilt. The raw cab's hinges alone cannot expose c's parts in this path.

**A shut hatch still offers a place behind the deleted grille.** Repeat on the same default high cab with only `hatch` changed to `standard`, `hatch_folded`, then `hatch_shut`. All three are accepted. Compare `cab_room.places(lay.room)`. All three share the same room object and the same `behind_grille` origin (1.5352, 0, 1.3000 m in cab coordinates). The last choice explicitly removes the upper grille opening at `cab_parts/hatches.py:69`. `truck_space.py:249–258` and `cab_room.py:294–305,529–557` see the original cuts. Once c supplies that family, it can be selected for a hole that is gone. Resolve actual exterior openings before choosing the parts behind them.

### A raised 6×6 clears only at the start of travel

Take 1019p's P, site tipper 6×6, 3.60 m, six_11, auto_12_retarder, whole engine. Repeat `tests/test_truck_axles.py:115–137` using the placed Full axle nodes for IDs. Send both front wheels the same lift through `core.vehicle_rig.plan` and `place`, others still. Apply the first axle matrix to DIFFERENTIAL and AXLE HOUSING. Intersect with OIL PAN, PAN RIB, PAN RAIL and PAN BOLT as below. Through 35 mm sampled at 0, 20, 30 and 35 there are zero pairs. At **40 mm** the differential gives **7**, at 60 the two together give **105**, at the allowed 80 they give **204**. See `truck_space.py:178–193`, `truck_rig.py:19–41`, `core/vehicle_rig.py:525–574`. The higher frame cures p's static example only. Checking rods against their pins misses this.

## The 21 priorities in 1019p, in their original order

**No row is completely retired.** One through output now meets its shaft. The sump crossing disappears at rest and returns in bump. Source comparisons below are against [1019p's table and readings](../../1019/REF-connections.md#build-priorities). A's drive folder and truck_drive are identical to the reviewed A, B's springs, driven housings and truck rig identical to B. Only the named controls were remeasured. The rest are source comparisons.

**Repeat the geometry controls.** Use Full, whole engine, split pieces. Take `modular.model_of` then `placed`, after thinning. Count pairs with `BVHTree.FromPolygons`, all triangles, zero margin. T = long_round tractor 4×2, 3.50 m. S = site tipper 8×4, 5.10 m. E = electric tractor 4×2, 3.65 m. P = site tipper 6×6, 3.60 m. P-flat = site flat 6×6, 3.90 m. H = hydrogen behind long_round, X = electric axle. Counts depend on triangulation. Zero is only a negative result for the named pair and pose.

|#|Status and shortest repeat|
|---|---|
|1|Still hits. Translate the first driven left outer TYRE and TREAD straight up against MUDGUARD. T/S/E at 0 and 30 mm give 0. At 40 mm they give 62/41/62 pairs, at 80 mm 540/396/540. P-flat clears 50 but gives 368 at 80. `chassis/guards.py:47–58,72–79`.|
|2|Still cuts. FAN BLADE against WATER HOSE at rest gives T 20 + 3, S 36 + 3, E 0. FAN SHROUD RING against those hoses gives T/S 22 each and E 21 + 23. `drivelines/cooling.py:49,73–86`.|
|3|Slide, forks and face inclination remain. Inspect the single profiled shaft and end forks in `chassis/_steel.py:274–289` and the movement mismatch above.|
|4|Partial. S axle 3 has an output face at x = −5,415, z = 541 mm matching A's next start. B's `driven.py:62–79` still ends the inputs at 115 + 195 or 90 + 220 = 310 mm, against 315 rear and 320 front. P and P-flat at frame height 1,166 mm gave 0 oil pan, rib, rail or bolt pairs against the front housing and differential at rest. See the three missed front routes above.|
|5–7|Rod eyes and rocker, bag seats, damper halves and level links remain. Repeat 1019p's loaded and crossed-wheel cases on B's unchanged `chassis/springs.py:73–108,186–218,240–306,325–504` and `core/vehicle_rig.py:649–686`. The new cab slots do not solve the joints.|
|8|Same steering chain. At 0.1/m the first drag link still shares track_rod and the drop arm stays on the frame. Independent rack still averages the two strokes. `chassis/axle.py:133–153`, `core/vehicle_rig.py:688–778`.|
|9|Same cab link math. Compare 0, 5%, just over 5% and full tilt as in 1019p. Full panels did not change the moving links, lock release or barrel. `cab_kit.py` link calculation at 1019–1057 and `Cab` mounts at 1591–1620.|
|10–11|E's frame motor pair already met. H still ends 90 mm low. X still returns before the radiator, with both hose ends at one point per motor. No new pack, rack or thermal route. `drivelines/electric.py:164–166,214,247–254`, `truck_drive.py:218–219`.|
|12–13|T and S still return an empty exhaust run. The optional right silencer still joins the bend, 209 mm from the cap. No new inlet, charge sleeve, vent or retarder circuit. `truck_drive.py:197–210`, `chassis/on_frame.py:213`, `drivelines/cooling.py:73–94`.|
|14|Still fixed to body. Follow brake and sensor ends at bump in `chassis/axle.py:128–129`. The rail lines have no new distribution ports.|
|15–16|Spin ratios still local to individual parts. No crank-to-road chain, lock or retarder response. The six_16 belt path and fan drive are unchanged at `drivelines/inline.py:444–479` and `_draw.py:227–290`.|
|17–19|No complete PTO, assist, fuel, gas, urea or electrical return. Follow the old free ends in `drivelines/gears.py:246–247`, `chassis/driven.py:190–202`, `on_frame.py:76–77,114,142,315` and `at_rear.py:28`. The gas and hydrogen tags select engines only.|
|20|B's plate motion is present as already recorded in 1019p. No new release mechanism or jumper take-up. Tail lift still rotates the platform separately from the rams and hoses. `bodies/fifth_wheel.py:50–52,100–110`, `chassis/tail_lift.py:111–131`.|
|21|Keep the sheet comparisons as fit questions. The 620 mm tank, 700 mm preferred toolbox, 1,370 mm tandem pitch and A engine envelopes were not resized. A different engine or wheelbase can be selected. A sheet difference alone does not establish a fault.|

## 1023a on 60 Full trucks

Use the seeds above, exactly once each, in cab order electric, long_round, long_square, old_bonnet, site, town for the choice list. No rejected choices or replacements. With the two in-memory workarounds, run `core.build_check.inspect(truck_frame.make(sp, "full", True).parts, detailed=True)` on the truck at rest, without a trailer, allowances or poses. **60 returned results, all 60 flagged.** Median 18 rows, fewest 10 (1), most 53 (31). Of 1,471 rows, 1,089 have an open sight line by the checker's six-ray rule.

|Cab|Seeds|Rows|Full triangles, min–max|Median check, s|
|---|---|---:|---:|---:|
|electric|2,10,19,45|147|353,652–448,304|2.20|
|long_round|7,8,9,11,21,24,29,31,32,34,41,44,46,47,54,57|588|422,804–512,088|1.81|
|long_square|0,5,15,35,39,40,43,48,51,55,58,59|295|413,717–622,099|2.29|
|old_bonnet|13|15|506,496|3.02|
|site|1,6,12,16,20,23,28,37,50|122|364,420–511,310|1.95|
|town|3,4,14,17,18,22,25,26,27,30,33,36,38,42,49,52,53,56|304|372,478–503,288|3.12|

28 × 4×2, 13 × steered 6×2, 7 × 6×2, 7 × 6×4, 5 × 8×4. **All 60** chose automatic engine selection, outside only, single reduction, standard steering side and stock exterior choices. Each had 3–11 spin keys. This is why the forced combinations above matter.

### What the checker counted

- **742 loose ends.** Every truck has brake and lock hose flags. See the breakdown below. `core/build_check.py:246–289` accepts a nearby face within line radius + 25 mm even on the wrong part, and skips exhaust. Gaps below are to the nearest surface less radius. A pass cannot certify a 2 mm port fit.
- **656 crossed lines, all within the same part.** 530 on 30 trailer cables across 15 tractors, 126 on 18 town starter cables. Count each bad run once. Check seed 3, `drivelines/inline.py:44–45,419`. On the 830 mm engine the 18 mm cable reverses from x = 520 to 498 then returns to 590 mm. Intersect its triangle tree with itself, keeping i < j and rejecting faces sharing any vertex. **115** pairs remain. Seed 2's two trailer cables give **360 and 344**. Even the two air hoses give **361 and 358**. They share the 11-turn path in `bodies/fifth_wheel.py:100–107` but the crossing pass selects rope, wire and cable names (`core/build_check.py:509–556`). Check the bend itself as well as end fit. These self-intersections go beyond p's endpoint readings.
- **32 no floor**, both doors of all 16 long_round. Known false alarm, confirmed on the swapped cab. `core/build_check.py:205–231` starts down at x = 554, y = ±980, z = 1,474 mm. Raise the ray origin 1 m and it hits FLOOR at 1,635. The first ray starts below it.
- **19 overlaps.** Seed 7 and all other long_round have the rear tunnel against the rear beam, 67 mm by the checker (`cab_kit.py:1566,1598`). The swapped cab gave 76 intersecting pairs there. Whether a welded overlap is wanted remains open. Three crane oil tanks hit the slew cylinder (seed 17, 117–147 mm, `cranes/_shape.py:277,373`).
- **12 through steel**, two sensor cable passages per affected truck, 6 trucks, seed 17, rear axle beam, Ø9 mm (`chassis/axle.py:128–129`). The sensor, crane, floor and several loose ends are earlier observations in [FOUND-all](../../1023/FOUND-all.md) and [FOUND-first](../../1023/FOUND-first.md).
- **6 short ladder**, 3 trucks. Seed 28, silo, `bodies/_vessel.py:526`. The test samples the middle of the bounding box at the top. Check the actual landing at the bent ends before lengthening either side.
- **4 unsupported**, all on seed 55. Each amber board on the beavertail stands **81 mm** off the nearest ramp rung. Compare board start at hinge +71 with rung back at hinge −10 mm and check both heights on both sides. Nearest vertex to opposite face confirmed the gap in the placed body. A ramp node moves the sign with the ramp but gives it no bracket (`bodies/beavertail.py:82–98`). This is on the existing body.

|Loose end|Rows / trucks|Gap mm, rounded|First seed and drawing|
|---|---:|---:|---|
|Brake hose|288 / 60|25–87|0 · chassis/axle.py:128|
|Lamp cable|230 / 59|25–29|0 · chassis/at_rear.py:28|
|Lock hose|72 / 60|32–131|0 · chassis/driven.py:99|
|Oil pipe|24 / 24|29–63|0 · drivelines/_draw.py:414–415|
|Fuel pipe, fuel hose|23 / 23, 18 / 18|40–41, 26|0, 3 · drivelines/inline.py:329,367–369|
|Air conditioning pipe|21 / 21|32–55|7 · drivelines/cooling.py:65|
|Ram hose|19 / 8|31–82|6 · bodies/_open.py:244|
|Air pipe|17 / 13|43–265|0 · cab_kit.py:1954, bodies/silo.py:151–156, tank_milk.py:55|
|Steering hose|15 / 15|35–39|0 · chassis/axle.py:152|
|Reel rod, milk pipe, wash pipe|4 / 1, 1 / 1, 1 / 1|37, 145, 53|39 · bodies/tank_milk.py:54,108,208,226–228|
|Blower pipe, mixer hose, spray pipe|2 / 2, 2 / 2, 2 / 1|53, 34, 52|28, 16, 25 · bodies/side_things.py:33, mixer.py:346–352, sweeper.py:296|
|Pressure pipe, tank pipe|1 / 1, 1 / 1|29, 44|50 · bodies/tank_water.py:125–126|
|Shifting rod|1 / 1|54|13 · drivelines/gears.py:219|

## Triangles and time at each level

**Close-up goes over by 26,105 on long_round and 79,242 on site.** The 8×4 site truck also goes **24 over Normal** with main's rail allowance. Repeat just the site's rails with `modular.model_of(p, "near", False, budget)`. Main's 2,700 yields 2,252, A's 1,920 yields 1,890. Substituting that one count gives **63,662**. Take A's lower allowance on landing. The Close-up excess needs a separate fix.

Each cell is **placed triangles / CPU seconds making geometry**. From `vehicles.new("truck", design=…)` use defaults except `vehicles.change(…, axles="8x4")` for site. These are today's wheelbases, different from the held ones in the contact checks.

|Level|long_round tractor 3.70 m|site tipper 5.10 m|electric tractor 3.60 m|
|---|---:|---:|---:|
|Far|268 / 1.14|300 / 1.78|256 / 1.30|
|Traffic|7,633 / 42.33|9,108 / 48.53|7,639 / 46.04|
|Normal|52,133 / 79.41|64,024 / 45.73|51,853 / 71.54|
|Close-up|326,105 / 32.12|379,242 / 36.35|276,200 / 40.80|
|Full as offered|416,724 / 45.41|445,526 / 29.19|350,576 / 31.60|
|Full with whole engine, warm|424,053 / 5.34|452,855 / 7.31|352,122 / 2.79|

- **Clock and count.** Linux, Python 3.13, bpy 5.2.3, three concurrent processes, one per truck. In each, call `modular.pieces_at(lay, level)`, then `assembly.put_together`, unsplit, empty folder argument, top near → close → full → full with `engine_seen=whole`. Sum triangle rows for every placement including repeats, even where stored as near. Far = vertex count / 3 + lamp triangles. Time each distinct shape in `modular.model_of` by process CPU, including fallback levels. Far is the extra time from Normal, `bake.far` plus mean of ten final `assembly._far` combinations. No disk cache. In-process reuse, especially the whole cab in the last row, makes the times order-dependent.
- **Elapsed seconds** including preparation of pieces and packing, in the same truck column order. Normal makes Traffic and Far with it in **133.67 / 110.03 / 128.77**. Close-up **28.67 / 34.53 / 36.94**. Full **41.43 / 29.39 / 28.75**. Whole engine warm **6.34 / 8.34 / 3.21**. These are construction times on a shared machine. They exclude app placement and rendering.
- **Which limits.** [0885](../../0885-simple-and-detailed-vehicles.md) gives Close-up 300,000 and the older Traffic target 6,000. All three exceed that Traffic figure. The current modular test `tests/test_truck_frame.py:188–190` allows 15,000 Traffic, Far 300, Normal 60,000 + 4,000 per axle beyond three + 6,000 for a crane. All pass Traffic by that test. `TruckFrame.most` (60,000 / 8,000) is for `bake.model`, a different path. Per-piece thinning in `truck_frame.py:23–30,338–349` supplies no whole limit to `assembly.py:64` and `modular.py:277–285`. The test above never asks for Close-up.
- **The 60** total 150,738 parts and 26,519,719 triangles, median 440,505. Seed 58 leaves the least room below 1.5 million, 877,901 triangles, before adding the missing work. Four batches of 15 sorted by design, size and body reused identical piece keys at the same level and split. Full build elapsed 0.25–98.61 s, median 5.77, mixed warm and cold. Inspection alone 0.67–10.73 s, median 2.36, sum 170.45, seven over 5 s. These Full runs do not establish the 1019a speed ratio.

## Detached merge record

The merge notes use the conflict locations at each step. The five tips named here matched the remote branches in TASKS.md on recheck.

- **Three cab specifications would be lost.** Inspect the incoming `cabs_first/electric.py:77`, `old_bonnet.py:166`, `town.py:72`. Main replaced those cabs. Keep the deletions and carry 0896a's engine room values 0.39, 0.95 and 0.46 m and the old cab's usual `motor="old_12"` to the current cab definitions. Falling back to the common 0.61 m allowance changes the engine fit.
- **Two kinds of rotation must survive.** At `parts.py:293` keep the incoming spin calculation before the current x/y/z test. At `kit.py:194` describe both x and spin. At `blender/vehicles.py:786` keep the current call to `_fit_parts` and take spin into the shared pose path. Restoring the old object loop would bypass the new fitting work. Retain the folded-door alternative and the spin radius check in `tests/test_vehicles_core.py`.

After 0896a, 0896b `45445612d` stops in six paths. After those choices 0903b `666338e48` and 1023a `ccce9b7a8` both merge cleanly. Only the detached trial combines files. No trial merge goes to main.

|Conflict|What to keep together|
|---|---|
|Both TASKS.md conflicts|Keep current lead status for unrelated work and merge the task rows individually on landing. The trial retained main's list.|
|A, looks/base.py:16|Main discovers LOOKS files. A still builds a global numbered list. Register the new drive rows once, keep main's OWN, UNDER and GRAIN. Reuse existing copper, zinc and rust or give distinct looks distinct IDs. Copying A's three different values under those names trips the duplicate check in looks/__init__.py:34–38 (buses.py:6, machine_kit.py:6, loads.py:7).|
|A, truck_frame.py:19,202,330|Keep every current cab size, outside and inside fields, body choices and both part shelves. Add Drive after Axles and length, the drivelines folder, its facts and budgets, and the condition fields at the end. Use the existing nose for rail length without the old motor selector. Compare A's 1,920 Normal rail target with main's 2,700 retained in this trial.|
|A, tests/test_truck_frame.py:95–103, tests/test_vehicles_core.py:343 vs main:359|Union imports, engine/gearbox roles, fixture values and stand budgets with the shelf examples, keeping the slot exclusion and both rotation tests above. Trial retained current tests at conflicts.|
|A then B, chassis/axle.py:374 then 20,186,209|A removes old shafts. B needs its driven housings, springs, hub motors, pin and shaft end data. Keep those, guard spots and B's asks. Draw A's shafts once. B's hung names still need to reach them.|
|B, chassis/axle_sets.py:26 and rails.py:179|Give 8×4 both the 4.25 m short body option and B's 4.30 m tractor pair. Keep A's low cross tube and brackets. B's high tube and call to the old motor would occupy the drive bay again.|
|B, truck_frame.py:195,319,356|Add B's axle facts, PULLED and ordering to A's drive fields and Full flag. Keep the two meanings of lifts apart (axle lift flag versus lifting eyes).|
|A, truck_space.py:538,737 then B:392,631,835,856|Keep body overhang and zip the front stations with B's pulls. Count slot weights, A's engine difference at x=0 and B's suspension/drive increment at the rear once each. Keep A's drive pieces and B's per-axle facts. B reads shafts before assignment if only its conflict hunk is taken. Its original initial value −1.47 m was used for the rig trial only. Use the actual flange and each actual shaft in the build.|

## Before each starts

### 1019a · connections and drive

1. Land A and B together in the sense of [their agreement](https://github.com/Fresing-nl/CAD-render-animation/blob/45445612d/tasks/0896/AXLE-API.md#L16-L17). Give the motor choice one owner. Derive axle internals, mass, axle loads, cooling and node from it. Check the four 4×2 combinations above before any automatic change of wheelbase or axle count.
2. Build the route from the actual gearbox or transfer faces, carriers and driven entries. Require every driven input to be served exactly once. Make the test assert the expected shafts exist before comparing their motion. `tests/test_truck_axles.py:115–146` builds its node set from axles alone. Include 8×6, 8×8, 10×8, through drive, reverse, both sides, locks, retarder and power take-off in the turns and ratios check.
3. Reserve moving space first. Repeat the 6×6 sump, tyre, fan, crane cylinder, lock hose, bent starter cable and electric cases. Test loaded, crossed, steered and tilted positions with real travel limits. Keep the two motor types, hub reduction, hydrogen, gas and uncommon bodies as forced examples alongside the 10,000 random builds.
4. Publish `tasks/1019/LINES-API.md` before d draws. Give both ends a named part, node, medium, diameter and direction. Check the required circuit, ≤2 mm end error, bend, length and route through travel. Include connectors for body equipment. Use 1023a alongside those checks. Its name filters and 40/60 mm overlap thresholds (`core/build_check.py:111–135`) miss the fan against hose and thin shells. Compare like-for-like cold and warm runs for the 1.1× requirement.

### 1017b · inside

1. Start with [FULL-API](../../1017/FULL-API.md), the Survey case and the right-hand truck above. Exercise all three long_round sizes, both sides and all three sets. Then fit each family to all 19 sizes. Check heel, eye, hand and knee space against the seated person and the actual closed door.
2. Agree the complete engine, wall and floor envelope with c and d. Check the tank and hose first. Include the known 130–410 mm missing front floor, low-entry rails, the 160 mm pedal space in old_bonnet and the 24 mm long_round hatch intrusion. A downward door ray cannot locate the heel.
3. Give separately selectable screens and gauges a dashboard which leaves the slots free. `cab_inside/plain_dashboard.py:63` takes both. Check `cab_room.py:735–759,788–800` for unexpected removal or duplication when mixing sets. Keep one steering axis and the driver's controls on the chosen side. Check ignition lights, night view, window outlines, moving lids, seats and bunk. Allow 45,000 per slot and 350,000 inside.

### 1017c · behind the panels

1. Use the actual chosen hatch, grille, lamps, bumper and steps. Compare the three hatch cases above. Remove each panel separately and check the matching opening, fasteners, wall, air path and lamp wiring. A dark joint backing can hide a missing part.
2. Carry the hatch hinge and cab tilt into the path used for the pictures. `cab_room.py:823–835` emits both frame and cab placements on body here. Keep the bumper and frame steps down, door parts with their own leaf, and tilt the cab equipment. Check closed, half and open with the mirrors on both sides. Test the hoses across those boundaries with 1019a.
3. Work from actual inner surfaces, 40 mm behind front skin and 25–55 mm inside doors per FULL-API. Leave the tank and moving cooling runs clear. Check all 19 sizes with the outer swaps, 45,000 per slot and 250,000 behind. The measured truck has only the five inside pieces to build on.

### 1017d · frame and underbody

1. [1019's dependency](../../1019-under-the-truck-as-in-real-life.md#1019--under-the-truck-everything-is-connected-and-works-as-in-real-life) adds 1019a to the prerequisites in TASKS.md. Draw from its ports, routes, clips and moving nodes. Agree who supplies the end on a detachable body, cab or crane.
2. Request whole engine and cooling at Full without changing the saved exterior choice. Verify both diesel legs, charge runs, electric heat rejection, exhaust and brake equipment seen through the rims. Check the floor and fan before filling the bay. Repeat the frame tests with tanks, crane, all axle sets and wheelbases, through travel.
3. `modular.py:37,241–257` reuses Close-up unless the module opts into Full. The drive kinds have no larger allowance in `FULL_MOST`. Count the placed truck including repeated wheels, both cab budgets and accessories. Hold the 1.5 million ceiling and recheck all four lower levels, especially the two Close-up overruns and the site rails.

## What remains unproved

- This trial resolves overlapping branches one way. The final landing, an unmodified successful build, and the complete 1023a command with moving poses remain unproved. No code delivery, GitHub run or app render.
- The 60 cases test static geometry. The separate rig and intersection controls cover the stated parts and positions. No continuous clearance proof, complete remeasurement of p's 1,081 rows, approval of any real component dimension, or certification of the ladder landings and beam joint.
- No comparison to Windows, graphics hardware, saved project reopening, a game export or the 1019a speed baseline. The measured trucks precede b, c and d.
- **Model and effort.** The brief names GPT-6.3 Astra · High. The session identifies Codex, GPT-6. The exact picker variant and effort are unavailable here. High is appropriate for the geometry, load and motion checks.

## Fix rows

Sizes are estimates. S is local, M spans a few files, L crosses modules, XL changes the moving system.

|Title|Files|Size|
|---|---|---|
|Keep the merged truck buildable and preserve both rotation paths|truck_frame.py, truck_space.py, chassis/axle.py, rails.py, axle_sets.py, cabs, looks/base.py, parts.py, kit.py, blender/vehicles.py, merged tests|L|
|Use a stable port cache key and let measurements pass|truck_drive.py, cab_kit.py, tests/test_truck_drive.py, tests/test_cab_room.py|S|
|Accept spin, level and cab in the checker and start floor rays high enough|core/build_check.py, tools/build_check.py, checker tests|M|
|Select and weigh one electric drive|truck_drive.py, truck_space.py, drivelines/electric.py, chassis/driven.py|L|
|Connect every powered axle through travel and keep the differential out of the sump|drivelines/shafts.py, chassis/axle.py, driven.py, truck_rig.py, core/vehicle_rig.py, tests/test_truck_axles.py|XL|
|Fit the whole cooling system below the cab at Full|truck_space.py, truck_drive.py, drivelines/cooling.py, cab_room.py, cab_kit.py|L|
|Pass the chosen openings and moving hinges to the parts behind|slots.py, cab_room.py, cab_kit.py, cabs/long_round.py, cabs/site.py|L|
|Remove cable folds and support the four signs|drivelines/inline.py, bodies/fifth_wheel.py, bodies/beavertail.py|M|
|Join and check the named circuits and running gear in p's order|lines.py, chassis, drivelines, truck_rig.py, body and crane modules, tests|XL|
|Enforce the complete truck limits, including Close-up|truck_frame.py, assembly.py, modular.py, tests/test_truck_frame.py|M|
