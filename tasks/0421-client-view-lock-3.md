# 0421 – Client view lock round 3: Shift+H, stray Blender keys, Measure size, Space

**Who:** worker · **Status:** done (0.2.300) · **Branch:** `claude/keen-hawking-t8l2ls`
**Started by:** lead, 30 Nov 2026 (hunt 10 F3) · **Model:** Opus · effort Medium
**Area:** Client view lock – `blender/lock.py` (`BLENDER_KEYS` ~500, `_guard` ~349, `_hold` ~280), `blender/context_menu.py` (`ctx_show_all`), `blender/measure.py` (`selection_size` ~1291) **only after 0381a has merged** (update your branch to `main` first), their tests, the guide's Client view section.
**Not:** `ui_left.py`, `lead_motions.py` (0423), `quiet.py` (0429).

## Do

Hunt 10 rows **3**, 13, 20, 8 and row 19's Space (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)).
**Lead's choice (30 Nov; the owner may change it):** in the Client view the main view stays the 3D view – no key opens
the Python console, Properties, the Text editor or the Dope Sheet there. Full access keeps Blender's keys.

1. **Row 3:** in the Client view H / Shift+H / Alt+H go to the app's own view-only hide and Show all (as the right-click
   menu does). The customer cannot empty the view; Show all always brings everything back; helper objects ("Joint …
   (motion)", cylinder helpers) never show. A project saved empty that way: Show all brings the parts back.
2. **Row 13:** Shift+F4 / F7 / F11 / F12 (Shift+F5 stays), T, N and Ctrl+Space swallowed in the Client view – or the
   lock's guard puts the 3D view back at once; pick one, say why.
3. **Row 20:** Ctrl+G, Ctrl+L, Shift+S, F9, F11 swallowed like Shift+A.
4. **Row 19's Space:** while the Build is set aside after a lead motion, Space does Back to start + Play (or nothing) –
   never a running playhead with nothing moving. (Row 19's label and flag are **0423**'s.)
5. **Row 8 (after 0381a):** Measure > Size in the Client view sizes the part under the last click, or the whole shown
   model – or the promise leaves What's new (CHANGELOG line). Say which.
6. Tests: the keys in the lock's real-app test; Show all after Shift+H.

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

**Chat / date:** Claude Code on the web, branch `claude/keen-hawking-t8l2ls`, 30 Nov 2026

**What changed** (all five points done):
- **Row 3 – H keys.** In the Client view H / Shift+H / Alt+H are the app's (`fresing.cv_hide_key`, `lock.CLIENT_APP_KEYS`):
  H hides the part under the mouse, Shift+H shows only it, Alt+H shows all – in the view only, as the right-click menu.
  Outside the Client view the keys pass on to Blender. **Show all** in the Client view (menu and Alt+H) also brings back
  parts that Blender's own hide left hidden (`context_menu.stray_hidden`: a model part hidden in the view but not in the
  render), so a project saved empty that way gets its parts back; helper empties (not model parts) are never shown.
- **Row 13 – picked: swallow, not the guard.** Shift+F1 … F12 except Shift+F5 are in `BLENDER_KEYS` (outside Full
  access); T, N and Ctrl+Space in the lock's `_KEYS` (Client view only). Why: nothing flickers or loses its state (the
  guard would turn a Properties editor back only after it was drawn, and a maximised area or a hidden left panel would
  need their own undo), the same keys are also harmless in Sales / All functions, and Settings > Keys lists them under
  "do nothing outside Full access". Shift+F9 (Outliner) is swallowed too now, before the guard's Info swap.
- **Row 20.** Ctrl+G, Ctrl+L, Shift+S, F9 in `BLENDER_KEYS`. **F11** is not swallowed: it is the quiet Render menu's
  View Last Render – before any render in the session it gives "No picture yet in this session: F12 renders one"
  (`fresing.key_last_render`, a `render_complete` handler), after a render Blender's F11 shows the picture.
- **Row 19's Space.** While a lead motion has set the Build aside in the Client view, Space = Back to start (the Build
  comes back) + play (`fresing.space_key`, "Frames" keymap, head). Otherwise Blender's Space.
- **Row 8 – Measure size works in the Client view** (promise kept, no CHANGELOG retraction): the lock remembers what a
  click picked before it takes the selection back (`lock.LAST_PICK`, also the right-click's part), and
  `measure.size_parts` sizes that part (subassembly in that pick mode), else the whole shown model. Done before 0381a
  merged: 0381a changes two lines of `measure.py` (~36, ~265), mine are at `size_parts` / `selection_size` (~1240–1300) –
  no shared hunk.
- Settings > Keys texts (`blender/keys.py` KEPT), guide (Client view section, Keys section, Measure size), tooltips.
- Tests: new `tests/test_client_view_lock3.py` (8); `tools/ui_test_client_keys.py` +6 checks (the stray keys, Shift+H /
  Alt+H / H, Alt+H after all parts hidden by Blender's hide; `MIN_CHECKS` 18); `tools/ui_test_lock.py` makes its
  full-size area with Blender's operator now that Ctrl+Space is swallowed (+1 check, 20);
  `test_keys_right_click.py` means plain F12 / Ctrl+F12.

**Tested and measured** (4-core web machine, test crane): the area's pytest files 183 passed; real app `clientkeys`
18/18 (0.6 min), `lock` 20/20 (0.5 min). No PC-check line: these are keys pressed in a window, which the background PC
check cannot press (the real-app tests do on every run). No tour stop: no new function to show.

**Runs:** 5 – lane run 1 red (the lock test still expected Ctrl+Space to maximise – fixed); `[full run]` 1 red (the
Client view's allow-list cap in `test_workspaces_independent.py` – fixed); `[full run]` 2 green; the merge + version
run was a full run, not a catch-up (the `changed=` stamps in `core/functions.py` count as code for the catch-up
check – only `since=` is a stamp there; tools lane point) – green, 86 min; then two merges of the lead's task files
only. Released as **0.2.300**.

**Open points:** a click on empty space in the Client view does not reset Measure's size to the whole model (Blender
sends no change); a click on another part does.

**Owner's check:** Client view on the test crane: Shift+F7, Shift+F4, T, N, Ctrl+Space, Ctrl+G do nothing; mouse on the
boom, Shift+H → only the boom, Alt+H → all back; click the boom, Measure ▾ → "Size: 7 750 × 900 × 875 mm"; after a lead
motion over a built animation, Space plays it from the start.
