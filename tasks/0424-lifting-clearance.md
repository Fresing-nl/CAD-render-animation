# 0424 – Lifting: clearance only against real obstacles; one name per lift block

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0424-lifting-clearance`
**Started by:** lead, 30 Nov 2026 (hunt 10 F6) · **Model:** Opus · effort Medium
**Area:** Lifting – `blender/lifting_zones.py` (`clearance_for` ~266, `obstacle_objects`), `core/lifting_zones.py` (words ~460–475), `core/lifting_path.py` (`_write` ~248 / SUB), `blender/lifting.py` ~558 (0414 point 21: `.children` per part – use 0431's `tree_maps` if merged), their tests, the guide's lifting section.
**Not:** 0412's new plan / drawing files; `lifting_model/` (0425).

## Do

Hunt 10 rows **5**, 22 (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).
**Owner's pick 30 Nov:** the 3.05 m (power-line) clearance is checked against **everything except the crane's own
parts, its rigging, the load and the ground / quay**.

1. **Row 5:** as picked. The lifting set's "Lift Pump skid" is not red where the chart and the mats allow it; frame 1's
   "UPPER FRAME … to FR Quayside" row goes. Words: distances without "%", no name twice.
2. **Row 22:** "Lift · Luff / telescope k/6" becomes "… k/6 luff" and "… k/6 telescope"; timeline markers not cut.
3. `lifting.py` ~558: the per-part children call (0414 point 21) with one map per operation.
4. Tests: a clearance test with the crane's own mats and the quay (not counted) and a mast beside the path (counted);
   the tour set "lifting" check stays green.

## Done when

- [ ] Every point done, or a report line saying why not
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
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

**Running beside it (30 Nov 01:xx – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`,
`web/fr_tools.js`) – holds the version claim · **0381a** hide_viewport (`handlers.py`, `joints.py`, `logic.py`,
`states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`, `lifting_path.py`, `lifting_zones.py`,
`welds.py`, `weld_cad.py`, `pccheck/stress.py`) · **0399** follow-ups (`setup_crane.py`, `ops_motion.py`, `__init__.py`
line, the test-mill STEPs) · **0359** assets P6 (`assets.py`, `assets_looks.py`, `ops_assets.py`, `ui_assets.py`,
`form_window.py`, `ui.py`, `ui_topbar.py`, `core/assets_use.py`) · **0358** assets P4 (`installer/`,
`tools/build_release.py`, `tools/release_tools.py`, workflows, new `assets_install` files, `ui_settings.py` Assets tab) ·
**0408** cable-lay sea side (`paths_sea.py`, `core/catenary.py`, `core/paths.py`, `paths.py`) → **0409** drum side ·
**0410** picker names (`ui_material_picker.py`, `core/material_labels.py`) · **0412** Lifting L7 (`lifting_plan*.py`,
`ops_lifting*.py`, `ui_lifting.py`, `core/dxf.py`, `core/pdf.py`, `core/lifting_drawing.py`, `core/lifting_sheet.py`) ·
**0350a** old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`,
`waycover.py`, `ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0413** house v1.0.2
(`core/house_scene.py`, `core/house_hash.py`, `core/house_snow.py`, the example house) · **0417** Blender study (no code).
**This wave (30 Nov):** 0416a checked format list (`core/compat.py`, `blender/compat.py`, new `core/compat_fields.py`,
`tools/compat_fields.py`) · 0419 save over a colleague (`project_name.py`, `project_lock.py`) · 0420 Learn copy
(`learning.py`, `ops_learning.py`, `core/assets_small.py`) · 0421 Client view lock 3 (`lock.py`, `context_menu.py`;
`measure.py` after 0381a) · 0422 animation edits 2 (`animation.py`, `ui_motion.py`, `ops_motion.py`; after 0399) ·
0423 left panel (`ui_left.py`, `lead_motions.py`, `house_import.py`; `workspaces.py` after 0350a) · 0424 lifting
clearance (`lifting_zones.py`, `core/lifting_zones.py`, `core/lifting_path.py`, `lifting.py`; after 0381a + 0412) ·
0425 built-in models clean (`lifting_model/`, `data/lifting/`, `tools/make_lifting_cranes.py`, `tools/make_test_loads.py`,
`clash.py`, `ui_clash.py`) · 0426 small points (`ops_export_mesh.py`, `kinds.py`, `ui_flex.py`, `cable_looks.py`,
`welcome.py`, `ops_demo.py`) · 0427 coolant change (`liquid.py`, `ops_liquid.py`, `longjob.py`) · 0428 model-update
names (`reimport.py`) · 0429 workspaces small (`quiet.py`, `ops_workspace.py`, `core/functions.py` workspace lists) ·
0430 3D page clicks (`web3d.py`, `web/fr_page.js`, `ui_web3d.py`; after 0382) · 0431 children walks (`linkages.py`,
`section.py`, `fade.py`, `sequence.py`, `remove.py`, `joint_show.py`, `house_bake.py`, `doublearm.py`, `coolant.py`,
new `tree_maps.py`) · 0432 grille (`finishes.py`, `core/finishes.py`) · 0433 spindle run-up (`core/gcode.py`,
`ui_gcode.py`; `gcode.py` after 0350a) · 0434 learning-set framing (`tour.py` sets; after 0413) · 0435 PC check orbit
(`pccheck/stress.py`, new `pccheck/orbit_child.py`; after 0381a) · 0436 AI user tests study (no code). **On Monday
30 Nov 0340** (import + looks: `importer/`, `build.py`, `core/part_types.py`, `core/cad_materials.py`, `ops_import.py`,
new `import_settings.py` / `core/import_options.py`; `reimport.py` additively, after 0428) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2). **When 0416a has merged:** a new saved field needs its line in
`tests/data/compat/fields.json` (`python3 tools/compat_fields.py --record`, then mark it) – before your claim.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 1 Dec 2026 (branch `claude/gracious-faraday-i2ghtu` – the session's own
branch name; the brief's `task/0424-lifting-clearance` was not used).

**What changed:**
- **Row 5 – what the clearance counts** (`blender/lifting_zones.py`, owner's pick 30 Nov): left out now – the crane's own
  parts (as before), **what the crane stands on** (a mesh entirely below the crane's base, + 5 cm, that reaches under
  its standing parts – carrier, outriggers, pads – + 0.5 m: the tour's "Tour crane mat N"), **the whole Quayside**
  (every `FR Quayside: …` surroundings object: floor, kerb, fenders, bollards, lamp posts, its containers), the
  ground / floor / sea roles (as before), the load and its rigging. Everything else counts (other models, other
  cranes, props, a hall's walls).
- **Row 5 – counted once:** the rigging (shackles, slings) and a hung load lie under the crane's hook block, so they
  were ALSO read as crane parts – the "FR shackle … (FR shackle …)" words. Now each moving part is one body (rigging
  or load), never a crane part too.
- **Row 5 – words** (`core/lifting_zones.py`): no "%" – "Clearance 1.79 m: the rigging (FR shackle Pump skid D) to
  PALLET – red: 3.05 m needed." / "… – amber: 3.05 m needed, amber below 4.07 m." The name once.
- **Row 22** (`blender/lifting_path.py` `_write`): a step that moves several joints names each block by its joint:
  "Lift · Luff / telescope 2/6 luff", "… 2/6 telescope", "… 2/6 hoist"; the plan's moments (`lifting_plan.PIECE`)
  still read one step per movement.
- **Point 3** (`blender/lifting.py` `remove`): the collections of a removed crane from one `tree_maps.Maps()` (one walk
  of the file), not `users_collection` per part. The objects themselves still come from `logic.descendants` (the
  logical tree: the physical tree removed more objects and broke the remove tests' counts).
- Tooltip of "Clearance needed", the guide (Clearance & zones, Lift path), function `changed=` stamps.

**Tested and measured** (4-core web machine, bpy module): `test_lifting_zones_app.py` (+2: mats + Quayside not counted,
a mast at the same place counted, words; one name per block), `test_tour_lifting.py` (+1: the set's path never names a
mat or the Quayside, every shackle counted once as rigging, no "%"), the lifting path / plan / zones / rigging tests.
Tour set "lifting", Check along the path: before "0.77 m … to Tour crane mat 4" (red) and "UPPER FRAME … to FR
Quayside: contents 1.15 m"; now worst **1.79 m: the rigging (FR shackle Pump skid D) to PALLET – red** at frame 748 of
773, while the skid is lowered onto its set-down point beside the IBC on its pallet (2.6–3.0 m from the IBC cage along
the slew). That obstacle is real under the owner's rule.

**Runs:** 4 on GitHub. (1) `[full run]` red: the independent drawing test still expected the old block names
(fixed); pccheck-b also hit the 45-min job limit (a runner problem, not this change). (2) `[full run]` green, run
46769420736. (3) Catch-up as 0.2.322, run 46852936380: one unrelated test (`test_update_reuse.py[decals]`) failed once,
passed here and on GitHub's re-run, so green – but the push to `main` was refused by the session's safety check and the
claim ran out (0471 took it). (4) Claim again as 0.2.324, catch-up run 46900325624 green, but the push to `main` was refused again by the session's safety check and the claim ran out (0469 took it). (5) Claim again as 0.2.325, catch-up run 46934892505 green; this time the push to `main` went through (4b1a11c), main's run 46938700180 green, released as v0.2.325. A small CHANGELOG wording push (5497ed8) was made because the run list showed no run yet – it was only slow to update; that push cost one extra docs run on `main`. Subagents: none.

**Open points / follow-up tasks:**
- **Owner's choice:** the 3.05 m power-line distance now makes the tour lift red only because the skid is set down
  1.8 m from the IBC on the ground. Options: a set-down point further from the IBC in the tour set (0434's `tour.py`),
  or count only parts marked as hazards (hunt 10's other option), or leave the last metres of the lowering out.
- Timeline markers: `animation.py` (0422's file) puts one marker per block; the joints of one piece start at the same
  frame, so their markers lie on top of each other and Blender cuts a marker's name at the next marker. The names are
  now distinct; one marker per start frame would be an `animation.py` change (Animation lane).

**Owner's check:** tour set "lifting" → 8 Lifting plan > Lift path & checks → Check along the path: the Clearance row
never names "Tour crane mat" or "Quayside", has no "%", names each part once; 6 Animation > "Lift Pump skid": each
"Luff / telescope k/6" block ends in its joint's word.
