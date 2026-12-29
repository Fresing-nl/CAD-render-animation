# 1002c – The eight together (second AI, 29 Dec 2026)

**Verdict so far** – Hold 0884m for the turning claim, 0629e for lane placement and 0905d1 for the cab check. All eight merge without a hand edit to code.

## Faults

1. **0884m says the pair goes round a ring it cuts into by 46 cm in the app.** In `core/vehicles/page.py` take the samples `truck_long_round` and `semi_long_flat`, then `Page.hang(1, trailer)`. The bend box says “Goes round the legal ring (25 m, 7.2 m of road)”.
   - Use `combination.puller` and the trailer's `layout(...).drive()` with `drive_trailer.standing` and `Follower` at a steady reference radius of 10.05639 m. Sample 201 points per edge of both outlines in world space. The outer corner is at 12.500 m. The inner edge reaches 4.840 m from centre, inside the 5.300 m island. This takes **7.660 m** of road. With `semi_flat_step` it takes 7.525 m.
   - `core/vehicles/combination.py:317–332,351–352` lets the king-pin shortcut override the pair's measured clearance. A user planning a bend gets a yes even when the trailer clips the middle. These are the app's own outlines. I did not verify the legal exemption or measure a real truck.

2. **0629e puts every heavy vehicle in the fast lane and says it stayed empty.** Make `r = roads.new("motorway", [(0,0),(400,0)])`. Pass `vehicle_sets.lanes(r)` to `many.road` with `many.ask(way="ROAD", seed=5, gap=30., only=("truck",))`. The app says “The inner lanes stay empty”. All 21 trucks (11 one way, 10 the other) stand at ±4.4 m. None at ±8 m. Same on left-hand drive, also all 19 with trailers only.
   - `core/roads.py:2076–2081` makes lane 1 the shoulder side on motorways. `blender/vehicle_sets.py:286–290` still marks the highest lane number as outer. `core/vehicles/many.py:200–218` trusts that flag. `tests/test_road_interchange.py:364–367` checks offsets alone. `tests/test_vehicle_sets.py:245–257` uses an ordinary road. The film shows the reverse of the promise in `docs/guide/100-scene/140-props.md:212–213`.

3. **0905d1 accepts an incompatible locomotive cab.** In `fresing_render/core/vehicles/train_space.py:95,441–448,607–611`, the new `Layout.needs(radius=None)` replaces the method that checks module requirements. Building a layout now asks for a width and throws the answer away. In `core/vehicles/trains/cab_box.py:451` the upright cab still requires a long box.
   - With `core.vehicles.spec` as `S`, take `S.new("rail_loco", design="rail_diesel_hood")` and change `head` to `loco_cab`. The hood gives only `hood`. Both `S.why_not` and `S.problems` are clear, the change succeeds and `consist.Row(...).faults()` is empty. Same on `rail_shunter_three` and `rail_diesel_middle`. A builder can save a combination the old layout rejected. Passenger stock is still behind the scenes.

## Checks so far

- The 146 designs each went through a default, dirt change and seed 4 round trip. Across whole and moving parts, 3,058 distinct keys. No key mapped to different builder names or limits in that sample.
- Nine trains through four 300 m bends over a rise in `test_rail_drive_breakers.bendy()`, including a locomotive with coach and sleeper, double-deck, both fast trains, metro and tram. Train text wrote back identically, axle sums matched mass. At eight times each, the biggest sideways or vertical wheel error against the rails was under 0.04 mm.

## What I put together

In a detached copy, combine main `495adace7` with train 0.2.727 `69d09a1b1`. Use the train's merge driver, task rows and shared lists. Take the six named in the waiting list in order, then the two outside it in brief order. Use branch tips including reports.

| Task | Tip |
| --- | --- |
| 0884m | `2e2a1f983` |
| 0985 | `f354deb69` |
| 0629e | `31b4e1a5a` |
| 0893d | `b3c0b25a9` |
| 0925 | `85d00c9c9` |
| 0905d1 | `afdca9fc6` |
| 0888d | `8abc1dea2` |
| 0855a | `3a21e4663` |

## Fix rows

| Title | Files under fresing_render unless named | Size |
| --- | --- | --- |
| Show actual clearance separately from any legal allowance. Test the inner edge at 12.5 m | core/vehicles/combination.py, tests/test_vehicle_combination.py, docs/guide/100-scene/140-props.md | S |
| Identify the shoulder lane for both road kinds. Place trucks on left- and right-hand motorways | blender/vehicle_sets.py, core/roads.py, tests/test_vehicle_sets.py | S |
| Give the bend width and the module check separate names. Test both on the same layout | core/vehicles/train_space.py, core/vehicles/consist.py, tests/test_train_frame.py | S |
