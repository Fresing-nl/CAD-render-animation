# Review of task 0950c – What waits to land (second AI, GPT-6, 29 Dec 2026)

**Verdict – faults.** Three steps claim the same saved number. Land one first.
The bus and trailer moves also need one joint implementation. Sending them on separate trains alone will not solve it.
The rehearsal starts at `4f787dd94`. Only this review goes to main.

## Faults

1. **The app cannot load the combined step list.** In `fresing_render/blender/steps/`,
   0870d `cable_lift.py:61`, 0897b `truck_crane.py:59` and 0898c `jet.py:86` all take **22**.
   Include 0870d and 0897b, even if you keep one side of the conflicting lists.
   `from fresing_render.blender import steps` raised `ValueError: step kind number 22 is taken by 'CABLE_LIFT'`
   at `steps/__init__.py:138`. The train also stopped on `tests/data/compat/fields.json`.
   Keep the first landed number. Reserve 23 and 24 for 0898b (`carry.py:97–99`).
   Give the other two the next free numbers in landing order and record the fields and step dump again.
2. **Two different versions of the same moves panel.** Merge 0884j and then 0888f.
   Both supply `core/vehicle_moves.py` and the three Blender files `[ops_|ui_]vehicle_moves.py`.
   The commands in `ops_vehicle_moves.py` are different (`moves_step` and `vehicle_move_step`).
   Taking either file whole drops commands. Keep both sets of actions in one panel and repeat both clips.

## Old starting points

Count only app commits with `git log --no-merges PARENT --not CHILD 4f787dd94 -- fresing_render`.
0884h lacks three from 0894c including the deck corrections in `49e30c686`.
0887b2 lacks 0903c's long-van fix `065d91ff2`. 0891g lacks 41 from 0891f including
the second loader round. 0892e lacks two from 0892d (`2d38063af`, `758176e83`).
0890e1 lacks seven from 0890b. 0894g lacks `e34f45fb6` from 0894b.
By contrast 0884i contains both 0884d and 0884f tips. 0892c through f all contain the 0892b tip.

Rehearsal in progress. Per-file results and landing order follow.
