# Review of task 0950c – What waits to land (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults.** Keep the cable lift's step number if it lands first. Renumber two others before they ship.
Unify bus and train lettering before the second one lands. A valid train number failed after a clean merge of the file.
Of 69 public candidates, **43 need hand work against main**, 19 merged directly and 7 stopped only on lists or task notes.
I included rows asking for a look, pictures or a choice. Some are partial. I checked 26 more tips for dependencies and newer work.
Check the crane dump on the train machine first. I queued nothing and pushed only this review.

## Faults and evidence

1. **The combined step list fails to load.** In `fresing_render/blender/steps/`,
   0870d `cable_lift.py:61`, 0897b `truck_crane.py:59` and 0898c `jet.py:86` all take **22**.
   With 0870d and 0897b together, `from fresing_render.blender import steps` raised
   `ValueError: step kind number 22 is taken by 'CABLE_LIFT'` at `steps/__init__.py:138`.
   Their new files merge silently. The train stops on `tests/data/compat/fields.json` too.
   0898b and 0898c already conflict with main there on `FRAnimBlock.kind`.
   Keep the first published number and reserve 23 and 24 for 0898b (`carry.py:97–99`).
   Recheck the next free numbers, record fields and rebuild the step dump each time.

2. **Adding buses breaks train numbers.** Start on main, merge 0905b, run
   `tests/test_train_texts.py::test_several_of_the_same_have_numbers_that_count_up` – passed.
   Merge 0888b, favouring the train side in the four conflicts elsewhere. Git merged
   `core/vehicles/spec.py` cleanly with **two** classes called `Text` (merged lines 95 and 154).
   The bus class wins. `train_frame.py:339` now passes “Lettering” as the allowed characters.
   `LETTERING[0].takes("905 040")` changed from true to false. The same test failed at line 53 with
   `AttributeError: 'Text' object has no attribute 'range'`. Keep the separate shape and character rules
   for both. Also check container numbers and bus signs. 0888c and 0905c1/c2 inherit the same definitions.

3. **The function list can merge and still fail.** Run
   `tests/test_functions_split.py::test_every_entry_stands_in_the_file_of_its_family_with_its_own_order`
   after each pair. The source files merged automatically. Some other files stopped.
   - 0884j + 0879b gave 512 entries but 509 positions. Both use 2329.991 through 2329.993 in
     `core/functions/motion.py` (lines 172–180 and 230–239 on the respective tips).
   - 0907a + 0927 gave 507 entries but 506 positions (both `scene.py:58`, 1476).
     0894b + 0883m gave the same counts (both `scene.py:61`, 1475). 0898c also takes 1475 at line 51.
   - On main plus 0894g, **`--settle` exited 0** but the test gave 506 entries and 505 positions.
     `vehicles_paint` took 1473, already used by `truck_doors`. 0894h's `pump_reach` does the same.
     Use 0894b's newer paint entry once and allocate unused positions to the others.

4. **0892d brings back an old release note.** With the train driver,
   `git merge-tree --write-tree --name-only --no-messages 4f787dd94 34676859` gives a tree.
   Compare that tree to main under `changes/`. It adds **0836d1** as well as boat notes.
   The same file appeared after landing 0892b and 0892c locally first.
   `CHANGELOG.md:601` already lists those trailers. The boat session must drop the old fragment.

5. **The two moves panels need joining.** Merge 0884j then 0888f. Both supply
   `core/vehicle_moves.py` and Blender's `vehicle_moves.py`, `ops_vehicle_moves.py` and `ui_vehicle_moves.py`.
   The commands differ (`moves_step` and `vehicle_move_step`). Keeping either whole loses commands.
   Keep the truck and trailer actions when adding bus stops and test both from the same panel.

## Smaller points and changed bases

Use `git log --no-merges PARENT --not CHILD 4f787dd94 -- fresing_render` for missing app commits.
The counts below refer to the recorded tips, including work carried from other tasks.

- **Trailer and van parts.** 0884h lacks three from 0894c including deck fixes in `49e30c686`.
  It has all the app commits from 0884f. 0884i contains both d and f tips.
  0887b2 lacks 0903c's long-van fix `065d91ff2`.
- **Machines.** 0891g lacks 41 from 0891f including the second loader round.
  0891c, 0891e and 0910 have the forklift through `cdd91f9de`. The 0891b tip adds
  three telehandler app commits. The brief at `tasks/0891-machines-you-put-together.md:135`
  says to land the forklift alone. 0891f/g and 0908b use even earlier kit work.
  0905b copied the kit from `8cba78504` in `06dc7996e`. Compare the three different
  `machine_kit.py` blobs on 0891b, 0891c and 0905b before taking a whole file.
- **Ships.** 0892c–f all contain the 0892b tip. 0892e lacks two commits from d
  (`2d38063af`, `758176e83`). 0890e1 lacks seven from 0890b.
- **Other parents.** 0888c lacks two from b. 0894g lacks `e34f45fb6` from b and h lacks seven.
  0860d lacks three from 0918. Both 0905c tips lack b’s final merge `29285b9cc`
  (UI) and report. At the first check 0925 and 0879b lacked one and four from 0920.
  They also need the later example change in `968cdbccb`. Follow 0949 before landing.
- **Saved keys.** Run `shared_lists.merge_fields` on main’s fields and the two individually merged copies.
  0884k + 0860d returned “both sides changed keys fr_load”. One is a saved object choice
  (`vehicle_loads.py:36,305`), the other a derived mesh attribute (`maker_things.py:38,294`).
  0855b + 0864a similarly stopped on `fr_edge` (shader node versus material and mesh).
  0850a already stops on `fr_a` against main. Distinguish the names or record both uses where the
  kind agrees. I found no evidence of an overwritten project from these keys.

## What I checked

I compared each tip alone with `4f787dd94` using the counts driver and
`git merge-tree --write-tree --name-only --no-messages`. I also merged all 95 tips
one after another in a detached worktree. No code fixes, queue, stamps or external test runs.
The 26 marked **+** cover parents, other picture rounds and neighbouring work.
The 95 split into 32 direct merges, 10 list or task-note stops and 53 hand merges.

The last column shows **additional stops in that rehearsal**. Repairs can change them.
To continue past a stop I favoured the accumulated side of conflicting hunks and kept
surviving files on delete/edit stops. I excluded later cascading fields-list failures
after the first unresolved step clashes. Read each line across for the rehearsal order.

```
0842c 0870d 0884j 0886 0888f 0897b
0639b 0825b 0855b 0884f 0894c 0891b
0639d 0629e 0884d 0892b 0896a 0897a
0884e 0884g 0884k 0884l 0884n 0896b
0884h 0884i 0885a 0887e 0887f 0887g
0903c 0903b 0887d 0887i 0883f 0910
0887b2 0891c 0891e 0891f 0908b 0908e
0891g 0892c 0892d 0892f 0889b 0889e
0892e 0847f 0898b 0898c 0922c 0907a
0855a 0850a 0863c 0904d 0904f 0858c
0864a 0860h 0906c 0899a 0900a 0921a
0818c 0825c 0860c 0860d 0862c 0838c
0890b 0894b 0905b 0888b 0927
0890e1 0894g 0905c1 0836e2 0836e3
0918 0888c 0888e 0905c2 0894h 0889d 0847d 0920 0925 0879b 0883m 0929 0852m
```

Later tips checked against main were 0864a `d3ac139b`, 0870d `b31bdab1`, 0907a `f4d2f46e`,
0927 `2576614d`, 0894h `0be5d983`, 0920 `968cdbcc` and 0879b `53511217`.
The solo conflict files stayed the same. 0920 still hits 0925 in `core/soil_air.py`
and 0879b in `core/surf.py` and the Motion PC check.

## Which stops clear

- **Lists.** `~/venv/bin/python tools/merge_train.py --settle` during individual merges
  returned 0 for 0639d, 0842c and 0860h (tour dump), 0894g (function dump) and 0907a
  (`TASKS.md`). 0852m has the task list and tour dump, already handled in the riding train.
  The command does not check every order number. See fault 3.
- **Hold 0892e and 0908e for a separate check.** Only `TASKS.md` stopped Git.
  The rows settled, then `--settle` exited 1 on `tests/data/steps_0585g/dump.json.gz`.
  Repeat on untouched main with `tools/steps_dump_0585g.py out.json --sets workshop_crane --jobs 1`.
  The load swings → Build → Overhead crane hoist → delta_rotation_euler index 2 gave **94 keys**
  (`ff6c41cdff0e5416`) against **72** recorded, exactly as on both merges. The same 94 versus 72 appeared on
  trains 1 and 2 combined with a fresh Blender settings folder. `tools/steps_dump_0585g.py:306`
  requires the counts to agree. Check this on the train machine before accepting a new dump.
  This is a local main discrepancy. I could not attribute it to a waiting task.
- **Notes.** 0639b stopped on `tasks/0639-workshop-with-crane.md`. The command returned 1 and
  named it. 0888c stopped on `tasks/0888/BUS-API.md` and `BUS-WAY.md`.
  The train handles task documents separately (`tools/merge_train.py:620`). Check both reports
  and current bus limits when doing it by hand. Every other named file needs hand work before settlement.
- **Pair checks.** 0886 and 0896b each merge with main but together stop on
  `core/vehicle_rig.py`. Adding 0883m after 0907a stopped on `pccheck/lines/scene.py`.
  0905b and 0888b clash in `blender/ops_vehicles.py`, `blender/ui_vehicles.py`,
  `core/vehicles/modular.py` and `page.py` in addition to the silent fault in `spec.py`.
  The table below also separates the overlapping truck, trailer and van files.

## What I could and could not check

- The shared rail and machine check combined 0904d/f, 0891c and 0908e with 0886.
  I stopped the run after 15 minutes in `machine_arm.py` with 145 passed and no failure so far
  (`test_rail_points_scene`, `test_rail_beside_scene`, `test_machine_frame`, `test_machine_tools`).
  The remaining machine cases are unproved. Linux, Blender 5.2.3 as a Python module.
- I checked changed paths for models and media and consulted the public example rules.
  No private repositories or private approvals checked. I did not inspect every image or every frame.
  No Windows, GPU, full suite, live CI verdicts or stamped releases. The cumulative tree locates conflicts.
  Only isolated checks establish behaviour. I did not try every possible pair or prove a minimum number of trains.

## Fix rows for the lead

| Work | Files | Size |
| --- | --- | --- |
| Reserve step numbers and verify saved steps | blender/steps, tests/data/compat/fields.json, tests/data/steps_0585g | M |
| Make bus and train text work together | core/vehicles/spec, modular, page, bus_frame, train_frame, trains/containers | M |
| Restore unique function positions | core/functions/scene.py and motion.py, tests/data/functions_dump.json | S |
| Keep old release notes out | changes/ and the 0892d report | S |
| Join ready moves and repeat both clips | core/vehicle_moves.py, blender/vehicle_moves.py and its UI and operators, panel image | L |
| Separate property keys or record both uses | vehicle_loads, maker_things, round_edges, water_edge, maker_falls_look, fields.json | S |

## Landing order

Same number means one possible train after approval. Leave blocked tasks out and keep independent work moving.
Wait for each named parent to land before queueing its child. For each row, get the owner's decision where required,
merge the new main, resolve the named files, run `--settle`, check the shared tests, verify a green run for the result
and finish the report and Done row. Use the brief's no-version route only for eligible tasks.
Check `changes/` after each parent lands. Keep main's `CLAUDE.md` where listed.

**Trains 1 and 2** also merged in sequence on the exact riding tree `4e0f2cdc6` with the refreshed tips.
Only the tour dump and task list stopped Git. The train’s list merge accepted them before regeneration.
Resolve the crane dump check above before relying on these groups.
The function-order test passed there. The step registry loaded with CABLE_LIFT at 22.
Further rows are proposals after repairs. I separated repeated conflicts in the vehicle code so that the next
session can take the previous result once.

The last two columns give the hand conflicts against main and the extra files in the rehearsal.
A dash means none observed there. **Lists** and **Notes** are explained above.
Python suffixes are omitted. Bare module paths start at `fresing_render/core/vehicles/`,
`B/` at `fresing_render/blender/`, `PC/` at `fresing_render/pccheck/lines/`.
`core/` and `pccheck/` start at `fresing_render/`. Files starting with `test_` are in `tests/`.

| Train | Task and original tip | What its session does first | Main alone | Additional files in sequence |
| --- | --- | --- | --- | --- |
| Riding | 0852m + `856d31fc` | Check train result before 0825b changes the hook. | Lists | `core/lifting_hook` |
| Riding | 0842c `70ce0b1b` | Check train result. Then refresh 0920. | Lists | – |
| 1 | 0870d `8d777e75` | Keep 22 if still free. Coordinate the example with 0949c. | – | – |
| 1 | 0884j `ef6e509f` | Land the truck and trailer moves first. | – | – |
| 1 | 0892b `529ffecf` | Get the steel boat decision. Release this base for c–f. | – | – |
| 1 | 0904d `813c2225` | Check moving points with the wire present. | – | – |
| 1 | 0904f `908e5a9c` | Keep both sets of hooks in rails. No version. | – | – |
| 1 | 0921a `6830f28d` | Land the wear controls before 0825c. | – | `PC/looks` |
| 2 | 0864a `8f77b7f6` | Keep the latest foam fix. Check the edge with 0842c. | – | `B/ops_main`, `B/states` |
| 2 | 0899a `df65cf6f` | Finish the picture review. No version. | – | – |
| 2 | 0900a `9877d963` | Finish the hull and lift review. No version. | – | – |
| 2 | 0908e `0811e7b9` | Hold for the crane dump check. Keep both couplers and arms. No version. | Lists | `machine_kinds/walkers`, `machine_parts/digger_arms_more`, `machine_tools/couplers` |
| 2 | 0896b + `45445612` | Keep both axle changes with 0893a. Check suspension before 0886. | – | `core/vehicle_rig`, `chassis/axle`, `chassis/rails`, `truck_frame`, `truck_space` |
| 2 | 0888b + `f720d57a` | Confirm coach scope. Land the bus text API first. | – | `B/ops_vehicles`, `B/ui_vehicles`, `core/lamps`, `assembly`, `bake`, `bus_frame`, `bus_parts/doors`, `bus_parts/sides`, `bus_parts/things`, `bus_space`, `modular`, `page`, `van_kit`, `test_bus_frame` |
| 3 | 0847f `fb137316` | Check the revised clip and keep 0884j’s tour cases. | – | `test_tour` |
| 3 | 0860h `15a8a858` | Check the yard choices before adding road props. | Lists | `B/asset_sources`, `B/ui`, `core/asset_picker`, `core/float_body`, `core/props_detail`, `core/surroundings` |
| 3 | 0639b `d0e5f125` | Preserve both reports. Land the large workshop first. | Notes | – |
| 3 | 0907a + `2f627c41` | Use the second clip. Reserve one free list position for rail gear. | Lists | – |
| 3 | 0890b + `3c6a3081` | Keep both sets of boat looks and frames after 0892b. | – | `core/boats/looks`, `core/boats/ship_frame`, `test_ship_cranes`, `test_ship_frame` |
| 3 | 0918 + `150fd8fa` | Combine render changes before the close-up models. | `B/render` | `docs/guide/100-scene/190-image-size.md`, `docs/img/panel_5_output.png`, `B/ops_render_view`, `B/tour_sets/props` |
| 4 | 0886 `c0defec2` | Join cab and axle motion in core/vehicle_rig.py after 0896b. Keep the tour and guide entries. | – | `test_tour`, `tools/guide_screens` |
| 4 | 0847d + `8ddc6c2c` | Reconcile the outdoor lists with 0860h. Check the cycle strip fix. | – | `docs/guide/100-scene/095-outdoor-buildings.md`, `B/asset_sources`, `B/maker_roads`, `B/ui`, `B/ui_maker_outdoor`, `core/asset_picker`, `core/props_detail`, `core/roads`, `core/surroundings` |
| 4 | 0892f `2c334fcb` | Check all 17 types against the landed boat kit. | – | – |
| 4 | 0639d `33a75f72` | Combine both workshop sizes with b and retain the water hook from 0864a. | Lists | `B/bg_workshop`, `core/bg_workshop` |
| 4 | 0927 + `16871b57` | Move off 0907a’s list position. Keep the placement options. | – | `docs/img/vehicles_page.jpg`, `B/ops_vehicles`, `PC/scene` |
| 4 | 0818c `bd229e3f` | Connect the close trees to 0918’s switch after approval. | – | – |
| 5 | 0891b `160aa280` | Use forklift-only cdd91f9de as the starting point. Keep the telehandler separate. | `B/vehicles`, `looks/base`, `machine_arm`, `machine_space`, `machine_tools/plain`, `modular` | – |
| 6 | 0910 + `2ca4c84a` | Bring in the landed forklift kit before the other machines. | `B/vehicles`, `kit`, `looks/base`, `machine_arm`, `machine_space`, `machine_tools/plain`, `modular` | – |
| 6 | 0892d `34676859` | Keep main’s CLAUDE.md. Remove the old trailer note. Publish the harbour kit. | `CLAUDE.md`, `tools/ci_layout` | – |
| 6 | 0903c `79b93d71` | Check the long van and light strip before the city van. | `vans_new/large`, `test_slots` | `vans_first/large` |
| 6 | 0863c `9803d4bc` | Keep both licence notices and the current terrain store. Land before 0906c. | `docs/COMPANY-USE.md`, `B/maker_water`, `B/ui_maker_outdoor`, `B/web3d`, `core/real_place`, `core/terrain`, `fresing_render/licenses/COMPANY-USE.md`, `test_undo_rule` | `B/maker_roads`, `B/props`, `tools/build_guide` |
| 7 | 0891c `1f1c75eb` | Use the landed forklift plus 0910. Recheck the bent plates. | – | `machine_arm`, `machine_space`, `machine_tools/plain`, `modular` |
| 7 | 0892c `9436722b` | Keep both CI splits. Leave one Done row for this task. | `tools/ci_layout` | – |
| 7 | 0906c `56a6d087` | Reconcile the fetcher and cache with 0863c. | – | `B/place_fetch`, `core/place_store`, `tests/place_server`, `test_place_fetch` |
| 7 | 0897b `726d9fa4` | Take the next unreserved step number, e.g. 25. Check both lifts. | `B/vehicles`, `test_tour` | `test_screen_step`, `test_step_kinds_0585g`, `tools/build_guide`, `tools/colour_inventory`, `tools/guide_screens` |
| 7a | 0891b2 | After separate approval, bring only the telehandler forward onto the landed forklift and warehouse trucks. | Same tip as 0891b | Recheck the machine frame |
| 8 | 0891e `af34467b` | Reuse c’s forklift pieces and 0910’s kit. | `B/vehicles`, `looks/base`, `machine_arm`, `machine_space`, `modular` | `looks`, `machine_frame`, `machine_parts/forklift_35`, `machine_tools/plain` |
| 8 | 0892e `2926e7df` | Check the crane dump. Take d’s final harbour changes. | Lists | `core/boats/looks`, `tools/boat_pictures` |
| 8 | 0887b2 `21e4a8b2` | Refresh 0903c and keep both van sizes in the slot tests. | `van_kit`, `vans_new/large`, `test_slots`, `tools/van_measure`, `tools/van_sheet` | `vans_first/city`, `tools/van_page` |
| 8 | 0898b `a4832105` | Keep published values. Add Fill and Empty as 23 and 24. Recheck the combined step list. | `B/remove`, `B/soil`, `core/places`, `pccheck/heavy`, `PC/motion`, `tests/data/compat/fields.json`, `test_screen_step`, `test_step_kinds_0585g`, `tools/guide_screens` | – |
| 9 | 0891f `13c3ee62` | Use round two with 0908e’s tools. Wait for its own picture decision. | `B/vehicles`, `looks/base`, `machine_frame`, `machine_space`, `machine_tools/buckets`, `machine_tools/clamps`, `tools/ci_layout` | `looks`, `machine_parts/bodies`, `test_machine_frame` |
| 9 | 0890e1 `3fb97871` | Refresh 0890b including the hulls. Recheck the three work ships. | – | `B/ship_looks`, `core/boats/looks`, `core/boats/ship_frame`, `core/boats/ship_parts/hulls`, `core/boats/ship_space`, `test_ship_frame` |
| 9 | 0887e `bcc453df` | Adapt the bodies to the current van and truck frames. | `bodies/box`, `bodies/reefer`, `looks`, `truck_frame`, `truck_space`, `van_space` | `bodies/plain`, `kit`, `parts`, `van_bodies/plain`, `van_frame` |
| 10 | 0891g `d5c68b66` | Discard the old loader base in favour of f’s approved round two. Check site machines. | `B/vehicles`, `looks/base`, `machine_frame`, `machine_parts/_kit`, `machine_space`, `machine_tools/buckets`, `machine_tools/clamps`, `tools/ci_layout` | `machine_parts/earth_cabs`, `test_machine_frame`, `tools/earth_check` |
| 10 | 0894c `dc0c423b` | Land the finished deck kit before 0884h. | `bodies/car_transporter`, `chassis/at_rear`, `truck_frame`, `truck_space`, `test_truck_frame` | – |
| 10 | 0629e `3fcd5f92` | Keep the later test-folder restoration. Clear the way for the roads and track page. | `tools/ui_test_lifting_make` | – |
| 11 | 0903b `a7521dc7` | Keep main’s CLAUDE.md and all cab slots and tests. | `CLAUDE.md`, `cab_kit`, `cab_parts/grilles`, `kit`, `slots`, `test_slots`, `test_slots_random`, `tools/ci_layout` | `cabs/long_round`, `cabs/site` |
| 11 | 0887f `d4f9eea4` | Fit the ten trades to the current van frame. | `looks`, `van_fit/plain`, `van_frame` | `test_van_frame` |
| 11 | 0889b `f677220f` | Keep both vehicle imports with 0889c. | `__init__` | – |
| 11 | 0883m + `dbf2a72a` | Preserve bus choices and door controls. Give Save as mine a free order. | – | `docs/img/vehicles_page.jpg`, `B/ops_vehicles`, `B/ui_vehicles`, `B/vehicles`, `lettering`, `page`, `paint`, `picture`, `PC/scene` |
| 12 | 0905b + `29285b9c` | Unify Text with 0888b and use the newer machine kit. Retest numbers and signs. | – | `B/vehicles`, `kit`, `machine_kit`, `modular`, `page`, `tools/machine_sheet`, `tools/smooth_check` |
| 12 | 0858c + `75f93828` | Keep the new ship cranes alongside the other lift checks. | `PC/lifting`, `test_tour` | – |
| 12 | 0860c + `7d9862c0` | Refresh 0918 and 0921a. Keep the small workshop fittings. | `core/workshop_small`, `test_workshop_small` | – |
| 13 | 0905c1 `c1b78ae3` | Take b’s final UI merge. Test lettering on locomotives. | `B/ui_vehicles` | – |
| 13 | 0897a `145717fe` | Keep b’s loader moves. Check CLEAR for every added size. | `bodies/plain`, `truck_frame`, `truck_space`, `van_frame`, `van_space`, `test_truck_frame` | `cranes/_shape`, `cranes/loader` |
| 13 | 0860d + `48151de6` | Take final 0918. Separate rack attributes from trailer load keys. | `B/render`, `core/workshop_site` | `core/lifting_shapes` |
| 14 | 0905c2 + `746b0b36` | Take final b and c1. Preserve the wagon’s machine kit edits. | `B/ui_vehicles` | `B/vehicles` |
| 14 | 0884d `1f93caef` | Establish one chassis and one set of fittings before f and i. | `trailer_chassis/fronts`, `truck_rig` | `trailer_extras/things` |
| 14 | 0922c `90e5b573` | Reconcile both PC check lists and setup-window tests. | `PC/looks`, `PC/motion`, `test_setup_window` | – |
| 15 | 0888c + `cda756ee` | Take b’s final coach and door changes. Reconcile both API notes. | Notes | `bus_parts/sides`, `bus_space`, `test_bus_frame`, `tools/bus_page`, `tools/bus_sheet` |
| 15 | 0850a `a6dc7a0c` | Reconcile fr_a and the water maker. No version. | `B/maker_water`, `tests/data/compat/fields.json`, `tests/water_undo_child` | – |
| 15 | 0883f + `1c2221f1` | Finish the accessory review. Fit the current cabs and truck space. | `truck_frame`, `truck_space`, `test_truck_frame` | – |
| 16 | 0888e + `a9772b41` | Preserve c’s regional interior choices. Retest the bus frame. | – | `bus_frame`, `bus_inside/plain`, `bus_space`, `buses/regional`, `test_bus_frame` |
| 16 | 0825b `f35fdec0` | Reconcile the hook with 0852m and keep the wear settings. | `B/lifting_inhook`, `B/lifting_wrap`, `core/lifting_hook` | – |
| 16 | 0929 + `b7e42f2f` | Check the two-carrier fix before 0889d adds supports. | – | `B/transporter` |
| 16 | 0894b + `e34f45fb` | Preserve the new axle sets and doors. Reserve a free order for paint. | – | `B/vehicles`, `assembly`, `bake`, `chassis/axle`, `chassis/axle_sets`, `truck_space`, `tests/data/truck_uses.json`, `tools/truck_special_sheet` |
| 17 | 0908b `bf32c92f` | Separate the borrowed machine pieces from the excavators. Keep 0908e’s tools. | `B/vehicles` | `bake`, `kit`, `machine_frame`, `machine_parts/shapes`, `machine_tools/buckets`, `machine_tools/jibs` |
| 17 | 0898c `07689160` | Use the next step number, e.g. 26, and a free list position for jets. | `B/find_in`, `B/reimport`, `PC/scene`, `tests/data/compat/fields.json`, `test_step_kinds_0585g`, `tools/colour_inventory`, `tools/guide_screens` | – |
| 17 | 0887g `2af6d059` | Port people and interiors onto the current designs. No version. | `looks`, `van_frame`, `van_space`, `vans_first/city`, `vans_first/electric`, `vans_first/large`, `vans_first/medium`, `test_van_frame` | – |
| 18 | 0884f `9f8e4500` | Keep d’s chassis and j’s tests. Publish the flat and bulk bodies. | `B/vehicles`, `kit`, `parts` | `test_trailers` |
| 18 | 0889e `8a3ec6c4` | Keep b’s imports and both carrier families at far detail. | `B/vehicle_pieces`, `__init__`, `assembly`, `far` | – |
| 18 | 0920 + `7b817762` | After 0842c, meet 0949’s history rule before either child. | – | `B/soil`, `PC/motion` |
| 19 | 0884e `2d707636` | Build on the combined fittings and open bodies. Keep closed bodies too. | `B/vehicles`, `kit`, `parts`, `trailer_bodies/plain` | `trailer_extras/things`, `trailer_frame`, `trailer_space`, `test_trailers` |
| 19 | 0925 + `2e3b0ea1` | Take the final 0920 cloud change. Follow 0949 before queueing. | – | `core/soil_air` |
| 19 | 0825c `c1483c01` | Integrate 0918 and 0921a. Retest with 0825b’s slings. | – | `core/lifting_pictures`, `test_lifting_shapes` |
| 20 | 0884g `851dc1fd` | Reconcile heavy axles, lamps and frame with d–f. | `B/vehicles`, `assembly`, `bake`, `kit`, `parts`, `trailer_chassis/fronts` | `trailer_chassis/axles`, `trailer_chassis/lamps`, `trailer_extras/things`, `trailer_frame`, `trailer_loads/plain`, `trailer_space` |
| 20 | 0879b + `713e020e` | Refresh 0920. Follow 0949 and renumber all three function rows. | – | `B/soil`, `core/places`, `core/surf`, `PC/motion`, `test_tour_clash`, `tools/colour_inventory`, `tools/guide_screens` |
| 20 | 0855b `e6b08624` | Integrate the queue changes. Separate the edge key from 0864a’s. | `B/queue` | – |
| 21 | 0884h `876bbe79` | Take the finished deck and 0884f. Retest ramps and car spaces. | `B/vehicles`, `bodies/car_transporter`, `chassis/at_rear`, `kit`, `modular`, `parts`, `truck_frame`, `truck_space`, `test_truck_frame` | `semis`, `trailer_chassis/stands`, `trailer_frame`, `trailer_space`, `test_trailer_frame` |
| 21 | 0889d + `f058fe99` | Finish the support changes on top of 0929. Check both carrier modes. | `B/ground_drag`, `B/ops_place`, `test_tour`, `tools/ci_layout`, `tools/colour_inventory`, `tools/guide_screens` | `B/tour_sets/carried` |
| 21 | 0862c + `226045b6` | Confirm the second water round and preserve hover handling. | `B/moving_water` | `B/hover` |
| 22 | 0884i `ab1aeddb` | Refresh d and f from main. Check the small drawbars against the combined frame. | `B/vehicles`, `kit`, `parts`, `trailer_chassis/fronts`, `truck_rig` | `trailer_parts`, `trailer_space` |
| 22 | 0855a `5d622b5a` | Preserve b’s queue changes and 0918 rendering. Check web and workshop defaults. | `B/props`, `B/queue`, `core/web3d_env`, `test_web3d_workshop` | `B/render`, `PC/looks` |
| 23 | 0884n `c9c7537f` | Use g’s final heavy chassis. Verify the whole convoy. | `B/vehicles`, `assembly`, `bake`, `kit`, `parts`, `trailer_chassis/fronts` | `trailer_chassis/axles`, `trailer_frame`, `trailer_space` |
| 23 | 0838c `6726a326` | Apply the selected variant and refresh the vessel tour. | `B/tour_sets/vessel_work`, `B/vessel_work` | – |
| 24 | 0896a `7e86ea74` | Port to the current cab modules. Retest axle and crane combinations. | `cabs_first/electric`, `cabs_first/old_bonnet`, `cabs_first/town`, `kit`, `looks/base`, `parts`, `truck_frame`, `truck_space`, `test_truck_frame`, `test_vehicles_core` | – |
| 25 | 0884l `928ea5a3` | Check random trailers against the finished bodies and current truck uses. | `modular`, `spec`, `trailer_chassis/fronts`, `truck_uses` | – |
| 25 | 0888f `74262576` | Join both move lists and the current bus door kit. Repeat both clips. | – | `docs/img/panel_vehicle_moves.png`, `B/ops_vehicle_moves`, `B/ui_vehicle_moves`, `B/vehicle_moves`, `B/vehicles`, `core/places`, `core/vehicle_moves`, `bake`, `test_tour`, `tools/colour_inventory`, `tools/guide_screens` |
| 26 | 0894g `ce9ae021` | Refresh b and its paint order. Limit this landing to the three reviewed kinds. | Lists | – |
| 26 | 0884k `05466a45` | Keep both load types. Check lashing against the current trailer catalogue. | `looks/base`, `PC/motion`, `tools/colour_inventory`, `tools/guide_screens` | `trailer_frame`, `trailer_loads/plain`, `trailer_space` |
| 27 | 0894h + `b0daa894` | Take final b. Assign the pump a free order. Retest reach. | `truck_frame` | `docs/guide/100-scene/140-props.md`, `truck_space`, `test_truck_bodies_special`, `tools/truck_special_sheet` |
| 28 | 0885a `5cb1887e` | Recheck detail levels against the combined vehicles and wheels. | `B/vehicles`, `bake`, `kit`, `modular`, `truck_frame`, `test_truck_frame`, `test_vehicles_core` | `B/vehicle_pieces`, `chassis/wheel` |
| 29 | 0887d `15e67e31` | Port the older designs onto the current van slots. | `B/vehicles`, `paint`, `van_kit`, `test_slots`, `test_vehicles_core` | `vans_first/large`, `vans_first/large_old`, `vans_first/old` |
| 30 | 0887i `0a04604d` | Reconcile the classic van with all six earlier types and tests. | `B/vehicles`, `looks/base`, `modular`, `paint`, `slots`, `spec`, `vans_new/large`, `test_slots`, `test_van_frame`, `tools/ci_layout`, `tools/van_measure`, `tools/van_sheet` | `looks`, `van_frame`, `van_kit`, `vans_first/large` |
| Hold | 0836e2 `91395a21` | Hold for the design picks and completion of round two. | – | – |
| Hold | 0836e3 `2c79e5e4` | Hold for the review. Refresh van slots before the final cars. | `__init__`, `slots`, `vans_new/large` | `van_kit`, `vans_first/large` |
