# 0514 – Labels and logo before the finished video, and "Short clip for e-mail"

**Who:** worker · **Status:** done (0.2.384, 6 Dec) · **Branch:** `task/0514-labels-before-and-email-clip`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/callouts.py`, `blender/ops_callouts.py`, `blender/ui_callouts.py`, `blender/video.py` (the title / end card and logo drawing), `blender/cameras.py` (a "fit the camera to the model" helper – 0517 reuses it), `blender/turntable.py` if the clip builds on it, `blender/ui_motion.py` (the Video box, one button); `props.py` additions; tests.
**Not:** `product_video.py` (0480a – read how it frames a model, reuse don't copy); the queue (0515); output folders (0516).

## Owner's picks (4 Dec 2026 21:52)

V4 both ★ · V5 clip ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Labels, the title / end card and the logo are drawn only into the finished MP4; the camera view, a Time test frame and a queued still show none (B4 P3, B7 P6). B9's sales tester queued a turntable: the boom left the top of the picture (camera not fitted) and there was no title / end card / logo (B1 pick 1, B9 P2 (a)).

## Do

1. **Labels, title card and logo before the video** (V4): drawn in the 3D view while it looks through the camera (a POST_PIXEL overlay in the same place and size as in the MP4 – one drawing function for both, so they cannot drift), on the Time test's picture and on 0513's quick look. Never in a picture where the user turned them off.
2. **Short clip for e-mail** (V5): one button (Make list + the Video box): 5 s, e-mail size (say the MB it will be; aim ≤ 10 MB), a turntable or the film's first 5 s if there is an animation – ask one question "Turn round the model / Start of my film"; the camera **fitted to the whole model** (the helper: bounding box incl. moving parts' reach over the clip, the boom stays inside); the brand kit's title / end card and logo; 0513's estimate first.
3. The fit helper goes in `cameras.py` as one function with tests (a tall boom, a long ship, a single part).
4. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] the camera view shows the labels / title / logo as the MP4 will; the e-mail clip of the crane keeps the boom inside and ends with the end card
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026. Branch `task/0514-labels-before-and-email-clip`. The Video box button
(`ui_motion.py`) was built in a second session after 0480b merged (main merged once then).

**What changed:**
- `core/finish_layout.py` – ONE description of the finishing (title card, end card, logo in its corner, captions,
  labels with lines) in picture pixels. `video.py` builds the MP4's strips from its numbers; the new overlay
  `blender/finish_view.py` draws the same items over the camera's frame in the 3D view (POST_PIXEL, gpu + blf). Labels
  are worked out once per frame / camera / scene change, not at every redraw. Off with 6 Animation > Finishing > "Show
  in the camera view" (also in 5 > Labels); a pick Title card / End card / Film shows a card over the view.
- The Time test picture gets the logo and labels of its frame (`video.finish_test_frame`); the quick look (0513) now
  puts the cards, logo, captions and labels on its MP4.
- **Short clip for e-mail** (`fresing.email_clip`; Make > Animation, and 6 Animation's Video box under Render animation): asks "Turn round the
  model / Start of my film" when there is a film, makes the animation "E-mail clip" (5 s turn, or a copy of the film with
  a piece 0–5 s), the camera "E-mail clip camera" fitted with the new `cameras.fit_whole_model` (over the turn, or over
  the clip's frames, so a swinging boom stays in), the saved scene "E-mail clip", the brand kit's title / end card and
  logo, 960 x 540 at a fixed 3,500 kbit/s (about 3.8 MB for 1.5 + 5 + 2 s, said before it starts), the 0513 estimate
  first, then into the render queue. A film whose own camera steps move the camera in the first 5 s keeps its camera.
- `queue.py` (0515's file – two small additions, no change of what was there): a fixed bit rate when the finishing asks
  for one; the Time test calls `_finish_test`.
- PC-check line `video.email_clip`, tour stops `finishview` and `emailclip` (crane set), function entries
  `animation.finish_in_view` / `animation.email_clip` + guide anchors, guide sections, compat fields recorded
  (`finish_in_view`, `finish_card_view` choices; `fr_email` derived).

**Tested and measured** (4-core web machine, bpy module, test crane): `test_finish_layout.py` 8, `test_email_clip.py`
15 (fit on a tall boom / long ship / one part, turned and not; boom swing; TURN; FILM; camera that moves; the queue run
with cards and size; button; camera-view picture; Time-test logo; quick-look finishing), tour stops of the crane set,
`test_lessons.py`, `test_functions.py`, `test_tour_versions.py`, `test_compat_fields.py` – all pass. GitHub lane run
47543965464: green except `test_pccheck` "since a later version" (the line says 0.2.375 before the version is raised –
goes away with the raise). `[full run]` 1 (run 47572005675): red only on the new PC-check line (`ctx.picture` without its key,
Linux and Windows); fixed, the line run locally (2/2 OK, 59 s); `[full run]` 2, run 47575243579: green (63.6 min with the
queue). The Video box button: a drawing test of 6 Animation's panel (`test_the_video_box_has_the_button`).

**Open points / follow-up tasks:**
- Picture cards (corner pictures) are drawn in the MP4 only, not in the camera view overlay.
- Guide pictures of the changed panels not made again yet.
- `queue.py` is 0515's file: 0514 only added (fixed bit rate, the Time test's finishing); whoever merges second keeps both.
- The PC check's first part (Full) is near its 25-min limit on the slower EPYC runners now that Full has 211 lines.
- No subagents ran (the independent review was skipped: no Windows-only code).

**Runs:** 6 on GitHub – a lane run (red only on the not-yet-raised version of the PC-check line); `[full run]` 1, run
47572005675 (red: the PC-check line's picture call); `[full run]` 2, run 47575243579 (green); after the claim 0.2.383
(a hand-settled conflict in `__init__.py` → full), run 47608334351: red only because the PC check's first part passed its
25-min limit on an AMD EPYC 7763 while GitHub was busy (every other job green, the Windows PC check with this line too) –
that one job re-run, green (26.3 min); the claim was meanwhile taken over by 0536a (its time-out does not count a re-run
job: lead point); claim again 0.2.384, catch-up run 47616233352 green; fast-forward of main after a merge of 0536a's
report (tasks only). Waiting for the claim: about 7 h in all (0515, 0502, 0523, 0480c, 0531, 0523, 0536a before this task).

**Owner's check** (after Update now, on your PC):
1. Open the test tour's crane project, 6 Animation, select "Queue video", and look through the camera (Numpad 0): the
   labels "Boom" and "Trolley" and your logo stand where the video puts them.
2. 6 Animation > Finishing > Show in the camera view: pick **Title card** – the title card covers the view; pick **Film**.
3. 6 Animation's Video box: **Short clip for e-mail** → **Turn round the model**. The message says about 3.8 MB.
4. 7 Render queue: when "E-mail clip" is done, open it: title card, the crane turning once with the whole crane in the
   picture, end card with the logo; the file is under 10 MB.
5. Send the result of the PC check's line "Short clip for e-mail, labels and logo before the video".
