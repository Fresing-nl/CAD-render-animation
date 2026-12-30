# 1002c – The eight together (second AI, Codex GPT-6, 29–30 Dec 2026)

**Verdict — hold five for fixes and one for a test update.** All eight merged without a hand edit to code. Two checks that pass on the individual tips break in this train. The low furniture truck fails with 0893d and 0888d together. The 0925 test reads the old kind of spray.

| Decision | Tasks and reasons |
| --- | --- |
| Hold for fixes | **0884m** loses truck settings and overstates clearance. **0893d** reuses overwide bodies. **0888d** reuses floating wheels. Together the last two break tyre clearance. **0629e** puts heavy traffic in the wrong lane. **0905d1** skips the cab check and loses coach bogies. |
| Hold for a test update | **0925** needs its spray assertion brought up to date with 0.2.727. The cut removed the right drops. |
| No hold from this review | **0855a**, **0985**. The browser and timing limits below apply. |

## Faults

1. **0884m silently resets the truck's tyres when only the trailer changes.** Place `truck_long_round` with `semi_curtain_long` from the page. Under Vehicles on their wheels, give the truck Soft tyres (`vehicle_tyres.put`). Use Change to replace just the trailer with `semi_box_long`. No drive path. Both checks in `blender/ops_vehicles.py:368–377` are clear. `vehicle_trains.change` returns `(2, [])`. The truck is still coupled but Soft is now Round, also after saving and reopening. Reapplying the original pair keeps Soft.
   - `blender/vehicle_trains.py:78–85,103–140` takes the wheels off **both** if either shape differs. `blender/vehicle_rig.py:868–914` deletes the rig that holds the pressure. The next Build loses the user's tyre deformation and softer ride.

2. **0893d reports 2.55 m for a new truck with a 2.60 m body in a reopened project.** In 0.2.727 save four `truck_long_round` with `body` set to `curtain`, `beverage`, `livestock` and `box`. Open with the eight, add the same four again. At Near take max Y minus min Y on the **new** body instances, excluding the cab. The layout says 2,550 mm for each.
   - Reopened project, in that order, **2,600 / 2,600 / 2,578 / 2,550 mm**. Fresh project, **2,550 / 2,550 / 2,527 / 2,550 mm**. A fit check based on the stated width can be 50 mm short. Only Box flags the old one as old and gives the new one a separate shape.
   - `core/vehicles/bodies/curtain.py:73`, `beverage.py:95` and `livestock.py:121` keep version 1 despite the common change in `_closed.py`. Compare `box.py:68`. Both the vehicle and its shared body can hit old entries (`blender/vehicles.py:413–425`, `blender/vehicle_pieces.py:101–109`). `tests/test_body_detail.py:125–135` measures freshly built bodies only.

3. **0884m says the pair goes round a ring it cuts into by 46 cm in the app.** In `core/vehicles/page.py` take the samples `truck_long_round` and `semi_long_flat`, then `Page.hang(1, trailer)`. The bend box says “Goes round the legal ring (25 m, 7.2 m of road)”.
   - Use `combination.puller` and the trailer's `layout(...).drive()` with `drive_trailer.standing` and `Follower` at a steady reference radius of 10.05639 m. Sample 201 points per edge of both outlines in world space. The outer corner is at 12.500 m. The inner edge reaches 4.840 m from centre, inside the 5.300 m island. This takes **7.660 m** of road. With `semi_flat_step` it takes 7.525 m.
   - `core/vehicles/combination.py:317–332,351–352` lets the king-pin shortcut override the pair's measured clearance. A user planning a bend gets a yes even when the trailer clips the middle. These are the app's own outlines. I did not verify the legal exemption or measure a real truck.

4. **0629e puts all 21 test trucks in the fast lane and says it stayed empty.** Make `r = roads.new("motorway", [(0,0),(400,0)])`. Pass `vehicle_sets.lanes(r)` to `many.road` with `many.ask(way="ROAD", seed=5, gap=30., only=("truck",))`. The app says “The inner lanes stay empty”. All 21 trucks (11 one way, 10 the other) stand at ±4.4 m. None at ±8 m. Same on left-hand drive, also all 19 with trailers only.
   - `core/roads.py:2076–2081` makes lane 1 the shoulder side on motorways. `blender/vehicle_sets.py:286–290` still marks the highest lane number as outer. `core/vehicles/many.py:200–218` trusts that flag. `tests/test_road_interchange.py:364–367` checks offsets alone. `tests/test_vehicle_sets.py:245–257` uses an ordinary road. The placement reverses the promise in `docs/guide/100-scene/140-props.md:212–213`.

5. **0905d1 accepts an incompatible locomotive cab.** In `fresing_render/core/vehicles/train_space.py:95,441–448,607–611`, the new `Layout.needs(radius=None)` replaces the method that checks module requirements. Building a layout now asks for a width and throws the answer away. In `core/vehicles/trains/cab_box.py:451` the upright cab still requires a long box.
   - With `core.vehicles.spec` as `S`, take `S.new("rail_loco", design="rail_diesel_hood")` and change `head` to `loco_cab`. The hood gives only `hood`. Both `S.why_not` and `S.problems` are clear, the change succeeds and `consist.Row(...).faults()` is empty. Same on `rail_shunter_three` and `rail_diesel_middle`. A builder can save a combination the old layout rejected. The same hood in 0.2.727 raises “This cab needs a locomotive with one long box” at consist creation. Passenger stock is still behind the scenes.

6. **0893d × 0888d break tyre clearance together.** Run `tests/test_truck_frame.py::test_no_two_things_stand_in_one_place`. One of 500 fails. Take `sp, _ = wild(207)` and `in_one_place(sp)` from that file. Low 8×4 site truck, air springs, furniture body, 6.1 m wheelbase. `V.problems` is clear. The outer tyres on both rear axles intersect the side sills.
   - 0893d moves the sill inward 25.5 mm (`core/vehicles/bodies/_closed.py:23,40,155–162`). 0888d turns the ten-sided Light tyre so a corner meets the ground. The opposite corner now reaches higher (`core/vehicles/kit.py:746–751`, `wheels.py:31–32`).
   - Left outer rear tyre and sill, bounding-box overlap across × vertically at Light, in mm. 0.2.727 **40 × 26.5**, 0893d tip **65.5 × 26.5**, 0888d tip **40 × 52.8**, together **65.5 × 52.8**. Both tips separately give zero complaints on this truck. The local merge immediately before adding 0888d gives zero, immediately after gives four, also with all eight.
   - Blender's BVH confirms intersecting faces at Light, Near and Close even on 0.2.727. What is new is going past the 40 mm test on all four (`tests/test_truck_frame.py:65–79,234–266`). Keep the narrower shell and grounded wheels. Give them room under the body.

7. **0905d1 drops the running gear at Far.** Add a default `rail_coach` in Blender with `vehicles.add` at zero and set Far. Read the lowest vertex of its Far mesh. All 144 vertices are at least **1.090 m** above the rail. The same coach in 0.2.727 had 180 vertices, lowest at 0.410 m. A wide shot loses both bogies.
   - `core/vehicles/trains/gear_coach.py:36–44,84–86` adds the Far boxes only while making Light. `core/vehicles/bake.py:152–153,174–175` looks for them on Near. Wheelsets have no Far budget of their own (`train_frame.py:30`). This is visible on the whole coach, independent of the rail solver.

8. **0888d reuses old wheels on newly added vehicles.** Save a 0.2.727 project with default `semi_reefer_town` and `trailer_centre_box`. Open in the combined app and add the same two again. Both new ones share their predecessor's mesh. Lowest Far vertex **+28.496 mm** for each. Start an empty project on the same build and add them again. Both give **−12.000 mm**. With `trailer_car_flat` it is +11.902 vs −12.000 mm.
   - `core/vehicles/bake.py:19` advances the disk cache to 6 for the new tyres (`far.py:71–76,107`). All three designs still say `made=1`. The library in the project finds the old shape first (`blender/vehicles.py:413–425`, `core/vehicles/spec.py:658–668`). `blender/ops_vehicles.py:663–671` says they are current, so Newest shape cannot refresh them. Keep old instances as saved, give new ones their new wheels.

9. **0893d takes a three-axle refrigerated truck over the Close-up limit.** With `s = S.new("truck", design="truck_site", body="reefer")` count `kit.triangles(S.design_of(s).make(s, "close", False).parts)`. No special options, no crane, no problems reported. **301,394**, up from **284,254** on 0.2.727. Near is 59,731 and Light 8,582.
   - `tasks/0885-simple-and-detailed-vehicles.md:38` caps the truck at 300,000. `core/vehicles/truck_frame.py:23–27,301–303` budgets pieces only. `tests/test_truck_frame.py:176–187` checks the whole at Near and Light. Small overrun, no slowdown measured. Close-up is still a builder level here. This alone need not hold the train.

10. **0925 still tests spray as separate instances. The changed water on 0.2.727 breaks that check.** Run `tests/test_ground_cut_slot.py::test_no_splash_hangs_in_the_opening` in a fresh process. At lines 302–304 it expects the surviving drop near (−12.061, 87.466). It reads the instance at (0, 0), with or without the cut. The test function passed on the 0925 tip with the same saved slot. That older tip also warned about a newer road setting, so I checked the actual geometry in the combined app.
    - 0862c on the base turns the drops into mesh and point cloud (`blender/moving_water_look.py:328–349`). `blender/ground_cut_draw.py:655–672` cuts each. Read `ob.evaluated_get(dg).evaluated_geometry()` on the test's two drops. With the cut off, 42 mesh vertices and 16 fine points around **each**. With it on, 42 and 16 around the outside drop, **zero** around the inside one. The visible geometry does what the test asks. The obsolete check would stop a green run.

## Vehicle and list checks

- The 146 designs each went through a default, dirt change and seed 4 round trip. Across whole and moving parts, 3,058 distinct keys. No key mapped to different builder names or limits in that sample within one build.
- In Blender, first design of each of the 29 kinds in `spec.kinds()`, plus the four new buses, sleeper, double-deck end, fast end, regional middle, town and site trucks. Box, furniture and refrigerated bodies on the three trucks. Set dirt to 0.31, switch Auto, Near, Light and Far, save all 39 together, open. All texts matched. Counting triangles on the evaluated instances on two loads gave identical counts. Near 12,986–59,731, Light 1,144–8,582, Far 48–292, Auto matched Near here.
- Also called the Close builder on the 37 of 39 with a modular frame. All returned finite vertices. The empty bolster arm on `semi_container_long` was empty at Near and Close on 0.2.727 too. The empty toolbox panel on the site truck was already in 0976g. Forklift and telehandler have no modular Close builder.
- Use `test_vehicle_combos.scene` and the path (0,0), (35,0), (65,9), (83,32), (85,70) at 6 m/s. All ten semi kinds went through Mine save/load, Change on a paired truck, Build, save and open. Both drawbars correctly refused a tractor. On a box truck they drove, as did a dolly. Also tried a link behind a tractor and a small trailer on a van with a ball. Across these 15 pairs, sampled every fourth frame, the largest horizontal pin gap was 5.84 mm for the turning drawbar and under 0.01 mm for the other 14. All 15 reopened coupled, matching texts and part matrices at five frames.
- 33 baked road and machine files in total. The 15 pairs above, five buses, truck, van, forklift, telehandler, transporter, five machines, plus three repeat drives. The app picked Glide for the two tracked machines and the loader. I also ran those with Tracked and Truck respectively. Reopen each file, apply each of the four levels, save, open again and compare first, middle and last frames. All 132 kept the specs, link counts and sampled matrices. Moving parts cap Far at Light by design (`blender/vehicles.py:550–556`).
- Nine trains through four 300 m bends over a rise in `test_rail_drive_breakers.bendy()`, including a locomotive with coach and sleeper, double-deck, both fast trains, metro and tram. Train text wrote back identically, axle sums matched mass. At eight times each, the biggest sideways or vertical wheel error against the rails was under 0.04 mm.
- Lists after regeneration held 517 PC checks, 145 tour sets with 358 stops, 518 functions, 471 guide questions and 2,628 stored fields. The train's comparison flagged 11 curves in the two crane sets already noted by 0985. Rebuilding those sets on the untouched 0.2.727 base here reproduced all 11. All 882 curves agree between the local base and the eight using the repository's rounding rule. No new fault counted for that.

## Local tests

- First run finished in 2 h 35 min. **5,450 passed, 6 skipped, 5 failed, 693 setup errors**. 181 files together, including all 41 changed test modules. Linux, Python with bpy 5.2.3, `pytest -n 3 --dist loadfile -q -ra --tb=short --durations=12`, one OpenBLAS and OMP thread, `FRESING_SELFTEST_NO_GPU=1`.
- The furniture truck test also fails on its own with the eight and passes on 0.2.727. The terrain save took 6.37 s against 5 s. On its own 7.09 s, with 7.31 s on 0.2.727. The joint stress test could not write `/proc/self/clear_refs` in the sandbox. On rerun with access, its correctness checks passed on 11,228 parts and extra memory was 119 MB. It missed the scaled 10 s target at 12.05 s. Repeating the test's measurement on the same cache gave 13.22 s on 0.2.727 and 11.24 s with the eight. Neither timing failure establishes a new regression.
- The other two failures and all 693 errors were duplicate `FRMaterialGroup` registration. Confirmed the known order effects in 0975c and the 0905d1 report. Run either `test_bus_open.py::test_the_page_and_its_fields_take_what_is_typed` or `test_train_texts.py::test_what_stands_on_the_side_in_the_scene` before `test_lamps.py::test_no_weather_is_day`. The latter errors in both cases. Put the lamp test first, then bus and train, and all three pass.
- Reran **all 59 affected files**, one process per file. **786 passed, 2 failed, no setup errors**. These overlap the first run. The two failures uncovered were the spray assertion in finding 10 and `test_web3d_env_blender.py:204`, where Playwright had no browser executable. The latter passed its Node script fallback with `NODE_PATH` empty.
- Supplemental run, 14 files together covering rail drives and hand control, keeping animation edits, film stamps, queue fixes, stacked joints, step kinds and light workshop cranes. **438 passed, 3 skipped**. Playwright's browser was absent and system Chromium blocks local file links.
- Also ran `test_slot_app`, `test_slot_film`, `test_slots_random` and `test_maker_water` together. **107 passed, 1 skipped** (water undo needs standalone Blender).
- Separately loaded the generated pages into system Chromium in memory. With software drawing and the test's 300 ms wait, even 0.2.727 could still show the previous pose. Waiting for the next drawn frame at 480 × 320, all three crane cases matched Blender at frames 0, 30, 62 and 100 within 5.04 mm (limit 6 mm). Four workshop door positions within 0.069 mm (limit 1 mm). The camera returned to its saved position. Sea and rain detail increased across Phone, Balanced and Best. On both builds the sea page stayed at Best past the test's 7 s auto-reduction deadline. At 900 × 600 the browser had drawn just two or three frames by then.

<details>
<summary>How to select the same 181 files on the combined tree</summary>

Take the union of the changed `tests/test_*.py` files since the 0.2.727 base and the files whose paths match this regular expression. Sort once and remove duplicates before passing them to pytest.

```text
^tests/test_(vehicle|train_|trains_0974|trailer|truck_|bus_|road|coach|body_|ground_cut|view_colours|weather|cylinder|joint|linkage|maker_roads|maker_interchange|drive_|clamp|couplings|terrain|soil|lamps|render_view|moving_water|guide_source|guide_search|compat_fields|functions|web3d_env|ground_drag|showroom|queue_view|queue_folder|ground_under_wheels|wheels_on_road|undo_rule|colour_inventory|pccheck_split|tour_split|auto_joints|machine_joints)
```

</details>

## What I put together

In a detached copy I combined main `495adace7` with train 0.2.727 `69d09a1b1`. I used the train's merge driver, task rows and shared lists. I took the six in the waiting list in order, then the two outside it in brief order. The tips include reports.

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

## What I could not verify

- Linux with bpy 5.2.3. The rail trips used the core solver and saved consist text. I opened the individual vehicles in Blender. There is no passenger train drive page in these tips. I tested vehicle operations directly. The separate mouse scripts need a matching standalone Blender and display, unavailable here. The six main-run skips were four real Blender undo checks (roads, terrain, water and trailers) and two browser checks (workshop doors and camera).
- Checked the changed file list and sampled sources and examples for private equipment. No private model file spotted. I did not verify every picture's origin.
- Reviewer model exposed here as Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I cannot verify the picker name or actual effort setting. High was appropriate for the geometry and saved projects.

## Fix rows

| Title | Files under fresing_render unless named | Size |
| --- | --- | --- |
| Keep the unchanged truck’s rig settings on a trailer swap. Warn about anything lost | blender/vehicle_trains.py, blender/vehicle_rig.py, tests/test_vehicle_trains.py | M |
| Raise the three body versions. Test additions in a 0.2.727 project against fresh geometry | core/vehicles/bodies/{curtain,beverage,livestock}.py, tests/test_body_detail.py, tests/test_truck_pieces.py | S |
| Show actual clearance separately from any legal allowance. Test the inner edge at 12.5 m | core/vehicles/combination.py, tests/test_vehicle_combination.py, docs/guide/100-scene/140-props.md | S |
| Identify the shoulder lane for both road kinds. Place trucks on left- and right-hand motorways | blender/vehicle_sets.py, core/roads.py, tests/test_vehicle_sets.py | S |
| Give the bend width and the module check separate names. Test both on the same layout | core/vehicles/train_space.py, core/vehicles/consist.py, tests/test_train_frame.py | S |
| Clear the rear tyres with the low furniture body. Keep seed 207 as a regression case | core/vehicles/bodies/_closed.py, core/vehicles/bodies/furniture.py, tests/test_truck_frame.py | M |
| Keep bogies on Far coaches and check the whole silhouette | core/vehicles/trains/gear_coach.py, core/vehicles/train_frame.py, tests/test_coach_looks.py | S |
| Version the in-project wheel geometry and check new placements beside old ones | core/vehicles/modular.py, core/vehicles/spec.py, blender/vehicle_pieces.py, tests/test_vehicle_sets.py | M |
| Check whole trucks at Close and trim the refrigerated combination to its limit | core/vehicles/truck_frame.py, core/vehicles/bodies/reefer.py, tests/test_truck_frame.py | S |
| Check both spray components inside and outside the opening on the current water | tests/test_ground_cut_slot.py | S |
