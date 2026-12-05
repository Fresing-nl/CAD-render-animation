# 0513 – Quick look, a piece of the film, and the time before it starts

**Who:** worker · **Status:** done – 0.2.371 (claude/magical-bardeen-pawdqg) · **Branch:** `task/0513-quick-look-and-time`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** `blender/video.py`, `blender/ops_video.py`, `blender/ui_video.py`, `blender/render.py`, `blender/ops_make.py`, `blender/queue.py` (the Time test's piece only), `core/presets.py` (V8), `blender/ui_motion.py` (the Video box ~1300–1400 only, after 0480b), a new `blender/quick_look.py` + `core/estimate.py` (no Blender) if it keeps `video.py` small; `props.py` additions; appends as usual; tests.
**Not:** `callouts.py` / labels on pictures (0514); the queue's start time and other projects (0515); output folders (0516); `product_video.py` (0480a).

## Owner's picks (4 Dec 2026 21:52)

V1 quick-look ★ · V2 from-to ★ · V3 estimate ★ · V8 add ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

A Draft is the cheapest video: a 5 s film took 4.5 h on the 4-core test machine, the 27 s mill program 11.2 h; one tester used Blender's viewport recording instead (126 frames in 5.5 min). Render animation always renders the whole film and ignores the timeline's Start / End (Build & play puts End back). A picture says nothing before it starts (Esc / ✕ stop it since 0444); a 50-frame turntable took ≈ 70 min with no warning. 9:16 exists, 4:5 not. Asked in B1 pick 1–2, B2 P4–P5, B3 pick 5, B4 P2, B5 P1, B6 P5, B9 P2 (reports `tasks/0439…0485`).

## Do

1. **Quick look** (V1): a button beside Render animation – the 3D view's own drawing of the camera saved as an MP4 in the Renders folder (Blender's viewport render / Playblast), the film's frames or the From – to piece, the 3D view's look (say so in one line under the button). Works in the background test machine too (no window → skip with a plain line). Measure it on the crane demo and the stress model.
2. **From – to (s)** (V2): a line under Video, filled from the timeline's Start / End when the user opens it; Draft and Final both use it; the line says "Renders 12.0 – 14.5 s (60 frames)"; the Time test counts only the piece. Build & play no longer fights it (Build may set End – the From – to line keeps its own two numbers).
3. **About N min on this PC** (V3): before every Make (picture, video, queue job, turntable) a short measurement (1–2 frames at the chosen quality, or the last Time test if nothing changed since) → "about 14 min on this PC"; over ~10 min (picture) or ~1 h (video) a question **Start / Make it smaller / Cancel** – "smaller" offers the From – to piece, Draft, or half size, with each one's new estimate. A Make that is quick says nothing extra. The estimate is stored nowhere in the project.
4. **4:5 upright** (V8): 1080 × 1350 next to 9:16 in every size list (`core/presets.py`), named "Upright 4:5 (LinkedIn, Instagram)".
5. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [x] Quick look of the crane demo in seconds on the web machine; From – to renders only the piece; every Make says its time first; 4:5 in the lists
- [x] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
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

**Chat / date:** Claude Code on the web, 4 Dec 2026 · release **0.2.371**

**What changed:**
- **V1 Quick look** – `blender/quick_look.py` + `fresing.make_quick_look` (Make > Animation, above Time test, with
  Open and the one-line note "the 3D view's own drawing … not a real render"). Blender's viewport render
  (`render.opengl(animation=True, view_context=True)`) of the largest 3D view through the camera, 540 px on the short
  side in the video's shape, MPEG-4/H.264, `<project>_<animation>_quick_look[_a-bs].mp4` in the Renders folder; builds
  the film first when it is not built; camera view, shading (Rendered → Material preview), overlays, gizmos, size,
  fps, timeline Start / End and the output settings are put back. No window (background, PC check on a server): a
  plain line, nothing made.
- **V2 From – to** – `FRAnimation.piece_on / piece_from / piece_to` (choices; ticking it fills From – to from the
  timeline's Start / End, the whole film when they cover it), drawn under File in Make > Animation with "Renders
  12.0 – 14.5 s (60 frames)". A queue job keeps its piece (`FRQueueJob.piece_first / piece_last`, in queue.json too);
  the queue renders only those frames (`queue.job_piece`), a piece is its own job (not "already in the queue"), its
  label and file name say the piece (`_12.0-14.5s.mp4`, so it never overwrites the whole film); a piece leaves out the
  title / end card, picture cards and music (captions and labels keep their times: `video.for_piece`,
  `steps_for_piece`). The Time test renders the piece's first frame and a middle one and counts only its frames. Build
  & play is untouched (it still plays the whole film; From – to keeps its own two numbers). Frames: frame f is at
  (f − 1)/fps, halves round up (`core/estimate.piece_frames`).
- **V3 The time first** – `core/estimate.py` (no Blender: the model, words, when to ask, the smaller choices) +
  `blender/estimate.py` (the measurement and the question). The measurement: two small renders of the camera's picture
  (¼ of each side, ≥ 160 px) at 16 samples with adaptive sampling off – cold (scene loading) and warm (persistent
  data) – plus one frame change; settings put back; kept 30 min while the scene, its looks, camera, shown meshes and
  device stay the same; never in the project. A video uses the last Time test of the same quality, size and piece when
  no step changed since. Said by Render image, Render animation (queue_add ANIMATION), a queued picture, Start queue
  (the whole queue) and Turntable: " – about 14 min on this PC" on their start line; under a minute nothing.
  A picture over ~10 min or a video / queue / turntable over ~1 h asks (a popup menu): **Start (time)**, **Make it
  smaller:** Only a piece (the timeline's Start – End, or the first 5 s of a film over 10 s) / Draft / Half size, each
  with its new time – a click changes that setting and asks again – and **Cancel**. Only a click measures (`invoke`):
  scripts, background runs and event-simulated tests do not (`FRESING_ESTIMATE_TEST=1` turns it on for tests,
  `FRESING_NO_ESTIMATE=1` off). `ADAPTIVE` = 0.9: measured on the test crane at Draft (below).
- **V8 4:5** – `upright` "Upright 4:5 (LinkedIn, Instagram)" 1080 × 1350 next to 9:16 in the Picture's Format and the
  video's Shape. Both enums now carry explicit numbers (`presets.FORMAT_NUMBERS`): the old items keep theirs, upright
  = 13 (Picture) / 3 (video) – recorded in `tests/data/compat/fields.json`.
- Appends: function entries `animation.quick_look`, `animation.piece`, `queue.time_first` (+ `scene.shapes` and
  `queue.time_test` changed=), PC-check line `video.quick_look` (MIN_LINES_FULL 193), tour stop `quicklook` (crane set,
  `shapes` changed=; MIN_LINES_TOUR / MIN_CHECKS tour 140), real-app test `quicklook` (group motion, 15 checks), guide
  sections `film-piece`, `quick-look`, `time-first` + 4:5 in Image size and Make the video, compat field lines.

**Tested and measured** (4-core web machine, no graphics card; test crane `test_crane_a.step` unless named):
- Quick look in the real app (xvfb, 3D view drawn by the processor): the 4 s film (97 frames, 4:5 540 × 676) **17 s**;
  the piece 0.5 – 1.5 s (24 frames) **4.3 s**; the view put back. Stress model (11,228 parts, `stress-model` release,
  imported Draft in 144 s): its 5 s film (126 frames) **338 s** with the build, **284 s** built (2.3 s a frame) – on the
  owner's RTX 3090 the 3D view draws far faster (expected, not measured). The demo "Vessel in a wind park" was not
  measured.
- Estimate vs a real render (bpy module, Draft 540 × 676, the piece 13 – 36 = 24 frames): the render took 325 s; the
  measurement took 1.4 s and said 254 s with ADAPTIVE 0.7 → set to 0.9 (≈ 326 s). PC-check line: estimate "under a
  minute", the 3-frame piece rendered in 40 s. Stress model: measurement 4.9 s; Draft 5 s film ≈ 2 h, a Final HD
  picture ≈ 17 min (→ it asks). In the real app the Draft crane film said "about 31 min", Final 1080p "about 22 h"
  and asked; Make it smaller > Draft → "about 2 h" and asked again.
- Tests: `tests/test_estimate.py` (17, pure Python), `tests/test_film_piece.py` (11, bpy: fill from the timeline, a
  piece is its own job, the queue renders only the piece + MP4 frame count + 4:5 size, the Time test counts the piece,
  says / asks / choices / smaller, never stored, quiet in scripts, a real measurement < 30 s and settings put back,
  Quick look without a window, both size lists, Make > Animation draws), `tools/ui_test_quick_look.py` 15/15,
  `tests/test_tour.py` 163 passed, PC check line OK (42 s), tooltip report clean, compat fields OK.
- GitHub: 2 `[full run]`s – the first red (4 causes: the Time test's middle frame of the whole film moved from 24 to 25;
  'Time first' had no short label for the favourites bar; the PC-check line's since= ahead of main; the render-stop
  test's child app – no event simulation – measured and asked before its render; plus an older test-order fault the
  new test files uncovered: `test_toolbox_forward` read `test_toolbox_blender`'s last result once both shared a pytest
  group), the second green (run 47446836965, 136 min – queued behind other tasks). After the claim the merge of main ran full (main brought shared files), run 47476013118: one check red – on that runner the measurement read 2.4 s per sample and megapixel (the web machine ~0.9), so even the Draft film came out "about 1 h" and the app asked first instead of queueing it; the test now takes either right answer. Then a full run again, green (run 47479425258, 35.5 min); main fast-forwarded to it (2d5a5643).

**Subagents:** none (the work touched shared files – props, queue, tour, the operators – that stay with the worker).
No independent review: no Windows-only code.

**Owner's check** (on your PC, after the update):
1. Open a project with an animation, click **Make > Animation**, press **Quick look (MP4 in seconds)** – a few seconds
   later the MP4 opens with **Open** (the film drawn as the 3D view draws it). Tell me how many seconds it took.
2. Tick **Only a piece of the film**, set From 2 and To 4, press **Render animation** – 7 Render queue renders only
   that piece (`…_2.0-4.0s.mp4`).
3. Untick it, set Quality **Final** and press **Render animation**: it says "about … on this PC" or, over an hour,
   asks **Start / Make it smaller / Cancel**. Tell me the estimate and the real time when it is done.
4. In 5 Scene & Render > Image size & render, Format **Upright 4:5 (LinkedIn, Instagram)** shows 1080 × 1350.

**Open points / follow-up tasks:**
- **6 Animation's Video box (`ui_motion.py`) is not changed** – it was 0480b's area (not started). From – to, Quick look
  and the last estimate are in Make > Animation; the piece set there also applies to Render animation in 6 Animation.
  0480b (or a small follow-up after it) can draw `ui_video.draw_piece` / `draw_quick_look` / `draw_time` in the Video
  box.
- `ops_motion.py` (0480b's future file) got small additions only: `queue_add` / `queue_start` invoke + `checked`.
- **Render this view** and **F12 / Ctrl+F12** (`lock.py`, 0518's area) do not say their time yet; the Time test does
  not ask (it renders two frames). Product video (0480a) and the web 3D export are not covered.
- The estimate's `ADAPTIVE` share is one number from the crane at Draft; Final on a real model and the GPU path are not
  calibrated (the owner's check step 3 gives the first numbers). The first frame on a GPU includes the kernel load the
  measurement sees as `setup`.
- The measurement is noisy between machines: on one GitHub runner it read ~2.4 s per sample and megapixel, about 3 x the web machine's, for the same crane (the same runner kind's real render time was not measured). The owner's check step 3 shows how close it is on a real PC; if it is far off, measure with more samples or a larger picture.
- No guide picture of the Make > Animation window existed; none made.
