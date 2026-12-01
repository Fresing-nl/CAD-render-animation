# 0469 – "What this joint moves" without whole-file searches (0468 T1)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0469-joint-show-what-it-moves`
**Started by:** lead, 1 Dec 2026 (0468 study, fix A; owner 1 Dec 00:26: "an action works only on the parts it affects or
nearby") · **Model:** Sonnet · effort Medium
**Area:** `blender/joint_show.py` (`_objects` ~196, `_draw` ~258, `_arrow` ~221, `_fill` ~242, `hidden_count` ~83,
`joint_parts` ~57), a new test file; the PC check's Stress line in `pccheck/stress.py` **only after 0435 has merged**
(update your branch to `main` first; if 0435 is still running when everything else is done, leave that point, say so in
the report and the lead puts it into the next `pccheck/` task).
**Not:** `joints.py`, `build.py` (0468 T2, later – `cad_pose`, `ensure_bases`), `ui_motion.py` (0422 – line ~243 keeps
calling `hidden_count` as today), `tree_maps.py` (read only), `ui.py`, `ui_top.py`, `workspaces.py` (T3, later),
`hover.py` (T4), `logic.py` (0459).

## Why

On the owner's PC one turning joint on 0465's 100k test ship took about 7 minutes (window white ~2 min, one core busy).
0468 found where: the "what this joint moves" overlay (0290) looks every moved part up by name with
`bpy.data.objects.get` – Blender searches the whole file for each name – three times at every 3D-view redraw. A click
on the wheel picks the whole top-level sub-assembly (36,505 parts), so one redraw took 277 s at 100k. 0468's prototype
(fix A) brought a redraw to 0.5 s and the click from 301 s to 11 s. Owner's rule (1 Dec): **on a big model an action
touches only the parts it affects or that are close by, never all parts.** This is the first and biggest of 0468's six
fixes.

## Read first

- `tasks/0468-study-big-model-actions.md` on `main`: "In short", the table "Every 'all parts' step on that path" rows
  1–4 and 8, "Ranked fix list" row 1, "Proposed build tasks" T1, "Open points".
- The prototype on branch `task/0468-study-big-model-actions`: `tasks/0468/proto_fix.py` (part A), the driver
  `tasks/0468/joint_click.py`, `tasks/0468/prep.py` and the raw numbers in `tasks/0468/results/` (read them with
  `git show origin/task/0468-study-big-model-actions:<path>` – do not merge that branch). The ship generator is
  `tasks/0465/ship_scene.py` on `claude/study-whole-ship-cad-hwl39x` (0468's report says how it made 11k / 25k / 100k).

## Do

1. **One name → object map per file state** for the overlay (one pass over `bpy.data.objects`, ~32 ms at 80k), rebuilt
   after undo, file load and when the object count changes; a rename of a moved part must never show a wrong or missing
   part (key the map so a stale entry is noticed and the map rebuilt). `_objects`, `_draw` and `_arrow` use it – no
   `bpy.data.objects.get(name)` per moved part per redraw.
2. **The arrow's size once per show** (row 2): `build.world_bounds` of the moved parts when the overlay is shown and
   when the joint's members change – not at every redraw.
3. **The hidden count from the shown lists** (row 4): `hidden_count` / `joint_parts` count from the lists the overlay
   already holds, not a parent → children map of every object at every redraw of the joint's panel. Change only
   `joint_show.py`; the panel keeps calling the same function.
4. **One merged GPU batch per joint** (row 3, not in the prototype): the moved parts are rigid with the joint, so build
   one batch in the joint's own frame once per show and draw it with the joint's matrix, instead of one draw call per
   part per redraw. A moving joint (drag, playback) must still draw in the right place. **The look stays exactly as
   today** (colour, alpha, outline, arrow): one picture of a small invented model before and after in
   `tasks/img/0469_*.png`.
5. **Row 8 stays** (the show path's one children map, 0.1–0.3 s once) unless it comes free with point 3.
6. **Measure** before (`main`) and after, at 11k and 100k as 0468 did (or the largest the container holds): click →
   overlay shown, one redraw, a drag step with the joint selected. Table in the report; 0468's prototype numbers are the
   target (a redraw 277 s → ~0.5 s at 100k).
7. **PC check (after 0435 has merged):** a Stress line "A joint on a big sub-assembly: what it moves – ms per redraw"
   (0468 T1: "joint on a 25k part subassembly: show ms"), its `MIN_LINES_*` count, the guide's PC-check table line.

No saved data changes (no project-format change).

## Done when

- [ ] Points 1–7 done, or a report line saying why not
- [ ] A test that fails on today's `main` and passes on your branch: with `bpy.data.objects.get` counted, a redraw of
      a joint with many moved parts makes no lookup per moved part; plus a rename test (rename a moved part, redraw –
      the overlay still shows it) and an undo test
- [ ] Every visible change: guide, PC-check line, tooltip where one changes (the overlay's look must not change)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line: open 0465's 100k ship on the new
      version, click the wheel, Add rotate joint, hover the hub, click – how long until the overlay shows (it was
      ~7 min), then turn the view (no white window)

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

## Report (filled in by the chat that did the task)
