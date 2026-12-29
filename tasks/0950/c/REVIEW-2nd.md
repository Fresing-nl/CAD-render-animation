# Review of task 0950c – What waits to land (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults.** Keep the cable lift's step number if it lands first. Renumber two others before they ship.
Unify bus and train lettering before the second one lands. A valid train number failed after a clean merge of the file.
Of 69 public candidates, **43 need hand work against main**, 19 merged directly and 7 stopped only on lists or task notes.
I included rows asking for a look, pictures or a choice. Some are partial. I checked 26 more tips for dependencies and newer work.
The order below assumes approval. It gives no approval and no branch was queued.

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
   - 0884j + 0879b gave 512 entries but 509 positions. Both use 2329.991–993 in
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

## Old starting points

Count only app commits with `git log --no-merges PARENT --not CHILD 4f787dd94 -- fresing_render`.
0884h lacks three from 0894c including the deck corrections in `49e30c686`.
0887b2 lacks 0903c's long-van fix `065d91ff2`. 0891g lacks 41 from 0891f including
the second loader round. 0892e lacks two from 0892d (`2d38063af`, `758176e83`).
0890e1 lacks seven from 0890b. 0894g lacks `e34f45fb6` from 0894b.
By contrast 0884i contains both 0884d and 0884f tips. 0892c through f all contain the 0892b tip.

Rehearsal in progress. Per-file results and landing order follow.
