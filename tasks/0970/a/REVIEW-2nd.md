# 0970a – Cable lifts and mixed lifting sets · 29 Dec 2026

Second AI · Codex (GPT-6). The brief calls for GPT-6.3 Astra · High. The exact picker label and effort setting are unavailable to me.

## In short

Review in progress on main 0.2.716 (`55b7c1fea`). 0870d landed in `7c0204c1a`.
The first check is whether the load shown for the crane includes the cable as it leaves the rack.
0930b was still on the merge train at this revision.

## Faults

1. **A refused replacement loses the lift.** In the short three-cable example, set Lies behind to 4 m and put the crane at (60, −60, 0) m. Choose **Click again…** on the existing step and pick the original cable, rack, hook and quadrant. I repeated the four picks through `cable_lift.add` with that step. “Out of reach” left the step’s reference empty instead of `Lift 1` and the guide at **0 m**. The next `tidy` removes the unreferenced rows. Even failing the rack check alone cleared the reference. `blender/cable_lift.py:749–760,800–806,816–824` writes before validation and clears on failure. The picker returns CANCELLED (`ops_drawn.py:310–318`).
