# 1011a – The digging film together · second AI, Codex GPT-6 · 30 Dec 2026

**No. Fix the pit ends, captions and camera framing before relying on this film.**  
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

4. **The run's own rear camera crops the depth line.** Change the second piece from **Beside it** to **Behind it**, rebuild and reopen. Keep the travelling opening and depth to Cable 1 on. No framing warning. At frame 690 the tool is in the opening, the dimension spans 2.312 m, yet the bottom of the line is below the picture. The client cannot see where the measurement ends.

   At 480 × 270, project the evaluated bottom of the dimension with `world_to_camera_view`. Height above the lower edge is −3.0, −5.2, −8.3, −9.6 and −5.9 pixels at 668, 690, 707, 750 and 802. With the original **Beside it** camera the same points are 61, 58, 55, 53 and 56 pixels inside. This is separate from the missing dimension on bends. `blender/cable_run.py:1220–1246` and `core/run_film.py:361–391` set the camera from the box dimensions and terrain with no allowance for the line below. Keep **Beside it** for that shot or frame it yourself. A warning when an enabled mark falls outside the camera would help.

5. **Changing a 10 s shot trims the requested view. The message hides the entered start.** Set piece two's From to 60 m, leaving piece one at 0–65. In the bottom information row, “the second one starts at 65 m, where the first one ends”. Its field still reads 60. The film planner actually starts that camera at 65.002 m and fits the rest into 10 s. `core/run_film.py:112–139` prints the previous end and trims to that value. `blender/ui_cable_run.py:173–190` shows it as information. Change piece one's To to 60 as well to get the intended camera from 60 m.

## What appears first

- Before marking the spot turn the panel finds an 8.3 m bend at 44 m requiring 64.1 m. **Round it** and **Lift, turn, lower** are beside the error. With the turn marked the tick **Everything goes through** concerns the route. Two notes below still flag the tool going down at 3 and 4 m. See `blender/ui_cable_run.py:93–117,173–190`.
- Give the inland section zero depth. The panel says there is no pit, the tool is up and to give that section a depth. Set the second piece to 145–145 m. It says it has no length and will be left out. A 65 m start clears the overlap message.
- The tick stays separate from the Build notes. Both first Builds returned the same 15 warnings. The first says Cable 1 misses its path over the quadrant by 177 mm at 34.7 m. It suggests lifting higher, holding farther apart, adding length or time. Cable 2 misses by 195 mm. Other notes include both slings losing contact, tight bends, and the cables up to 0.21 m above the floor at frame 362. The guide bend warnings give actual and minimum radii at 365 without a remedy. Neither lift was skipped. Treat this as a test of a warning case, not approval of a lift.

- Only the camera changed. Each rebuild returned 17 warnings, the same 15 plus “Kept your own change to the keys of 'FR ground cut window'” and the note about a swinging load following the steps' keys. No keys edited by hand. This repeats the false warning already in 0933a. Save before acting on the suggestion to stop the animation.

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

Linux, Blender Python 5.2.3, background, two concurrent processes pinned to disjoint pairs of CPUs on a four-CPU quota. Same saved input, scene and settings. Before = 0925 + 0879b + 1006c, after = those three + 1006g + 1006h. Wall seconds per stage, process peak resident memory through that point in MiB. Build excludes save. Reopening starts a new process. One run each, shared host. A few per cent either way does not establish a speed change.

| Stage | Before | After |
| --- | ---: | ---: |
| First Build | 275.1 s / 1,953 MiB | 282.5 s / 1,918 MiB |
| Change 596–835, Build again | 234.1 s / 2,689 MiB | 243.4 s / 2,668 MiB |
| After reopen, prepare the live ground and water for rendering | 242.3 s / 1,927 MiB | 239.7 s / 1,962 MiB |
| Jump from 1 to 692, step back to 687 with water, measure all six | 241.5 s / 2,478 MiB | 244.2 s / 2,450 MiB |
| First Draft picture (688) | 70.8 s / 3,117 MiB | 69.2 s / 3,155 MiB |
| Median per further picture (689–692), peak through MP4 | 72.3 s / 3,510 MiB | 71.6 s / 3,538 MiB |

Both returned 1,440 frames (60 s at 24 fps). Lift steps end at 169 and 322. The run starts at 356. All 1,085 rows of positions, headings, times, distances, depths and shot indices agree exactly, also after reopening the first combined save and both edited saves. The camera field reopened as Behind it. Read the box and camera curves backwards over all 1,440 frames after the edit. The values agree exactly between the two versions.

All 1,440 soil states were available in each case (184.7 MB of shared tile states counted once), with one moving water area. The six reverse readings agreed in both versions. Nearly four minutes of that row went into reaching 692. Both stacks sampled during the wait were stepping through earlier tides in `blender/moving_water.py:1507–1526`, `core/moving_water.py:1368–1390` and `core/wading.py:282`. Allow time to reach a late piece even if it is only a few frames long.

**Draft piece.** Both edited saves, 480 × 270, Cycles CPU, 48 samples, two render threads, live ground, opening, marks, beach and moving water on. Used the queue's frame writer, piece settings, captions and MP4 encoder after Build and reopen. Seconds per picture including the frame change and checked PNG write were 70.8, 69.7, 118.9, 74.9, 64.3 before and 69.2, 67.7, 114.8, 75.5, 63.7 after. Other checks shared the host, including a camera check during 690. **No clear gain here.** These medians exclude the jump, preparation, opening, saving the project and encoding.

Decoded both H.264 files with `ffprobe -count_frames`, five frames each at 24 fps. First decoded frame of the combined piece shows 3.0/3.0 and 2.4 m. Compared all five pairs of PNGs before captions. Mean absolute RGB channel difference 0.014–0.021 on 0–255 per pair, maximum 13. They are close but not pixel-identical. This comparison does not isolate a cause.

## Thirty geometry checks

At the same 30 frames in reverse order in both edited saves the evaluated box, tool margins, camera, label, cable samples and caption agree. Comparing the combined film before and after the edit, **only camera frames 596–835 change** among the camera and box curves. No change in any box key value.

- The centre of the digging arm's lowest 20 mm, projected onto the cut's measured line, lies between the opening ends and sides **30/30**. Smallest end and side margins 0.784 and 0.502 m. At 1325 the raised tip is above the camera frame in the ends shot. Camera visibility is a separate check.
- Arm below ground at 19 samples. Cable line present at 14. At each I recovered the two levels from the evaluated dimension vertices, removing the drawn offsets, and cast a separate vertical ray onto Cable 1 at that station and lateral offset. All 14 lower ends agree within 1 mm. Versus terrain over the cable, the largest difference is about 3 mm from measuring at the cut face. At 1240 that crosses rounding, 2.12 m on the face versus 2.11 m straight down. No line at 566 or 1001, 1050, 1100, 1150. The bend case is already 0933a #5. The other 11 samples had the arm up. A dimension present in the mesh may still be cropped by the camera (finding 4).


Measured the box's displacement along its heading and its yaw between neighbouring frames. Split the turn between the tracks at ±1.90 m. Divide by the run's elapsed seconds, since the film compresses the travel. No track caption during the five rack samples. Of the 25 drive samples, 21 speed pairs agree at one decimal. The caption holds 3.0/3.0 at 356 (measured 0.34/0.34), +49.7/−49.7 at 503 and 523 (about ±22.94 and ±24.87) and 2.5/2.5 at 1440 (0.22/0.22). At 513 the box does turn at ±49.74. This is the one-second sampling in 1002b #4, separate from the gap in finding 2.

**Reading the numbers.** Arm = metres from local undisturbed ground down to the lowest arm vertex. Line / ray = metres to Cable 1 on the face / from terrain over the ray. Those are different places from the arm. Cable columns give **mm above the live floor** under the two tubes, ring centre less radius, nearest to 0.5 m behind the guide (0.45–0.55 m away), then at the free ends. Dashes mean absent or no laying check while up. L/R in m/min. All 30 soil states were read at frame minus one on the zero-based 0.10 m grid. A second run stepping the first save backwards with live soil gave the same sampled gaps within 0.01 mm. Evaluated ring centres agree with the cable paths within 0.04 mm.

| Frame | Arm | Line / ray | Cable 1 / 2 | Caption L/R | Box L/R |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | up | – | – | – | – |
| 95 | up | – | – | – | – |
| 160 | up | – | – | – | – |
| 250 | up | – | – | – | – |
| 320 | up | – | – | – | – |
| 356 | up | – | – | 3.0/3.0 | 0.3/0.3 |
| 385 | 2.17 | 2.04 / 2.04 | +447/+447 | 3.0/3.0 | 3.0/3.0 |
| 421 | 1.40 | 1.40 / 1.40 | +493/+493 | 3.0/3.0 | 3.0/3.0 |
| 503 | up | – | – | 49.7/-49.7 | 22.9/-22.9 |
| 513 | up | – | – | 49.7/-49.7 | 49.7/-49.7 |
| 523 | up | – | – | 49.7/-49.7 | 24.9/-24.9 |
| 566 | 0.84 | – | +163/+164 | 3.0/3.0 | 3.0/3.0 |
| 595 | 1.41 | 0.99 / 0.99 | +165/+166 | 3.0/3.0 | 3.0/3.0 |
| 630 | 2.13 | 1.72 / 1.72 | +171/+171 | 3.0/3.0 | 3.0/3.0 |
| 668 | 2.45 | 2.28 / 2.28 | +209/+209 | 3.0/3.0 | 3.0/3.0 |
| 707 | 2.44 | 2.29 / 2.29 | +219/+219 | 3.0/3.0 | 3.0/3.0 |
| 750 | 2.45 | 2.30 / 2.30 | +176/+176 | 3.0/3.0 | 3.0/3.0 |
| 802 | 2.44 | 2.29 / 2.29 | +165/+165 | 2.0/2.0 | 2.0/2.0 |
| 850 | 2.46 | 2.28 / 2.28 | +192/+192 | 2.0/2.0 | 2.0/2.0 |
| 899 | 2.45 | 2.28 / 2.28 | +233/+233 | 2.0/2.0 | 2.0/2.0 |
| 950 | 2.25 | 2.10 / 2.10 | +363/+363 | 2.5/2.5 | 2.5/2.5 |
| 1001 | 2.21 | – | +209/+209 | 2.5/2.5 | 2.5/2.5 |
| 1050 | 2.25 | – | +174/+174 | 2.5/2.5 | 2.5/2.5 |
| 1100 | 2.24 | – | +203/+170 | 2.5/2.5 | 2.5/2.5 |
| 1150 | 2.25 | – | +204/+171 | 2.5/2.5 | 2.5/2.5 |
| 1198 | 2.25 | 2.09 / 2.09 | +197/+164 | 2.5/2.5 | 2.5/2.5 |
| 1240 | 2.25 | 2.12 / 2.11 | +138/+105 | 2.5/2.5 | 2.5/2.5 |
| 1270 | 1.54 | 1.96 / 1.96 | end +151/+151 | 0.0/0.0 | 0.0/0.0 |
| 1325 | up | – | end +151/+151 | 2.5/2.5 | 2.5/2.5 |
| 1440 | up | – | end +151/+151 | 2.5/2.5 | 0.2/0.2 |

The cables are still coming down just behind the guide. Do not treat all that clearance as a fault. Farther back the live soil can already be closing. I also compared the tube bottom to the **cut's own floor** (`gc_dug` interpolated at the ring station). At 1001, 1050, 1100, 1150 and 1198, 4.99–5.13 m back, both tubes were still **45–47 mm above** it. For example, at 1198 the cut goes 2.25 m down and the cable bottom about 2.20 m. Check the tool's actual height including settlement when mending finding 3. I did not isolate the effect of track pressure.

## Scope and limits

- Followed the guide's workflow through Blender's Python interface, including the example pick helpers and app settings. Read the panel's checks and returned notes. No manual mouse session, Windows or GPU available here.
- Used the render routines directly on the reopened animation. No separate queue worker or full minute rendered. Blender repeatedly logged a shore Net modifier without a group output and a shore wave rebuild message. The water simulation was active. I cannot vouch for every shore effect. The sandbox denied thumbnail cache writes. Both projects saved and reopened.
- The combined check covers the five tasks in this film. Two cables, one bend and the turn as asked in 1011a. No repeat of each branch's separate scale, random-route, depth or tour matrix. No extra shapes, private inputs or GitHub test run.
- Checked reverse motion with the saved curves, jumps across the whole film and consecutive scene frames around the render. No real-time playback rate measured. The gap and overlap variants were checked in the planners only. I did not test a stop and resume.
- The assignment names GPT-6.3 Astra · High. This session identifies itself as Codex GPT-6 without a finer model or effort readout. High was appropriate for the geometry and merge checks.

## For the owner

1. Keep the rack and box level. Leave a straight start past the pick-up length. Here 44 m worked.
2. Build the two lifts before the drive. Check both sling contacts and bend warnings before keeping the shot.
3. At a sharp corner choose **Lift, turn, lower**. Allow for a break in the slot.
4. Keep a positive depth in the last section to get a pit.
5. Match each **From** to the previous **To**. Change both fields when moving a cut.
6. For gaps use **Pieces to the render queue** and join those videos.
7. Turn off **Track speeds in the caption**. Use a short note of your own on steady stretches.
8. Use **Beside it** on a straight stretch for a depth close-up. Check the lower arrow stays in frame.
9. Check the loose ends after the guide leaves. Use a top view or stop earlier if they float.
10. After an edit, rebuild, save and reopen. Check a short Draft across each changed boundary before the whole film.

## Fix rows

| Chat | Title | Files | Size |
| --- | --- | --- | --- |
| 0879b | Keep travel out of the finished cut and limit speed captions to their own rows | core/run_film.py, core/brand.py, blender/cable_run.py, video.py, queue.py, tests | Medium |
| 0879b | Settle the two free ends on the open pit floor | blender/cable_run.py, core/land_lay.py, tests | Medium |
| 0879b with 0925 | Check the run camera against the enabled depth mark | core/run_film.py, blender/cable_run.py, ground_cut_marks.py, tests | Medium |
| 0879b | Show entered and effective start at overlaps | core/run_film.py, blender/ui_cable_run.py, tests | Small |
| 1006g, 1006h separately | Carry only each performance change forward after the clean 0879b lands and retest | Branch history, check outgoing STEP paths per 0949 | Small each |
