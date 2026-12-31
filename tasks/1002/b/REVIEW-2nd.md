# 1002b – The digging film (second AI, Codex GPT-6, 29 Dec 2026)

**Five findings. Follow-up needed.** Keep **Check hoses** on, check both lifts and switch off track speed captions before spending a night on the queue. The full film resumed correctly. Preview the return shot with a fixed cut. Code paths below start in `fresing_render/`.

## What went wrong

1. **Unticking “Check hoses” hides the only clash in a job with no hoses.** Second recipe, **6 Animation > Clash check**, default depth 0.5 mm. Check all 314 frames. One clash, Cable 2 against DIGGING ARM at frame 123, 20.48 mm. Checked frame 123 again on its own with the tick and got the same row. Untick it and repeat. Zero rows. `blender/props.py:5212–5216` names only Hoses and drag chains. `docs/guide/110-animation/140-clash.md:75–88` expressly excludes Cables and paths. Yet `blender/paths_ground.py:1692–1701` uses that tick for ground cables too. The guide can lead a user to turn off a check they need.

   **Today** leave **Check hoses** on and press **Check for clashes** again. Read Build's cable-against-cable warnings separately.

2. **Both lifts are skipped. Build blames a 21 m move that did not happen.** Follow the rehearsal below with the first corner at 16 m. Build says the machine stands 21.01 and 20.82 m elsewhere. The rack step is already first. At frames 1, 85, 154, 170 and 171 the same wheel centre stayed at (2.20, 0.14, 4.255) m. The drive starts at (0, 0) as placed, settling 45 mm vertically. The second cable's lift expects straight cable out to X 30.82 m. The cable in the drive turns at X 16. `core/lift_over.py:834–844` measures the **largest difference along the cable**, and `blender/cable_lift.py:1178–1207` calls that machine displacement and drops the lift. Moving the start by the reported distance would put it in the wrong place.

   **Today** start on level ground with a straight run beyond both pickups and match the resting height to the drive. The second recipe below got both lifts moving, with warnings.

3. **The opening stays on the previous leg.** Build the second recipe with **Along > The machine's way**, **Opening > Goes along**. At frame 277 the opening reaches the tool. At 304 the point it follows is (−28, 9.55) m. Read the opening's two ends on the evaluated cut line. They are (−9.50, 39.82) and (−21.50, 39.97) m. The 12 m opening is over 30 m away. The print still has a hole in the background and no layers beside the tool. No warning. `blender/ground_cut.py:311–338` passes the whole trip to `core/ground_cut.py:131–165`. It treats a change of direction past a right angle as going back over the same ground. Only 113.91 m of path survived here.

   **Today** for the return shot use **More > Along > A line**, from (−28, 15) to (−28, 3) m, 12 m long, Ahead 0, **Seen from > Right**, **In front > Taken away**. This stays in place and the tool passes it in frames 300–308.

4. **The captions show two forward speeds and a digging depth during a turn with the tool up.** In the second recipe tick **Track speeds in the caption**. At frame 203 the box is at (44, 0), turning from 0.53 to 0.96 radians in one frame, depth zero. The run's speeds at that row are −49.7 and +49.7 m/min. The caption supplied to the encoder for frames 195–218 reads “Left track 3.0 m/min · right track 3.0 m/min · slot 0.2 m deep”. `blender/cable_run.py:1277–1286` samples the middle of each film second and uses that for the entire second. A brief turn can vanish from the explanation.

   **Even at the sample itself, the two clocks disagree.** Frames 219–242 say +1.1 and +1.1. The sample, frame 231, is turning at (44, 40). At run second 1739.41 the speed table has already finished that turn (1738.66). The drive began it at 1738.50. Compare `core/cable_run.py:1877–1899` with `blender/cable_run.py:1014–1023,1281–1284`. Slowing the view does not solve it. In the film planner with only metres 80–88 over 10 s, sample 133 of that piece still gives +3 and +3 as heading changes from 2.5805 to 2.5981 radians in place.

   **Today** untick **Track speeds in the caption** on runs with turns. Use a step label for the turn.

5. **Make passes 17 flat triangles in each format.** In the first recipe select the box's top row, **Show only selected > File > Model for 3D printing…** at 1 ∶ 100, **By colour group**, defaults, **Make**. Eleven pieces, one bed, one moving slide, 48.50 mm of travel and 0.20 mm clearance. No errors. Read back the STLs and plate with `core/print_files.py:178,210`. Count zero cross products of the two edges of each triangle. Both have 17 in Welded frames & structures 2. STL triangle 1756 (from zero) has X 14.37833, 12.59833, 13.15833 mm, all three at Y 4.57214, Z 1.52900. Three **different** corners on one line. Both files passed `sound`. Unlike 0950a's repeated corners, these can survive `tidy` (100–123) and `check` (242–264) never tests area. At the same scale **By sub-assembly** still leaves nine in BODY in each format. A slicer may have to repair them.

   **Today** choose **1 ∶ 150** and Make again if the smaller size suits. Seven pieces, one bed, 32.33 mm of travel, 0.20 mm clearance and zero flat triangles in all seven STLs, the plate and the gap test here.

## Rehearsal

1. Empty project, Draft imports, Z up. Use the plain `test_run_box.step` as in the Cable run example, its two tracks, Tool depth slide, both wheels and one guide. Slide limits 0 to 4.85 m, down. Add the two ground cables (90 and 50 mm) with **Next cable…**. Set **Lies behind** to 25 m. Import `test_cable_rack.step` and use the example's AT-40 at (3, −11, 0) m.
2. **Beach…** Detailed, along 110, width 40, sea 60, land 50 m, slope 1 in 12, high tide, no bars, North Sea force 2. **Lift a cable over**, first two rack picks at X 3.5 m, Y −4.1 and −4.6 m, first wheel DISC 90, **Next cable…**. For the rehearsal, 0.5 s to each and 1 s over, two slings, no end hold. Build correctly warns that this is too quick.
3. **Cable run** through (0,0), (16,0), (16,17.668), (−16,17.668), (−16,−5) m. **This part digs**, **Lift, turn, lower** at the three corners, pit off. Beach / water / beach starts at 0 / 25.8 / 77.5 m, depth set to 1.2 / 0.8 / 1.2 m. **Moves the water**, **Wet sand**. One piece over all 88.335 m, 4 s at 24 fps. **Add to animation** after the lift. Turn off **Its own camera**.
4. Three 28 mm camera cuts at 0, 7.10 and 10.108 s. From (13,−17,9), (7,6,52), (−35,8,3) m towards (0,−2,3), (1,8,0), (−16,8,0) respectively. Two part labels and track speed captions. **Look into the ground**, depth line to the first cable, 12 m opening, Beach, Bold for film. **Cut the ground** 0–100% over 7.892–9.277 s. **Build & play** gave 266 frames. The bend and guide warnings also deserve attention. These speeds are for testing only.

### Second recipe, same project

Extending the straight start to 44 m still left a reported 44 cm error. With the longer route below and pad margin 23 m, slope 10 m it was down to 8 cm. Here is the combination that ran.

- Drive (0,0), (44,0), (44,40), (−28,40), (−28,−5) m, the same three spot turns, 201 m in 6 s. **More > Pad margin** 30 m, **Pad slope** 8 m. Lower the box 45 mm. Under **Cables and paths** set **Up before** 10 m. **Read again** gives beach / water / beach at 0 / 62 / 170 m. Keep the three depths.
- Overhead camera at (11,19,88) m, last camera at (−47,10,3) m starting at 11.55 s. Keep the camera angles. Open the ground at 10.95 s over 0.72 s. Build gives 314 frames, lifts through frames 85 and 154, drive from 171. The two cables still finish the lifts 278 and 193 mm off the intended line and bend too tightly. Allow more time and check the result before showing it.

## What I checked in that project

- Saved the Build and opened it again. At frame 85 the first cable reaches Z 6.00 m over its wheel, the second is still waiting. At 154 both are there. At 189 both centre lines have reached below ground by 1.16 and 1.18 m.
- Water level −1.10 m. At frame 255 the bottom under the box is −3.33 m, tool depth 0.80 m. The two cables reach −4.01 and −4.03 m. At 304 the ground is back at zero and depth is 1.20 m. The cameras change from the rack to overhead to the return. The opening measures 0 at frame 256, 9.62 m at 276 and 12 m at 304. Both label anchors are in shot at 304.
- **Check for clashes** took 324.65 s including 11,836 checks between pictures. Frame 123 is a cable against a part. Frame 280 is a cable against a cable, reported by Build.
- For a dimension on the cut face, clear **Depth line to**, set **Words** to “Slot” and use the slot bottom. Checked nine frames from 276 to 314, all with the dimension line in the mesh. This measures the hole. Leave it out if the client needs depth to the cable. See 0933a for the earlier depth-line report.
- **Do not present this as a clean lay.** Build also warns about the bend at 239, cables crossing at 280 and the cable up to 25 cm above the bottom at 297. These are warnings on a deliberately hard route.
- Repeated the 1 ∶ 150 export after these changes. Same travel and clearance. Read all seven STLs and all nine objects in the two 3MFs. No flat triangles this time either.
- The water check had one moving patch and 17 parts. It produced water at 171, 220, 256, 292, 304 and 314. The greatest drop in live ground sampled along the route was 0 at 171 and 1.24 m at 304.
- **Render image**, frame 304, Flyer A5 landscape, 300 dpi setting, Draft. Read the resulting 1240 × 874 PNGs. Both labels, waves and a wet shore are visible. **Seen from > Right** alone moved the distant opening. The fixed line above with “Slot” put the cut, scale and named layers beside the tool. At A5 this is about 150 dpi because Draft halves the dimensions.
- **7 Render queue > Animation**, Draft MP4, saved before starting. **Stop after this frame**, **Render again**, **Start queue** with no edits. Checked saved PNGs by modification time and SHA-256 before and after. On the first recipe stopped at 133, finished 134, resumed at 135, retained 134/134. Decoded 266 H.264 frames at 24 fps, 11.083 s. The two missing lifts did not prevent a finished MP4.
- **Second recipe, both lifts.** Stop pressed at 157, job stopped after 158, same film settings on restart. The worker began at 159. All 158/158 earlier files kept their times and hashes. The job finished in 44 min 32 s including both starts, stop and labels. Decoded the entire H.264 MP4, 314 frames, 24 fps, 13.083 s. Checked the pictures either side of the stop and sampled each camera in the MP4 and the saved frames.
- **Framing for a client film.** I kept the old camera angles when I extended the drive. The box leaves the picture at the first corner and is still out of shot when the return camera takes over. Aim the overhead view again and cut later to the close view. This was my setup.
- The two whole queue runs use the scale switch from `tests/queue_small.py` on Very small, giving 48 × 28 and 96 × 54. This checks the queue and continuity. Labels can cover the picture at these test sizes. I checked the full caption text in the encoder input.
- **Return shot at the app's Very small size**, without test scaling. Same project with the fixed line, slot bottom and speed captions off. **From – to** 12.4583–12.8333 s. Decoded all nine frames (300–308) at 480 × 270. Checked 300, 304 and 308. Both part labels follow the box, the layers stay beside the tool and the slot figure is visible at 308.

## How long it took

Seconds on four Linux CPU cores with other checks running. One run at each size. Start with the 201 m project at the 23 m pad setting, before correcting the lifts. Both lifts were skipped in these timings. From 472 imported parts, add static linked copies of the same 170-vertex rack part to reach the counts below. Counts from `build.iter_parts`. Draft, 314 frames, first five actually rendered with Cycles. The queue test scale was 48 × 28 to measure preparation and part count. Use **Time test** at delivery size on the intended PC before promising a date.

| Parts | Build | Start of Build through first PNG | First picture alone | One more picture |
| ---: | ---: | ---: | ---: | ---: |
| 3,000 | 124.46 | 229.89 | 6.43 | 4.67 |
| 10,000 | 373.85 | 704.69 | 12.90 | 8.42 |

Timed `animation.bake` inside `queue._setup_animation`. The total includes preparing live ground and water, checking the film settings, rendering and saving. Excludes opening the project. Last column is the median of pictures 2–5. Shared load varied. These are elapsed times for the rehearsal only.

## Where the branches meet

Throw-away copy only, starting at `a497b68e7`, in the order in 1002b.

**The rack and the run both set the length behind the guide.** Merge 0925 (`85d00c9c9`) then 0879b (`8ac139fb6`). In `fresing_render/blender/paths_ground.py` the conflict is at the call to `lay`, but 0879b lines 335–336 *above* the conflict also replace the caller's `behind` even when the run gives no value. `cable_lift.py:418` explicitly asks for zero for a lift ahead. Taking the run side as written would substitute the project's length. Taking only main's call drops the run's end frame. For this rehearsal I kept the lift's explicit value, then the run's value, then the typed length, and kept the run's end frame. This was a local merge decision.

The remaining conflicts in this local copy were settled as follows.

- 0925 and 0855a (`3a21e4663`) – kept the current task table at `TASKS.md` conflicts. For 0855a combined the guide questions and kept both the new stop and the renumbering in the tour dump.
- 0879b – also took the tracked direction in `blender/soil.py`. Kept the landed slot version in `blender/tour_sets/slot.py`, `core/functions/motion.py`, `pccheck/heavy.py` and `pccheck/lines/motion.py`, with the new cable run line. Kept the newer slot and cloud work in the 0920 brief and layout and `tests/test_soil_look.py`. Combined the additions in `docs/SEARCH-WORDS.md` and under `tests/data/` in `compat/fields.json`, guide questions, functions, PC check and tour dumps and tour set seconds. Kept main's `tools/ci_layout_times.json` and `ci_times.json`.
- 0862c (`e264218b3`) – kept the search words including Cable run. 0985 (`f354deb69`) – kept both reports in the 0982 brief and took 0985's `tests/data/steps_0585g/dump.json.gz`. 0825b (`5859fe575`) and 0971 (`4b97b7dc8`) merged cleanly. The written test lists were not regenerated or certified.

## What I could not check

- I followed the guide with the app's controls and underlying actions run from Python in Blender 5.2.3 on Linux. No mouse or Windows check. Only the app’s plain examples, using their setup helpers for picks. No graphics card, physical printer, slicer or overnight production render.
- 1002b asks for GPT-6.3 Astra · High. This session identifies itself as Codex based on GPT-6. The picker name and actual effort are not exposed. High fits this review given the measurements needed to catch plausible wrong answers.

## Fix rows

| Title | Files | Size |
| --- | --- | --- |
| Say that Check hoses includes ground cables and what Build checks separately | `blender/props.py`, `blender/ui_clash.py`, guide pages 060-cables and 140-clash | Small |
| Say where the cable stops matching and distinguish a moved start from a bend or change of height | `core/lift_over.py`, `blender/cable_lift.py` | Small |
| Follow all legs past a spot turn and check the tool is inside the travelling opening | `core/ground_cut.py`, `blender/ground_cut.py` | Medium |
| Use the built drive's time for the tracks and change or hide the figures through a turn or lift | `blender/cable_run.py`, `core/run_film.py` | Medium |
| Check triangle area after writing each format and repair or flag the affected piece | `core/print_files.py` | Small |
