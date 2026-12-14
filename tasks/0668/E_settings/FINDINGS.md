# 0668 – area E: Settings, start-up, Client view, keys, undo (0557, 0565, 0569, 0563, 0520, 0585c, 0525, 0647, 0662)
Measured on: the 4-core web machine; bpy module (pytest) and the real app (Blender 5.2.3 under xvfb, the app installed
into its own settings folder, extension built from main 0.2.523). Reviewed by a helper agent that did not write the
code; the worker wrote this file and checked the outputs. The `test_e_*.py` files are tests that FAIL on main while
the fault is there (`*.out` = their runs).

## 0565 Ctrl+Z after Paint faces no longer stops Blender (0.2.417) – its open list
1. **C** `blender/ops_lifting.py:197` `_Placer._placing_event` returns "pass" (PASS_THROUGH): **Ctrl+Z while Lifting >
   Place… is placing a crane crashes Blender at the first press**. The crane's ~126 objects came in inside the modal
   with no undo step, and the modal passes Ctrl+Z to memfile undo (CLAUDE.md section 8, task 0565's rule). Input: test
   crane imported, Place… AT-40, Ctrl+Z once the crane follows the mouse. Proven: `undo_lifting_place.py` (real app) →
   "Ctrl+Z 1 sent" then "Segmentation fault" (backtrace in `build.model_roots` ← `panel_cache.model_roots`,
   `undo_lifting_place.crash.txt`). Control (`E_CONTROL=1`): a click puts the crane down first (the operator's undo
   step), then 3 × Ctrl+Z – alive, 152 → 26 objects. Lifting > Move… shares `_Placer`. Fix idea: an undo push once the
   crane is in and at each place (0565's `undo_step`), or swallow Ctrl+Z while placing (`longjob`). Still on main: yes.
   (Lifting is 0667's lane – reported here because it is 0565's open list.)
2. **C** (suspected) the other 11 modals 0565 listed are unchanged on main (`modal_scan.py`: v0.2.417 vs main – same
   `bl_options`, PASS_THROUGH, no undo push, no Ctrl+Z handling): path_edit, cylinder_pick_view, decal_move,
   cnc_arm_check, cnc_pocket_click, cnc_rotary_check, lead_play, lead_test, lifting_move, lifting_point_add,
   person_path_draw, flex_route. Not run one by one; likely crashers are those that make or remove IDs inside the modal
   (lifting_move, lead_play / lead_test – `clear_keys` removes actions –, cnc_arm_check); the others give a wrong state.

## 0525 Backups for a team, and a zoom switch (0.2.463)
3. **W** `core/backups.py:198` `custom_folder(base, "")` + `blender/backups.py` `offer()` / `clean`: with a backup
   folder on a share, every PC's never-saved backups go to ONE folder `<share>/Unsaved projects` (named after the first
   model, or "Unsaved project"; before 0525 it was each user's own Documents): (a) a colleague's never-saved work is
   offered at my start ("Work that was never saved…" + Restore); (b) my backup's keep rule deletes the colleague's
   same-named backups. Proven: `test_e_backups_share.py` → offered `…/team share é/Unsaved projects/Unsaved project
   backup … .blend` (the colleague's); "colleague's files left: 0 of 3". Fix idea: unsaved backups stay in the user's
   Documents (or a per-user / per-PC folder on the share). Still on main: yes.
4. **S / X** `blender/prefs.py:427` `draw_backups` → `backups.target_folder` → `_try_write` (no cache): every redraw of
   Settings > Backups makes the project's folder on the share and writes + deletes a probe file – 10 of 10 redraws,
   folder made by drawing alone (same test file). The hint "The folder is made with the first backup" can never show.
   On Windows an unreachable `\\server\share` would stall each redraw for the network time-out (suspected, not testable
   here). Fix idea: the page asks a cached answer; only `make()` probes. Still on main: yes.
5. **W** (minor, old settings) `core/settings_file.py:101`: 0525 narrowed "Every (minutes)" from 1–60 to 1–30; a user's
   earlier 45 is reset to the default **5** (with a note), not 30 (`minutes_45.py` → "value used: default 5").
   Fix idea: clamp to the range when reading.
6. **K** `blender/prefs.py:420`: the box says "In the Backups folder next to this project" also when a backup folder is
   set (read).
- Checked and fine – **every new setting survives a real restart** with the app template: text size 1.25
  (`fresing_text_size.json`), Zoom where the mouse points and view_pointer (Blender's preferences, saved at quit),
  backup folder (accented path), backup minutes 17, the Blender switch (`fresing_layout.json`), online access (0520's
  save) – `restart_settings.py`, two starts, `restart_set.json` = `restart_read.json`. `backup_now` is refused in the
  Client view.

## 0557 Your text size stays after a restart (0.2.408)
- Checked and fine: 125 % kept over a restart (file and ui_scale); `text_size_pick` in the Client view changes only
  preferences.

## 0569 Leaving the Client view goes back to where you came from (0.2.439)
7. **W** (minor) `blender/workspaces.py:457` `_came_key` = (file path, scene name): a never-saved project that enters the
   Client view and is then saved forgets where it came from – Unlock… goes to All functions instead of Sales
   (`test_e_came_from.py` → "before the save: Sales; after the first save: All functions"). Fix idea: key on the scene in
   memory, or move the entry in a `save_post` handler. Still on main: yes.

## 0563 The app notices when it started as plain Blender (0.2.442)
- Checked and fine: the rule needs `installed.txt` AND no template; every start path passes `--app-template` (shortcuts,
  Safe start, toolbox inbox, update restart) – no false positive found. `open_app_layout` in the Client view saves first,
  as `fresing.save` already may there.

## 0520 / 0662 Update window and Allow online access (0.2.446 / 0.2.503)
8. **X** `update_window.py`'s Win32 / GDI window, `update_helper`'s progress writes: Windows only, not runnable here (an
   independent review in both tasks; GitHub's Windows part u is the only real run).
- Checked and fine: `allow_online` refused and greyed in the Client view; kept over a restart; no button offline or with
  a company set-up; `company()` / `policy()` read cached set-ups (no file read per redraw).

## 0585c Each button says itself whether it works in the Client view (0.2.451)
- Checked and fine: at run time all 778 registered fresing operators give the same `lock.allowed` answer at v0.2.450 and
  v0.2.451 (169 allowed each); `form_window.WINDOWS` (44) and `POPUPS` (23) identical (`cv_runtime.py`,
  `forms_runtime.py`). Since 0.2.389, 45 operators joined the Client view, none was dropped; the reasons of the 18 that
  joined after 0.2.450 are listed by `cv_sets.py`.

## 0647 The Blender switch (0.2.472)
- Checked and fine: `blender_switch` / `blender_all` refused in the Client view, the pill not drawn there; the setting
  survives a restart; `fresing.keys_blender` refuses outside Full access.

## Summary
- C 1 proven + 11 suspected, W 3 (two minor), S/X 1, X 1, K 1, L 0.
- Worst: Ctrl+Z while placing a crane crashes Blender; a shared backup folder mixes everyone's unsaved backups (a
  colleague's work offered, theirs deleted); the Settings page writes to the share at every redraw.
- Files: undo – `ops_lifting.py` (+ the 11 modals' files: `ops_camera_path`, `ops_cylinders`, `ops_decals`,
  `ops_doublearm`, `ops_gcode`, `ops_lead_motions`, `ops_lifting_rig`, `ops_people`, `ops_route`); backups –
  `core/backups.py`, `blender/backups.py`, `blender/prefs.py`, `core/settings_file.py`; `blender/workspaces.py`.
