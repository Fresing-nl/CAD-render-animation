# Review of 0942a – Digging film before landing (second AI, GPT-6, 28 Dec 2026)
**Verdict — faults.** Detached merge on `714c2d86b` with 0842c `70ce0b1b4`, 0925 `df61ca6e0` including 0920 `fef69fd42`, and 0870d `0a43d3a92` (same merged app with `8d777e75d`).
- **Missed clash.** Build `cable_lift_example.set_up_test(short=True)`. Check hoses at frame 464 alone, tolerance 1 mm. A 100 mm cube part centred at (5.34247, −0.01282, 4.51767) m cuts Cable 2. Zero clashes. Move it to (5.44933, −0.01595, 4.37665) and one appears. Both give 44 intersecting mesh face pairs. Samples are 354 mm apart (`cable_lift.py:1209`, `paths_ground.py:1637–41`).
- **Sloping slot after reopening.** Save a 1.2 × 0.6 × 12 m block digging 0.2 m into a level bed on 0842c. Reopen in the merge, tick narrow slot, hold 30 m and run `test_slot_app.dig` 4 m forward, 3 m deep. At x = 2 m the wall spans 100 mm sideways instead of zero. `soil_draw.py:42–53` reuses the saved 33-node group. Zero `fr_slot` corners against 744 fresh.
- **Depth plate covers Sand.** Build `ground_cut_example.set_up_test(0.2)` with slot bottom, no prefix, Plate, sand 1.9 m over clay. Last frame, Scale at and Line at both 50%. The plate overlaps 1,281 text face corners in front view. At 50.1% for Line, zero. Equal positions leave zero shift (`ground_cut_marks.py:58–64`).
- **Merge stop.** After 0842c, 0925 conflicts at `blender/soil_draw.py:44`. Tested with three bands and seven blocks to retain both walls and wet sand.
- **Checks in progress** on Linux with Blender 5.2.3. 0879b still predates the cutoff. Both new STEP models match their generators in geometry.
- **Fix M** · Check the segments between lift samples | `blender/cable_lift.py`, `blender/paths_ground.py`
- **Fix S** · Keep both tile layouts and renew the saved group identifier | `blender/soil_draw.py`
- **Fix S** · Separate the scale and depth line when their positions coincide | `blender/ground_cut_marks.py`
