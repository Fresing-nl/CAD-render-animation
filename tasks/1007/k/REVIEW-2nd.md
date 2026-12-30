# 1007k – The sea, all of it together

Second AI · 30 Dec 2026 · first reading, combined scene checks to follow.

## Do they merge?

Yes for the app. In a detached copy of main `224de922d`, take 0838d round 2 `0c3dd821c`, 0862e `1aa7a35e9`, 0890f round 2 `869d90880`, then 0864a `4a8c4a3db`. The last is already an ancestor of 0890f. No hand edit to a line of app code. Two list clashes to settle.

- `TASKS.md:878` on main. Merge 0838d. The branch still says “open – can start”, main says “round 2 built (30 Dec), waits for his look”. Keep main's 0838d row.
- `tests/data/tour_dump_0585d3.json:4934` onwards in the attempted 0890f merge. The list with the harbour stop and the list with the ship and water's edge stops both number the later stops. Keep all the stops and regenerate in their combined order (the train's settle step). For example `ship_float_on` must survive before `vessel_work`. Choosing either whole list loses coverage.

The combined tour from `tests/test_tour_split.py --write` has water_edge 57, moving_water_harbour 60, ship_float_on 164, vessel_work 165, ship_roll_on 166. This is the order in this copy. Land 0864a before 0890f as its report asks. The ancestry check alone would miss that release dependency.

## What meets on the sea

Local Blender 5.2.3 LTS (bpy, Linux CPU). Paths below start in `fresing_render/` unless they start with `tasks/` or `tests/`.

- **Simple sea, undo works.** Use `tests/test_wake_waves.py:27–42`, quarter scale at 6, 25 and 40 kn. Push undo states, undo twice and redo. The sea has 1,441 / 3,139 / 1,503 vertices. The coordinates came back byte for byte at 25 and 6, then at 25 after redo, save/open, Fit surroundings, 26 → 25. One hull strip and one wake group. Fast boat leaves at 6 kn. Simple has no 0864a skin even with the tick on (`blender/water_edge.py:73`).
- **1026p's height warning was taken up.** At this 0862e tip `core/moving_water_hulls.py:582–592` subtracts the drawn sea before lowering the interior. Keep the distinction between a river's world height and a sea offset. The thin-side exception in 0862e's report is separate.
- **The border is one decision for the entire take.** `blender/moving_water_hulls.py:402–437`, `core/moving_water_hulls.py:620–628`. Maximum half-second horizontal speed above 1.5 m/s rules out harbour water even during a long stop. Otherwise median depth up to 3 draughts or nearest dry ground within max(length, 10 m) admits it for the whole way. Vertical sinking alone never trips the speed limit. A tick, a saved ring name and a rendered bow wave are three different things.
