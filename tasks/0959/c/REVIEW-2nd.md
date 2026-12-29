# 0959c – Trucks, Shuffle and large ships (second AI, GPT-6 Codex, 29 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** Shuffle can erase a driver. Changing ship detail or mixer paint can lose keyframes. Random can point Save over at the wrong truck.
A keyed load jumped 7 m after Remove. A lowered ramp stopped 3.05 m above the quay.
I tested the ships through Blender functions. They are not in the menus yet.
Checked on `main` at `49b8977d9` with Blender 5.2.3 as a Python module on Linux. Paths start in `fresing_render/`.

## Findings

1. **Shuffle deletes a vehicle’s animation (0931).** In `tests/test_vehicle_sets.py` make a three-trailer queue (seed 2). Give the second trailer a Y location driver with expression `frame - 1`. At frame 21 it moved 20 m. Return to frame 1 and shuffle. All three were replaced without warning. On returning to frame 21 all three stood at Y = 0 with no animation data. `blender/vehicle_sets.py:254–257,399–400` checks actions and NLA tracks but misses drivers at the original position.

2. **Changing detail loses the ramp and crane animation (0890b).** At Normal detail on the 200 m carrier, lower both ramps, omit wires and parent the saved mixer to the side ramp. Key the side ramp at 0° and −15° about X on frames 1 and 20. At frame 20 switch Normal → Light → Normal via `boats.set_level`. All four ramp objects vanished at Light. The side ramp returned at 0° with no animation. The mixer stayed on the ship root even at frame 1. On the 217 m heavy transport ship, key crane slew from 0° to 15° about Z and attach a marker. Same loss. `core/boats/car_ramps.py:255–259,290–294` and `core/boats/ship_crane.py:83–85` merge the moving parts into fixed ones at Light. `blender/boats.py:257–264,304–316` then removes the originals.

3. **A ready paint stops a keyed mixer drum (0883m, 0894b, 0931).** Use the 8×4 mixer in parts from `tests/test_vehicle_ready.py:51–56`, plain drum, typed name. Key drum X rotation at 0 and 0.5 radians on frames 1 and 20. Parent Cargo to it at frame 20. Change colour 1 to RAL 3000 through `vehicle_sets.change_all`. The drum still had animation and its turn of 0.5 radians. Apply Blue cab, drum half white, half blue the same way. One change, no warning. Both logos and Cargo remained, but the replacement drum had zero rotation and no animation. `core/vehicles/page.py:431–436` changes the drum pattern, which counts as a shape change. `blender/vehicles.py:733–749` replaces its objects.

4. **Random keeps the previous Save over target (0883m, 0894b).** Save just Mixer (8×4) and Collector (6×2), both site trucks. Take Mixer, choose Only mine and press Random. The page showed the collector with Mixer still selected in Mine. Save over names **Mixer**, including in its confirmation. Executing it left two files containing the refuse collector. `core/vehicles/page.py:473–485` keeps the old path. `blender/ui_truck_page.py:76–77,177` and `blender/ops_truck_page.py:459–464` use it.

5. **A load jumps after “it stays where it was” (0931).** Combine the held and keyed cases of `tests/test_vehicle_keeps.py:91–104` on a mixer. Fix Cargo with the app’s Child Of constraint, key X at −4 and −2 m on frames 1 and 20, then move the mixer +7 m in X. World X was 3 and 5 m. Remove at frame 1. Cargo stayed at 3 m until I scrubbed to 20 and back. It went to −2 and −4 m. `blender/vehicle_loads.py:105–121` preserves the origin of keys for a parent, but applies the constraint offset only once.

6. **Shuffle loses a 10 mm sideways move (0931).** Make a three-trailer queue, seed 2, from (40000, 0) to (41000, 0) m. Move the first +10 mm in Y and the third +40 mm. Only the third kept its offset. At X = 40992.18 m, `blender/vehicle_sets.py:227–229` allows 21 mm on every axis, even at Y = 0. The brief asks for 1 mm.

7. **“Down on the quay” leaves a gap (0890b).** Repeat `tests/test_ship_carrier.py:69–81` at 200 m with both ramps down, main car deck 18 m above bottom and quay 2 m above water. No problems or clashes. The lowest side ramp vertex was 5.053 m above water. The side plate and first stern plate measured 20.15° and 17.93° against the test’s 10° limit. With default deck and quay the same plates measured 5.48° and 0.54°. `core/boats/ship_parts/car_hull.py:491–499` offers both heights. `core/boats/car_ramps.py:61–68,85–86,269–272` caps the angles without checking contact.

8. **A colleague gets lettering in place of the logo (0883m, 0894b).** Choose the 8×4 site mixer, Random on Wheels (seed 3), blue and white halves, and a 101 × 33 PNG called Sample on the drum. Save as mine. Bring just the `.frvehicle` into a fresh project with an empty brand library and place it. Both logos now use a 573 × 281 picture of the word “Sample”. No warning. `core/vehicles/own.py:67–71` saves the kit name alone. `blender/vehicles.py:874–882,893–910` looks it up locally. The guide offers a one-file transfer (`docs/guide/100-scene/140-props.md:169–173`).

9. **Water tank stays ticked after the logo disappears (0883m, 0894b).** On an 8×4 site mixer type a name, select only Water tank, then change the tank from Across to Upright, at the side. Change reported one vehicle and no warnings. Two logos became zero. `core/vehicles/page.py:399–402,443–448` still lists the tank. `core/vehicles/bodies/mixer.py:594–603` supplies places only for Across.

10. **Only mine changes two vehicles to unsaved designs (0883m).** Save just a mixer. Select two long curtain trailers and open Change. With Type locked and Only mine, Random correctly said none was saved for that type. Choose Each its own, at random and apply (seeds 1 and 2). “2 vehicles changed” to an empty trailer and a deep bed. `blender/ops_vehicles.py:274–279,529–538` silently uses ordinary Random when no saved vehicle fits.

## Smaller point

11. **Bring one in loses the newer app notice (0883m).** Save a valid format 1 mixer with the app version set to 9.0.0. Bring it into 0.2.713. The only message was “'Mixer' is one of your own vehicles now”. Its copy says 0.2.713. `core/vehicles/own.py:94–107,172–174` mentions the newer app only if the choices fail or the format is newer.

## Checks across the tasks

- **Mixer.** I changed the first member of a two-trailer queue (seed 2) into the mixer in finding 8, attached Cargo, shuffled, then saved the placed mixer. Shuffle kept Cargo’s parent and position. The new project kept the paint colours and wheel choices.
- **Refuse collector and heavy ship.** Repeated with a 6×2 site collector, Wheels seed 7, All orange and a typed name. The name remained on both sides after transfer. In the new project I parented the collector to the 217 m heavy transport ship and Cargo to the collector. Adding and removing the jacket, saving and reopening the project, then removing ship and truck in turn kept Cargo within 1 mm.
- **Existing tests.** 54 passed, 23 warnings. I ran `test_vehicle_own.py`, `test_vehicle_ready.py`, `test_vehicle_keeps.py`, the ramp contact test in `test_ship_carrier.py` and the attachment test in `test_ship_scene.py`. I saw no private equipment in the reviewed changes or picture sheets.

## What I could not check

I used page and scene functions and Blender operators. I did not test Windows, interactive undo, GPU renders or timings on large sets. The logo transfer used two local library folders on one machine.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep drivers and small moves through Shuffle | blender/vehicle_sets.py | S |
| Keep ramp and crane objects through detail changes | core/boats/car_ramps.py, core/boats/ship_crane.py, blender/boats.py | M |
| Preserve the drum’s animation when repainting | blender/vehicles.py, blender/vehicle_loads.py | M |
| Clear or change the save target after Random | core/vehicles/page.py, blender/ops_truck_page.py | S |
| Keep the origin of keyed loads when releasing a hold | blender/vehicle_loads.py | M |
| Check both ramps against deck and quay heights | core/boats/car_ramps.py, core/boats/ship_parts/car_hull.py | M |
| Keep the logo with a saved vehicle or warn on transfer | core/vehicles/own.py, blender/ops_truck_page.py, blender/vehicles.py | M |
| Offer logo places for the selected tank | core/vehicles/page.py, core/vehicles/bodies/mixer.py | S |
| Honour Only mine on a group change | blender/ops_vehicles.py | S |
| Tell the recipient a newer app saved the file | core/vehicles/own.py, blender/ops_truck_page.py | S |
