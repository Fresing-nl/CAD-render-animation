# 1002b – The digging film (second AI, Codex GPT-6, 29 Dec 2026)

**Faults.** Check both lifts before spending a night on the queue. Review in progress. Paths below start in `fresing_render/`.

## What went wrong

1. **Both cables stay on the rack. Build blames a 21 m move that did not happen.** Follow the rehearsal below with the first corner at 16 m. Build says the machine stands 21.01 and 20.82 m elsewhere. The rack step is already first. At frames 1, 85, 154, 170 and 171 the same wheel centre stayed at (2.20, 0.14, 4.255) m. The drive starts at (0, 0) as placed, settling 45 mm vertically. The second cable's lift expects straight cable out to X 30.82 m. The cable in the drive turns at X 16. `core/lift_over.py:834–844` measures the **largest difference along the cable**, and `blender/cable_lift.py:1178–1207` calls that machine displacement and drops the lift. The two distances are unsafe guides to where to start the drive.

   **Today** give the cables a long straight approach before the first turn. Check the rack and the slings in Build before pressing Start queue. A longer approach is being checked.

2. **Make passes 17 flat triangles in each format.** From the same project select the box's top row, **Show only selected > File > Model for 3D printing…** at 1 ∶ 100, **By colour group**, defaults, **Make**. Eleven pieces, one bed, one moving slide, 48.50 mm of travel and 0.20 mm clearance. No errors. Read back the STLs and plate with `core/print_files.py:178,210`. Count zero cross products of the two edges of each triangle. Both have 17 in Welded frames & structures 2. STL triangle 1756 (from zero) has X 14.37833, 12.59833, 13.15833 mm, all three at Y 4.57214, Z 1.52900. Three **different** corners on one line. Both files passed `sound`. Unlike 0950a's repeated corners, these can survive `tidy` (100–123) and `check` (242–264) never tests area. A slicer may have to repair them.

   **Today** choose **1 ∶ 150** and Make again if the smaller size suits. Seven pieces, one bed, 32.33 mm of travel, 0.20 mm clearance and zero flat triangles in all seven STLs, the plate and the gap test here.

## Rehearsal

1. Empty project, Draft imports, Z up. Use the plain `test_run_box.step` as in the Cable run example, its two tracks, Tool depth slide, both wheels and one guide. Add the two ground cables (90 and 50 mm) with **Next cable…**. Import `test_cable_rack.step` and use the example's AT-40 at (3, −11, 0) m.
2. **Beach…** Detailed, along 110, width 40, sea 60, land 50 m, slope 1 in 12, high tide, no bars, North Sea force 2. **Lift a cable over**, first two rack picks, **Next cable…**. For the timing check only, 0.5 s to each and 1 s over. Build correctly warns that this is too quick.
3. **Cable run** through (0,0), (16,0), (16,17.668), (−16,17.668), (−16,−5) m. **This part digs**, **Lift, turn, lower** at the three corners, pit off. Beach / water / beach starts at 0 / 25.8 / 77.5 m, depth set to 1.2 / 0.8 / 1.2 m. **Moves the water**, **Wet sand**. One piece over all 88.335 m, 4 s at 24 fps. **Add to animation** after the lift. Turn off **Its own camera**.
4. Three camera cuts at 0, 7.10 and 10.108 s. Two part labels and track speed captions. **Look into the ground**, depth line to the first cable, 12 m opening, Beach, Bold for film. **Cut the ground** 0–100% over 7.892–9.277 s. **Build & play** gave 266 frames. The bend and guide warnings also deserve attention. This is a compressed test, not a recommended speed.

## Where the branches meet

**The rack and the run both set the length behind the guide.** Merge 0925 (`85d00c9c9`) then 0879b (`8ac139fb6`). In `fresing_render/blender/paths_ground.py` the conflict is at the call to `lay`, but 0879b lines 335–336 *above* the conflict also replace the caller's `behind` even when the run gives no value. `cable_lift.py:418` explicitly asks for zero for a lift ahead. Taking the run side as written would substitute the project's length. Taking only main's call drops the run's end frame. For this rehearsal I kept the lift's explicit value, then the run's value, then the typed length, and kept the run's end frame. This is a merge decision, not a fault observed in a released film.
