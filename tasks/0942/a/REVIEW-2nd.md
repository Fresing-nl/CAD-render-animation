# Review of 0942a – Digging film before landing (second AI, GPT-6, 28 Dec 2026)

**Verdict — faults. Follow-up needed.** Linux, Blender 5.2.3. Main `714c2d86b` plus 0842c `70ce0b1b4`, 0925 `df61ca6e0` including 0920 `fef69fd42`, and 0870d `0a43d3a92`.

**Reopened slots lose their upright walls.** On 0842c save a Live ground bed at zero with a 1.2 × 0.6 × 12 m block digging 0.2 m. Reopen in the merge, tick narrow slot, hold 30 m and run `test_slot_app.dig` 4 m forward at 3 m depth. At x = 2 m the wall runs from y = 0.20 to 0.30 m. Fresh, both edges are at 0.30 m. Both solve to −3 m. The saved 33-node tile has zero `fr_slot` corners against 744 with 57 nodes fresh (`soil_draw.py:42,53,205` reuses group 4).
**Merge stop.** Merge 0842c then 0925 onto main. Git stops at `blender/soil_draw.py:44`. Keep 0920’s three bands, rows and wall constant together with 0842c’s seven blocks for wet sand. I tested this combination in a detached worktree.
Still checking the combined film. 0879b was last pushed before the cutoff.
**Fix** · Keep both tile layouts and renew the saved group identifier | `blender/soil_draw.py`, `tests/test_slot_app.py` | S
