# 0445 – Render queue says what it is doing

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0445-queue-words`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B1 F5 (rows 7, 8, the "−" tooltip), B2 row 5; + wave 2: B4 rows 4, 11, 15, 18; B5 row 7) · **Model:** Opus · effort Medium
**Area:** `blender/queue.py` (`queue_add`, the queue's state words), `blender/ops_queue_schemes.py`, the queue panel's rows (wherever they are drawn – `ui.py` is 0359's until it merges: update your branch to `main` first), their tests.
**Not:** `ops_make.py` and `render.py` (0444) – give the feedback from `queue_add` / the queue's own message so the Make window needs no change; if it does, leave that line for 0444's report and say so. `lessons/mill.py` (0446 – it names its queued picture).

## Why

Newcomers and the sales helper clicked Render animation / Time test in the Make window and saw nothing, clicked again,
and got two or three jobs; Make > Queue then said "Report: Error – The queue is already running". A lesson's queued
full-size picture made a 2-frame Time test wait at "0 %" for 8 minutes with no word why.

## Do

Rows: `tasks/0439-ai-user-tests-b1.md` rows 7 (the queue half), 8 and the "−" without tooltip (section "Seen once"); `tasks/0440-ai-user-tests-b2.md` row 5.

1. Adding a job says where it is, right where the user clicked: "Added to the queue – 2 waiting before it" (a message
   at the click, as other app messages do) and the queue panel shows the row at once.
2. A second click on the same job while it is queued: "Already in the queue (place 2)" – no second copy unless the
   user asks for one.
3. Make > Queue / Start while the queue runs: "The queue is running – N left", never "Error".
4. A waiting row says what it waits behind ("waiting behind 1 picture, about 6 min") and the running row shows time
   left (use 0444's time-left function once it has merged; until then the queue's own frame count).
5. The queue's "−" and every queue button: a tooltip.

**Wave 2 (lead 30 Nov 13:xx) – rows from the AI user tests B4–B6** (repeat case, cause and files in each row):

6. **`tasks/0455-ai-user-tests-b4.md` row 4:** a video can wait for the night: with a delayed start set, Render animation (the operator
   `queue_add` with `start=True`, used by Make > Animation and 6 Animation) asks "Now / With the others at 22:00";
   7 Render queue gets "Add this animation" (no start). The question comes from the operator, so `ui_motion.py`
   (0422) and `ui_top.py` (0423) need no change; their tooltips' words: report line if they need it.
7. **`tasks/0455-ai-user-tests-b4.md` row 11:** "−" on a waiting job works after Stop now too (mark it skipped also when the queue is not running;
   the status sync ~872 must not put it back).
8. **`tasks/0455-ai-user-tests-b4.md` row 15:** each queue row shows its quality, size and time left.
9. **`tasks/0455-ai-user-tests-b4.md` row 18:** Start now says that the 22:00 plan goes; "Stop after this frame" shows "stopping after this
   frame…"; All scenes skips shots already waiting (or says so).
10. **`tasks/0456-ai-user-tests-b5.md` row 7:** `queue.py` `_redraw` ~615 redraws every window that shows the queue (the Make window too).

## Done when

- [x] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [x] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [x] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [x] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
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

**Chat / date:** Claude Code on the web, 1–2 Dec 2026, branch `claude/eloquent-johnson-gkfmfw` (the session's own branch,
not `task/0445-queue-words`; `ci_status.py --task 0445` for the claim).

**What changed:**
- New `core/queue_words.py` (no Blender): every word the queue says – row state, short facts ("Draft 540p"), what a
  waiting job waits behind, "Added to 7 Render queue – N jobs before it", "Already in the queue (place N)", "The queue
  is running – N jobs left"; time left read from the runner's frame line, else from how fast the progress moves.
- `blender/queue.py`: `find_same`, `place_of`, `in_run`, `stopping`, `time_left`, `job_size` / `job_facts`,
  `row_words`, `state_words`, `waiting_words`, `left_count`; `_redraw` (and the poll) redraws every window's 3D views.
- `blender/ops_motion.py` (queue operators only; 0422 holds the file's animation part – hunks kept apart):
  `queue_add` says where the job went, no second copy (`again=True` asks for one), `when` = Ask / Now / With the others
  (a popup menu when a later start waits – `_asks`), All scenes skips scenes already waiting; Start queue / Start now
  while running: a plain line, no Error; Start now says the set time is dropped (tooltip + message); Stop after this
  frame: "Stopping after this frame…"; − marks the job skipped whether the queue runs or not; − got a docstring.
- `blender/ui_motion.py` 7 Render queue (the queue part only): rows "Final 1080p · 2nd" / "Draft 540p · 23 % · 6 min",
  the box: whole size + what it waits behind + time left on the bar, "Stopping after this frame…", header "stopping…",
  a row "Animation '<name>'" (adds without start) instead of the hint line.
- PC check line `queue.words` (Full; MIN_LINES_FULL 179 → 180), function entries `queue.still / video / time_test /
  start_later` `changed=`, guide chapter 7 + `panel_7_queue.png`, `tests/test_clash.py`'s queue note test (it added
  one video three times on purpose: now with `again=True`).

Rows: **B1 row 7** (queue half): fixed – the waiting row says what it waits behind and the running one its time left
(the lesson's own job naming is 0446's) · **B1 row 8**: fixed · **B1 "−" tooltip**: fixed (docstring; the
description was there already, the report tool said "ok") · **B2 row 5**: fixed · **B4 row 4**: fixed (operator asks;
`ui_motion.py` 6 Animation and `ui_top.py` need no change; Render animation's tooltip names the question) · **B4 row
11**: fixed · **B4 row 15**: fixed · **B4 row 18**: fixed (all three) · **B5 row 7**: fixed.

**Tested and measured** (web machine, 4 cores, Blender 5.2.3 as module + real app under xvfb, test crane):
`tests/test_queue_words.py` 12 tests – the 8 Blender tests fail on main of 1 Dec (checked in a worktree of
`origin/main` with only the new words module copied in), pass here; `test_queue_*.py`, `test_clash.py` queue note,
`test_phase2.py`, `test_functions.py`, `test_user_guide.py`, `test_form_window.py`, `test_usage.py` green; PC-check
line `queue.words` OK (bpy module, no GPU). Guide picture made with `guide_screens.py` (GUIDE_ONLY=panel_7_queue).

**Runs:** 3 full runs + 1 re-run of 2 jobs. Run 1 (`[full run]`, 46776104119) red: the PC-check line's `since=`
was the next version (0.2.312), newer than the app – the stamps now stay at the app's version until the claim. Run 2
(`[full run]`, 46808817139) green. Claim 0.2.322 waited ~3 h behind 0435, 0409, 0424, 0471. Catch-up (46868901346) ran
**full** (a conflict in `tools/ci_check_pccheck.py`, MIN_LINES_FULL 181 + 1 = 182, settled by hand): 2 failures outside
this task, both green on a re-run of those jobs – the real-app render-stop control (task 0444: Blender's own render
stopped after 3.75 s, limit 3 s, on a runner 3 x slower than usual) and `test_update_reuse.py[weldment]` (task 0324:
decal objects 4 full vs 2 fast; passed locally alone and with its file). The second one may be a flaky test of 0324 –
lead: worth a look. Released as 0.2.322.

**Owner's check:** Update, open the Learning hub's crane, 7 Render queue: rows read "Final 1080p · Done" etc.; 6
Animation > Time test twice → the status bar says "Already rendering … No second copy"; 7 Render queue > Start later
at 22:00, then Make > Animation > Render animation → a small menu "Render this video now / With the others at 22:00";
pick the second, the row waits; Start now → "the start at 22:00 is dropped"; Stop after this frame → "Stopping after
this frame…"; Stop now, select a waiting job, − → it stays gone. PC check line "The render queue says what it is
doing".

**Open points:**
- A job added while the queue runs waits for the next Start queue (the runner takes its jobs at its start); the
  message says so. A queue that picks up later jobs by itself would be a runner change (its own task if wanted).
- Waiting time of jobs not started yet is not estimated (only the one rendering now has a time left).
