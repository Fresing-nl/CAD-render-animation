# 1007k – The sea, all of it together

Second AI · 30 Dec 2026 · faults, follow-up needed. Combined scene checks in progress.

## Faults

### 1. The fourth sinking leaves a dry hole in the sea

Put down **Heavy transport ship** in Detailed Sea, Beaufort 2, no current, On the waves and automatic dip zero. At 25 fps repeat these Big ship steps four times, starting at 0, 18, 36 and 54 s. Sink to 6.293 m in 6 s, hold for 4 s, return to 0 in 6 s. Build. I got 1,776 frames, **no warnings**. At 9 s into each cycle the deck was 3.000 m below still water. Count the evaluated sea vertices in the middle 40 × 20 m in ship coordinates.

| Frame | Sea vertices | Median water above plates |
|---|---:|---:|
| 226 | 38,140 | 1.508 m |
| 676 | 38,142 | 1.430 m |
| 1,126 | 38,141 | 1.422 m |
| 1,576 | **0** | no surface |

`core/ship_flood.py:219–241` finds each crossing. `blender/ship_flood.py:26,62,277–286` keeps three, with the last ending at 1,429 in this take. At 1,576 the inactive front sends interior points to the delete node (313–329,359–362). Rebuilding the same steps cannot put back the missing water. Even one descent with several separate dips across the sill needs a count of **entries**, independent of how many steps the user added.

I reopened the saved take in another process. A CPU Cycles render from (0, −120, 135) towards the origin showed water across the middle at 1,126 and an exposed rectangular deck at 1,576.

### 2. Trimming by the stern can switch the whole flood off

Same ship, a single **Goes deeper or comes up** step, 6 s, **Bow up 3°**, **Deeper 0 m**, then 6 s tail. At frame 300 the local point (−78, 0, 3.293) on her deck is at world z = −0.794 m. Build gave no warning, no Flood modifier, no carrier and zero parts with `fr_ship_wet`. Only Horizon and Waves remained. Water went straight through the boat. For example, inside the dry forward portion at x = −30 ± 1 m, |y| < 10 m, 329 sea vertices remained near mean level, below the plates.

`core/ship_moves.py:145–162` reads corners for runoff but computes the wet mark from the centre's translation alone. `blender/ship_water.py:405–410` requires that mark to reach 2 cm before it even asks which edge is under. A 1026a sill test behind that guard would never run.

### 3. A partly flooded last frame breaks the wet band

Change only **Deeper to 0.03 m** in 2. Build now returned “could not broadcast input array from shape (26,) into shape (25,)”. It left Flood 1 in place, **zero** parts with `fr_ship_wet` and 301 frames to play. The front now exists but the steel has lost its response.

When a dry part remains at the end, `core/ship_flood.py:230–241` can return end = n+1. In `blender/ship_water.py:413–424` met = 302, so the slice [276:302] of 301 numbers has 25 places for 26 values. `blender/ship_moves.py:431–434` turns that failure into a warning. A never-reached plate should remain dry. Merely shortening the ramp would still darken the entire deck.

## Do they merge?

Yes for the app. In a detached copy of main `224de922d`, take 0838d round 2 `0c3dd821c`, 0862e `1aa7a35e9`, 0890f round 2 `869d90880`, then 0864a `4a8c4a3db`. The last is already an ancestor of 0890f. No hand edit to a line of app code. Two list clashes to settle.

- `TASKS.md:878` on main. Merge 0838d. The branch still says “open – can start”, main says “round 2 built (30 Dec), waits for his look”. Keep main's 0838d row.
- `tests/data/tour_dump_0585d3.json:4934` onwards in the attempted 0890f merge. The list with the harbour stop and the list with the ship and water's edge stops both number the later stops. Keep all the stops and regenerate in their combined order (the train's settle step). For example `ship_float_on` must survive before `vessel_work`. Choosing either whole list loses coverage.

The combined tour from `tests/test_tour_split.py --write` has water_edge 57, moving_water_harbour 60, ship_float_on 164, vessel_work 165, ship_roll_on 166. This is the order in this copy. Land 0864a before 0890f as its report asks. The ancestry check alone would miss that release dependency.

There is a separate local check on the generated steps. Running settle on the first merge reported changes in the crane curves. I ran `tools/steps_dump_0585g.py` with `--sets crane --jobs 1` on unmodified main and on the combination. Both produced 50 keys and the same digest for the barrel's vertical position, versus 48 recorded. I would not attribute that to this merge or replace the reference on this evidence.

## What meets on the sea

Local Blender 5.2.3 LTS (bpy, Linux CPU). Paths below start in `fresing_render/` unless they start with `tasks/` or `tests/`.

- **Simple sea, undo works.** Use `tests/test_wake_waves.py:27–42`, quarter scale at 6, 25 and 40 kn. Push undo states, undo twice and redo. The sea has 1,441 / 3,139 / 1,503 vertices. The coordinates came back byte for byte at 25 and 6, then at 25 after redo, save/open, Fit surroundings, 26 → 25. One hull strip and one wake group. Fast boat leaves at 6 kn. Simple has no 0864a skin even with the tick on (`blender/water_edge.py:73`).
- **1026p's height warning was taken up.** At this 0862e tip `core/moving_water_hulls.py:582–592` subtracts the drawn sea before lowering the interior. Keep the distinction between a river's world height and a sea offset. The thin-side exception in 0862e's report is separate.
- **The border is one decision for the entire take.** `blender/moving_water_hulls.py:402–437`, `core/moving_water_hulls.py:620–628`. Maximum half-second horizontal speed above 1.5 m/s rules out harbour water even during a long stop. Otherwise median depth up to 3 draughts or nearest dry ground within max(length, 10 m) admits it for the whole way. Vertical sinking alone never trips the speed limit. A tick, a saved ring name and a rendered bow wave are three different things.

- **Detailed at 25 kn.** In that same quarter-scale scene switch to Detailed, camera at (−14, −7, 11) looking at (0, 0, 1). The 60,403 sea vertices matched exactly after 25 → 35 → 25, undo twice, redo twice and reopen. Eleven objects marked for 0864a. The 200 × 128, two-sample CPU Cycles pictures at 25 before and after reopening matched at every RGB pixel.
