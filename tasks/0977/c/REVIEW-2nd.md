# 0977c – Joints and motions (second AI, GPT-6, 29 Dec 2026) · Faults need follow-up
Main `fcd5adbc8`, Linux bpy 5.2.3. High effort appropriate for geometry.
- **Short stroke without warning.** In `tests/test_cylinders.py` use arm and make on test_cylinder_a, Drive, then limit Luff to ±3°. Film 0–570 mm linear over 2 s at 25 fps. Actual stroke 85.491 mm at frame 1, 274.246 at both 26 and 51. Build and step check say nothing. `blender/steps/cylinder.py:45–56` checks the rated stroke before clipping the angle. With the original arm and 4 m rated stroke instead, asking for 4 m silently gives 2.861 m at full reach (`core/cylinders.py:144–154`).
- **Control.** Original ends match the cosine rule at 1,092.793 and 1,662.792 mm, +5.7124° and −12.5309°.
- **Still checking** stacked motion, speed and impossible loops. No Windows run.
- **Fix rows** · M report achievable cylinder travel in Build and step check (`blender/steps/cylinder.py`, `blender/clamps.py`).
