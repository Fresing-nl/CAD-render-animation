# 0430 – 3D page: no slow clicks with its panel open; light estimate, phone pan, strict checks

**Who:** worker · **Status:** running (30 Nov) · **Branch:** `ccr-7b930bab-haq5u3` (the session's own)
**Started by:** lead, 30 Nov 2026 (0414 G1) · **Model:** Opus · effort Medium
**Area:** Web 3D – `blender/web3d.py` (`_marine_estimate`, `own_share_key`, `needs_own_bake`), `web/fr_page.js` (pan scale), `blender/ui_web3d.py` (labels), `pccheck/checks.py` (the two web3d lines, additively), their tests.
**Not:** `web3d_env.py`, `fr_tools.js` (0382's, then free – only if a point needs them); 0407 (Sea on the page, later).

## Do

0414 **G1**: points **1**, 5, 22a (`tasks/0414-open-points-recheck.md` (section "The 22 points")); hunt 10 row 25's "Own folder: Ren…".

1. **Point 1:** with the Web 3D panel or Make > 3D page open, each click, selection or frame change costs ~80 ms on the
   small demo (870 parts). Keep a per-part key between clicks; measure on the small demo: **≤ 5 ms** after a click.
2. **Point 5:** the phone pan speed (`fr_page.js`); **point 22a:** the strict page checks as 0414 lists them.
3. Make > 3D page "Own folder: Ren…" reads whole.
4. Point 2 (measuring free-form edges): not in this task (0414: later).

## Done when

- [ ] Every point done, or a report line saying why not
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)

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

**Merged by 0464 in 0.2.304 (batch 2).**

**Chat / date:** Claude Code on the web (Opus, effort Medium), 30 Nov 2026. Branch `ccr-7b930bab-haq5u3` (the session's own).

**What changed:**
- **Point 1 – no slow clicks** (`blender/web3d.py`, `blender/lightbake.py`): `_changed` (the depsgraph handler) takes an
  update whose entries are only the scene and objects, none with a transform / geometry / shading flag, for a
  **selection** (`_SELECTS`), not a change (`_CHANGES`); an update with no entries stays a change. `_kept` adds the
  shown objects' version (`_shown_version`: the names of `context.visible_objects`, read again only after such an
  update, ~0.2 ms) – so H / Show only still change the estimates. When something did change: both estimates share one
  walk of the parts (`_panel_targets`), `needs_own_bake` / `own_share_key` keep their per-material answers (marine
  look? which object attributes?) and the marine estimate its per-mesh areas in `_memo` (kept while `_CHANGES` stays –
  frame changes keep it); `lightbake.quick_estimate` reads face areas with `foreach_get` and keeps them per mesh
  (`areas=`), `_scale` is `max(mw.to_scale())`. While the animation plays, a new frame alone keeps the last estimate
  (`_playing`); it catches up when the animation stops.
- **Point 5 – phone pan** (`web/fr_page.js` `resize`): `controls.panSpeed = canvas height / free area height` –
  OrbitControls pans by the canvas height, the camera's frame is the free area's.
- **Point 22a – strict page checks** (`pccheck/checks.py`): one helper `_web_page` opens a page for every web 3D line
  (small, film, lead motions, the player in export, moving, under, welds, surroundings); a browser without an answer,
  no WebGL, an error or a page still loading fail the line with a plain reason (they returned "…; not counted" and the
  line passed). The player page is opened once (`read_page` itself gives a loading page a second, longer opening);
  `web3d.moving` fails when the page gives no cables back; `web3d.surroundings` fails when the page does not get ready.
  Only a PC without Edge or Chrome still skips the page (said in the line).
- **"Own folder: Ren…"** (`blender/ui_locations.py` `draw_save_to`, every output's Save to): "Save to own folder:
  <name>" is a wrapped line of its own.
- Guide: phone pan, and when the Marine detail estimates are worked out. Function list: `web.phone` and
  `web.marine_detail` `changed=` the new version.

**Tested and measured** (4-core web machine; small public demo made by `tests/demo_made.py`, 870 parts, 73 marine
bakes; Blender 5.2.3 as a module; `tasks/0430/p1_clicks.py` draws the whole Web 3D panel, every fold open, Soft light):

| | before | after |
| --- | --- | --- |
| panel after a selection / click (median of 10) | 81.8 ms | **1.4 ms** |
| panel after a frame change (median of 8) | 83.1 ms | 11.7 ms (0 while playing) |
| marine estimate alone, click / frame | 31.4 / 34.3 ms | 0.3 / 9.2 ms |
| light estimate alone, click / frame | 45.0 / 49.1 ms | 0.3 / 4.4 ms |
| panel, nothing changed | 2.1 ms | 1.0 ms |

- Real clicks (`tasks/0430/p1_real_click.py`, real Blender 5.2.3 with a window under xvfb, the demo, event-simulated
  left clicks in the 3D view): every click that changed the selection gave only the scene + objects without a flag
  (`_SELECTS` +1, `_CHANGES` +0); a click that changed nothing gave no update; the first update after the load (the
  file's first full evaluation) is a change.
- Phone pan (`tests/test_web_player.py::test_a_pan_follows_the_finger_on_a_phone`, Chrome via Playwright, 360 x 780
  upright and 844 x 390 sideways): a 100 x 60 px pan moves the model's middle by 100 x 60 px; without the fix 79 x 47 px
  (the "~1.3x slow"). Not tried on a real phone.
- Tests: new `test_a_click_does_not_work_the_estimates_out_again`, `test_only_a_selection_update_is_no_change`,
  `test_the_estimates_stand_still_while_the_animation_plays`, `test_quick_estimate_keeps_mesh_areas`
  (`test_web3d_own_bake.py`), `tests/test_pccheck_web_pages.py` (each failing page answer, no "not counted" left),
  `tests/test_save_to_words.py`; `test_web3d_read_page.py`'s source check follows the helper. Locally green:
  `test_web3d_own_bake`, `test_web3d_panel`, `test_lightbake`, `test_lightbake_sizes`, `test_web_player`,
  `test_web3d_read_page`, `test_locations_blender` and the new files. The web PC-check lines themselves were not run
  locally (GitHub's full run runs them, Linux and Windows).
- Runs: 3 full runs. 46372388548 red: `test_lightbake_break` (my `_scale` took the max of `to_scale()`, negative on a
  mirrored copy – now its absolute value, with a test) and the Linux PC check: all 8 web page lines failed, **"chromium
  without a window gave no answer: the browser showed nothing (exit code -6)"** – GitHub's Linux Chromium had never
  started (Ubuntu 24.04 blocks the sandbox's user namespaces), and the lines had passed there as "not counted" all
  along; Windows (Edge) passed them strictly. `core/web3d_env.py` now starts the browser with `--no-sandbox` on Linux
  only (the page is our own local file; Windows unchanged) and a page that shows nothing says the browser's last line.
  46395491494 red: the 8 web lines **passed on Linux for the first time** (export, small, film, lead motions, moving,
  under, welds, bake, surroundings); `test_web3d_light_page`'s two probe tests now also ran there and read the
  background – full Chromium without a window gives a page 780 x 380, the headless shell (where their probes were
  measured) 800 x 600; they now run only where the page is 800 x 600 and check the script with node elsewhere, as
  before. Reproduced and checked locally with Playwright's full Chromium (`FRESING_BROWSER`), and all 10 test files
  that open pages with `read_page` with it (107 passed). Third run (e239b65) green.

**Open points / follow-up tasks:**
- A frame change with the panel open still costs ~12 ms on the small demo (the shown parts walked, the marine parts'
  share keys); while the animation plays it costs nothing. Not worth more now.
- No PC-check line or tour stop for the click speed: on the test models the work is a few ms anyway, so a line there
  would prove nothing; the demo measurement above is the proof (`tasks/0430/p1_clicks.py`).
- `test_web3d_light_page`'s probe tests still do not run on GitHub (page size, above); a later Web 3D task could give
  `read_page` one page size for every browser (`--window-size` takes 200 px off the height in Chromium 1243's new
  headless – measured here – so it needs a check per version) and let them run there.
- Point 2 (free-form edges) stays out (0414: later). 22b (real-app tests opening panels the app's way) is G8.
- Subagents: none. Leftover branch: none besides this session's `ccr-7b930bab-haq5u3`.

**Owner's check:** after the update, open a big model (or Help > Make demo project…) with 5 Scene & Render > Web 3D
model open (or Make > 3D page): clicking parts one after another should feel as quick as with the panel closed. On
the phone, open an exported page held upright and move the model with two fingers: it should stay under your fingers.
