# 0450 – The Learning hub's crane is a clean customer project

**Who:** worker · **Status:** done – 0.2.335, merged 3 Dec · **Branch:** `task/0450-crane-set-clean`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B2 G2; + wave 2: B4 row 5; B6 row 1) · **Model:** Sonnet · effort Medium
**Area:** `blender/tour.py` – the crane set (`_fresh` ~6981, `_camera` ~270 / ~543, the brand contact ~587, the queue ~606–612), the tour fingerprints / versions, their tests; `tour._fresh` and `tour_of_file` for every set.
**Not:** every other set's content (0434 owns the sets' framing; this task changes only the crane set's queue, folder, camera names and contact), `queue.py` (0445), `web3d.py`.

## Why

Sales people copy the Learning hub's crane to show customers. In wave 1 its queue already held 2 jobs that ran before
Mark's own, its 3D page showed "Tour blur / Tour explode …" view names, the video's end card said "www.example.com ·
test tour", and a copy of it exported into the colleague's own Learning hub folder (an absolute path stored in the set).

## Do

Rows: `tasks/0440-ai-user-tests-b2.md` rows 6, 7, 16, 17.

1. **Row 6:** the crane set's build leaves the queue empty; the queue stop adds its jobs when its Go is pressed.
2. **Row 7:** learning projects store no absolute output folder (a relative `//Renders`, or none – `locations.output_dir`
   decides); a second export asks before it overwrites.
3. **Row 16:** plain camera names a customer may see ("Three-quarter view", "Exploded", "Upright", "Soft background").
4. **Row 17:** the brand kit's Contact is empty in the set (the end card shows no placeholder).
5. Check the other sets for the same four things; fix only where it is the same line of `tour.py`, list the rest in Open
   points.

Record the tour fingerprints / versions the change moves (CLAUDE.md section 8).

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row): – **every** learning set, not only the crane:

6. **`tasks/0455-ai-user-tests-b4.md` row 5 + `tasks/0457-ai-user-tests-b6.md`'s known 0440 row 7:** no learning set or lesson project stores an absolute output folder
   (`tour._fresh` ~6968 / ~6981 is shared by every set and by `lesson.new_project` ~817): renders, time tests and the
   3D page follow the saved project ("Renders" next to it, as set up). `lesson.py` is 0446's – if its
   `Lessons/Renders` argument must go, leave that line for the report.
7. **`tasks/0457-ai-user-tests-b6.md` row 1:** a learning set saved elsewhere (Save As to Documents) keeps the Learning hub working:
   `tour_of_file` ~153 must not derive the tour folder from where the file now lies – keep it in the project or fall
   back to the standard hub folder (or the copy says it is no longer a hub project). `ops_tour.py` ~280 is 0447's –
   if a line is needed there, leave it for the report.

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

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

**Chat / date:** worker, Claude Code on the web, 2–3 Dec 2026

**What changed:** (all in `blender/tour.py` unless named)
- Row 6: the crane's build leaves the queue empty; the "queue" and "startlater" stops add their two jobs when Go is
  pressed (`_queue_jobs`, adds nothing the second time). The lessons stop's check leaves the lesson's queue step out
  (the hub opens with an empty queue on purpose).
- Row 7 + B4 row 5 (every learning set and lesson project): `_fresh` stores no output folder (`out_folder` empty), so
  `locations.output_dir` decides ("Renders" next to the saved project). `lesson.py` still passes its `Lessons/Renders`
  argument – now ignored; that line is left for 0446. The 3D page's Export… asks before it overwrites (`check_existing`
  on the operator, `ops_web3d.py`) – the file browser's own warning; not tried in a real window here.
- Row 16: the crane's cameras are "Three-quarter view", "Exploded", "Soft background", "Upright" (`CRANE_CAMERAS`).
- Row 17: the crane's brand contact is empty.
- B6 row 1: `tour_of_file` keeps the tour folder only when the file still lies where the tour made it; a copy saved
  elsewhere uses the standard Learning hub folder. `ops_tour.py` needed no change.

**Tested and measured** (4-core web machine, Linux, bpy): new tests in `tests/test_tour.py` that fail on today's main:
`test_the_crane_opens_clean_for_a_customer` (rows 6, 16, 17), `test_the_queue_stop_adds_its_jobs_at_go`,
`test_no_learning_project_stores_an_absolute_output_folder` (row 7, B4 row 5),
`test_a_hub_project_saved_elsewhere_keeps_the_hub_folder` (B6 row 1). The Go tests of the queue, startlater, schemes
and lessons stops pass. GitHub: full run green (below).

**Runs:** 4 lane/full runs. Red 1: lane run – `tour_versions.json` not recorded + the lessons check counted the queue
step. Red 2: full run 46933454219 – real-app tour: the Start later stop needed a waiting job ("Nothing to render"),
and test suite 2 hit the 40-min limit on slow tests of other tasks (lifting rigging, thor), not mine. Green: full run
46953014546. Then the claim (0.2.335): a full run (main had brought shared files, so no catch-up) green 47164547435, 35 min; main's newer
docs-only commit fast-forwarded without another run of its own tests. 6 runs in all.

**Owner's check:** open the Learning hub's crane (Fresing > Learn… > Crane > View): 7 Render queue shows an empty
list; 5 Scene & Render > Web 3D model > Export… proposes a "Renders" folder next to the project, and the page's views are
"Three-quarter view / Exploded / Soft background / Upright"; the brand kit's Contact is empty. Press Go on the
"Render queue: picture + video" stop: two jobs appear.

**Open points:**
- Row 7 second half (asks before overwriting) is Blender's own file-browser warning; check once on your PC.
- Saved-scene names stay "Tour view" in every set (many stops use the name); other sets' cameras are still named
  "Tour view" / "Tour …" – the same line of `tour.py` per set, left for a follow-up with 0434's framing.
- The hub file is still called "Test tour <version>" (row 16's file name): the Learning hub's, 0447's.
- `lesson.py` ~1049 still passes `Lessons/Renders` (ignored now): 0446 can drop it.
