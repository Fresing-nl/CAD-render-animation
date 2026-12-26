# 0563 – After a "reset" popup the app came back as plain Blender: the Fresing layout was missing

**Who:** worker · **Status:** running (7 Dec 2026, branch claude/confident-bell-z7bs4q) · **Branch:** your own (`task/0563-…` or the session's)
**Started by:** lead, 7 Dec 2026 16:3x (the owner's screenshot, 0.2.403 / 0.2.404 notice) · **Model:** Opus · effort Medium
**Area:** a new small module `fresing_render/blender/app_layout.py` (the check + the operator), one line in
`ui_left.py`'s top (beside the update notice), `blender/quiet.py` **`template()` only** (after 0560 merges – see below),
one `register` line in `fresing_render/__init__.py`, `app_template/fresing_render/__init__.py` only if step 1 shows it
must change, a pytest + a real-app test, the user guide line, the PC check (`panel.*` – one new line).
**Not:** the update helper's own restart (it already passes the template – keep it so); first-start set-up
(`first_setup.py` – 0557 is in it); the welcome / What's new; Blender's splash picture.

## What the owner saw (his PC, 7 Dec ~16:1x, Windows 11, RTX 3090, driver 621.47 since today)

His words: *"after a pc check test (learning hub) was done and i went back to Fresing render after a while. I got an
error popup to reset the app. after reset. it opened with the normal blender startscreen of the animal instead of
Fresing render start screen. and a Blender cube. and a blender logo on the top left"*

His screenshot (lead's reading – **the picture stays out of the repository**): window title `* (Unsaved) - Blender
5.2.3 LTS`; Blender's default scene (cube, camera, light); the Fr mark, File / Edit / Render / Window / Help /
Fresing / Lead motions / Measure in the top bar; the left panel with "Update available: 0.2.404 – You have 0.2.403",
All functions, Learning hub, Favourites "1 question" (the declutter question, `ui_usage.QUESTION`), What's next; the
right panel's Import and Lifting plan sections. So: **the extension loaded, the app template did not** – Blender was
started without `--app-template fresing_render` (the shortcut's `appicon.APP_ARGS`). His preferences look intact
(the extension and its panels are there).

The popup's words are **not known yet**; the owner was asked for them and for `%TEMP%\blender.crash.txt`. The lead
will paste them into this session if they come – **ask for them in your first message if they are not here.**

## Facts on `main` (lead, 7 Dec – check, don't trust)

- No Fresing code shows a "reset the app" popup (grepped `fresing_render/`, `app_template/`, `installer/`).
- `updates.build_restart` (~l. 322) adds `--app-template` only when `preferences.app_template` is set – right for
  Update now, but a start that already lost the template keeps losing it.
- `quiet.template()` (~l. 215) returns `preferences.app_template` → in a start without the template, **New project
  (`quiet.new_project`) opens Blender's General again**. 0560 (`claude/practical-goodall-2w0aac`, merging soon) adds
  lines right after `template()` (~l. 221) – **merge `main` after 0560 has merged before you change `quiet.py`.**
- Nothing on `main` notices that the extension runs in the app's own Blender **without** the app template.
- The PC check runs in a separate background Blender (`pccheck/runner.py`); its Learning hub mode renders every stop on
  the graphics card (10–15 min) while the owner's app stayed open. A graphics-driver reset during that run (new driver
  that day) is the lead's first guess for the popup – **a guess only.**

## The work

1. **Findings first (report section "What restarted the app"):** which program can show a reset / restart popup that
   starts Blender again without its arguments. Check at least: Blender 5.2.3's own Windows code (GHOST: does it call
   `RegisterApplicationRestart`, a GPU-backend / device-lost message box, the crash handler), Windows' own restart of a
   hung or crashed program, the NVIDIA driver's reset, `winexe.py`'s "Fresing Render.exe" copy and `blender-launcher.exe`,
   `update_helper.restart`. For each: does it keep the command line? Quote sources (file + line / doc + date). If the
   owner's popup text has arrived, start from it. Say plainly what stays unknown.
2. **The app notices it (the main fix):** at the start of a window session (never `bpy.app.background`), when the
   extension runs in **the app's own Blender** (the install folder, e.g. `%LOCALAPPDATA%\FresingRender\…`, or the
   `Fresing Render.exe` copy – decide the rule in `app_layout.py`, one function) and `preferences.app_template` is not
   `fresing_render`: one line at the top of the left panel, above the update notice:
   **"Started without the Fresing Render layout"** + button **"Open Fresing Render"** (tooltip: closes this window and
   starts Fresing Render again; asks to save first when there is unsaved work – reuse Update now's save question).
   The button restarts through `updates.build_restart(..., "fresing_render", <project>, windows)` (the project when one
   is open). A plain Blender where the user installed the extension himself (another install folder) gets **no** line.
3. **New project always opens the app:** `quiet.template()` returns `"fresing_render"` when the extension runs in the
   app's own Blender and the template folder exists (`updates.py` ~l. 76), so New project / File > New give the Fresing
   start, not the cube. Keep `''` for a plain Blender with the extension.
4. **If step 1 finds a path Fresing controls** (e.g. a restart the app registers, or a launcher that drops arguments):
   fix it there too, with a test. If the cause is outside Fresing (driver, Windows, Blender): the report says so in
   plain words + what the owner can do; no workaround beyond steps 2–3.
5. **Tests:** pytest for the rule in step 2 (paths: app folder / copy / another Blender / background) and for
   `template()`; a real-app test that starts Blender **without** `--app-template` on Linux with the extension enabled:
   the line shows, the button's command carries `--app-template fresing_render` (don't actually restart in CI).
6. **Guide, function list, PC check:** a short guide line (Help: "Fresing Render opened as plain Blender (a cube)"),
   the function list entry with `since=`, and one PC-check line `panel.app_layout` (the rule + the command; no restart).

## Done when

- [x] report: "What restarted the app" with sources, and what is still unknown
- [x] the line + button in a start without the template (app's own Blender only); New project opens the Fresing start
- [x] a Fresing-side cause (if any) fixed with a test
- [x] pytest + real-app test; lane green; one `[full run]` green; version claim; merged; released; report with an
      **"Owner's check"** line: *start `Fresing Render.exe` from its install folder without the shortcut (or the
      `blender.exe` there): the left panel says "Started without the Fresing Render layout" – Open Fresing Render
      brings the normal start screen; File > New in such a start opens the Fresing start, not the cube*
- [x] TASKS.md: this row done

**Running beside it (lead 7 Dec 16:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
**0560** (`quiet.py` right after `template()` – merge `main` after it merges, then change `template()`); **0557**
(`first_setup.py` – stay out); `fresing_render/__init__.py` gets one line from many running tasks (0508, 0546, 0551e
and others) – add yours, whoever merges second merges `main`; `ui_left.py`: check the open branches' hunks
(`git diff origin/main...<branch> -- fresing_render/blender/ui_left.py`) before you add the line, and put it next to the
update notice only.

---

## Report (filled in by the chat that did the task)

### What restarted the app (step 1)

**Blender's own crash box – almost certainly the owner's "reset" popup.** Blender 5.2.3 on Windows shows, when it
crashes in a window session, a box titled **"Blender"** – **"Blender has stopped working"**, "A problem has caused the
program to stop functioning correctly … The crash log can be found at: …" – with the buttons **Restart**, **View Crash
Log**, **Close** (`source/blender/blenlib/intern/system_win32.cc`, `BLI_windows_exception_show_dialog`, tag v5.2.3,
~l. 597–708). **Restart** (~l. 662–679) runs `ShellExecuteW` on `bli_executable_path_get` (~l. 527–576): the crashed
program's path with its file name swapped for **`blender-launcher.exe`** when that file is in the same folder (it is in
ours – the app's own `Fresing Render.exe` lives there too), with **one argument only: the last project file**
(`G.filepath_last_blend`, from `source/creator/creator_signals.cc` `windows_exception_handler`, ~l. 172–215). **No
`--app-template`** – so Blender's General start (cube, Blender's splash, Blender's logo) with the extension switched on in
the user's preferences: exactly the owner's screenshot. Not shown in background runs (`!G.background`), so the PC check
(a background Blender) cannot show it; it was the owner's **open app** that crashed.

| Who could restart | Shows a reset / restart popup? | Keeps `--app-template`? | Source |
| --- | --- | --- | --- |
| Blender's crash box (Restart) | yes – "Blender has stopped working" | **no** (launcher + last file only) | above |
| Blender's own `RegisterApplicationRestart` (Windows' restart after a crash / hang) | – | – | not called anywhere in Blender 5.2.3's `GHOST_SystemWin32.cc` / `system_win32.cc` (grepped) |
| Windows' "not responding" box | Close / Wait – no restart | – | Windows' own box; it never restarts a program that did not register with `RegisterApplicationRestart` |
| NVIDIA driver reset (TDR) | Windows shows at most a "display driver stopped responding and has recovered" notice; Blender itself then crashes or loses its window drawing → **Blender's** crash box above | – | |
| `updates.build_restart` / `update_helper` (Update now) | no popup | yes, when the template was on (`updates.py` ~l. 322) | kept as it was |
| `Fresing Render.exe` / `blender-launcher.exe` | no popup | the launcher passes its own arguments on; the crash box gives it none | `winexe.py`, Blender's launcher |

**Still unknown:** what crashed (the owner's `%TEMP%\blender.crash.txt` – or `%TEMP%\<project>.crash.txt` – would say;
a new graphics driver that day is the lead's guess, not shown), and the popup's exact words (not received in this
session; "Blender has stopped working … Restart" is the only restart popup in Blender's code). **Fresing-side cause: none**
– the restart is Blender's own code, which Fresing cannot change. What the owner can do: in that box press **Close**
and start the app from its **Fresing Render** shortcut; send the crash log. Steps 2–3 make Restart harmless.

**The owner's popup (lead, 7 Dec, after this session started):** "Blender has stopped working" – Restart · View Crash
Log · Close; he pressed **Restart** and Blender came back without `--app-template`, with the app's backup offer. That box
looks like a Windows box but is **Blender's own** (`TaskDialogIndirect` in Blender's `system_win32.cc`, title
"Blender"). That crash was an undo after Paint faces (task 0565 fixes it); the ~16:1x one came after only a PC check
Learning hub run.

**Can this Restart keep the template? No.** Its command is fixed in Blender's code: `blender-launcher.exe` (or the
crashed program) + the last project file in quotes, nothing else (`system_win32.cc` ~l. 662–679). It does not read the
original command line, an environment variable or a setting, and the launcher only passes on the arguments it gets.
Fresing cannot add `--app-template` to it without changing Blender. So the app notices that start instead: the
Restart's Blender is `blender-launcher.exe` → `blender.exe` in the install folder, no template → the rule of
`app_layout.missing` is true, the left panel shows "Started without the Fresing Render layout" with Open Fresing
Render (with or without the project the Restart reopened, and beside the backup offer – the button opens the project
again with the layout; unsaved changes: it asks first), and New project opens the Fresing start. The real-app test
starts Blender exactly that way (the install folder's program, no template; a project opened by the Restart is covered
by the button's "opens the project again" check).

### What changed

- `blender/app_layout.py` (new): the rule (`missing` / `app_folder`: the app's own Blender = Install.bat's folder found by
  `appicon.install_dir` – `blender.exe` and `Fresing Render.exe` alike –, not background, template installed, the
  template not in use), `wanted_template()` for New project, and **Open Fresing Render** (`fresing.open_app_layout`:
  Update now's kind of save question – Save and open / Open without saving (a backup copy when backups are on) /
  Cancel; restarts with `updates.build_restart(binary, "fresing_render", <project>, windows)`; `FRESING_APP_LAYOUT_DRY`
  only works out the command). In `lock.ALLOWED` (works in the Client view).
- `blender/ui_app_layout.py` (new): the left panel's notice, registered right under Live preview / Build & play and
  **above the update notice** (`left_order` in `__init__.py`). Title row "App layout missing" (the full sentence is cut
  off in a title row at the default width), first line under it "Started without the Fresing Render layout – after
  Blender's own Restart button, or started from its program directly.", then the blue **Open Fresing Render**.
- `quiet.template()` asks `app_layout.wanted_template()`: the template in use, else `fresing_render` in the app's own
  Blender, else '' (a plain Blender with the extension: as before). New project, File > New, Ctrl+N and 0560's
  `project_name` path all go through it.
- Function `help.app_layout` (in every workspace), guide section "Fresing Render opened as plain Blender (a cube)"
  (Troubleshooting, `#plain-blender`), PC-check line `panel.app_layout` (MIN_LINES_FULL 225), `places.OTHER`.

### Tested

- `tests/test_app_layout.py` (8): app folder / `Fresing Render.exe` / another Blender / background / no template
  installed; `quiet.template()` three ways; the command; the button starts nothing in a dry run; the order above the
  update notice.
- Real app `applayout` (new, group motion, 19 checks, ~0.2 min): ci_real_app makes an install folder (`installed.txt`,
  Blender's program linked in, the rest beside it linked) and starts that Blender **without** `--app-template`: the
  panel's poll and drawing, above the update notice, Open Fresing Render's command = the same program +
  `--app-template fresing_render` + the saved project (nothing restarted), then **New project really opens the Fresing
  start** (template in use, no cube, mm + Cycles, extension still on, the notice gone). Locally 19/19 on the web machine.
- PC-check line run locally: OK. Locally also test_quiet, test_panel_order, test_panel_title_rows, test_pccheck,
  test_left_folds, test_functions, test_places, test_workspaces_independent, test_user_guide: green.
- Not tested: a real crash on Windows and the real restart (only the command is checked – CI must not restart).

### Owner's check

Start `Fresing Render.exe` from its install folder (`%LOCALAPPDATA%\FresingRender\blender-5.2.3-windows-x64\`) by
double-clicking it, without the shortcut (or `blender.exe` there): the left panel says **"App layout missing – Started
without the Fresing Render layout"** – **Open Fresing Render** brings the normal start screen; File > New in such a start
opens the Fresing start, not the cube.

### Runs and release

- 4 full runs + 1 re-run of a job: `[full run]` 1 red (the left panel's order test and the popup list did not know the
  new panel and box – fixed), `[full run]` 2 green after re-running "real app scenes" once (rulesets / lessoni slow on
  that runner; 38/38 locally); after the claim the merge of `main` settled 5 files by hand (lock.py, functions.py,
  pccheck/checks.py, ci_check_pccheck.py, ci_real_app.py – both sides kept, MIN_LINES_FULL 240), so a full run: red on
  one test – `main` had filled the Client view's allow-list count to its limit (167 < 168), Open Fresing Render made it
  168; the limit raised to 169 with a note – then green (35 min).
- Waited ~35 h for the version claim (8 Dec 00:18 green → 9 Dec 11:34 claimed).
- Version **0.2.442**, main at 9fe7f9ed: https://github.com/Fresing-nl/CAD-render-animation/releases/tag/v0.2.442

