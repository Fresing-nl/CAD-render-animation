# 0976g – Vans, cars and buses · second AI, GPT-6, 29 Dec 2026 · faults, review in progress
- **0888f** 742625760 · test_bus_moves.spec("articulated",door="plug") at origin, bend_2 at +35°, a 16 cm cube at (−8.804,−2.584,1). look_round gives no warning though a ray from door 3 hits it at 7.2 cm. Move it to (−10.0775,−1.455,1) and it warns at 9 cm beside the straight bus. vehicle_moves.py:446–464,548–557 uses one transform for both halves.
- **0888f** The actual leaves, hangers and arms stayed with their half at −35°, 0° and +35°, both swing directions and plug, eleven opening positions each (largest relative matrix change 0.00000112).
- **0903b** truck_site with sleeper, driver door, three guards and old rims, modular.model_of on toolbox at Close returns TOOL BOX PANEL with zero triangles (chassis/on_frame.py:186).
- **Fix** Measure from each door’s half (vehicle_moves) M · make a solid panel (on_frame) S.
