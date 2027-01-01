# Review of task 0803b – Loads swing on the lifting plan’s cranes (second AI, GPT-6, 28 Dec 2026)

**Verdict:** faults – a follow-up task is needed

## Faults (most serious first)

Changing only **Load swings** can hide or create a red **Load above the ground** warning. I reproduced both cases at `d342a91c9` and `fb3d50be7` with Blender 5.2.3 on Linux.

1. **Active winch at sea hides a warning.** `fresing_render/blender/lifting_rig.py:1317` takes the swing off the hook frame but keeps the film’s extra rope. `winch_sea.py:490` (line 470 when merged) calculates that length differently for None and Lively.
   - In `sea_winch_scenes.on_deck()`, set the pedestal crane’s hoist to 1,400 mm and its winch to Active. Hang a 1 m cube weighing 0.5 t on 2 m slings. In a 6 s film at 25 fps, slew to 25° from 0.8 to 2.8 s. Put a level plate at z = 0.326 m under the box at frame 24.
   - Rebuild with None → Lively → None. The plan measured **11.6 → 9.0 → 11.6 mm** into the plate. The warning vanished and returned at the 10 mm threshold. With the winch off, the two heights agreed within 0.003 mm.

2. **Another crane’s swing creates a warning.** `fresing_render/blender/lifting_rig.py:1438–1455` straightens the load being checked, then line 1407 casts rays against the other load where the film shows it.
   - Start with `swing_scenes.mobile()`. Hang a separate 0.6 × 0.6 × 1 m box from a second AT-40, centred at (−5.6, 8.6) m with its bottom at 3.40 m. At frame 202, force a fresh ground check on this box.
   - Change only the first crane from None to Lively and rebuild. **100 mm clear** became **27 mm inside** the first box. The plan should measure both loads hanging still.

## Smaller points

- The fixed-hook exception and the tie-break for equally bad moments go beyond the brief. Both have tests.
- I found no private material in the changes or the sample panel picture.

## Done when, line by line

1. **Met.** Equipment has the row and tooltip. Placing or setting up a crane gives Calm. The test at `tests/test_lifting_swing.py:60` sets None manually. I also opened an AT-40 saved with the previous release. It stayed None beside a new Calm KB-20.
2. **Partly met.** Panel and sheet use the requested sentence. The single-crane land readings matched across all 526 frames, including those skipped by the test at line 147. The two cases above break the general promise.
3. **Partly met.** The live ground row corrects the selected load’s lean. Both faults affect this row.
4. **Met.** The five rigging cases passed, including wraps, the modelled spreader and hook links.
5. **Met.** The lift box explains why a shared load hangs straight. The beam moved identically through 201 frames with None, Calm and Lively.
6. **Met.** GitHub run 52336014221 passed after the first run failed. The change note, report and queue entry are in `dccb47caa`, `1db3473b6` and `de43e5905`.

## What I could not check (and why)

Across the five changed test files, 117 tests passed. Two undo tests skipped because only the Python module matched Blender 5.2.3. I could not check the Windows interface or GPU playback on this Linux machine.
