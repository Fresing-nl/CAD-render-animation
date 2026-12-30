# 1007j – A truck with everything new in it

**Hold the combined truck for integration.** In a detached worktree at main `224de922d`, merge 1017a `efa1d9dbf` then 0896a `7e86ea74f` with ordinary Git. The first merges cleanly. The second stops in 13 paths, including three deleted cabs. The [1019p reading](../../1019/REF-connections.md) is already on that main. Its two drive tips are exactly the ones under review.

## First merge decisions

Line numbers here refer to the unmerged worktree, paths under `fresing_render/core/vehicles/` unless stated.

- **Three cab specifications would be lost.** Inspect the incoming `cabs_first/electric.py:77`, `old_bonnet.py:166`, `town.py:72`. Main replaced those cabs. Keep the deletions and carry 0896a's engine room values 0.39, 0.95 and 0.46 m and the old cab's usual `motor="old_12"` to the current cab definitions. Falling back to the common 0.61 m allowance changes the engine fit.
- **Two kinds of rotation must survive.** At `parts.py:293` keep the incoming spin calculation before the current x/y/z test. At `kit.py:194` describe both x and spin. At `blender/vehicles.py:786` keep the current call to `_fit_parts` and take spin into the shared pose path. Restoring the old object loop would bypass the new fitting work. Retain the folded-door alternative and the spin radius check in `tests/test_vehicles_core.py`.

## Three stops after the text conflicts

1. **60/60 fail before a truck can be drawn.** Use `vehicles.random_spec(i, {"design": CABS})`, seeds 0–59, CABS the six `truck_` IDs in `truck_frame.modules("cab")` order, as in `tests/test_truck_frame.py:316`. Call `truck_frame.FRAME.layout(sp).pieces()`. All return the same exception, `TypeError: unhashable type: 'dict'`. 0896a `truck_drive.py:65–72,199,230` caches ports by frozen engine object. The inherited `Module.moving` on main (`modular.py:49`, present since `eaf2b9d6d`) is a dictionary even when empty. Hashing fails before the port function runs. This also blocks the lower levels. Cache by a stable engine identity with version and shelf invalidation, or measure without caching.
2. **The two cabs 0903b changes cannot supply Full's room.** After bypassing that cache, try seed 1 (site), or ask a long_round layout for `room` directly. 1017a `cab_room.py:147,302` and `cab_kit.py:1194–96` return a Survey for measurements. 0903b `cabs/site.py:274` and `cabs/long_round.py:263` pass it to `cab_kit.for_slots`, line 2034, which iterates its non-existent `parts`. Both files merge cleanly. Let the survey through unchanged and keep the renaming for actual meshes. This blocks b and c on their first cab.
3. **The 1023a command cannot even prepare a rest pose with the new shafts.** With the cache bypassed, seed 0, call `build_check.joints(truck_frame.make(sp, "full", True))`. The spin door from `drivelines/shafts.py:44–49` reaches `core/build_check.py:341`. Looking up "spin" in "xyz" raises `ValueError: substring not found`. Also `tools/build_check.py:142–145` fixes the cab and level to site and Close-up. Give it a design and level, and treat spin as turns × 360° around the supplied axis, including its sign. The static check below uses the unchanged inspector on placed parts directly.

## Merge record continued

After 0896a, 0896b `45445612d` stops in six paths. After those choices 0903b `666338e48` and 1023a `ccce9b7a8` both merge cleanly. Only the detached trial combines files. No trial merge goes to main.

|Conflict|What to keep together|
|---|---|
|Both TASKS.md conflicts|Keep current lead status for unrelated work and merge the task rows individually on landing. The trial retained main's list.|
|A, looks/base.py:16|Main discovers LOOKS files. A still builds a global numbered list. Register the new drive rows once, keep main's OWN, UNDER and GRAIN. Reuse existing copper, zinc and rust or give distinct looks distinct IDs. Copying A's three different values under those names trips the duplicate check in looks/__init__.py:34–38 (buses.py:6, machine_kit.py:6, loads.py:7).|
|A, truck_frame.py:19,202,330|Keep every current cab size, outside and inside fields, body choices and both part shelves. Add Drive after Axles and length, the drivelines folder, its facts and budgets, and the condition fields at the end. Use the existing nose for rail length without the old motor selector. Compare A's 1,920 Normal rail target with main's 2,700 retained in this trial.|
|A, tests/test_truck_frame.py, tests/test_vehicles_core.py|Union imports, engine/gearbox roles, fixture values and stand budgets with the shelf examples, keeping the slot exclusion and both rotation tests above. Trial retained current tests at conflicts.|
|A then B, chassis/axle.py:374 then 20,186,209|A removes old shafts. B needs its driven housings, springs, hub motors, pin and shaft end data. Keep those, guard spots and B's asks. Draw A's shafts once. B's hung names still need to reach them.|
|B, chassis/axle_sets.py:26 and rails.py:179|Give 8×4 both the 4.25 m short body option and B's 4.30 m tractor pair. Keep A's low cross tube and brackets. B's high tube and call to the old motor would occupy the drive bay again.|
|B, truck_frame.py:195,319,356|Add B's axle facts, PULLED and ordering to A's drive fields and Full flag. Keep the two meanings of lifts apart (axle lift flag versus lifting eyes).|
|A, truck_space.py:538,737 then B:392,631,835,856|Keep body overhang and zip the front stations with B's pulls. Count slot weights, A's engine difference at x=0 and B's suspension/drive increment at the rear once each. Keep A's drive pieces and B's per-axle facts. B reads shafts before assignment if only its conflict hunk is taken. Its original initial value −1.47 m was used for the rig trial only. Use the actual flange and each actual shaft in the build.|

## New failures in a combination that passes the choices check

The figures from here on describe a **diagnostic assembly**. I called the original unwrapped ports function in memory and passed a Survey straight through the exterior part renamer. Neither changes triangles. I used A's drive pieces and B's housings and suspension as in [AXLE-API](../../0896/AXLE-API.md). I left the two electric selectors independent to see what the two branches accept. No new attachment or drive logic was supplied. Line numbers below are in this combination or the cited branch. The two workarounds are needed even if Git reports a clean merge of 0903b. Direct room queries failed on all three long_round and all three site sizes, and returned a room on the other 13.

### The weight changes with which of two controls means "motors on the axle"

Start from the electric tractor, hold 4×2, 3.60 m wheelbase, load 0. Change only the two named fields in the specification and run `vehicles.problems` and `FRAME.layout`. **All four report no problem.** Empty and front loads are the program's values, in tonnes.

|engine / final_drive|Empty|On front|What is drawn|
|---|---:|---:|---|
|auto / auto|9.81|6.519|Frame motor, shaft, pinion|
|auto / electric|10.16|6.519|Frame motor and shaft, **no pinion** on the powered axle|
|electric_axle / auto|9.89|6.599|Motor pair on the body, standard pinion with no incoming shaft|
|electric_axle / electric|10.24|6.599|Two motor pairs on one driven axle|

A adds 80 kg at x=0 for the axle option. B adds 350 kg at the rear. The axle option alone thus puts all its increase on the front axle. Both together take 430 kg out of the available mass. These are inconsistent alternatives, not a measured real motor mass. See `drivelines/engines.py:22–23`, `truck_drive.py:130,148–150,217–220`, `chassis/driven.py:22,48–54`, `truck_space.py:170–173,201–207,215–223,624–660`.

With load left automatic, `vehicles.change` took the last case to a legal 6×2, 3.0 m. In Full with the whole engine, the two E-MOTOR meshes ride **body** and both AXLE MOTOR meshes ride **axle2.beam**. They share **544 intersecting triangle pairs** at rest. The two motor centres per side differ by 55 mm along x and 20 mm vertically. A bump separates their motion. Only the fan remains in the cooling group. See `drivelines/electric.py:225–254`, `chassis/driven.py:126–141`. This is the consequence of the known overlap in B's report. The newly measured choice and weight errors remain even if one merely hides one drawing.

### A driven axle can receive no shaft at all

Use site, flat, each of the 15 axle IDs in turn. All 15 kept their ID and returned no problems. Inspect the shaft piece's `shaft_front`, the front entries of `layout.xs`, and the hung list from `truck_rig.suspension` using the drawn shaft nodes as IDs.

- **8×6** drives only the second front at x = −1,995 mm. A aims at x = −320 on the unpowered first axle. The driven nose is at −2,310. This misses by **1,990 mm** along x and puts the shaft on the wrong side of the transfer output at −1,237. **8×8 and 10×8** each drive both fronts but still get only one front shaft. The 4×4 and 6×6 have just the one driven front. See B `chassis/axle_sets.py:30–32`, A `truck_drive.py:222–229`, `drivelines/shafts.py:19–20,44–46`. A's own `tests/test_truck_drive.py:127–137` assumes the first front and a Boolean. Check each true entry of `pulls`.
- **0 of 15** attached any of A's shaft nodes to B's moving axles. B `truck_rig.py:22–34` asks for e.g. `axle2.shaft` and quietly skips missing IDs. A emits `shaft_1`, `shaft_2`, …, `shaft_front`. A turn about a fixed axis cannot follow bump. B's `chassis/axle.py:52–60,185–195` also places its own pivots. On the site 8×4 the rear hanger for a long shaft cannot be picked by renaming every section. Select the last span after the bearing, then the separate span between axles. Derive their pivots from the same path that draws them.

### Full still leaves out the upper circuits

Default long_round tractor, choose Full and inspect `pieces_at`. It includes `engine_below` and `cooling_below`. The latter omits the header tank, upper diesel hose and both charge runs. `truck_space.py:265–270` changes the cab only. `truck_drive.py:212–216` takes the outside flag independently of level and `drivelines/cooling.py:69–94` obeys it. Explicitly choosing the whole engine brings the missing runs back. Make this a Full-only choice at assembly time so the saved lower-level choice survives.

## The 21 priorities in 1019p, in their original order

**No row is completely retired.** One through output now meets its shaft. The known sump crossing also disappeared in the raised 6×6 control. Source comparisons below are against [1019p's table and readings](../../1019/REF-connections.md#build-priorities). A's drive folder and truck_drive are identical to the reviewed A, B's springs, driven housings and truck rig identical to B. This is a status check, not a second list of new faults.

**Repeat the geometry controls.** Use Full, whole engine, split pieces. Take `modular.model_of` then `placed`, after thinning. Count pairs with `BVHTree.FromPolygons`, all triangles, zero margin. T = long_round tractor 4×2, 3.50 m. S = site tipper 8×4, 5.10 m. E = electric tractor 4×2, 3.65 m. P = site flat 6×6, 3.90 m. Counts depend on triangulation. Zero is only a negative result for the named pair and pose.

|#|Status and shortest repeat|
|---|---|
|1|Still hits. Translate the first driven left outer TYRE and TREAD straight up against MUDGUARD. T/S/E at 0 and 30 mm give 0. At 40 mm they give 62/41/62 pairs, at 80 mm 540/396/540. P clears 50 but gives 368 at 80. `chassis/guards.py:47–58,72–79`.|
|2|Still cuts. FAN BLADE against WATER HOSE at rest gives T 20 + 3, S 36 + 3, E 0. FAN SHROUD RING against those hoses gives T/S 22 each and E 21 + 23. `drivelines/cooling.py:49,73–86`.|
|3|Slide, forks and face inclination remain. Inspect the single profiled shaft and end forks in `chassis/_steel.py:274–289` and the movement mismatch above.|
|4|Partial. S axle 3 has an output face at x = −5,415, z = 541 mm matching A's next start. B's `driven.py:62–79` still ends the inputs at 115 + 195 or 90 + 220 = 310 mm, against 315 rear and 320 front. P at frame height 1,166 mm gave 0 oil pan, rib, rail or bolt pairs against the front housing and differential at rest. See the three missed front routes above.|
|5–7|Rod eyes and rocker, bag seats, damper halves and level links remain. Repeat 1019p's loaded and crossed-wheel cases on B's unchanged `chassis/springs.py:73–108,186–218,240–306,325–504` and `core/vehicle_rig.py:649–686`. The new cab slots do not solve the joints.|
|8|Same steering chain. At 0.1/m the first drag link still shares track_rod and the drop arm stays on the frame. Independent rack still averages the two strokes. `chassis/axle.py:133–153`, `core/vehicle_rig.py:688–778`.|
|9|Same cab link math. Compare 0, 5%, just over 5% and full tilt as in 1019p. Full panels did not change the moving links, lock release or barrel. `cab_kit.py` link calculation and `Cab` mounts at 1591–1620.|
|10–11|E's frame motor pair already met. H still ends 90 mm low. X still returns before the radiator, with both hose ends at one point per motor. No new pack, rack or thermal route. `drivelines/electric.py:164–166,214,247–254`, `truck_drive.py:218–219`.|
|12–13|T and S still return an empty exhaust run. The optional right silencer still joins the bend, 209 mm from the cap. No new inlet, charge sleeve, vent or retarder circuit. `truck_drive.py:197–210`, `chassis/on_frame.py:213`, `drivelines/cooling.py:73–94`.|
|14|Still fixed to body. Follow brake and sensor ends at bump in `chassis/axle.py:128–129`. The rail lines have no new distribution ports.|
|15–16|Spin ratios still local to individual parts. No crank-to-road chain, lock or retarder response. The six_16 belt path and fan drive are unchanged at `drivelines/inline.py:444–479` and `_draw.py:227–290`.|
|17–19|No complete PTO, assist, fuel, gas, urea or electrical return. Follow the old free ends in `drivelines/gears.py:246–247`, `chassis/driven.py:190–202`, `on_frame.py:76–77,114,142,315` and `at_rear.py:28`. The gas and hydrogen tags select engines only.|
|20|B's plate motion is present as already recorded in 1019p. No new release mechanism or jumper take-up. Tail lift still rotates the platform separately from the rams and hoses. `bodies/fifth_wheel.py:50–52,100–110`, `chassis/tail_lift.py:111–131`.|
|21|Keep the sheet comparisons as fit questions. The 620 mm tank, 700 mm preferred toolbox, 1,370 mm tandem pitch and A engine envelopes were not resized. A different engine or wheelbase can be selected. A sheet difference alone does not establish a fault.|
