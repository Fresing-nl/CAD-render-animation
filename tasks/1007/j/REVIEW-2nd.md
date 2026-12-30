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
