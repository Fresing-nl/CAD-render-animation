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

- [ ] report: "What restarted the app" with sources, and what is still unknown
- [ ] the line + button in a start without the template (app's own Blender only); New project opens the Fresing start
- [ ] a Fresing-side cause (if any) fixed with a test
- [ ] pytest + real-app test; lane green; one `[full run]` green; version claim; merged; released; report with an
      **"Owner's check"** line: *start `Fresing Render.exe` from its install folder without the shortcut (or the
      `blender.exe` there): the left panel says "Started without the Fresing Render layout" – Open Fresing Render
      brings the normal start screen; File > New in such a start opens the Fresing start, not the cube*
- [ ] TASKS.md: this row done

**Running beside it (lead 7 Dec 16:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
**0560** (`quiet.py` right after `template()` – merge `main` after it merges, then change `template()`); **0557**
(`first_setup.py` – stay out); `fresing_render/__init__.py` gets one line from many running tasks (0508, 0546, 0551e
and others) – add yours, whoever merges second merges `main`; `ui_left.py`: check the open branches' hunks
(`git diff origin/main...<branch> -- fresing_render/blender/ui_left.py`) before you add the line, and put it next to the
update notice only.

---

## Report (filled in by the chat that did the task)
