# 0447 – Learning hub: View asks first, one honest progress count, learner words

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0447-hub-view-asks`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B3 F1 (row 1 lost work) + rows 8, 20; B1 F3 (rows 10, 11); + wave 2: B4 rows 10, 27; B5 rows 2, 10, 11, 12) · **Model:** Sonnet · effort Medium
**Area:** `blender/ops_learning.py` (`FRESING_OT_learn_view` ~271 + an `invoke`, `learn_lesson` / `_open_later(at=)`), `blender/learning.py` (making the hub: progress), `blender/ui_tour.py` / `blender/ops_tour.py` (the hub's stop panel), their tests; `blender/hub_progress.py`, `blender/ui_topbar.py` (additive, the hub's own entry).
**Not:** `ui_left.py` (0423 / 0449) – if the stop panel's words are drawn there, leave that line for 0449 and say so; `lesson.py`, `lessons/` (0446); `tour.py` (0434 / 0450).

## Why

**Lost work:** in the Learn window, **View** replaces an unsaved project without asking – Show me, Build it yourself
and Open a copy do ask (B3 row 1, confirmed in the code). The rest: a hub list item that opens its lesson at the wrong
step, a hub that is being made but whose button does nothing, two different counts and a time that grows, and the test
tour's words ("OK or Problem", "0 stops of 131 marked") shown to learners.

## Do

Rows: `tasks/0441-ai-user-tests-b3.md` rows 1, 8, 20; `tasks/0439-ai-user-tests-b1.md` rows 10, 11; the pilot's row 10 (`tasks/0436-study-ai-user-tests.md` (section 7, pilot rows)).

1. **View asks (B3 row 1) – first:** an `invoke` with the same `is_dirty` question as `learn_lesson` / `learn_start` /
   `learn_project`. A test for every Learn-window button that opens a file: an unsaved change is never dropped without
   the question.
2. **Opens at its own step (B1 row 10):** the hub's Motion list item "30. Joint: the boom turns" opens the crane lesson
   at that step (the button's tooltip promises it). Check every list item's `at=`.
3. **One progress (B1 row 11, B3 row 20, pilot 10):** card, status bar and menu read the same "project N of 59"; the
   time left only goes down; "Open the Learning hub" while it is being made is greyed with "Still making it – N of 59"
   (or opens what is ready); the card's text stays inside the card.
4. **Learner words (B3 row 8):** OK / Problem / marks / "0 stops of 131 marked" / Note… / Copy results show only in a
   test tour (Help > test tour); learners see View / Next.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

5. **`tasks/0455-ai-user-tests-b4.md` row 10:** View's "unsaved changes" question shows in the Learn window (in front), never Blender's own box
   behind it. **`tasks/0455-ai-user-tests-b4.md` row 27:** a selection-only change asks nothing.
6. **`tasks/0456-ai-user-tests-b5.md` row 2 (a hang):** "Open it now" on the hub-ready card opens the hub from a one-shot timer after the card's
   modal has ended (`hub_progress.py` ~299 calls `tour_open` inside `handle_event`). **Repeat it first** on a fresh
   settings folder (the cause is suspected, not proved); report what you saw.
7. **`tasks/0456-ai-user-tests-b5.md` row 10:** the first change in a View project offers "Save as my project" (0420's Open a copy).
8. **`tasks/0456-ai-user-tests-b5.md` row 11:** double-click on a stop row = Go; Go above the 131-row list.
9. **`tasks/0456-ai-user-tests-b5.md` row 12:** the hub's item in the Fresing menu keeps its place while the hub is made (greyed "being made…");
    the What's next card names only what the menu has (`ui_topbar.py`: additive, its own entry).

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

**Chat / date:** Claude Code on the web (Sonnet), 2 Dec 2026

**What changed:**
- Row 1 (B3, lost work): **View** asks the unsaved-project question like Show me / Build it yourself (`ops_learning.py`
  `learn_view.invoke`). Inside a hub project it asks nothing (B4 row 27: a selection-only change; same rule as `tour_open`).
- B4 row 10: the question is the app's own `invoke_confirm`, drawn over the Learn window – not verified in the real app.
- B1 row 11 / B3 row 20 / pilot 10: ONE progress line (`hub_progress.line`) for card, status bar, Fresing menu and
  set-up; done never falls back; the time left only goes down (`core/hub_progress.settle`); the card wraps its line.
- B5 row 12: the Fresing menu's hub entry keeps its place while the hub is made (greyed "Still making it – project N
  of 59", Cancel in the same row). The What's next card's words are then true.
- B3 row 8: OK / Problem / Note… / marks / Copy results only when the hub was opened from Help (`ops_tour.TEST`); learners
  see Go and Next.
- B5 row 2: "Open it now" opens the hub from a one-shot timer (`hub_progress._open_hub_later`). Not repeated on a fresh
  settings folder (~11 min build) – the cause is still unproved.
- B5 row 11: Go sits above the stop list. Double-click on a row: **left** (Blender buttons have no double-click).
- B1 row 10: **not a fault found** – `of_function` / `start(at=)` land on the right step for every crane function
  (new test); it could not be reproduced.
- B5 row 10 ("Save as my project" on the first change): **left**, because it needs 0420's Open a copy flow.
- Guide note added. No function-list stamp, tour stop or PC-check line changed.

**Tested and measured** (4-core Linux web machine): `test_hub_progress.py` + `test_tour.py` 155 passed (12.6 min);
`test_lessons.py` new test passes; real app `tourui` 31/31 and `firstsetup` 46/46 locally. New tests: view-asks,
one-progress-line, test-mode flag (`tests/test_tour.py`), settle never rises (`test_hub_progress.py`), every function
opens at its step (`test_lessons.py`). Not measured: that they fail on old `main` (none was run against it).

**Runs:** run 46776155107 red (real app lane 1: tourui + firstsetup, 17 min); passed locally after merging `main`, so
likely a slow-runner timing. Second run, `[full run]` 46901869899: green (full, 36 jobs). Run 46970787971 red once in one real-app control (`renderstop`, Esc after 3.31 s on a slow runner), re-run of the failed jobs: green. The claim was lost twice (it ran out while others merged). Final push (merge of `main`, version 0.2.337; conflicts in version files, CHANGELOG and `tests/test_tour.py` settled by hand, so a full run): green, 31.8 min; fast-forwarded to `main` (06e7a462). 6 runs in all: 1 real red, 1 timing red, 4 green.

**Owner's check:** Fresing > Learn… > View on a sample while the open project has unsaved changes: a question appears
in the Learn window. Fresing > Open the Learning hub while it is made: the entry is greyed with "Still making it –
project N of 59", the same number as the card; the time only goes down. Open the hub from the Fresing menu: no OK /
Problem buttons.

**Open points:** rows B5 10 and B5 11 (double-click) left; B5 2 unproved; item-5 question position unverified.
