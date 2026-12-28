# Review of 0942c – The guide against the app (second AI, GPT-6, 28 Dec 2026)

**Verdict** — Faults. A follow-up is needed.
Restore can discard edits in a project that has never been saved. Save it before restoring.
The guide’s line-pull calculation can give a different warning colour from the plan.

## Findings, worst first

Paths below start in `docs/guide/` and `fresing_render/`. Checked main `a54485115` (0.2.707).

1. **Restore promises a copy it never makes.** `020-start-here.md:931–936`, `blender/ops_backups.py:115–122`. In a new, never-saved project make backup A, add a cube, then Restore A before the next backup. The confirmation says the current work will be kept. In Blender 5.2.3 the operator finished, the cube was gone and only A and its recovered copy existed. A spy on `write_copy` counted zero calls. `blender/backups.py:496–513` saves the current state only if there is a project path. Cover the new edit in `test_restore_of_unsaved_work_opens_a_recovered_file` and keep it or stop the restore.

2. **Two winches change the C10 calculation.** `130-lifting.md:689–702` gives one fall count throughout. Try 320 t gross on the AT-500’s 52 falls. Using 52 for N and S and the printed K of 1.02 gives 9.95 t per line, 79.6% of 12.5 t (amber). `core/lifting.hoist_line_pull(320000, 52, 12500, k=1.0204, ropes=2)` gave 7.99 t, 63.9% (green). Use **26 per rope** for efficiency and **52 total** for the divisor (`core/lifting.py:1128–1136`, `data/lifting/AT-500/AT-500.json:3116,3130,3154,3228`). All twelve files use 1.0204. On 14 falls it reproduces the guide’s 86.2%, whereas 1.02 gives 86.5%. These are sample inputs for C10 alone.

3. **A listed crane may be impossible to place.** `160-lifting-equipment.md:4–10` offers GLB, OBJ and FBX alongside STEP. Put the sample AT-40 JSON beside `data/test_mesh_crane.glb` named `AT-40.glb`. The library returned a valid item with no problems. Place returned “AT-40: no STEP model next to its file”. `core/lifting_library.py:65,547` finds all four formats, but `blender/ops_lifting.py:298–300` requires STEP or STP. Say which files work for placement.

4. **Pick the deck crane first.** `130-lifting.md:752–754` says Place, then pick. With an empty pick, `bpy.ops.fresing.lifting_place()` returned CANCELLED and “Pick a crane first”. Both click and execute check the pick immediately (`blender/ops_lifting.py:287–293,303–306,317–320`). Use the order at lines 30–38. The button below the list reads **Place [name]…** (`blender/ui_lifting.py:389`).

Review in progress. Checking the other chapters and gathering fix rows.
