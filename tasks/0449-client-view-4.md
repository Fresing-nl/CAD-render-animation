# 0449 – Client view round 4: the customer stays in the customer's project

**Who:** worker · **Status:** open – can start (lead 1 Dec 22:xx: every task it waited for has merged – see "Running beside it now") · **Branch:** `task/0449-client-view-4`
**Started by:** lead, 30 Nov 2026 (AI user tests wave 1: B2 G1 (rows 2, 3, 14; owner's picks P1 / P2), B3 row 7) · **Model:** Opus · effort Medium
**Area:** `blender/lock.py` (`ALLOWED` ~70–91), `blender/ui_left.py` (hub / tour panels in the Client view), `blender/quiet.py` (File menu in the Client view; the button menu on list rows), `blender/ops_workspace.py` (the Workspace list's Full access), their tests and real-app tests.
**Not:** `learning.py` / `ops_learning.py` / `ui_tour.py` (0447), `props.py` index names (0451).

## Why

The Client view is what a sales person hands to a customer. In wave 1 the customer could pick "Full access" in the
Workspace list in one click, the Learning hub on the left replaced the customer's project after one question, and File >
New / Open / Revert / Quit were there; Ctrl+S saved the colleague's file with the customer's slider pose.

**Owner's picks (30 Nov):** P1 (leaving the Client view) = **only through Fresing > Unlock… with a "Leave the customer view?" question; the Workspace list in the Client view has no Full access row (a PIN option in Settings may come later – not in this task)** · P2 (File menu / Save in the Client view) =
**New / Open / Revert / Quit are hidden in the Client view; Save stays and says "Saved – it opens in the Client view, with this pose"**.

## Do

Rows: `tasks/0440-ai-user-tests-b2.md` rows 2, 3, 14 (pictures `tasks/0440/s1_client_view_*.png`); `tasks/0441-ai-user-tests-b3.md` row 7 (the right-click half).

1. **Row 3 – lost session:** in the Client view the left panel shows no Learning hub / tour / demo panels; take
   `fresing.learn_*`, `hub_mode`, `tour_*`, `demo_*` out of `lock.ALLOWED`. A test: none of those operators runs in the
   Client view.
2. **Row 2 – leaving (P1):** as picked above. Whatever the pick, the Workspace list in the Client view does not offer
   Full access as a plain row.
3. **Row 14 – File menu and Save (P2):** as picked above; when Save stays allowed, it says "Saved – it opens in the
   Client view, with this pose".
4. **B3 row 7 – right-click on a list row:** outside Full access the button menu on a list row (tree, groups, rows) is
   the app's own menu (Hide, Zoom to it…) or none – never Blender's raw one with "Insert Keyframe" / "tree_index".
5. Ctrl+Z taking back the customer's slider moves (B2 row 24) is fine – no change.

## Done when

- [ ] Every point done, or a report line saying why not (rows from the reports: say "row N: fixed / not a fault /
      left, because …")
- [ ] Every visible change: tooltip, guide, function-list `changed=` stamp, tour stop / PC-check line where it fits
- [ ] A test per fixed row that fails on today's `main` and passes on your branch (name it in the report)
- [ ] Tests of your area locally; lane runs while building; **one `[full run]`** green; version claim; merged; released
      (CLAUDE.md section 2); report filled in with an **"Owner's check"** line (what he looks at on his PC)
- [ ] Owner's check names: open a project in the Client view, try to leave it and to open the Learning hub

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

**Chat / date:** Claude Code on the web, 2 Dec 2026 (one session, no subagents – the change is small and in one area).

**What changed:**
- **Row 3 (B2) – lost session: fixed.** In the Client view the left panel has no Learning hub (its function `learn.*`
  and the Help / Fresing menus' test tour, demo, "Start here", Learn… are in `core/functions.NO_CLIENT`, so the
  workspace hides `FRESING_PT_hub`) and no Lesson panel (`ui_lesson.py` poll). `fresing.learn_*`, `hub_mode`,
  `hub_show`, `tour_*`, `demo_*` are out of `lock.ALLOWED`: greyed with the lock's message. The tour stops panel
  (`ui_tour.py`, 0447's file) was left alone: it shows only in a Learning hub project, and its buttons are refused now.
- **Row 2 (B2, owner's pick P1) – leaving: fixed.** New **Fresing > Unlock…** (`fresing.client_unlock`, `lock.py`): only
  in the Client view, asks "Leave the customer view?" (Leave it / Cancel), then switches to Full access. Also at the
  bottom of the Workspace list and the File menu. The Workspace list in the Client view lists only workspaces that keep
  the lock (`ops_workspace.menu_rows`); a click (invoke) on a workspace without the lock and "Show everything" are
  refused with "The Client view stays: Fresing > Unlock… leaves the customer view". Scripts and tests (execute) still
  switch as before. The lock's messages now name Unlock… (`lock.MESSAGE`, `quiet.LOCKED_TEXT`, the Workspace panel's
  line, the key settings' line).
- **Row 14 (B2, owner's pick P2) – File menu and Save: fixed.** The Client view's File menu has only **Save** and
  **Unlock…** (no New, Open, Open Recent, Revert, Quit); Ctrl+N, Ctrl+O, Ctrl+Shift+O, Ctrl+Q give the lock's message;
  F4's file menu has only Save there. Save in the Client view says **"Saved – it opens in the Client view, with this
  pose"** (`project_name.py`, 4 lines – 0463's file, it had not started).
- **B3 row 7 – right-click on a list row: partly fixed, partly left.** Blender 5.2.3 builds this menu in C
  (`interface_context_menu.cc`); Python can only add to it. Every `*_index` setting is now not animatable
  (`quiet.plain_indexes`, run in `register()` before the classes – no change in `props.py`): **no Insert Keyframe,
  Add Driver or Keying Set lines** any more. On a parts-tree row, outside Full access, the app's own **Zoom to <name>,
  Hide <name>, Show only <name>, Show all** come first (on the row picked in the tree – Blender's right-click does not
  pick the row). **Left, because Blender draws them in C for every property:** Reset to Default Value, Copy to
  Selected, Copy Data Path, Copy Full Data Path, Copy as New Driver (they change nothing in the model). The menu title
  "tree_index" goes with 0451's index names.
- **Row 24 (Ctrl+Z):** no change, as the brief says.
- Guide (Client view section + "Leaving the Client view"), function list (`panel.client_unlock` new,
  `panel.client_view` changed=), PC-check line `panel.client_unlock` (MIN_LINES_FULL 180). No new tour stop: the
  Client view's stop "workspace" already shows it.

**Tested and measured** (4-core web machine, test crane / test machine):
- New `tests/test_client_view_4.py`, one test per row – all 4 **fail on `main`** and pass on the branch:
  `test_row3_…`, `test_row2_…`, `test_row14_…`, `test_b3_row7_…`.
- Updated: `test_workspaces.py` / `test_workspaces_independent.py` (the lock's message names Unlock…; Unlock… is the
  Client view's own button).
- Locally green: the workspace, quiet, keys, project name, lessons, left panel, guide and compat-field tests (see Runs),
  PC check lines `panel.workspaces` + `panel.client_unlock` (OK, 1.8 s / 0.8 s), precheck, tooltip report.

**Runs:** 2 full runs before the claim. Run 46778597598 red: three tests still expected the Learning hub / demo /
Make demo project to work in the Client view (`ui_test_start.py`, `test_start.py`, `ui_test_demo_kits.py`) and the new
function's `since=` was above the current version – updated. Run 46790200169 green (24 jobs, ~2 h in the queue).
Locally: the real-app `lock`, `clientkeys`, `menus`, `quiet`, `start`, `demokits`, `left`, `lessoni` tests (one
`lessoni` failure while pytest ran beside it; 38/38 alone, on `main` and on the branch). Claim 0.2.323 after
~4 h of other tasks holding it; the merge of `main` had one conflict (`MIN_LINES_FULL`, 182 + this task's line = 183),
so the run after the merge is full, not a catch-up. Run 46880874105 red only in pytest group 7: two skipped tests
(at most 1 per group) – 0435's real-Blender orbit test in `test_stress.py` and `test_web3d_keys.py`'s meshopt test
landed in one group. The orbit test now checks the PC check's command where there is no real Blender instead of
skipping.

**Owner's check:** open a project, Workspace > Client view, save it. (1) The left panel has no Learning hub; Fresing >
Learn… and Open the Learning hub are grey. (2) The Workspace list shows only Client view (and Unlock… at the bottom),
no Full access. (3) File shows only Save and Unlock…; Ctrl+O does nothing but the lock's message. (4) Move a slider,
Ctrl+S: the status bar says "Saved – it opens in the Client view, with this pose". (5) Right-click a row of 2 Structure:
"Zoom to …", "Hide …" on top, no Insert Keyframe. (6) Fresing > Unlock… asks "Leave the customer view?"; Leave it →
Full access, everything back.

**Open points:**
- Blender's own lines in a list row's right-click menu (Reset to Default Value, Copy Data Path, Copy as New Driver …)
  cannot be removed from Python in Blender 5.2.3; the title "tree_index" waits for 0451's names.
- Strings still saying "Workspace > Full access unlocks it" in files other tasks own: `ops_backups.py` (0448),
  `ui_setup.py` (0448). One line each for a later task in their lane.
- The What's next card's "Next to learn" line (`ui_top.py` / `learning.py`, 0459 / 0447) still draws in the Client
  view; its buttons are greyed there now.
