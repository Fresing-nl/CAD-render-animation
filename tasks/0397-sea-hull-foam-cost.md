# 0397 – Sea S0: the hull foam's cost on big models

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:**
`task/0397-sea-hull-foam-cost`
**Started by:** lead, 29 Nov 2026 (study 0396, build task S0 – owner's "yes" 29 Nov 16:2x) · **Model:** Opus · effort Medium
**Area:** Sea – `blender/surroundings.py` (hull foam part: `_hull_foam_*`, `_build_hull_foam`), `core/sea.py` only if
needed, their tests, a PC-check / Stress line. **Not:** the rest of the sea's look (S1–S7 come after the owner's picks
on the 0396 page), `handlers.py`, `liquid.py` (0398).

## What 0396 measured (report `tasks/0396-study-sea-round-2.md` and `tasks/0396/probe_updates.py`, `results/` – on branch `task/0396-study-sea-round-2`)

- Stress model (11,228 parts, Draft), playback `frame_set`: Detailed Rough **26.9 ms** a frame, Simple **25.5 ms** (the
  Simple sea has 1,500 points), still sea 4.4 ms – so ~21 ms is not the waves.
- Ruled out by measuring: the water's time drivers (muted or removed: the same), the Python frame handlers, the hull
  foam's Geometry Nodes modifier alone. **Hiding the hull-foam object (1,331 points) → 6.7 ms.**
- The invented 124 m hull and the demo (small form) do not show it – it grows with the model.

## Do

1. Find what the hull-foam object pulls into every frame on a big model (likely candidates to check, not answers: an
   object-info / relation to the vessel's root or the sea that makes the depsgraph re-evaluate the model's objects; a
   driver or constraint on the strip; the outline taken from the model each frame; the cut-away material). Measure each
   on the stress model, the same way as 0396 (`frame_set`, best of 2 x 40 frames, `tools/` script or `pccheck/stress.py`'s
   own timing).
2. Cut it so the moving sea on the stress model costs about as much as the hidden-foam bound (goal ≤ ~8 ms for Simple;
   say the number reached). **Nothing changes in the look:** the foam strip still rides the waves and follows vessel
   motion / Vessel at work; compare before / after pictures (Cycles still, the demo vessel shot and a Vessel at work frame).
3. A Stress / Heavy PC-check line "Sea: moving sea on a big model, ms a frame" (or a number in an existing line) so the
   owner sees it on his PC; the 3D page export is unchanged (check its sea test).
4. Old projects: the hull foam is app-made and rebuilt (CLAUDE.md section 6) – a project saved before opens with the new
   set-up without a crash; say in the report whether a "re-build the sea" is needed.

## Done when

- [ ] Every point fixed or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] A test per point that fails before the fix and passes after; full suite passes (also on GitHub)
- [ ] (UI) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow any visible change (`since=` / `changed=`)
- [ ] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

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

**Running beside it (29 Nov afternoon – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0389** Left panel (`ui.py`, `ui_left.py`, `lead_motions.py`, `__init__.py`) – merging ·
**0391** Workspaces (`workspaces.py`, `ops_workspace.py`, `updates.py`, `core/compat.py`) · **0392** Coolant
(`ops_liquid.py`, `liquid.py`) · **0376** Flex (`flex.py`, `paths.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`web3d_drawn.py`, `core/flex_chain.py`, `core/flex_kinds.py`) · **0382** 3D page light (`web3d.py`, `web3d_env.py`,
`core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) · **0395** Size + Export mesh (`measure.py`, `ops_measure.py`,
`ui_measure.py`, `ops_export_mesh.py`, `core/measure.py`, `core/export_mesh.py`, `quiet.py`, `ui_topbar.py`,
`__init__.py`) · **0357** Settings > Assets (`assets.py`, `ops_assets.py`, `ui_assets.py`, `ops_settings.py`,
`ui_settings.py`, `prefs.py`, `gpu_choice.py`, `core/assets_view.py`, `__init__.py`) · **0381a** hide_viewport
(`logic.py`, `handlers.py`, `joints.py`, `states.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`,
`lifting_zones.py`, `measure.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0361** Assets light (`world.py`,
`surroundings.py`, `ops_main.py`, `core/assets_registry.py`) · **0363** Assets learning + small looks (`learning.py`,
`ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`; `cable_looks.py` after
0376) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) after 0361 + 0381a · **0398** Coolant idle cost
(`liquid.py`, `coolant.py`, `liquid_lab.py`) after 0392 · **0399** small follow-ups (`setup_crane.py`,
`tools/make_test_mill.py` + the test-mill STEPs, `ops_motion.py` queue, `lock.render_animation`; `__init__.py` one line
last). Shared files only additively, each in its own spot: `props.py`, `ui.py` (own rows), `core/functions.py`,
`tour.py`, `tests/data/tour_versions.json`, `pccheck/checks.py`, `tools/ci_real_app.py`, the guide. Whoever merges
second updates its branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
