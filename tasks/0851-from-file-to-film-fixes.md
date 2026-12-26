# 0851 – From file to film: the small stops (0851a – e)

**Started by:** lead, 23 Dec 2026, from 0830c's report (`tasks/0830-a-customers-film.md`, fix groups C3 – C7). Both testers lost their time here, not on the cable. The owner makes such films for customers from January.
**Private vessel:** no. Test on 0830c's invented workboat (`tasks/0830/c/make_customer_step.py`) and the public test models.

| Part | Title | Model · effort | Starts |
| --- | --- | --- | --- |
| **a** | Cameras and film steps (C4) | Sonnet · Medium | **now** |
| **b** | One Time test, one length (C5) | Sonnet · Medium | **now** |
| **c** | The ship floats (C6) | Opus · Medium | **now** |
| **d** | Tracks say what was clicked (C7) | Sonnet · Medium | **now** |
| **e** | Drawing the wire says the right thing (C3) | Opus · Medium | brief later (lead) – after 0845b (same files) |

a – d have files of their own and run side by side. **Each:** a test that failed before · one green `[full run]`, `changes/<part>.md`, guide text where a button changed, report, queued. A row that cannot be repeated in the real app is written down as "not repeated", not "fixed".

---

# 0851a – Cameras and film steps

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/cameras.py`, `FRESING_OT_camera_add` in `ops_main.py`, the camera list in `ui.py` (5 Scene & Render), `blender/steps/camera.py`, `FRESING_OT_block_duplicate` in `ops_motion.py`

1. **"Where I look now" keeps exactly his view** (row 9; owner 22 Dec: "Keep exactly my view", also with *Whole model* on). **Find the cause first:** by reading, `add_from_view` already takes the view and never asks *Whole model*. Suspects: it takes the FIRST 3D view of the window, not the main one; the picture's shape against the view's; something that frames afterwards. *Render this view* (`ops_render_view.py`, `core/view_camera.py`) already works out a camera that shows what the view shows: use that, no second way.
   Done when what stood at the edges of the view stands in the picture, at 16:9, square and upright, in perspective and without.
2. **A second camera comes as Cut to** (row 10). The first Camera step stays as it is; steps in saved projects do not change.
3. **A copied step keeps its length** (row 11: 0.0 s today). Every step kind, also one whose length follows a rule. Task 0809's two typed fields (`start_typed`, `duration_typed`) stay left out of the copy.
4. **Names after what is in the picture** (row 15): "Camera 3 – HULL" for the hoist and for the stern view says nothing. When the name found is the biggest part or one a camera already has, take the next smaller thing in the middle of the picture. Names already given stay.
5. **The camera list keeps its height** (row 20): a new camera does not move the buttons under it away from the mouse.

**Not:** the film moves of study 0675 (waits for the owner's picks), Propose three shots.

## Report – 0851a (22 Dec, Sonnet · Medium)

1. **Where I look now.** Cause (from reading the code; the testers' own clicks could not be replayed): after every new
   camera the app leaves the view looking *through* it; zooming there moves no camera, so the button copied the last
   (whole-model) camera. It also took the first 3D view, and an upright picture cut off the sides. Now: the main view,
   placed by *Render this view*'s code; looking through a camera, what of its picture is on screen. Checked in the real
   Blender window (Linux, xvfb) in nine cases – 16:9, square, upright, without perspective, camera view zoomed and
   panned: the view's edges land inside the picture, touching on one axis.
2. **A later Camera step is Cut to.** Saved steps unchanged.
3. **Copied step 0 s:** every step kind with its own length. Cause: copying the hidden *seq_part_time* recalculated the
   length. Reproduced by script, fixed, tested over all kinds.
4. **Names:** not the biggest part and not a name a camera has; else the next smaller thing in the middle. When there is
   none, the first name stays.
5. **Camera list:** always five rows (more scroll).

Tests: in `tests/test_render_view.py` and `tests/test_fewer_clicks_0767.py`. Guide text (170-camera, animation) and
`panel_5_camera.png` updated. No new function, so no new PC-check line or tour stop.

Runs: four full runs. 1 red from my change (the new camera also switched the view when the tour build added one; fixed,
the review test caught it) and from the restart test (`crashstart`); 2 red on `crashstart` only, also on a re-run of the
job; main then had task 0832's fix for it, merged in, green. Sonnet · Medium was right. No subagents.

---

# 0851b – One Time test, one length

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/ui_video.py`, `ui_motion.py`, `estimate.py`, `FRESING_OT_output_time_test` in `ops_scene.py`, the lessons' render step. **Not:** `blender/queue.py`, 0849 works there

1. **Two buttons called "Time test (2 frames)"** (row 6): the upper one made a new 55 s product video, made it the active film and timed that. Each button names its film ("Time test: Hoist film"), and the product video's one is only there when a product video is; it never makes or changes the active film without saying so first.
2. **One length everywhere** (row 18): Finishing said 23.0 s, Video 20.0 s, the estimate 501 of 576 frames, because the title card counted in one place only. One function gives the film's length and frames, cards included; every line that shows them asks it.
3. **A lesson's renders do not wait in his queue** (row 21, "2 waiting" in a new project): find out what leaves them there. A lesson that ends or is left takes its own jobs out; his own jobs are never touched. If that needs `queue.py`, say so in the report and leave it.

## Report – 0851b (23 Dec 2026)

**What changed**
- **One length (row 18):** `video.film_length` (seconds, frames, card frames) counts the title and end card (MP4 only).
  The 6 Animation header and list, the Video box, Finishing, the Product video's line and the "built" messages ask it.
  The Time test result reads "for 576 frames (501 to render)": the cards take no render time.
- **Time test buttons (row 6):** they name their film ("Time test: Hoist film"). The product video's is only there once
  there is a product video, tests it as it is and never makes one. The turntable's still makes its turntable first and
  keeps the active film (it did already).
- **Lesson renders (row 21):** every lesson's queue step added its job to the PC's one queue and nothing took it out
  (found by reading; the cable lessons add one each). Stopping a lesson or opening another project now takes out the
  jobs its queue steps added that have not rendered. Other jobs stay. `queue.py` is not touched.
- The lesson highlight accepts a button text that ends in ":" as "begins with" (the Time test's text now varies).

**Tested** (web machine and GitHub, not clicked by hand in the app): four new tests in `test_output_time_test.py` /
`test_lessons.py` fail on the old code and pass now; the PC check's lesson lines read the queue before Stop.

**Left open**
- Closing the app while a lesson runs leaves its jobs in the queue.
- A saved lesson project opened again shows the queue step as not done (its job was taken out).
- `queue.py`'s own words (the row's progress "frame 3 of 501", the stored Time test message) count rendered frames.

**Runs:** three `[full run]`: the first red for my change (PC check reads the queue after Stop, `fr_lesson_jobs` not
marked, the step dump of the panel); the second green after one re-run of real-app `crashstart` (known flaky); the
third green, needed because `main` had since changed core files (no catch-up possible).
Sent back by the train once (step dump, 23 Dec): merged `main` again, step dump written again by `--settle`, fourth
`[full run]` green after one re-run of real-app `tourui` (past its 10-minute limit).
**Model:** Sonnet · Medium as given; right. No subagents.

---

# 0851c – The ship floats

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** new `core/draught.py` (no Blender), `props._background_changed`, the Water level row in `ui_sea.py`, tour or PC check line, guide. **Not:** `blender/surroundings.py` (0805, 0804 and 0838b stand in line there; it reads `water_level` already)

Today a boat put on the open sea stands ON the water, and no word about it. **Owner, 22 Dec: "Suggest a water level".**

1. Picking a sea background for the first time, with Water level never touched: when the model looks like a hull, the app sets Water level to **a third of the hull's height** and says so under the row: "Suggested: 2.1 m, a third of the hull. Type the real draught."
2. **The hull's height, not the ship's:** up to the main deck, without house, masts and cranes. How it was read goes in the report, with the number for the workboat, the public demo ship and three other models.
3. **What is no hull stays at 0:** a machine, a crane, a turbine on its pile, a frame. When unsure: no suggestion.
4. Never over a value he typed or a project that already has a sea, never on the vessel deck or the quay, and one Ctrl+Z takes it back together with the background.
5. A cable, hoses or vessel motion made before: they follow as after typing the level by hand.
6. Read `tasks/0839/TRACK-API.md` and `tasks/0840-things-that-float.md` first: 0840b will know the real floating depth from the weight. One function gives the suggestion, so 0840b can put a better number in.

## Report 0851c (23 Dec 2026)

**Done.** The first time Open sea is picked, a model that is a hull gets Water level = a third of its hull's height, and
the row says so: "Suggested: 1.5 m, a third of the hull. Type the real draught." One Ctrl+Z takes the sea and the level
back (checked in the real app on Linux). A typed level, a project that has its sea, the vessel deck and the quay are
left alone. The line stays after another level is typed ("Suggestion was …"), so the rows below do not move.
A cable, hoses or vessel motion follow through the same write as typing by hand (no separate test).

**How the height is read** (`core/draught.py`; `suggest` is the one place for 0840b's better number): points spread over
the model's faces; main deck = the highest level still covering most of the plan (house, mast, crane and rails cover
little); keel = the level only a tenth of that plan reaches below (thrusters do not count, their depth is added to the
level, because Water level counts from the model's lowest point). It is a hull when the deck is long and narrow (2.2 to
14 times), at least 8 m, the height 0.12 to 0.75 of the beam, something well below the deck nearly everywhere and a wall
down both sides. Each imported model is read on its own; the largest hull counts.

**Numbers** (level counted from the model's lowest point):

| Model | Suggested | Note |
| --- | --- | --- |
| 0830c's workboat | 1.5 m | hull 4.5 m; drawn waterline 2.0 m |
| public demo ship (bare) | 5.6 m | of which 2.6 m under the keel; hull 9.0 m; drawn waterline 8.6 m |
| test_thrusters | 4.3 m | of which 2.7 m under the keel |
| test_sea, test_moving, test_lay | 1.5 m | hull 4.5 m |
| test crane, mills, gantry, wind park, all other test STEP files | none | stay at 0 |

So a third floats a ship higher than she was drawn; he types the real draught.

**Limit:** a plain rectangular block with a ship's proportions cannot be told from a pontoon: the demo's quay block
alone would get 3.2 m on the open sea.

**Tests:** `tests/test_draught.py` (16), PC check line `scene.sea_floats`, lessons / tour / compat tests local (604
passed). No tour stop. One `[full run]`; its job "real app r25" (`crashstart`) went red twice and green on the third
attempt (16/16 locally on this code), and the tour test ran over its 10-minute limit once. No subagent: the second
AI's review after the merge is the independent check. Effort Medium was right.

---

**Sent back by the train (23 Dec) and queued again.** `main` was merged (conflict in `props.py`: two neighbouring
additions, both kept). The new second-end lesson (0532g) picks Open sea without a water level and so got the
suggestion (1.5 m): the cable was 2 cm short and its length changed by 27.8 mm. The lesson now says water level 0
before picking the sea (`lessons/second_end.py`), as it was made. **Note for later briefs:** a lesson, tour set or
test that picks Open sea on a ship and counts on the level at the keel has to set `water_level` first.
Runs: a second `[full run]` was red from that (and one hung piece in `test_gear_rating_0833a_app.py`, which did not
recur), a third was green after one re-run of the "test tour – make" job (10-minute limit).

**Sent back a second time (23 Dec, `props.py` again)** and merged: `main`'s `props.keep_look()` (0834f) stands before
`_background_changed`; a background the app sets itself therefore gets no suggestion. While checking the red
"test tour – make" a fault of this task showed: the first pick of Open sea built the sea **twice** (writing the level
built it, then the pick did). Now once (`QUIET_LEVEL` in `props.py`, test added): on the web machine the pick takes
0.8 s instead of 1.7 s on the workboat with Simple surroundings (3.2 s, Detailed: one build). The full run is green
after a re-run of "test tour – make", over its 10-minute limit on an AMD EPYC 7763 runner – the same as another
branch without this change that hour; that test needs a split.

# 0851d – Tracks say what was clicked

**Who:** worker · **Model:** Sonnet · effort Medium · **Status:** open – **can start** · **Branch:** the session's
**Area:** `blender/ops_tracks.py`, `core/tracks.py`, `ui_tracks.py`

1. **"A track needs at least 3 links; 1 was found"** on a good track (row 13, both testers, not repeated by function call: the click hit something else). The message names the part that was clicked and what was wanted: "FRAME PLATE is no link: only one part like it. Click one link of the chain." The tool stays on that step, the wheels stay picked.
2. While picking, the hover text says beforehand what a click would take: "Link: 22 like it", or "Not a link".
3. **A missed pad** (row 14): the track is not made silently with 0 pads. Before Enter: "No pad yet: click one, or Enter for a track without pads."
4. **A track beside a cable that takes a speed of its own** says why ("Grips no cable: nearest one 85 mm away") and offers *Follow this cable*.

---

## Report – 0851d (tracks say what was clicked)

**23 Dec 2026 · Sonnet · Medium (right) · branch claude/dazzling-edison-03211j · web machine, no graphics card.**

**Changed**
- A click that is no link names the part and why ("'BASE FRAME' is no link: only one part like it. Click one link of the chain."), stays on that step, wheels stay picked. Also for too few copies that hinge together and an open chain. A call from a script gets the same sentence.
- While picking a link the text says "Link: 22 like it · NAME" or "Not a link – …". A click on a chain link in the pad step is refused (it used to be dropped without a word: one way to end with 0 pads).
- Until a pad is clicked: "No pad yet: click one, or press Enter for a track without pads."; the result says "(no pads)".
- A track with a speed of its own and a cable within 2 m: the panel says "Grips no cable: nearest N mm away" and shows **Follow this cable** (sets Follows); the result says the same.

**Tested:** three new tests in `tests/test_tracks.py`, red on the old code; the track and grip tests 106 pass; the real app with simulated clicks on the test tensioner (wrong part, good link, Enter without pads) and the panel with the new button. One full run, green (16 min).

**Row 13:** the testers' own click was not repeated; a click on a one-off part with two holes gave their sentence on the old code. **Row 14:** not repeated with a mouse as they did it; covered as above.

**Open:** no PC-check or tour line added (words and one button on an existing function). The distance is from the pads' faces to the cable's surface at the pose shown.

---

# 0851e – Drawing the wire says the right thing (brief 23 Dec, lead)

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done (25 Dec): **starts from 0870b's finished branch** (green, waiting for the merge train): if `main` does not have 0870b yet, merge `claude/relaxed-planck-5qsglf` into yours first; queue only when 0870b is on `main` (0835d is in) · **Branch:** the session's
**Area:** `blender/ops_drawn.py`, `drawn.py`, `paths.py` (`check_route`, `cut_words`), `ui_paths.py`, tests, guide

Report 0830c, rows 4, 5, 7, 12 and 19; both testers lost most of their time here. Repeat each first (`tasks/0830/c/`).
1. **A click on a sheave's side counts as that sheave** (row 7), as the guide says. Today the hover says "Flat face – a click here ENDS the cable". Only a flat face that belongs to no round part ends it. The prompt names *Flip side*.
2. **The right part is blamed** (row 4): a wheel clicked on its top gave "would run 6 mm into BASE FRAME … click the cable rollers", though the cause was the side of a wheel two contacts earlier. Try the other side of each wheel; when one works, name that wheel and offer it as a button. Else offer *Find stations*.
3. **A wire that does not reach the load says so** (row 5): the last click landed on the portal's post, the load went up, "winch pays out 0.00 m" and a green tick. The end's part moves with nothing the winch pulls, or the winch pays out nothing while a joint of the load moves: amber, with both names. *Start on* / *Ends on* → another part moves the end, not only the label.
4. ***What it touches*: Remove and Add** (row 12) puts the sheave back at its place in the order the cable runs, and the list has up and down.
5. **A sheave is not a chute** (row 19): a round part on an axis, wrapped 148°, taken as "Chute … does not turn". Offer to change it in its row.

**Done when:** the recipe's step 4 (`tasks/0830-a-customers-film.md`) works with clicks from the side, from the top and from three-quarter view · a real-app test with real clicks · the usual end.

## Report – 0851e (25 Dec 2026, Opus · Medium)

All five rows were repeated first and are fixed, but for one detail: the exact click that gave "Chute, 148°" (row 19) was **not
repeated**; a click on the frame round a sheave gave the same fault (a chute, 240°), and that is what was fixed.

| Row | What the app does now |
| --- | --- |
| 7 | A sheave's flat side, hub and pin, and the hole of the frame it sits in, all mean that sheave; the cable lies in its groove on the side clicked. Right on the middle there is no side: refused, "click nearer its rim". Only a flat face of a part that is no wheel ends the cable. The prompt names *Flip side*. The Lay line window and *Add* go the same way |
| 4 | "The cable passes 'GUIDE SHEAVE' on the wrong side …": key **F** or the button **Other side of GUIDE SHEAVE** turns it and the cable is drawn. No single wheel helps: the old sentence and **Find stations…** |
| 5 | "does not reach its load: it ends on 'PORTAL' … 'PUMP UNIT' goes up and down with joint 'Load up'"; in the app's warning colour (red, as every cable warning). The pipette at *Start on* / *End on* moves the end to the clicked place |
| 12 | Remove and Add gives the same place, side and size back, with or without a click on another side; **▲ ▼** in the row under the list |
| 19 | **It is a sheave: it turns** in the chute's row: the sheave takes its place and turns with the cable |

**Tested (web machine, 4 cores):** `tests/test_draw_wire_0851e.py` (19; new invented hoist `test_hoist.step`), a new real-app test
`drawwire` with real mouse clicks from the side, the top and a corner, the pipette and key F (12/12), PC-check line `cables.wheel_side`,
1,437 existing cable, hover, drum and lay tests. Measured: a click from any of the three sides gives the same groove radius (247 mm);
finding the wheel on the wrong side takes 1 – 4 s on that machine, at Enter only (at most 12 tries / 3 s, then the old sentence).
Not tried: the owner's PC, and the recipe's customer model itself (the invented hoist stands in for it).

**One existing test changed:** `ui_test_lay_route.py` wanted the view's text to be exactly the message; the view now adds where to go
from there, so it wants the whole message plus "Find stations".

**Runs:** 2 full. The first was red for that test (mine) and two others; `test_local_run` (a CPU-time check) did not come back.
`test_chips.py::test_queue_render_shows_chips` was red in both: the renderer passed its 300 s limit. Timed side by side: 165 s on
`main`, 168 s on this branch – not from this task. It shares a piece with another queued render; that job alone was run again: green.
**For the lead:** that test sits near its limit on a slow runner and may stop a train.

**Left open:** nothing of the brief. Queue only when 0870b is on `main` (this branch holds 0870b's commits).
No subagents; the independent look is the second AI's after the merge. Model and effort were right.

