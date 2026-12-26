# 0452 – Pictures keep the model in view: format change, mist, saved scenes

**Who:** worker · **Status:** done – released as 0.2.330 (3 Dec) · was: open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0452-scene-format-fit`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B2 G4 (row 9 goes to 0362); + wave 2: B4 row 19; B6 rows 2, 15) · **Model:** Opus · effort Medium
**Area:** `blender/cameras.py` (fit after a format / orientation change), `blender/states.py` (`OUTPUT_KEYS` ~278, the Use box), `blender/weather.py` (Sea mist preset, the "Visibility 1.5e+04" words), their tests; `blender/ops_scene.py`, `blender/ui_weather.py`.
**Not:** `surroundings.py` (the Sea chain 0397 → 0401 …; the Person prop's place is 0362's row), `render.py` (0444).

## Why

Sales switched to the 9:16 social-story format and the crane was cut off; the Sea mist preset gave an empty grey picture
of the park; "Use" on a saved scene quietly changed the picture size, quality and weather while its box said only
"Colours / Pose / Visibility: as saved".

## Do

Rows: `tasks/0440-ai-user-tests-b2.md` rows 8, 10, 11 (pictures `tasks/0440/s4_upright_cut_person_edge.png`, `s5_mist_overview_night.jpg`); the
owner's pick P10 in the same report is not picked yet – keep today's "Use sets the picture" behaviour and only say it.

1. **Row 8:** after a format or orientation change the active camera is fitted so the model stays in the picture (or
   the row offers "Fit to the picture" in one click – say which and why).
2. **Row 10:** Sea mist keeps the subject: visibility from the active camera's distance to the model, or a hint row
   ("the mist hides what is further than 1.5 km"). Plain words for the visibility number.
3. **Row 11:** the box under Saved scenes lists what Use changes: "Picture: HD (1080p), Final · Weather: clear" too.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

4. **`tasks/0457-ai-user-tests-b6.md` row 2 (lost work):** Build & play keeps the background and light look the user chose, or says so as it does
   for the sea: `states.start_scene_changes` ~337 also compares the surroundings and the light look; the Background
   and Light-look rows call `ops_scene.draw_start_scene` ~355 (where those rows are drawn in `ui.py` – 0359's – after
   0359 has merged, or leave the line for the report).
5. **`tasks/0455-ai-user-tests-b4.md` row 19:** one name per weather preset (the picture grid's word = the list's), the picture is a button, a
   note when weather changes overlap. **`tasks/0457-ai-user-tests-b6.md` row 15 (part):** "1 weather change" (`words.plural`).

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

**Running beside it now (1 Dec 22:xx – one owner per file; replaces the older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
**The repository moved to `Fresing-nl` on 1 Dec. Until 0384 has merged, `tools/ci_status.py` on `main` still calls
`smholte/cad-render-animation`, which a web session's proxy refuses (claim, run status, logs).** Do your local work
first; **before your first `tools/ci_status.py` call, merge `origin/main` into your branch once
`git show origin/main:tools/ci_status.py | grep -c Fresing-nl` prints more than 0** (if it prints 0, keep working
locally and check again later). 0384 changes only address lines (in `learning.py` and `ui.py` among your files) – a
conflict there: take 0384's line.
**0384** org move steps 10–11, merges first (address lines: CLAUDE.md, docs, `core/repo.py`, `about.py`, `updates.py`,
`outputs.py`, `installed_apps.py`, `core/house_*.py`, `core/toolbox.py`, `core/tbf/`, `learning.py`, `ui.py`, the
installer, `tools/ci_*.py`, `tools/build_site.py`, `tools/assets_check.py`, `site/`) · **0342** import options
(`importer/runner.py`, `step_reader.py`, `step_meta.py`, `build.py`, `import_settings.py`, `core/import_options.py`,
`reimport.py`, `settings_store.py`, `ui_settings.py`) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) ·
**0409** drum side (`spool.py`, `core/spool.py`, `paths.py`, `core/paths.py`) · **0422** animation edits
(`animation.py`, `ui_motion.py`, `ops_motion.py`) · **0424** lifting (`lifting.py`, `lifting_zones.py`,
`core/lifting_zones.py`, `core/lifting_path.py`) · **0434** learning sets (`tour.py` sets, `tools/tour_versions.py`) ·
**0435** PC check orbit (`pccheck/stress.py`, `pccheck/orbit_child.py`) · **0445** queue (`queue.py`,
`ops_queue_schemes.py`, the queue rows of `ui.py`) · **0446** lessons (`lesson.py`, `highlight.py`, `lessons/`) ·
**0447** Learning hub (`learning.py`, `ops_learning.py`, `ui_tour.py`, `ops_tour.py`, `hub_progress.py`) · **0448**
start + set-up (`first_setup.py`, `locations.py`, `core/locations.py`, `ui_setup.py`, `ops_setup.py`, `panels.py`,
`backups.py`, `core/backups.py`, `ops_backups.py`) · **0449** Client view (`lock.py`, `ui_left.py`, `quiet.py`,
`ops_workspace.py`) · **0451** product video (`product_video.py`, `ops_product_video.py`) · **0452** pictures
(`cameras.py`, `states.py`, `weather.py`, `ops_scene.py`, `ui_weather.py`) · **0453** engineer points (`ops_tracks.py`,
`tracks.py`, `weld_symbols.py`, `core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py`, `place.py`) · **0454** sales
points (`ui_web3d.py`, `web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`,
`core/web3d_env.py`) · **0459** house looks (`logic.py`, `ui_top.py`) · **0461** G43 (`gcode.py`, `core/gcode.py`,
`core/toolchange.py`) · **0462** CNC Check (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
`ops_toolpath.py`) · **0463** Save as (`project_name.py`) · **0469** what a joint moves (`joint_show.py`;
`pccheck/stress.py` after 0435).
**Shared, additive only:** `props.py` (0342, 0422, 0451's index names), `pccheck/checks.py` (0435, 0461),
`core/functions.py`, `ui_topbar.py` (0447), the guide, the function list, CHANGELOG. **Waiting, not started:** 0460
(after 0422), 0450 (after 0434), 0468's T2–T6, 0467, 0287, 0360, 0370 – do not touch their planned files beyond your
Area.

**Running beside it (30 Nov 10:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has
merged frees its files):** **0416a** checked format list – holds the claim for 0.2.298 (`core/compat.py`,
`blender/compat.py`, `core/compat_fields.py`, `tools/compat_fields.py`, `__init__.py` line) · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting*.py`,
`welds.py`, `weld_cad.py`, `decals.py`, `pccheck/stress.py`) · **0350a** old-project cleanup (`gcode.py`,
`toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`, `ops_waycover.py`, `props.py`) ·
**0358** assets P4 (`core/locations.py`, `about.py`, `assets_install.py`, `ui_assets.py`, `ui_settings.py`, installer,
`tools/ci_*.py`, `tools/build_release.py`) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0399** (`ops_motion.py`, `setup_crane.py`, test-mill
STEPs) · **0408** (`paths_sea.py`, `core/catenary.py`, `core/paths.py`) · **0410** (`ui_material_picker.py`,
`core/material_labels.py`) · **0412** (`lifting_plan.py`, `ops_lifting*.py`, `ui_lifting.py`, `core/places.py`,
`core/dxf.py`, `core/pdf.py`, `core/lifting_*.py`) · **0413** (`core/house_*.py`, the example house) · **0419**
(`project_lock.py`, `project_name.py`) · **0420** (`learning.py`, `ops_learning.py`, `core/assets_small.py`) · **0421**
(`lock.py`, `context_menu.py`, `keys.py`, `measure.py`, `ops_measure.py`) · **0423** (`ui_left.py`, `ui_top.py`,
`lead_motions.py`, `house_import.py`, `lock.py`) · **0425** (`clash.py`, `ui_clash.py`, `core/clash.py`, `data/lifting/`)
· **0426** (`ops_demo.py`, `ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`, `welcome.py`) · **0427**
(`liquid.py`, `ops_liquid.py`, `longjob.py`) · **0429** (`quiet.py`, `ops_workspace.py`) · **0430** (`web3d.py`,
`lightbake.py`, `ui_locations.py`, `web/fr_page.js`) · **0431** (`animation.py`, `coolant.py`, `doublearm.py`,
`fade.py`, `house_bake.py`, `joint_show.py`, `linkages.py`, `remove.py`, `section.py`, `sequence.py`, `tree_maps.py`) ·
**0432** (`finishes.py`, `core/finishes.py`) · **0433** (`gcode.py`, `ui_gcode.py`, `core/gcode.py`, `liquid.py`) ·
**0437** (`toolbox_inbox.py`, `ui_house.py`, `core/tbf/`, `core/toolbox.py`, installer) · **0438** (`tools/ci_status.py`)
· **0442** (`materials.py`, `marine_looks.py`, `toolmarks.py`, `weather_look.py`) · **0340** from today (`importer/`,
`build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`, `reimport.py`, new import-settings files).
Waiting, briefed: 0422 (`animation.py`, `ui_motion.py`, `ops_motion.py`), 0424, 0434 (`tour.py` sets), 0435.
**This wave (0444–0454) – one owner per file:** 0444 render (`ops_main.py`, `ops_render_view.py`, `render.py`,
`files.py`, `ops_make.py`, `ops_decals.py`) · 0445 queue (`queue.py`, `ops_queue_schemes.py`; the queue rows of `ui.py`
after 0359) · 0446 lessons (`lesson.py`, `highlight.py`, `lessons/`) · 0447 Learning hub (`learning.py`,
`ops_learning.py`, `ui_tour.py`, `ops_tour.py`) · 0448 start and set-up (`first_setup.py`, `locations.py`,
`core/locations.py` after 0358, `ui_setup.py`, `ops_setup.py`, `panels.py`, `backups.py`) · 0449 Client view 4
(`lock.py`, `ui_left.py`, `quiet.py`, `ops_workspace.py`) · 0450 crane learning set (`tour.py` crane set) · 0451 product
video (`product_video.py`, `ops_product_video.py`, `props.py` index names) · 0452 Scene & Render (`cameras.py`,
`states.py`, `weather.py`) · 0453 engineer small points (`ops_tracks.py`, `tracks.py`, `weld_symbols.py`,
`core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py` after 0350a) · 0454 sales small points (`ui_web3d.py`,
`web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`).
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **0416a merges first:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.
**When 0438 has merged:** a claim with no push for 45 min and no run going is taken over by the next `--claim` – keep
pushing while you hold it.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 2 Dec 2026.

**What changed:**
- **B2 row 8 – fixed (automatic, not a button):** a new Format / Orientation / Custom size moves the active camera
  along its own view until the whole model fits (`cameras.keep_in_view`, called from `props._output_changed`). Why
  automatic: the tester only pressed Render after the format change; a button would be one more thing to find. Only
  when the whole model was in the picture before (a close-up on purpose stays), never for the animation camera, a
  camera with keys, a parent or a constraint, and never while a saved scene's Use puts back its own camera and size
  (`cameras.hold_still`). A camera the app fitted and nobody moved since follows every later shape (typing a Custom
  width before its height made a 64 x 1080 picture for a moment; found by `test_studio_cameras.py`).
- **B2 row 10 – fixed (hint + one click):** when the active camera is further from the model than Visibility, the
  visibility line in Weather & time turns into a warning with **Clear the air** (tooltip: "The air hides what is
  further than 1.5 km: camera 'Park overview' is 2.1–4.8 km from the model, so all of it fades into grey"). The
  button sets Visibility to 1.25 x the far side and thins the sea mist by the same share. The preset itself is not
  changed (a mist that hides is sometimes wanted). Plain words: start-scene notes say "Visibility 15 km → 1.5 km",
  never "1.5e+04" (`states.distance_words`).
- **B2 row 11 – fixed (P10 not picked, Use still sets everything):** the box under Saved scenes adds "Picture:
  Presentation 16:9, HD (1080p), Final" and "Background, weather: Quayside · Grey sea, 13:00"; the hint above the
  list says Use sets all of it.
- **B6 row 2 – fixed:** Build compares and names the start scene's background, light and sky too ("Background Vessel
  deck → Quayside"); the box with **Save into start scene** shows under the Light look buttons and under Background;
  saving keeps the whole look together (background colour, light, sky, turn, strength, sun height, exposure, floor).
- **B4 row 19 – fixed:** one name per preset (Grey sea, Sea mist, Thunderstorm, Snow, Hot and calm – the same under
  the buttons, in the lists, in a step's name); the big picture of the weather in use is a button (Blender's picture
  view: click it, every preset as a picture, click one = the preset button's operator with its undo step); the
  Change-in-a-video box names overlapping changes ("Thunderstorm 2–7 s and Hail / sleet 6–11 s – they blend while
  both run"). Blender draws pictures in ordinary buttons at 16 px (CLAUDE.md), so the small grid of pictures became
  one big clickable picture + name buttons.
- **B6 row 15 (part) – fixed:** "1 weather change" (`plural`).
- Guide (5 Scene & Render: image size, saved scenes, start scene, weather presets, visibility, change in a video) and
  its three pictures; function list `changed=` on scene.shapes, scene.save, scene.weather_presets,
  animation.weather_change, scene.sea_mist, scene.start_scene_save; PC-check line `scene.format_fit` (Full); tour
  stops start_scene / wx_mist / wx_heat say the new names (weather set re-recorded).

**Tested and measured** (4-core web machine, test crane): `tests/test_scene_format_fit.py` – 13 tests, all failed on
`main`'s code (12; the custom-size one came later –
it fails without this task's second fix) and pass here: social story, close-up / saved scene, custom size
typed in two steps, mist far / near camera, plain visibility words, Use words, Build names background + light, Save
into start scene keeps them, one name per preset, the picture is a button, overlaps, singular. Also green locally:
test_weather*.py (round2 adjusted: no SHORT any more), test_sea_after_build, test_fixes_0120, test_vessel_work,
test_studio_cameras, test_outputs_format, test_render_view, test_functions, test_user_guide, test_places,
test_tour_versions (300+ tests).

**Runs:** 4 test runs of the branch. (1) `[full run]` 46904825697: 2 real faults – the new camera key
`fr_fitted_at` had no line in `tests/data/compat/fields.json`, and the placeholder version 0.2.325 was newer than the
branch's (`test_pccheck`); cancelled by the fix push. (2) The fix push's run looked missing for 45 min (GitHub's run
list lagged), so I started one by hand (46935318067) – that cancelled the push run: one run wasted. It found the
lessons test that read the removed `SHORT` table; also a real-app control timing (Blender's own render stop 3.47 s > 3 s
on a slow runner, not this change). (3) `[full run]` 46945715949: green. (4) After the claim (0.2.330): 46992983766,
mode full (main brought shared core files); one flake (`test_lifting_drawing_independent` PDF read: "truncated
stream", passes locally) – re-ran the failed job: green. Fast-forward of main to ed96ae7.

**Owner's check:** on your PC, demo project > 5 Scene & Render > Image size > Format = Social story 9:16: the whole
ship stays in the view's camera frame. Weather & time > Sea mist with the camera "Park overview": the Visibility line
says "Mist, 1.5 km" with a warning and **Clear the air**; click it and render Draft – the park shows through thin
mist. Saved scenes: the box under the list says Picture and Background, weather.

**Open points:** P10 (should Use set the picture at all) still the owner's pick. The tour has no stop for the format
fit (the PC-check line covers it). The private vessel demo kit is not touched by this change.
