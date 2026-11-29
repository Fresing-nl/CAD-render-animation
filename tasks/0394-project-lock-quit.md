# 0394 – The project lock goes at quit (hunt 9 F9)

**Who:** worker · **Status:** done (29 Nov) · **Branch:** `task/0394-project-lock-quit`
**Started by:** lead, 29 Nov 2026 (0380 hunt 9, fix group F9) · **Model:** Sonnet · effort Medium
**Area:** Projects – `blender/project_lock.py` and its tests.

## Row (report `tasks/0380-bug-friction-hunt-9.md`, row 9)

- Open a saved project, File > Quit → `<project>.blend.inuse` stays; a colleague sees "in use by …" for 15 min. At quit
  Blender switches the add-on off and `unregister()` removes the `_at_exit` handler, so `release()` never runs (traced).
  Call `release(_STATE["path"])` in `unregister()` before `atexit.unregister`. Also check: quit with unsaved changes →
  Don't save; quit while a render runs; the app closed by the window's X; a crash (the 15-min rule stays for that).
  A real-app test that quits and looks for the file; the Windows CI job too.

## Done when

- [x] Every row fixed or, if a row turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [x] A test per row that fails before the fix and passes after; full suite passes (also on GitHub)
- [x] (UI: none – no button, panel or text changed, so no screenshot, guide, PC-check line, tour stop or function entry) screenshots checked with `tools/ui_screens.py`; every new button has a tooltip; the user guide, PC-check line,
      tour stop and function-list entry follow the change (`since=` / `changed=`)
- [x] Report below filled in (incl. **Open points** and an **Owner's check** line when he should try something),
      merged with the version claim, released (CLAUDE.md section 7)

**Running beside it (wave 29 Nov):** 0386 CI (tools only) · 0377 Start & windows (`welcome.py`, `editors.py`,
`ops_settings.py`, `__init__.py`) · **0387** Motion (`animation.py`, `ops_motion.py`, `states.py`, `ui_motion.py`,
`ui_video.py`, `ops_product_video.py`) · **0388** Client view (`quiet.py`, `lock.py`, `keys.py`, `core/keys.py`,
`context_menu.py`, `ui_settings.py` Keys tab only, `queue.py` only if row 14 needs it) · **0389** Left panel (`ui.py`
message rows, `ui_left.py`, `lead_motions.py`) · **0390** Import (`reimport.py`) · **0391** Workspaces
(`core/workspaces.py`, `workspaces.py`, `ops_workspace.py`, `ui_top.py`, `compat.py`, `core/compat.py`, `updates.py`,
one line of `tour.py`) · **0392** CNC (`ops_liquid.py`, `liquid.py`) · **0393** 3D page window (`ui_web3d.py`,
`ops_make.py`) · **0394** Projects (`project_lock.py`) · **0395** Size + Export mesh (`measure.py`, `core/measure.py`,
`ui_measure.py`, new `ops_export_mesh.py`, one File-menu line in `ui_topbar.py`) · **0376** Flex (`flex.py`,
`core/flex.py`, `core/flex_kinds.py`, `ops_flex.py`, `ui_flex.py`, `cable_looks.py`) · **0378** Clash (`core/clash.py`,
`blender/clash.py`) · **0382** 3D page light (`web3d_env.py`, `web3d.py`, `core/web3d.py`, `web/fr_page.js`) · **0357**
Settings (`ui_settings.py` except the Keys tab, `prefs.py`; `ops_settings.py` only after 0377 merged) · **0361** Assets
light (`world.py`, `surroundings.py` backgrounds; `web3d_env.py` only after 0382 merged) · **0363** Assets learning +
looks (`learning.py`, `ops_learning.py`, `marine_looks.py`, `toolmarks.py`, `weld_looks.py`, `chips.py`, `decals.py`;
`cable_looks.py` only after 0376 merged) · **0381a** after 0387 (`logic.py`, `pccheck/heavy.py`).
Shared files only additively, each in its own spot: `props.py`, `ui.py` (own panels / rows), `core/functions.py`,
`tour.py`, `pccheck/checks.py`, the guide. **`lock.py` belongs to 0388 this wave:** a task that needs a `lock.ALLOWED`
entry names it in its report and adds it after 0388 has merged (merge `main` first). Whoever merges second updates its
branch to `main`; one merge at a time via `tasks/MERGING.md` (CLAUDE.md section 2).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (Sonnet, effort Medium), 29 Nov 2026. Branch `claude/task-0394-project-lock-quit-fwdpuz`
(the session's own branch name; the task's `task/0394-project-lock-quit` was not used).

**What changed:** *File > Quit (or the window's X) now removes `<project>.blend.inuse`.* Cause as traced in 0380: Blender
switches the add-on off at quit, `project_lock.unregister()` took the `atexit` handler away and released nothing. Now
`unregister()` first calls a new `_let_go()` (release this window's file, forget the project, never raises – a lock file
must not stop the app from closing); `_at_exit` uses it too, so a second release is harmless. One file changed:
`blender/project_lock.py`. A colleague's fresh lock is left alone (`release` only removes a lock with this window's own
number), a crash still leaves the file and the 15-minute rule frees it (unchanged). Checked ways of ending: File > Quit,
a project with an unsaved change (what "Don't save" ends in – the same `wm.quit_blender`), Quit while a render runs,
a colleague's lock, a crash. The window's X ends in the same Blender exit as File > Quit (not clicked: no way to click a
title bar under the virtual screen).

**Tested and measured** (4-core web machine, Linux, Blender 5.2.3 under xvfb):
- `tests/test_phase2.py`: three new tests – the lock goes when the add-on is switched off (**failed before the fix**: "the
  .inuse file stayed after Quit"), a colleague's lock and a never-saved project are left alone, an error while releasing
  never stops `unregister()`. The 5 lock tests of the file pass; `tests/test_ci_tools.py` 89 passed.
- New real-app test `tools/ui_test_projectlock.py` (key `projectlock`, group `scenes`, 13 checks, 0.7 min): the test app saves
  a project in a folder with an accent and sees its own file, then starts the real app five times on copies of it –
  clean Quit, an unsaved change, a Cycles render running (`is_job_running("RENDER")` true) when it quits, a colleague's
  fresh lock, the process ending at once (`os._exit`, as a crash does) – and looks in the folder after each. **Before the
  fix** the first case already failed ("File > Quit takes the in-use file away" FAIL, 0.2.279 code, run stopped there);
  **after** 13/13.
- GitHub: `[full run]` 46206138197 green (all jobs, incl. Windows A/B); catch-up 46211624168 green (version 0.2.282);
  fast-forward of `main` = reuse run 46213925181: release v0.2.282 published, the old version updated itself on Windows,
  offered to the apps, landing page built. **2 runs** of the branch (full + catch-up), none wasted; the claim waited
  ~35 min for task 0393.

**Windows job – not added, on purpose.** The in-use file is written only in a Blender with a window
(`bpy.app.background` skips it, `project_lock._take`), and every Windows step of `ci_windows_install.ps1` runs Blender with
`--background` (the runners have no graphics card for a window). So the Windows job could not show the file at all. What
Windows does differently: `os.remove` of an `.inuse` file a colleague has open for reading is refused – `release`
catches the `OSError`, the file then stays up to 15 min (as before). Owner's check below.

**Open points / follow-up tasks:**
- `__init__.unregister()` calls `project_lock.unregister()` in the middle of ~60 other `unregister` calls; if an earlier one
  raised, the lock would be skipped again. Not seen; a one-line `project_lock.unregister()` earlier would make it
  certain (`__init__.py` belongs to 0377 this wave – left alone).
- The check of a real X click on the window and of Windows' own behaviour is the owner's (below).
- **Owner's check (Windows, 2 min):** 1. Put a project on a shared or normal folder, open it in Fresing Render. 2. Look in
  the folder: `<name>.blend.inuse` is there. 3. Close the app with File > Quit (and once with the window's X). 4. Look
  again: the `.inuse` file is gone.
