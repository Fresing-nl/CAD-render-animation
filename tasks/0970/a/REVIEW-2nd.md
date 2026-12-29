# 0970a – Cable lifts and mixed lifting sets · 29 Dec 2026

Second AI · Codex (GPT-6). The brief calls for GPT-6.3 Astra · High. The exact picker label and effort setting are unavailable to me.

## In short

Review in progress on main 0.2.716 (`55b7c1fea`). 0870d landed in `7c0204c1a`.
The first check is whether the load shown for the crane includes the cable as it leaves the rack.
0930b was still on the merge train at this revision.

## Faults

1. **A refused replacement loses the lift.** In the short three-cable example, set Lies behind to 4 m and put the crane at (60, −60, 0) m. Choose **Click again…** on the existing step and pick the original cable, rack, hook and quadrant. I repeated the four picks through `cable_lift.add` with that step. “Out of reach” left the step’s reference empty instead of `Lift 1` and the guide at **0 m**. The next `tidy` removes the unreferenced rows. Even failing the rack check alone cleared the reference. `blender/cable_lift.py:749–760,800–806,816–824` writes before validation and clears on failure. The picker returns CANCELLED (`ops_drawn.py:310–318`).

2. **Next cable can stop with a Python error.** Keep rows 1 and 2, free row 3, then delete Cable 1 in Motion. Use **Next cable…** on the rack itself with Cable 3 still free. `add_next` raised `AttributeError: 'NoneType' object has no attribute 'diameter'` at `blender/cable_lift.py:785`. It reads the deleted cable before checking the rows. The picker’s exception list misses this (`ops_cable_lift.py:128–139`).

3. **A green chart can cover just the hook.** In the built short example, use the AT-40 with 8 t counterweight, typed 6 m spread and no separate Lifting load. At frame 185 both slings carry Cable 1. The panel’s readout gave **“Within entered limits”** at 450 kg gross / 12,800 kg capacity (3.52%). At 215 it gave 450 / 8,620 kg (5.22%). Both used **0 kg payload** and line pull passed. The original 2.91 m spread correctly gave no chart. The step points to Lifting (`ui_cable_lift.py:53–56`), which uses the selected load (`ui_lifting.py:732,762–783`, `lifting.py:1224–1229`). `cable_lift.py:476–481` passes no cable weight. The green result cannot answer whether this lift is within limits. Actual overload remains unproved.

4. **Scaling after the first pick puts the cables through the quadrants.** Keep only row 1. Disable the drive and guide steps, multiply the machine root’s scale by 1.10, update the view layer, add row 2 from the rack and Build. No warnings. At release (frames 276 and 699), the drawn centres peaked at **5.030 and 5.000 m**. The groove floor is now 2.970 + 2.200 m high, so the centres should reach **5.230 and 5.200 m**. Blender’s evaluated meshes had 318 and 148 intersecting face pairs. `blender/cable_lift.py:331–340` and `paths_ground.py:315–319` transform centres but keep the old radii from `paths.py:299–305`.

5. **A disabled step hides a clash in the active one.** At frame 185 put a 0.5 m cube part centred at (3.755, −3.292, 6.288) m. Check hoses for that frame, depth 1 mm. Cable 1 hit it. Duplicate the lift, disable the copy and assign that cube as the copy’s rack through its rack pointer. Build again. Zero hits on the cube. Delete the copy and rebuild. The hit returned. `blender/cable_lift.py:1213–1221` collects racks from every set with that cable. `paths_ground.py:1615–1624` skips them all.
