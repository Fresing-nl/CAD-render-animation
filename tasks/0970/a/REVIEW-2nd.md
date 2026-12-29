# 0970a – Cable lifts and mixed lifting sets · 29 Dec 2026

Second AI · Codex (GPT-6). The brief specifies GPT-6.3 Astra · High. I cannot verify the picker name or runtime effort setting. High was appropriate for comparing the load figures and measuring the drawn film.

## In short

**Faults – follow-up needed.** A refused replacement can lose a three-cable lift.
- The chart can show green with only the hook block counted. The cable load remains unchecked.
- Scaling the machine left two cables 200 mm too low. A disabled step hid a clash.
- 0870d reviewed on main 0.2.716 (`55b7c1fea`, merge `7c0204c1a`). 85 focused tests passed.
- 0930b is still on the 0.2.717 train at `9eceb6ddc`. Its review waits for main.

## Faults

Start each case with `cable_lift_example.set_up_test(short=True)` as in `tests/test_cable_lift_app.py:30–50`. I used Blender 5.2.3 on Linux through Python. Paths below are under `fresing_render/blender/` unless stated.

1. **A refused replacement loses the lift.** Set Lies behind to 4 m and put the crane at (60, −60, 0) m. Choose **Click again…** on the existing step and pick the original cable, rack, hook and quadrant. I passed those picks to `cable_lift.add` with that step. “Out of reach” left the step’s reference empty and the guide at **0 m**. Even failing the rack check alone cleared the reference. Running `tidy` then removed all three rows. `cable_lift.py:749–760,800–824` writes before validation and clears on failure. The picker returns CANCELLED (`ops_drawn.py:310–318`).

2. **Next cable can stop with a Python error.** Remove row 3 from the step, then delete Cable 1 in Motion. Use **Next cable…** on RACK FRAME at (2.6, −5.1, 1) m. `add_next` raised `AttributeError: 'NoneType' object has no attribute 'diameter'` at `cable_lift.py:785`. It reads the deleted cable before checking the rows. The picker misses this exception (`ops_cable_lift.py:106–120`).

3. **A green chart can cover just the hook.** Build with the AT-40. In Lifting use 8 t counterweight, typed 6 m spread and no separate load. At frame 185 both slings carry Cable 1. The panel’s readout gave **“Within entered limits”** at 450 kg gross / 12,800 kg capacity (3.52%). At 215 it gave 450 / 8,620 kg (5.22%). Both used **0 kg payload** and line pull passed. The grip and single sling also gave 0 kg at 185. The original 2.91 m spread correctly gave no chart. The step points to Lifting (`ui_cable_lift.py:53–54`), which uses the selected load (`ui_lifting.py:732,762–783`, `lifting.py:1224–1229`). `cable_lift.py:476–481` passes no cable weight. The green result cannot answer whether this lift is within limits.

4. **Scaling after the first pick puts the cables through the quadrants.** Keep only row 1. Disable the drive and guide steps, multiply the machine root’s scale by 1.10, update the view layer, add row 2 and Build. No warnings. At release (frames 276 and 699), the drawn centres peaked at **5.030 and 5.000 m**. The groove floor is now 2.970 + 2.200 m high, so the centres should reach **5.230 and 5.200 m**. Blender’s evaluated meshes had 318 and 148 intersecting face pairs. `cable_lift.py:331–340` and `paths_ground.py:315–319` transform centres but keep the old radii from `paths.py:299–305`.

5. **A disabled step hides a clash in the active one.** At frame 185 put a 0.5 m cube part centred at (3.755, −3.292, 6.288) m. Run Check hoses for that frame, depth 1 mm. Cable 1 hit it. Duplicate the lift, disable the copy and assign that cube as the copy’s rack through its rack pointer. Build again. Zero hits on the cube. Delete the copy and rebuild. The hit returned. `cable_lift.py:1213–1221` collects racks from every set with that cable. `paths_ground.py:1615–1624` skips them all.

6. **Two steps take the same physical cable.** Keep row 1, disable the drive and guide steps. Add a second lift picking the same 120 mm CAD cable, this time for quadrant 3. Both steps and Build gave no warning. At frame 1 the two drawn centre lines coincided along nearly 6 m of rack (Y −4.10, Z 1.06 m), with two end caps 342 mm apart. Both lifts ran. `cable_lift.py:193–202` compares destination names. The check for a repeated rack part at lines 778–780 runs within one list only.

## Smaller points

7. **Next cable takes a reserved quadrant.** Keep row 1, duplicate the step and use Click again to give the copy Cable 2. Go back to the first step and click rack cable 3 with Next cable. It chose **Cable 2**, leaving the copy in error and Cable 3 free. `cable_lift.py:645–658` only subtracts the current list.

8. **Reordering leaves the wrong times on screen.** Move row 1 down once. The lift now needs 33.7 s, but the duration and the following drive’s start stayed at 34.2 s. `ops_cable_lift.py:167–170` marks the film changed and misses the retiming that removal does. The first and last rows set the trip home (`core/lift_over.py:420–422`).

## Checks against 0870d

- Three cables with the KB-100 built without warnings. Sampled sling tops were within 0.001 mm of the hook. The largest handover change measured by `test_check` was 1.8 mm. The tour stop, guide and the owner’s recorded clip approval are present. The rack STEP copies match the generic example. I saw no private equipment in the changes or guide pictures.
- After cable 1, I moved the root 0.35 m in X, scaled it by 1.02 and used extra copies of the example wheel for eight lanes. All eight released, the last at frame 2012. The crowded layout produced crossing and two-layer warnings. At frame 185 of the three-cable film, undo and redo of a removal gave 2 → 3 → 2 rows.
- Updating after the first pick with the larger wheels and longer guide from `tests/test_paths_ground.py:383–399` kept the lift. I added cable 2, built with a grip, saved, reopened and built again. Cable 1’s drawn centre line at frame 185 matched exactly. One sling also built without warnings.
- All 85 tests in `test_cable_lift_app.py`, `test_lift_over.py` and `test_cable_lift_independent.py` passed, including moving the drive before the lift, copying and deleting steps, Stop and reopening.

## What I could not check

- 0930b on main. The train recorded a rerun in `f15bb6c5b`. Earlier review findings are excluded.
- Actual cable forces or overload. The step supplies no suspended mass or sling or grip ratings. I checked the figures passed to the panel.
- A full deck-crane clash sweep, a user-made crane, Windows, GPU, mouse clicks and private clips. The clash comparison used the hose check at one frame.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Keep the old lift and guide settings until the new picks succeed | cable_lift.py, ops_cable_lift.py | S |
| Check for missing cables before testing rack space | cable_lift.py | S |
| Mark cable load and gear as unchecked beside the chart and line pull | ui_cable_lift.py, ui_lifting.py, lifting.py, guide 060-cables.md | M |
| Recalculate scaled groove radii or request new picks | cable_lift.py, paths_ground.py, paths.py | M |
| Exclude only the rack used in this build | cable_lift.py, paths_ground.py | S |
| Reserve both rack parts and quadrants across enabled steps | cable_lift.py | M |
| Retime the lift and following steps on reorder | ops_cable_lift.py | S |
