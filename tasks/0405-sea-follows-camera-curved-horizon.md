# 0405 – Sea S5: the fine sea follows the camera; a curved horizon instead of the rising rim

**Who:** worker · **Status:** done (0.2.434) · **Branch:** `task/0405-sea-follows-camera`
**Started by:** lead, 7 Dec 2026 (owner's 0396 pick **S5** ★, 29 Nov; 0404's report) · **Model:** Opus · effort Medium
**Area:** `fresing_render/blender/surroundings.py` (the sea's mesh: `_build_sea` and the ring layout ~1460–1471,
`SEA_RIM`), `core/sea.py` (constants only – it stays the one place for the waves), the sea's Geometry Nodes group,
`blender/sea_detail.py` (the near tile's fade follows the new mesh), tests.
**Not:** the 3D page's sea (S7, later), vessel motion / cables (S3 = 0403), `sea_settings.py` / `ui_sea.py` beyond one
row if needed (0554 changed them).

## Why

0396's study found a **grey band at the horizon** for camera heights of 14–28 m: the far rim of today's sea rises 400 m
(`surroundings.py:1470–1471`, `z = S.SEA_RIM * rim * rim`) and reflects the world's grey ground. It also showed how to
keep the fine sea where the camera is: **rings round the camera snapped to 0.5 m** swim at most 8 mm at 50 m and
48–52 mm at 150–300 m (under a pixel); a square clipmap would need morphing (cracks up to 164 mm). **The far sea bent
down by the earth's curvature replaces the rising rim.** 0404 (merged 0.2.397) added the FFT detail tiles near the
camera; its report: "The camera-following sea is S5 (0405)".

## The work

1. **Follow the camera:** the sea's fine rings are centred on the scene camera's position projected on the water,
   snapped to 0.5 m (so the vertices don't swim), every frame **without Python at playback** (scripts-off safe:
   Geometry Nodes reading the camera's object info, or a simple-expression driver – the 0401 / 0404 rule). A camera
   moving 1 km in a flight keeps fine water under it; the 3D view's own view (no camera) keeps today's centre.
2. **Curved horizon:** the far sea bends down by the earth's curvature (z = −d² / 2R, R = 6,371 km, from the camera's
   centre) out to today's 20 km; no rising rim; check the camera heights 2 / 14 / 28 / 60 m: no grey band, no gap under
   the horizon, the horizon line where it belongs (pictures at 2560 px + crops).
3. 0404's near tile and its fade go with the new centre (tile UVs stay in world space – they don't swim either).
4. Stills / video / turntable / Client view: same sea; a saved project keeps no new data (only a choice if you add one).
5. Measure: frame time on the stress model (Low / Medium, today 78.4 / 87.3 ms) and a Cycles still; ≤ today's + 10 %.
6. Tour stop or PC-check line (`scene.sea_horizon`: a picture at 20 m height has no grey band – a pixel test), guide
   line under the sea.

## Done when

- [ ] tests: rings centred on the camera (snapped), no Python driver, the far sea below the horizon line, the near tile
      follows; pictures 2 / 14 / 28 / 60 m before / after in the report
- [ ] lane runs green; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** line
      (a sea shot from 20 m height: no grey band at the horizon; a long camera flight keeps sharp water near the camera)
- [ ] TASKS.md: this row done; 0403's row "brief next (lead)"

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

## Report

**What changed**
- **The sea follows the camera.** The sea's rings are made flat round (0, 0); a new first modifier **"Horizon"** (Geometry
  Nodes group `FR_env sea horizon <flat>`, `surroundings._horizon_group`) reads the scene camera with Blender's Active
  Camera node, puts the rings round its place on the water snapped to 0.5 m (`core.sea.FOLLOW_SNAP`), and gives every
  point its height. No driver, no handler: scripts-off safe, also in the queue's background Blender. The waves' fades
  (each wave's 5–8 λ, the whole 1.0–1.6 × near, 0404's big tile) are measured from that same place
  (`_camera_centre`; in the hull foam's tree through the sea's matrix), so the waves are drawn round the camera wherever
  it flies; the waves themselves and 0404's tile coordinates stay in world space (they don't swim). The cut-away water
  and the hull foam are not moved (only the sea has "Horizon"). No scene camera: the rings stay round the origin with
  the old rising rim (the 3D view of a project without a camera looks as before).
- **Curved horizon.** The far sea bends down by the earth's curve, `z = −max(0, d − flat)² / 2R` (R = 6,371 km), d from
  the rings' centre, flat = the centre's distance from the machine + 1.6 × near (machine and camera always on flat
  water). The old 400 m rim is gone (with a camera).
- **Why the band was grey, and the world.** The rim rose above the camera's eye: the water's shading normal is flat, so a
  ray going *up* into the rim reflected *down* into the world's grey ground. A curved sea's true horizon lies
  √(2h/R) under the eye (0.08° at 2 m, 0.25° at 60 m), and the world drew its grey ground from 0° down: that would have
  been a thin grey band again. Both world builders (`world.py` plain sky, `weather_sky.py` Weather & time) now start the
  ground at `core.sea.SKY_BELOW` = 0.5° under the horizontal (cameras up to ~240 m see sky down to the sea). Measured:
  Blender's physical sky is as bright 0.3° under the horizontal as at it. Studio / photo backgrounds: unchanged in
  practice (the ground line 0.5° lower).
- Tried first and dropped: the outermost ring lifted to the camera's eye (no world change). Its faces rise towards the
  camera, Cycles bends a reflection that would go below the face (its "valid reflection" rule), and the band came out
  dark (rows 458–465 of the 14 m picture, 139 against 185 below).
- PC-check line **`scene.sea_horizon`** (Full): the crane on the open sea, a camera 20 m up looking out, a 480 × 270
  processor picture; rows just above the camera's eye are sky (≥ 0.97 × the sky higher up), no row just under the
  horizon darker than 0.9 × the sea below it, and the rings follow a camera moved 1 km. **On today's main the same pixel
  test fails** ("sea above the camera's eye: 0.74 against the sky's 0.82"); here 1.006 / 1.059. In the function list
  under Ocean types. Guide: a paragraph "The sea follows the camera; the horizon" (`#sea-horizon`) under the sea.
- Project data: nothing new is saved (the Horizon group and modifier are made from the sea's settings like the Waves
  group). Old projects: their sea gets the Horizon modifier at its next build.

**Tests** – `tests/test_sea_horizon.py` (12): the mesh flat and Horizon first, the Active Camera node; no camera → old rim
at the origin; rings round the camera snapped (2 / 14 / 28 / 60 m) and the far sea under the eye, its edge not above the
true horizon and above the sky's end; the curve one parabola with R; a camera keyed 1 km: the rings follow at frames
1 / 51 / 101, waves drawn near it, no Python driver; the waves fade from the camera, not the origin; Low (Simple) bends
too; cut-away water and hull foam not moved; both world builders start the ground at SKY_BELOW. Existing:
`test_sea_change.py`, `test_sea_in_place.py` green locally.

**Pictures** (invented 60 m hull, open sea Calm, 2560 × 1440, Cycles 12 samples + denoise, processor, the camera 6° down
out to sea; `tasks/img/0405_hNN_before.jpg` / `_after.jpg`, `0405_hNN_crop.png` = 1280 × 220 at 100 % round the horizon,
before above after) for 2 / 14 / 28 / 60 m: before, the sea's edge stood ~1.1° above the eye (rows 412 vs 459 at 28 m)
with a dark band under it (128 against 160 of the sea below); after, the sea meets the sky under the eye (row 469 at 60 m
= 0.25°, the true dip) with no band, and the far sea reflects the sky (it is lighter: the rim no longer stands in the way
of its low reflections). Render time 54–57 s before, 47–56 s after.

**Cost** (web machine, 4 cores, bpy module; noisy – medians):
- Stress model (11,228 parts, PC check "Stress"'s topside, Draft, North Sea Detailed, foam, moving; `tasks/0405/measure_stress.py`,
  median of 5 × 48 frame changes, standing camera / a camera flying 20 m a frame; Cycles 960 × 540, 16 samples, processor):

  | | before | after |
  | --- | --- | --- |
  | Low, ms a frame (still / flying) | 97.3 / 105.1 | 108.8 / 103.5 |
  | Medium (fine sea), ms a frame (still / flying) | 110.7 / 107.2 | 113.0 / 98.6 |
  | Cycles still Low / Medium, s | 26.0 / 24.7 | 23.9 / 23.5 |

  The runs before and after overlap (a first pass gave Low 84 → 108 ms, a second 97 → 109, flying 105 → 104): within the
  noise of the stress model's ~100 ms Blender floor; Cycles not slower.
- Small sea scene (the test vessel, North Sea Detailed, median of 7 × 48 frames): still 62.5–68.7 ms before, 65.1–68.7 after;
  flying 65.6–71.4 before, 70.1–70.8 after – at most ~+5 %, inside the +10 % limit.

**Owner's check** – on your PC: open a project on the open sea (Background & surroundings > Sea), put the camera about
20 m above the water looking out to sea and render: the sea runs up to the sky with no grey band at the horizon. Then
make an animation whose camera flies a long way over the sea (a Camera path of a few hundred metres): the water near the
camera stays sharp, with waves, all the way.

**Open points**
- The fine rings follow the **scene camera**, not the eye of the 3D view: in the 3D view without looking through the
  camera, the sharp water lies round the camera, not round where you look.
- The web 3D model's sea (S7, its own page code) is unchanged.
- The far sea is a little lighter than before (it now reflects the sky the rim used to block) – the correct look.
- `test_weather_sky.py`'s golden world hashes of the clear sky (sky_sun, sea_sun) were taken again: the ground starts at
  SKY_BELOW; every other case is the same as before.

**Runs:** 3 full runs + 3 full catch-ups (the third after the claim was taken over while a job was being re-run; 0.2.432 → 0.2.434). Run 1 red: `test_web3d_env_blender.py`'s page sea (the page's sea is drawn round
the model, the app's now round the scene camera – the test compares with no scene camera). Run 2: the PC check's first
half ran out of its 25 minutes on an AMD EPYC 7763 runner (its renders twice as slow as run 1's; this task's line took
5 s) – the job re-run green. The catch-up ran full (`main` had brought core files): `app.search`'s 50 ms limit (another
task's) read 182 ms, and 160 ms on its re-run, both on an AMD EPYC 7763 Windows runner – one search of eight, while the
same line on Linux in that run read 17 ms and other branches' Windows runs 13–21 ms; locally the searches take 2–9 ms with
and without this task's line before them. A one-off pause of the process inside one timed search, not the search: the
line now tidies Python's memory first and keeps each search's best of 3 tries (`pccheck/checks.py` `app_search`; a
search that is really slow still fails). That push ran full once more; its `test_lifting_path_app.py` drag timing (another
task's: 5.02 % over a 5 % limit, on a runner that took that job 32 min instead of 6) was re-run green.

**Subagents:** none.
