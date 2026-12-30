# 1011a – The digging film together · 30 Dec 2026

**No. Faults need follow-up before the owner uses this film.**  
0925 first through the train, then 1006c once 0925 lands.  
0879b needs the clean single commit on that base, checks and fixes below.  
Then 1006g, then 1006h. Each needs its own clean commit and fresh green full run.  
Keep the old tips off main. The new 1006g passed the local clash checks.

## Findings

1. **Landing either speed branch as it stands brings back the history 0949 excludes.** Run
   `git merge-base --is-ancestor 8ac139fb6 5066eeeef` and repeat with `8a63eda12`. Both return 0. So does the new 1006g tip `3d2109563`.
   `git log --oneline 979f138ee..8ac139fb6 -- '*.step'` includes `cb27f2a88` before the replacement in `713e020e6`.
   See `tasks/0949-examples-are-plain-things.md`, general rule 3. Even after 0879b lands as one clean commit,
   merging that new main into either existing branch still leaves the earlier files reachable by the public release.
   Check the outgoing history of **both** descendants before queueing. The current example is the plain one. The lead has since confirmed this and held both in `tasks/answers/2026-12-30.md` under 1006g and 1006h.

2. **The whole video can keep a depth from a piece that ended.** In the rehearsal change only the second piece's From to 90 m. No warning. The first shot ends at frame 595. The next starts at 653. The run inserts 57 travel frames (596–652), even though **From** and **To** say the intervening way is not shown. In the first twelve of those frames the last shot's depth is still on screen. At 607 the caption says **1.1 m** and the drive is already at 75.24 m, lowering to **2.03 m**. The client sees both a fast move and an old number. This happens even with a correct last sample in a shot.

   Measured in the film and MP4 planners, without rendering this variant. `blender/cable_run.py:139–142,1265–1287` ends the label at 24.79167 s. Pass `video.captions_of` to `core/brand.plan` for the whole 1,497 frames. `core/brand.py:325–348` stretches it to 1.5 s, frames 572–607. `core/run_film.py:261–292` marks the intervening rows −1. `blender/queue.py:3154–3197,3225–3254` renders the whole range and uses those captions. A **From – to** check beginning at frame 596 drops that same label as expired (`blender/video.py:278–281`). A proof of that piece can therefore look clean. Use adjoining pieces or queue the pieces individually.

3. **Both loose ends hang in the air in the final pit.** Use the rehearsal below, leave depth from the tool, play past the guide lifting and stop at 1325 or 1440. At frame 1440 the guide is clear. The lowest vertex on each free end ring is at −0.729 m. The 8 × 3 m pit is 2.20 m deep. The undug surface at those vertices minus 2.20 m gives −0.881 and −0.880 m, also −0.880 m from the live soil under both centres. **About 151 mm of air remains under both ends.** Both project near the middle of the final shot. The earlier warning at 362 gives no reason to check here. The owner can show the pit from above or cut before the release.

   Repeated on the first save and checked the same end centres on the edited saves. The end already has that height at 1247, when the cable runs out. Check `blender/cable_run.py:1133–1165` and `core/land_lay.py:1094–1101,1243–1249`. The stop repeats station 315.4485 as the tool comes up. Taking the **last** depth at that station and limiting the rise to 0.3 m/m leaves only 1.253 m of target depth at release (probe `on_the_bottom` with 1.1 m input at index 1246). The deeper mouth wins and its depth is held. Let the loose ends settle to the already dug pit floor, independent of the later lift at the same station. Check the actual end rings after the guide clears.

4. **Changing a 10 s shot trims the requested view. The message gives the wrong reason.** Set piece two's From to 60 m, leaving piece one at 0–65. In the bottom information row, “the second one starts at 65 m, where the first one ends”. Its field still reads 60. The film planner actually starts that camera at 65.002 m and fits the rest into 10 s. `core/run_film.py:112–139` prints the previous end and trims to that value. `blender/ui_cable_run.py:173–190` shows it as information. Change piece one's To to 60 as well to get the intended camera from 60 m.

## What appears first

- Before marking the spot turn the panel finds an 8.3 m bend at 44 m requiring 64.1 m. **Round it** and **Lift, turn, lower** are beside the error. With the turn marked the tick **Everything goes through** concerns the route. Two notes below still flag the tool going down at 3 and 4 m. See `blender/ui_cable_run.py:93–117,173–190`.
- Give the inland section zero depth. The panel says there is no pit, the tool is up and to give that section a depth. Set the second piece to 145–145 m. It says it has no length and will be left out. A 65 m start clears the overlap message.
- The tick stays separate from the Build notes. Both first Builds returned the same 15 warnings. The first says Cable 1 misses its path over the quadrant by 177 mm at 34.7 m. It suggests lifting higher, holding farther apart, adding length or time. Cable 2 misses by 195 mm. Other notes include both slings losing contact, tight bends, and the cables up to 0.21 m above the floor at frame 362. The guide bend warnings give actual and minimum radii at 365 without a remedy. Neither lift was skipped. Treat this as a test of a warning case, not approval of a lift.

## Snapshot

Fetched main `979f138ee`. Only 0925 queued here, at `274e1ac83`. Its tip `d87114033` adds only the report.
Unqueued in numerical order, 0879b `8ac139fb6`, 1006c `1c7b92bbc`, 1006g `5066eeeef` → `3d2109563` (updated during review, full result unverified), 1006h `8a63eda12`.

On the first combined tree the step-change check in `test_film_check_0852h.py` and the saved check in `test_clash.py` both failed. On the second tree both passed. The three new clash checks in `test_build_many_parts.py` and all six tests in `test_digging_film.py` also passed (11/11 total). No GitHub run requested.

## Merge decisions in the disposable copy

- 0925 conflicts only in `TASKS.md`. Keep the current table for this review. The lead can move the finished row when it lands.
- 0879b against that tree, paths below `fresing_render/`. In `blender/paths_ground.py:375–385` take the resolution already in both performance branches. Rename the second result from ENDS to `run_behind`. Use that value or the typed length only if the caller supplied None. The lift asks for zero. Keep 0879b's ahead calculation and both calls with `runs_out=out`. Taking either conflict hunk alone loses information.
- In `blender/soil.py:376–424` take the incoming tracked direction after checking the slide, including both descriptions. For `blender/tour_sets/slot.py`, `core/functions/motion.py`, `pccheck/heavy.py` and the first conflict of `pccheck/lines/motion.py` keep the landed slot. Take the new Cable run PC check at the second conflict. Keep all three added function entries.
- In `tools/guide_screens.py:121,1605` keep main's wading example in both places and append the run panel with `test_run_box.step` to both. Keep main's 0920 brief and layout, `tests/test_slot_app.py`, `tests/test_soil_look.py` and the existing timings. Add the three cable run tests and their history to `tools/ci_times.json`, plus `cablerun`, `motion.cable_run` and `tour.cable_run` in `tools/ci_layout_times.json`. Keeping only main lost all six timing entries in `--settle`.
- **Also check the clean additions.** At this merge `git diff --cached --name-status` adds `changes/0920.md` again. The release is already in `CHANGELOG.md:292` (0.2.725). Keep only 0879b's new entry from that branch when preparing the single commit. Both performance tips already omit the old entry.

- Under `tests/data/` combine `compat/fields.json` (keep cable lifts and run), `guide_questions.json` and `tour_set_seconds.json` (add Cable run once). Regenerate `functions_dump.json`, `pccheck_dump_0585d1.json` and `tour_dump_0585d3.json` on the combined tree. I used the train's local settlement tool. It also reported the previously known crane key differences. I kept main's `steps_0585g/dump.json.gz`.
- 1006c conflicts only at the end of the 1006 brief. Keep both sets of reports. Repeat for 1006g then 1006h. Both also conflict on the guide questions, PC check and tour dumps, tour times and both CI timing lists. Keep the just-combined versions at those six conflicts. No further app conflicts. Repeated from 1006c with the updated 1006g and then 1006h. Same decisions.

## Rehearsal

Guide sections **Beach**, **Cables and paths**, **Lift a cable over**, **Cable run**, **Look into the ground** and **Pieces of the film**. Plain Cable run example, rack and AT-40, 472 parts. The example's pick helpers supplied the clicks. I added both kinds of turn to one line.

- Detailed beach, 240 m along, 70 wide, 110 sea, 170 land, slope 1 in 25, high tide, no bars, gap, North Sea force 2. Level start 50 m seaward of the waterline and 44 m left of the gap. Pad at −3 m, margin 30 m, slope 12 m. Lower the box 45 mm. Start the rack at the same pad offset, crane 3 m ahead and 11 m to the side. Up before 10 m. First two rack picks, two slings, 2 s to each and 3 s over, 14.8 s with the hook's stops and return. Rehearsal times only.
- Drive east 44 m, **Lift, turn, lower** 90° towards land. Straight through the gap into the example's wide bend (42°, radius 95 m, 25 m transitions, starts 12 m before the back of the dunes). Total 325.15 m. Sections start at 0, 94.8, 125.8, 187.6 m. Depths 2.4, 2.4, 2.4, 2.2 m. Wet sand, **Moves the water**, pit on. Travelling opening 16 m, Beach, Bold for film, **Depth line to** Cable 1.
- 24 fps, no tail, track captions and the run's camera on. Five consecutive pieces end at 65, 145, 315.4485, 318.4485 and 325.1485 m. From above 10 s, Beside it 10 s, Beside it 17.2 s, Where the cables end 4 s, Into the pit 4 s. Change only the second piece to Behind it for the rebuild.

## Before and after

Linux, Blender Python 5.2.3, background, two concurrent processes pinned to disjoint pairs of CPUs on a four-CPU quota. Same saved input, scene and settings. Before = 0925 + 0879b + 1006c, after = those three + 1006g + 1006h. Wall seconds in Build alone, process peak resident memory through that point in MiB. One run each, shared host. A few per cent either way does not establish a speed change.

| Stage | Before | After |
| --- | ---: | ---: |
| First Build | 275.1 s / 1,953 MiB | 282.5 s / 1,918 MiB |
| Change 596–835, Build again | 234.1 s / 2,689 MiB | 243.4 s / 2,668 MiB |

Both returned 1,440 frames (60 s at 24 fps). Lift steps end at 169 and 322. The run starts at 356. All 1,085 rows of positions, headings, times, distances, depths and shot indices agree exactly, also after reopening the first combined save and both edited saves. The camera field reopened as Behind it. Read the box and camera curves backwards over all 1,440 frames after the edit. The values agree exactly between the two versions.

## Thirty geometry checks

At the same 30 frames backwards in both edited saves the evaluated box, tool margins, camera, label, cable samples and caption agree. Comparing the combined film before and after the edit, **only camera frames 596–835 change** among the camera and box curves. No change in any box key value.

- The centre of the digging arm's lowest 20 mm, projected onto the cut's measured line, lies between the opening ends and sides **30/30**. Smallest end and side margins 0.784 and 0.502 m. At 1325 the raised tip is above the camera frame in the ends shot. This is a geometric test of the opening.
- Arm below ground at 19 samples. Cable line present at 14. At each I recovered the two levels from the evaluated dimension vertices, removing the drawn offsets, and cast a separate vertical ray onto Cable 1 at that station and lateral offset. All 14 lower ends agree within 1 mm. Versus terrain over the cable, the largest difference is about 3 mm from measuring at the cut face. At 1240 that crosses rounding, 2.12 m on the face versus 2.11 m straight down. No line at 566 or 1001, 1050, 1100, 1150. The bend case is already 0933a #5. No line expected while the tool is up here.


Measured the box's displacement along its heading and its yaw between neighbouring frames. Split the turn between the tracks at ±1.90 m. Divide by the run's elapsed seconds, since the film compresses the travel. No track caption during the five rack samples. Of the 25 drive samples, 21 speed pairs agree at one decimal. The caption holds 3.0/3.0 at 356 (measured 0.34/0.34), +49.7/−49.7 at 503 and 523 (about ±22.94 and ±24.87) and 2.5/2.5 at 1440 (0.22/0.22). At 513 the box does turn at ±49.74. This is the one-second sampling in 1002b #4, separate from the gap in finding 2.

## Fix rows

| Chat | Title | Files | Size |
| --- | --- | --- | --- |
| 0879b | Keep travel out of the finished cut and limit speed captions to their own rows | core/run_film.py, core/brand.py, blender/cable_run.py, video.py, queue.py, tests | Medium |
| 0879b | Settle the two free ends on the open pit floor | blender/cable_run.py, core/land_lay.py, tests | Medium |
| 0879b | Show entered and effective start at overlaps | core/run_film.py, blender/ui_cable_run.py, tests | Small |
| 1006g, 1006h separately | Carry only each performance change forward after the clean 0879b lands and retest | Branch history, check outgoing STEP paths per 0949 | Small each |
