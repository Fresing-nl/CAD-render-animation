# 0959c – Trucks, Shuffle and large ships (second AI, GPT-6 Codex, 29 Dec 2026)

## In short

**Verdict — faults. Follow-up needed.** Shuffle can erase a driver. Random can leave Save over pointing at a different truck.
A keyed load jumped 7 m after Remove. A lowered ramp stopped 3.05 m above the quay.
Checked on `main` at `49b8977d9` with Blender 5.2.3 as a Python module on Linux. Paths start in `fresing_render/`.

## Findings

1. **Shuffle deletes a vehicle’s animation (0931).** In `tests/test_vehicle_sets.py` make a three-trailer queue (seed 2). Give the second trailer a Y location driver with expression `frame - 1`. At frame 21 it moved 20 m. Return to frame 1 and shuffle. All three were replaced without warning. At frame 21 all three now stood at Y = 0 with no animation data. `blender/vehicle_sets.py:254–257,399–400` checks actions and NLA tracks but misses drivers at the original position.

2. **Random keeps the previous Save over target (0883m, 0894b).** Save just Mixer (8×4) and Collector (6×2), both site trucks. Take Mixer, choose Only mine and press Random. The page shows the collector but still selects Mixer in Mine. Save over names **Mixer**, including in its confirmation. Executing it left two files containing the refuse collector. `core/vehicles/page.py:473–485` keeps the old path. `blender/ui_truck_page.py:76–77,177` and `blender/ops_truck_page.py:459–464` use it.

3. **A load jumps after “it stays where it was” (0931).** Combine the held and keyed cases of `tests/test_vehicle_keeps.py:91–104` on a mixer. Fix Cargo with the app’s Child Of constraint, key X at −4 and −2 m on frames 1 and 20, then move the mixer +7 m in X. World X was 3 and 5 m. Remove at frame 1. Cargo stayed at 3 m until I scrubbed to 20 and back. It went to −2 and −4 m. `blender/vehicle_loads.py:105–121` preserves the origin of keys for a parent, but applies the constraint offset only once.

4. **Shuffle loses a 10 mm sideways move (0931).** Make a three-trailer queue, seed 2, from (40000, 0) to (41000, 0) m. Move the first +10 mm in Y and the third +40 mm. Only the third stayed. At X = 40992.18 m, `blender/vehicle_sets.py:227–229` allows 21 mm on every axis, even at Y = 0. The brief asks for 1 mm.

5. **“Down on the quay” leaves a gap (0890b).** Repeat `tests/test_ship_carrier.py:69–81` at 200 m with both ramps down, main car deck 18 m above bottom and quay 2 m above water. No problems or clashes. The lowest side ramp vertex was 5.053 m above water. The side plate and first stern plate measured 20.15° and 17.93° against the test’s 10° limit. With default deck and quay the same plates measured 5.48° and 0.54°. `core/boats/ship_parts/car_hull.py:491–499` offers both heights. `core/boats/car_ramps.py:61–68,85–86,269–272` caps the angles without checking contact.

6. **A colleague gets lettering in place of the logo (0883m, 0894b).** Choose the 8×4 site mixer, Random on Wheels (seed 3), blue and white halves, and a 101 × 33 PNG called Sample on the drum. Save as mine. Bring just the `.frvehicle` into a fresh project with an empty brand library and place it. Both logos now use a 573 × 281 picture of the word “Sample”. No warning. `core/vehicles/own.py:67–71` saves the kit name alone. `blender/vehicles.py:874–882,893–910` looks it up locally. The guide offers a one-file transfer (`docs/guide/100-scene/140-props.md:169–173`).

7. **Water tank stays ticked after the logo disappears (0883m, 0894b).** On an 8×4 site mixer type a name, select only Water tank, then change the tank from Across to Upright, at the side. Change reported one vehicle and no warnings. Two logos became zero. `core/vehicles/page.py:399–402,443–448` still lists the tank. `core/vehicles/bodies/mixer.py:594–603` supplies places only for Across.

## Checks across the tasks

- **Mixer.** I changed the first member of a two-trailer queue (seed 2) into the mixer in finding 6, attached Cargo, shuffled, then saved the placed mixer. Cargo kept its parent and position. The new project kept the paint colours and wheel choices.
- **Refuse collector and heavy ship.** Repeated with a 6×2 site collector, Wheels seed 7, All orange and a typed name. Both side names survived transfer. In the new project I parented the collector to the 217 m heavy transport ship and Cargo to the collector. Adding and removing the jacket, saving and reopening the project, then removing ship and truck in turn kept Cargo within 1 mm.

## What I could not check

I used page and scene functions and Blender operators on Linux. I did not repeat the interactive undo, Windows, render or timing checks.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep drivers and small moves through Shuffle | blender/vehicle_sets.py | S |
| Clear or change the save target after Random | core/vehicles/page.py, blender/ops_truck_page.py | S |
| Keep the origin of keyed loads when releasing a hold | blender/vehicle_loads.py | M |
| Check both ramps against deck and quay heights | core/boats/car_ramps.py, core/boats/ship_parts/car_hull.py | M |
| Keep the logo with a saved vehicle or warn on transfer | core/vehicles/own.py, blender/ops_truck_page.py, blender/vehicles.py | M |
| Offer logo places for the selected tank | core/vehicles/page.py, core/vehicles/bodies/mixer.py | S |
