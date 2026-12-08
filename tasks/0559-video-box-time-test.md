# 0559 – The Video box: the Time test shows progress and Stop, offers a quick film, the still's logo in the camera view

**Who:** worker · **Status:** waits – after **0551e** has merged (`finish_view.py`, `ops_video.py`) · **Branch:**
`task/0559-video-box`
**Started by:** lead, 7 Dec 2026 (AI user tests 0550 **F7** = rows 9, 10, 13, 19, 28; owner's pick **P4 (a)**, 7 Dec
14:3x) · **Model:** Sonnet · effort Medium
**Area:** `fresing_render/blender/ui_video.py` (the Video box, the Time test's result), `ui_left.py` (only the left
strip's job line – 0560 changes the read-only strip in the same file: different lines, whoever merges second merges
`main`), `finish_view.py` (the still's logo), the Time test's operator / estimate, tests.
**Not:** `queue.py` / `core/queue_store.py` (0551a), the e-mail clip's making (0551e's – only check its question covers
row 19), Quick look / From – to themselves (0513's – they are offered here, not changed).

## Why

0550's sales helper (Mark) and offshore engineer (Pieter):
- **row 9 + owner's pick P4 (a):** they wanted "a film in seconds" / "a cheaper film" on the 11,228-part model; the
  smallest they found was 4.7–5.5 h; **neither found Quick look or From – to** (0513). The owner picked: **the Video box
  offers Quick look and From – to right next to the Time test's result when it says more than ~30 min.**
- **row 10:** Video > Time test (2 frames): no progress, no Stop, no time in the box; the left strip says "Rendering this
  job only in the background (/root/p_S/…" (an internal path); 8 min at "Rendering the first frame"; Esc does nothing;
  Stop only in 7 Render queue > Stop now.
- **row 13:** Brand kit > Logo on still images > Corner is not shown in the camera view (the video's logo is).
- **row 19:** Short clip for e-mail made a second animation "E-mail clip" and a camera without a word; the list shifted
  and his next tick hit another step – check 0551e's "ask first" says what it will make; add the words if not.
- **row 28:** the Time test's old line "130.0 s per frame … 5.5 h" stays after Quality changed.

## The work

1. Under a Time test result over ~30 min: "Too long? **Quick look** (~N min) · **From – to** (pick a part)" – two
   buttons that open those with this film; their own estimate in the line if cheap to get.
2. The Time test shows progress ("frame 1 of 2 – 3 min") and a **Stop** in the Video box where it was started; Esc in
   the box stops it too; the strip names the job in words, never a path.
3. The camera view draws the still's logo (corner, size) when the camera view shows a still's frame (0514's overlay –
   after 0551e's change to `finish_view.py`).
4. The Time test's line is stamped with its settings (quality, size, samples, frames); a changed setting greys it with
   "Changed – test again".
5. Tests per point; guide 5 Video lines; PC-check `video.*`: add the Stop case if it fits.

## Done when

- [ ] tests fail before / pass after; a picture of the Video box with a long result and the offer
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
- [ ] TASKS.md: this row done

**Running beside it now (lead 7 Dec 15:xx – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- green, waiting for the claim: **0476a** show a row's parts (new `part_show` files; `joint_show.py`, `lock.py`,
  `prefs.py`, `ui_settings.py`, `pccheck/heavy.py`, `pccheck/stress.py`)
- running: **0508** asset picker – retaking its pictures (`libraries.py`, `core/libraries.py`, `material_picker.py`,
  `ops_material_picker.py`, `ui_material_picker.py`, new `asset_*` / `ops_asset_picker.py` / `ui_asset_picker.py`,
  `props_place.py`, `lock.py`, `ui.py`, `ui_settings.py`, `tour.py`, `lessons/mill.py`) · **0551e** camera-view labels +
  e-mail clip (`finish_view.py`, `callouts.py`, `email_clip.py`, `estimate.py`, `ops_video.py`, `video.py`, `lock.py`) ·
  **0546** the Lifting gear window (new `gear_window.py`, `ops_gear.py`, `ui_gear.py`)
- this wave (briefed 7 Dec 15:xx): **0551a** queue safety (`core/queue_store.py`, `queue.py`, `ops_queue_pc.py`, lines in
  `lock.py`) · **0551c** Add model from project + Place (`copy.py`, `ops_copy.py`, `ops_from_project.py`,
  `project_name.py`, `place.py`, `ops_place.py`, `ui_place.py`) · **0551d** Build record + hand keys + camera curve
  (`core/hand_keys.py`, `animation.py`, `camera_path.py`, `ops_camera_path.py`, `rebake.py`, `ops_scene.py`,
  `ops_motion.py` – the Build question only) · **0480g** exploded slider in the Client view + web page
  (`ui_lead_motions.py`, `web3d.py` – the motion clips, `fr_page.js`, `fr_player.js`, `xviews.py` `_mm_set` /
  `ui_xviews.py` / `props.py` `exploded_views_index` – the lock, a line in `lock.py`) · **0554** sea speed + Hs / Tp
  up front (`surroundings.py`, `sea_settings.py`, `ui_sea.py`, `core/sea_types.py`) · **0555** Build / Stop hooks
  (`people.py`, `vessel_work.py`, `tc_person.py`, `gcode.py` `prepare`, `air.py`, `coolant.py`) · **0556** part tree kept on
  a click (`handlers.py`, `logic.py`, `tree.py`) · **0557** text size kept (`view_start.py`, `first_setup.py`, one row in
  `ui_settings.py`) · **0558** animator round (`ops_motion.py` Show its keys, `joints.py`, `ui_motion.py`, `gcode.py`
  Build result line) · **0560** share + Structure words (`project_lock.py`, `ui_left.py` the read-only strip, `ui.py`
  the Structure row menu, `ops_main.py` the save question) · **0364** pack caps in the 3D page (`web3d_env.py`
  `sky_block`, `web3d.py` `Baker`, `ui_web3d.py`)
- briefed, waiting: **0551b** (after 0480g) → **0480e** → **0480h** → **0480j** (Exploded views lane, one after
  another) · **0405** (after 0554, Sea lane) · **0559** Video box (after 0551e)
- shared append files (`core/functions.py`, `core/places.py`, `pccheck/checks.py`, `pccheck/heavy.py`,
  `tools/ci_check_pccheck.py` `MIN_LINES_FULL` / `MIN_LINES_HEAVY`, `tools/ci_real_app.py`, `__init__.py` module lines,
  `props.py` additions, `blender/tour.py` new stops, `docs/USER-GUIDE.md`, `tests/data/compat/fields.json`,
  `lock.ALLOWED`): add only; whoever merges second merges `main` and settles the counts by hand.

## Report (worker, 7–8 Dec 2026)

**Done:** (1) a Time test result over ~30 min shows "Too long?" with **Quick look** and **From – to** (a toggle that opens the From / To fields under it; no minutes estimate for Quick look – it takes seconds). (2) While it renders the Video box says "frame 1 of 2 – N min left" and has **Stop the Time test**; Esc over the side panel stops it (`fresing.time_test_esc`, an add-on key in "Window", poll only when a test runs and the mouse is in the side panel – not tried in the real app, only its poll). The strip no longer shows a folder path (queue-start messages in `ops_motion.py` / `lock.py`). (3) New card choice **Still** under "Show in the camera view": the still's logo corner and size. New enum item at the end; `fields.json` re-recorded. (4) The result is compared with quality, size and frames now; a difference greys it with "Changed – test again". (5) Guide: Time test step and the Still card.
**Lead's addition (owner 7 Dec 18:54):** the Make > Animation window never showed the test's times because its line only reads the estimate that Render animation's Make records; a Time test goes through the queue and records none. `ui_top.draw_anim` now calls the same `ui_video.draw_time_test` (result, progress, Stop, offer); test `test_the_make_animation_window_shows_the_test_too`.
**Tested:** `tests/test_video_box_time_test.py` (10 tests, written with the code – not shown failing first); estimate, e-mail clip, compat fields, client-view keys, user guide, PC check unit tests pass locally. GitHub full run green. **Not done:** no picture of the Video box; no PC-check Stop line (a Time test needs a real render); 0551e's "ask first" wording for row 19 not checked; no tour stop.
**Runs:** 2 full runs (the first was cancelled by my second push, which added the Make-window fix).
**Owner's check:** in 6 Animation > Video press **Time test (2 frames)**: the box shows "frame 1 of 2" and a Stop button; the same in Make > Animation. After it finishes with a time over half an hour, **Quick look** and **From – to** stand beside it; change Quality and the result turns grey with "Changed – test again".
