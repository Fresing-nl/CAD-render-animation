# 0419 – Never save over a colleague's open project

**Who:** worker · **Status:** running · **Branch:** `claude/eloquent-feynman-eu2cm0`
**Started by:** lead, 30 Nov 2026 (hunt 10 F1) · **Model:** Opus · effort Medium
**Area:** Projects – `blender/project_name.py` (`FRESING_OT_save.execute` ~149), `blender/project_lock.py` (`other_user` ~75, `warning` ~134, its `save_pre`), their tests, the guide's shared-folder section.
**Not:** `ui_left.py` (0423), `ui.py` (0359), `__init__.py` (0399's `project_lock.unregister` line).

## Do

Hunt 10 row **1** (`tasks/0411-bug-hunt-10.md` (section "Rows": repeat case, cause, files)): a project a colleague has open (their fresh `.inuse`) can be saved over with Ctrl+S or
File > Quit > Save (the blue default); nothing in Welding / Machine builder shows it is in use.

1. **Ctrl+S and the app's Save refuse** while another user's fresh `.inuse` exists, the way `compat.refuse_save` does:
   "In use by <name> since <time> – use Save As… to keep your changes", with Save As… one click away.
2. **Blender's own quit dialog and File > Save** must not write over it either. `save_pre` cannot cancel a save: find
   what Blender 5.2.3 allows (the app's quit dialog offering Save As… instead of Save while in use, a redirect, …),
   measure it on the real app, say in the report which way works and why.
3. A stale `.inuse` (crashed PC, own user) keeps today's rules (0394).
4. **For 0423** (left panel, same wave): one small function here that gives the in-use text (or None) for the left
   panel's message row; name it in the report. Do not edit `ui_left.py` or `ui.py`.
5. Tests: hunt 10's repeat case hB as a real-app test – Ctrl+S refused, Quit > Save refused, Save As works.

## Done when

- [x] Every point done, or a report line saying why not
- [x] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [x] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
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

**Chat / date:** Claude Code on the web (worker), 30 Nov 2026.

**What changed:**
- `project_lock.py`: `refuse_save(op, target)` – the app's Save (Ctrl+S, File > Save, the Client view's Save) is
  refused while another user's fresh `.inuse` is there: "In use by anna.berg on WS-07 since 10:12 – not saved: use
  Save As… to keep your changes" in the message row + a small window with a **Save As…** button.
- **Blender's own saves** (point 2): `save_pre` cannot cancel a save, so `_guard` (in `save_pre`) puts an **empty
  folder at `<file>@`** – the temporary name Blender 5.2.3 writes the new file under before it swaps it in. Blender's
  write then fails ("Cannot open file …@ for writing: Is a directory"), the colleague's file is untouched, and
  Blender's quit question does not quit (it quits only after a save that worked). `save_post_fail` / `save_post`
  (and the next load / heartbeat) take the folder away again (`os.rmdir`: only an empty folder, never a file of
  Blender's). Why this way: the quit question is drawn in C and cannot be changed from Python, and a redirect of the
  window's X is not possible; making the write fail is the one thing that stops every save path, measured below.
  Same rule for Save As onto a colleague's open file. Off in a background Blender (no question there; the render
  queue's copies and the app's own projects save elsewhere) and for automatic backups.
- Stale lock (15 min) and this user's own crashed window: `other_user` is None → saved as always (0394 unchanged).
- **For 0423:** `project_lock.in_use_text()` → "In use by anna.berg on WS-07 since 10:12 – Save As… keeps your
  changes", or None (cheap: the cached state the heartbeat keeps).
- `project_name.FRESING_OT_save`: asks `refuse_save` first; tooltip says so.
- Function `help.save_in_use` (since 0.2.299), guide section "Never over a colleague's project" (`#save-in-use`) +
  a link from the shared-drive note in 1 Import, PC-check line `project.in_use_save` (`MIN_LINES_FULL` 174). No tour
  stop: nothing to look at in a picture.

**Tested and measured** (4-core web machine, Linux, real Blender 5.2.3 under xvfb):
- Background Blender first: a folder at `<file>@` in `save_pre` → `wm.save_mainfile` raises, file byte-for-byte the
  same, `save_post_fail` runs.
- Real app, hunt 10's hB (`ui_test_projectlock.py` mode `hb`, 19/19 with the old cases, 62 s): Ctrl+S refused (file
  size + mtime the same), File > Quit then Return on Blender's "Save changes?" (its blue Save) refused – the app
  stayed open, no `@` folder left –, Save As "kraan mine" works and gets its own `.inuse`; the colleague's file and
  lock untouched.
- `tests/test_save_in_use.py` (8 tests, 2 s): app Save, Blender save, Save As, Save As onto the colleague's file,
  stale lock, no lock, Blender's own leftover file at `@` left alone, the 0423 line.
- PC-check line `project.in_use_save` OK locally (2.9 s); it runs on GitHub's Windows too (proves the `@` folder on
  NTFS).
- GitHub: 4 runs. Full run 1 (98364b1) red: the new line's and function's `since=` were above the app version (test
  `test_every_line_is_complete`), fixed. Full run 2 46354304033 green (245 min – GitHub busy). After the claim, the
  merge of main + 0.2.299 had to be a full run (main brought `reimport.py`): run 46397935067 sat at 3 jobs at a time
  and was replaced by the lead's by-hand run 46412900307, green in 33 min. main then only brought task files: merged,
  fast-forwarded, docs run 46418212737 published **0.2.299**
  (https://github.com/smholte/CAD-render-animation/releases/tag/v0.2.299), the old version updated itself to it.

**Open points / follow-up tasks:**
- `updates.py` `save_project` (Update now saves before closing): with a colleague's lock the save now fails and the
  update stops with "The project could not be saved (…): save it yourself" – the right outcome, but the words show
  Blender's error. A one-line check of `project_lock.blocker()` there belongs to the updates lane.
- Blender writes its own red status-bar line "Cannot open file …@ for writing" when its save is refused; it cannot be
  hidden. The guide says what it means; our window says why.
- No independent review (not Windows-only code; the Windows behaviour is checked by the PC-check line on GitHub's
  Windows runner).

**Owner's check:** on your PC, copy a project into a folder, open it in Fresing Render on a second PC (or ask a
colleague to), then open it on yours, change something and press Ctrl+S: a window "Not saved: someone has this project
open" with **Save As…**. Then File > Quit > **Save**: the app stays open. **Save As…** saves your own copy.
