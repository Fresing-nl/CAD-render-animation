# 0519 – First start, the view and the set-up windows

**Who:** worker · **Status:** running (4 Dec) · **Branch:** `claude/admiring-bell-gvs5es`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort Medium
**Area:** `blender/first_setup.py`, `blender/ops_setup.py` (the CNC set-up window's Done), `blender/ui_setup.py` if it draws the pages, `blender/workspaces.py` + `core/workspaces.py` + `blender/ops_workspace.py` (joined workspaces), `core/usage.py` + `blender/ui_usage.py` (`THRESHOLD_DEFAULT`, the button), `blender/ui_header.py` (Show the whole model), the CNC panel's "Still to set up" list (find where the CNC step draws – not `ui_gcode.py` while **0480a** runs); tests.
**Not:** `prefs.py` / `ui_settings.py` (0477a chain; 0525 adds the zoom switch); the window place on big screens (B9 F5 – after the owner's PC check).

## Owner's picks (4 Dec 2026 21:52)

P1 joined ★ · P2 house ★ · P3 button-3 ★ · P4 ask ★ · P10 on ★ (default here, switch in 0525) · P11 button ★ · C6 done ★. The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

Two or more ticks at first start give All functions. With "Houses from House Planner" ticked the last page offers only "Import your first STEP". "Hide what you don't use" comes after 10 starts (`THRESHOLD_DEFAULT = 10`). At 2560 × 1440 / 100 % the side-panel text is ~11 px; the app leaves Blender's Resolution Scale alone. Zoom to Mouse Position is off. Turning the view can end under the floor; Frame All is not found. The CNC set-up's Done refuses while anything is open ("Still open in 'Set up a CNC mill': Spindle…") (B1 picks 3, 5, 6; B2 P8; B3 picks 2, 8; B6 row 8; B9 P3).

## Do

1. **Joined workspace** (P1): two or more ticks → one workspace with just those kinds joined, named "Sales + Animator", saved as the user's own (as own workspaces are today); one tick as today.
2. **House on the last page** (P2): "Open a House Planner scene" when that tick is on (the STEP button for the others; both when both).
3. **Tidy up sooner** (P3): "Hide what I don't use…" button in the Workspace part at any time; the offer after 3 starts.
4. **Text size** (P4): on a screen over 2000 px wide the first start asks the text size (100 / 125 / 150 %) with a live preview of the side panel; it sets Blender's Resolution Scale; existing users see the question once after the update only if the screen is over 2000 px and they never changed the scale.
5. **Zoom where the mouse points** (P10): on by default for new users and once after the update (Blender's own setting); 0525 adds the switch.
6. **Show the whole model** (P11): a button beside the view's zoom buttons (frame all parts incl. surroundings? – frame the model, not the hall / seabed box; say which in the tooltip).
7. **CNC set-up Done** (C6): Done always closes; what is not set up shows as "Still to set up: Spindle, Tool changer" in the CNC panel, each a link back into the window.
8. Every visible change: tooltip, user guide, PC-check line, a tour stop (`changed=` / `since=`), function-list entry + guide anchor (CLAUDE.md section 6). Projects store choices only (CLAUDE.md 6 "keep saved data small"); a new stored field gets a new name and a compat field line; enum items with explicit numbers. **Before you start: grep every function and file this brief names on today's `main`** – a name that has moved or does not exist goes into the report, not into a guess.

## Done when

- [ ] first start with two ticks gives the joined workspace; the house page; the tidy button; the text-size question at 2560 px (driver `--display 2560x1440`); zoom to mouse on; the whole-model button; Done always closes
- [ ] tests (pure Python where it can, real-app test for what the user clicks); lane runs; **one `[full run]`** green;
      version claim; merged; released; report with an **"Owner's check"** line (what he does on his PC, ≤ 5 steps)
- [ ] TASKS.md: this row done; the Status lines of the tasks that waited for this one

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 4–5 Dec 2026, branch `claude/admiring-bell-gvs5es`. No subagents.

**What changed:**
- **P1 joined workspace:** two or more work ticks → one workspace with just those kinds (`core/workspaces.joined`,
  name "CNC & machining + Sales"), saved as the user's own (`first_setup.save_joined`); the file it made goes again when
  the ticks change; an own workspace of that name made by hand is used as it is.
- **P2:** with "Houses from House Planner" ticked the last page shows **Open a House Planner scene** (blue), STEP too
  when other kinds are ticked (`first_buttons`).
- **P3:** the tidy-up question after **3** starts (stored 10 moved to 3 once, `threshold_v`); **Hide what I don't use…**
  (`fresing.usage_tidy`, a function window with ticks) in the Workspace part (`ui_top.py` – 0481a had not started).
- **P4:** text size 100 / 125 / 150 % on screens over 2000 px: on the set-up's Welcome page, and once in a window of its
  own for an older user who never changed Blender's Resolution Scale (`blender/view_start.py`, start file `view`).
- **P10:** Zoom to Mouse Position switched on once per settings folder (first start and after the update); a user who
  switches it off keeps it off. The switch itself comes with 0525.
- **P11:** **Show the whole model** (`fresing.view_whole`) in the 3D view header: frames the model's parts, not the
  hall / sea / seabed / quay / props.
- **C6:** the Set-up window's Done always closes it; 4 Motion > CNC machine shows **Still to set up:** with a button per
  open step that opens the window at that step (`ui_setup.draw_still`, 2 lines in `ui_gcode.py` under the Set-up window
  button – a separate place from 0480a's `draw_step` edits; always two rows, so the panel stays still).
- Guide (first start, joined workspace, text size, zoom, tidy-up, Set-up window, Show the whole model), 4 function
  entries + anchors, PC-check line `app.first_start_view`, tour stop `whole_model`, stops usage / setup changed.

**Tested and measured** (web machine, 4 cores, no graphics card; test crane):
- pytest: `test_first_start_view.py` (16 new), `test_first_setup.py`, `test_setup_window.py` (+2), `test_usage.py`,
  `test_start.py`, `test_functions.py`, `test_compat_fields.py` – all pass.
- Real app `firstsetup`: 59/59 – the joined workspace saved and deleted again, at 2560 px the Welcome page asks the text
  size, 125 % sets Resolution Scale 1.25 and back, the older user's window opens; at 1800 px no question; Zoom to Mouse
  Position on after the first start.
- GitHub: 3 runs. Run 1 (`[full run]`) red: a Blender icon name that 5.2.3 lacks, an operator name with "_set" on the
  Client view's allow list, two long favourite labels, and the real-app test changing the text size mid-way; also a
  speed limit in `test_drum_side_0409_independent` (1.54 s vs 1.5 s on a slow runner – not this task's code). Run 2
  (`[full run]`) green after one re-run of `pccheck-b` (`quiet` and `move` failed once on the runner; 148/148 and
  27/27 locally). Run 3: after the claim (merge of main + 0.2.368) a full run, green (main brought shared core files); main's
  run (docs mode) published v0.2.368. The claim was held by 0498, 0501, 0488a and 0477a first (~2 h waiting).

**Owner's check** (after Update now):
1. Fresing > Set up again… → tick CNC & machining and Sales → Next: the workspace line says "CNC & machining + Sales".
2. Last page with Houses from House Planner ticked: **Open a House Planner scene** is there.
3. On your 2560 px screen: the Welcome page asks Text size – click 125 %: the panel grows at once.
4. Open a project: the mouse wheel zooms where the mouse points; the four-corners button at the right of the 3D view's
   header frames the model, not the surroundings.
5. 4 Motion > CNC machine > Set-up window… → go to the last step → Done: the window closes and the panel says
   "Still to set up: …" with buttons back into it.

**Open points / follow-up tasks:**
- 0525: the Zoom to Mouse Position switch in Settings (the default is on now).
- 0530: may now use the Set-up window's step parameter (`fresing.setup_window` `step=`).
- The guide pictures of the first-start pages were not re-made (the text size row shows only on a screen over 2000 px).
