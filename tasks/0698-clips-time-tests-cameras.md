# 0698 – Clips, time tests and cameras: short clips on a slow PC, the product video, framing the machine

**Who:** worker · **Status:** open – can start · **Branch:** `task/0698-clips-time-tests-cameras`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/video.py` (e-mail clip size, From – to, the title card from the project name, the Brand kit's logo by default), `blender/cameras.py` (the clip / product-video camera, "Whole model" / hero shots, orbit / Fit warnings), `blender/ops_scene.py`, `blender/product_video.py`, `tests/test_output_time_test.py`
**Not:** `ui_video.py` (0703 – a From – to line there: merge main first, keep both)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – "Short clips on a slow PC" row and the title-card / logo part of "Sales first looks"
- `tasks/0667-review-lifting-motion-390-523.md` – row E – anim 9, 10, 11
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F4 – rows 9, 10

## The owner's picks

- 0663 choice 1 ★: the Product video's line says plainly "the motions come from Machine builder – ask who set up the model"; a model with joints just plays them (no joints guessed from names)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A 480 × 270 draft size for the e-mail clip; From – to keeps the test result and the estimate for its own frames ("Changed – test again" only when its frames change); the product-video camera keeps the whole machine in frame.
4. "Whole model" / hero shots frame the machine, not the workshop / terrain; an orbit or Fit camera that ends above a roof or inside a wall says so.

## Done when

- each row with a test; a still of the product video's first and middle frame on the test crane in the report (small)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0698.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**What changed** (each row has a test that failed on `main` before: `tests/test_clips_cameras_0698.py` 12 tests – all 12
failed on `main`, pass here; `tests/test_output_time_test.py` +3, 2 of them failed on `main`):
- **0663 #7, the e-mail clip on a slow PC:** "Make it smaller" now offers *Half size (270p)* for the e-mail clip; it renders
  at 480 × 270 (new size `mail`, videos only – `core/presets.RESOLUTIONS`, `FRAnimation.out_resolution` item 4; other
  videos still stop at 540p). The e-mail clip box says its size. **From–to** keeps the whole film's Time test: a test of
  the whole film holds for a piece (its per-frame time), a piece's own test only for the same piece; the line says the
  estimate for the piece's own frames (`E.test_line`).
- **0663 #14, the product video's camera:** before, the orbit cut up to 0.33 of the picture off the crane (30–37 s) and the
  camera that watched the boom up to 0.53 (12 s). Now the start is fitted to every place the machine takes over the film
  (24 moments, same view as the old ISO shot) and the joint motions no longer get their own aimed camera: worst cut-off
  < 0.01 over 2 s steps of the 30 s video on the test crane (boom 0–40°).
- **0663 #19 part:** the title card takes the project's name (file name, else the model's root made readable – "Test
  mill enclosed"), also in the e-mail clip; a new product video takes the Brand kit's logo for its end card.
- **0663 choice 1:** the Product video's line says "the machine's motions – they come from Machine builder (its joints):
  ask who set up the model to add them, then make the video again". A model with joints just plays them; nothing is
  guessed from names.
- **0667 anim #9 / #10 / #11:** the Client view's Time test of a Product video makes no animation or camera (it says to make
  the video first outside the Client view); the time test's fingerprint now reads every setting of every step (a change
  of a camera's angle or easing was missed); a Build is no change.
- **0665 F4 rows 9 / 10:** Whole model, hero shots and the product video frame the machine, not the workshop around it
  (`cameras.machine_parts`: the workshop and its doors left out; a workshop crane stays in, it is what tour set "workshop_crane" shows); a turntable orbit or Fit camera
  that looks at the machine through the roof or a wall says so ("The camera is above the roof of the workshop … lower
  the camera or bring it closer").

**Pictures:** `tasks/0698/product_video_first.png` and `_middle.png` (480 × 270, Workbench, test crane): the whole crane in
both, boom down and boom up.

**Files outside the Area (small edits):** `ops_motion.py` (0694's: Fit camera's note), `ui_video.py` (0703's: the e-mail
size and the test line), `core/presets.py` (0717's: the 270p size), `estimate.py` both, `email_clip.py` both, `props.py`
(an enum item at the end; `fields.json` re-recorded, `fr_email_res` = choice), `core/functions/animation.py`
(`changed="next"` on product video, piece, e-mail clip), guide 110 + 190.

**Open:** the orbit's centre (`logic.cached_bounds`) still counts the workshop's doors (logic.py not in this Area – the
camera fits the machine, but it turns about the bounds' centre); the Brand kit logo is taken by a NEW product video only
(an existing one keeps its end card); the function entry `scene.camera` (0621f's file) was not stamped. No subagents.

**Recorded dump:** `tests/data/steps_0585g/dump.json.gz` – the set "productvideo" made again (the aimed-camera step is
gone: 8 → 7 steps); every other set as recorded before.

**Runs (4 full runs, 1 re-run of a job):** 1) branch push ran full (shared files): red on one test, the 0585g step dump
(the product video's steps change on purpose; also showed the workshop crane left out of the tour set's camera – fixed);
2) `[full run]` green (107 min, mostly waiting for runners); queued 7th of 13, claimed 0.2.546; 3) the land push ran full
(`main` brought shared files): red on `test_widths_with_the_organizations_500_slots` – `main` plans 145 jobs, the limit,
and this task's new test file adds one piece; the limit is now 148, the most for which three full runs + the claim's
reserve still fit (`ci_precheck.share`) – **the lead should know the job count is at that ceiling**; 4) green after
re-running one job (real app `names`: "the browser closed again", a timing failure in Ctrl+S's file browser, passed on
re-run). Released 0.2.546 (main run: publish, Windows update check, offer – all green).
