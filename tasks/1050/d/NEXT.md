# 1050d – Draft briefs for the lead

In order of expected gain for the work. The first is the only one that stopped one of these films. Sizes are planning estimates.

## 1. Leave a load on a moving bed · large

**Reproduce** with a box, a crane and a flatbed. Set down on the bed, append Drive and play past release. The truck leaves the box in the air. Repeating the set-down pick cannot make it follow.

**Build** an optional **Leave on this vehicle** at the last pick. Name the vehicle and show the release frame. Keep the load still relative to the bed from release, with its angle and height intact. End the rigging display deliberately. Make the user account for clearing the hook and securing the load before departure. Keep the lift checks up to release and the support checks after it separate. Never infer capacity or restraint. If the vehicle is gone, say so and block that transfer.

**Prove** with a straight drive, a turn, a slope and a stationary deck. Check the last hanging frame, first carried frame and each frame after. The contact must stay within 1 mm and the load must never belong to both. Scrub backwards, undo, save, reopen, rebuild and compare the MP4. A lift without transfer keeps its warnings. Start in quick_crane, lifting_landing, lifting_rig and drive.

## 2. A timed pause that stays with the move · small

Add **Wait** after a move, in seconds or frames. Let the following linked move follow the pause while an overlapping camera keeps rolling. Show the wait as a gap with its duration. In the spindle film change the opening from eight to ten seconds. The three-second pause must remain three seconds, including after undo and reopen. Check a camera cut during the gap and a disabled move. Start in step_times and the time line.

## 3. Cut to this camera · medium

Beside each camera in Add to the animation offer **Cut here**. Keep the existing flight. Use the playhead time and show the cut in both time line views. At an occupied frame let the animator replace the cut in one undoable action. Check the five trench times at 24 and 25 frames/s, a cut inside a move, a cut on frame one, a deleted camera and an export starting between two cuts. The frame before the cut must still show the previous view. Start in the left panel, the camera step and the time line.

## 4. Copy a move to the other side · medium

Offer **Copy to joint** with a preview of the start, finish and direction. Offer **Opposite direction** for compatible axes. Use the other joint’s current value and reverse the travel, without changing its axis or guessing a mirror plane. Name incompatible units, driven joints and out-of-range values before writing. Test two sliding doors with unequal zeroes, opposite hinge axes, limits and a coupled follower. One undo removes the copy. Start in ops_motion and steps/joint.

## 5. Mark a beat · medium

Put named marks on the music bar while playing or stopped. Snap cuts and keys to marks, with an override. A music mark follows the file’s start. A film mark stays at its frame. Neither is printed on the video. Check a shifted track, title card, missing file, deleted mark, different frame rates and a piece rendered from the middle. Start in film_extras and ops_anim_bars.

## 6. Try a different running time · large

From 6 Animation ask for total seconds, show the proposed changes before applying and keep a way back. Separate holds, linked starts, cards and overlaps from fixed-speed work. Respect lift limits, drive times and timed programs. Say which step sets the shortest possible film. Check 30 to 20 to 30 seconds, hand keys, captions, five cuts, a long sound track and a request below the lift minimum. Check frame rounding after reopening. Start in step_times, real_speed, lifting_film and video.

## 7. Compare two takes · medium

Start with two Quick looks from the same camera. Show both by one playhead, optionally aligned at a chosen mark. Name the source take and flag an outdated preview. A short take holds its last frame. Do not change the active take. Test two drives of unequal length, a missing preview, scrubbing and closing without saving. Start in drive_take and quick_look.

## 8. See a pose while dragging · large

Preview the current frame at the proposed key time. Show the path of a picked point on the moving part, with equal-time dots and the speed in plain words. Use the actual joint pivot and limits. Keep heavy scenes responsive by showing a single pose or the last valid preview with an explicit delay. Esc must leave keys untouched. Compare the preview against Build at the same frames for a slide, a swinging arm and two overlapping moves. Start in ops_anim_bars, trails and animation.
