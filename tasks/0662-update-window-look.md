# 0662 – The update window: its Fresing look back, and it closes when the app is up again

**Who:** worker · **Status:** done (0.2.503) · **Branch:** `task/0662-update-window`
**Started by:** lead, 12 Dec 2026 17:3x (owner's report on the update to 0.2.492, his PC) · **Model:** Opus · effort Medium
**Area:** `fresing_render/update_window.py` (the window, Windows API via ctypes), `fresing_render/blender/updates.py`
(only where it starts the window / writes `progress.json` `up`), `fresing_render/update_helper.py` (only its progress
lines), tests (`view` texts without a window), CHANGELOG. **Windows-only code: an independent review** (CLAUDE.md 6).

## Goal

The small "Fresing Render update" window looks like Fresing again (as it did before), and it goes away by itself when
the updated app is open – it never stays behind after the restart.

## The owner's words (12 Dec 2026 17:2x, screenshot of the update to 0.2.492)

"It used to have the Fresing looks but is now a plain download bar. And stays open after the app closed for restart."
The screenshot: a plain Windows window titled "Fresing Render update", "Downloading Fresing Render 0.2.492 … 77 of 83 MB",
a plain green progress bar, "Then Fresing Render closes, updates and opens again by itself. Closing this window does not
stop the update.", a Close button.

## Background

- Task 0520 (owner's pick P9) made the window: `update_window.py` – plain Python started with Blender's Python, Windows
  API via ctypes (elsewhere tkinter or "no window"), reads `progress.json` 4 × a second; stages `download` … `up`;
  `FINISHED = ("up", "cancelled")` closes it `UP_CLOSE_SECONDS` after "up"; `STALE_SECONDS`, `MAX_SECONDS`.
- "It used to have the Fresing looks": find which version drew it with Fresing's look (the logo / Fr mark, colours,
  font) and which change made it plain – `git log -p -- fresing_render/update_window.py` (fetch enough history; the
  0520 report and later tasks that touched it, e.g. a ctypes clean-up or a fallback path). It may also be that the
  styled path fails on his PC and falls back to the plain one – then the log next to `progress.json` says so; ask for
  it in the Owner's check if you cannot tell.

## Do

1. **Findings first (report):** (a) why the window is plain now (the change, or the fallback and why it is taken);
   (b) why it stays open after the restart – does the restarted app write `up` into the same `progress.json` (the
   path, the moment, a second copy of the app, a timer that never runs because the start is quiet / the welcome is
   open), does the window read it, `STALE_SECONDS` / `MAX_SECONDS` behaviour. Prove each with a test of `view` / the
   progress flow, and – Windows-only parts – by reading the code with the reviewer.
2. **Fix both:** the Fresing look back (the version that had it is the reference; colours from `core/ui_colours` /
   `colours` where they apply – a separate process, so copy values, never import Blender); the window closes ≤ 3 s
   after the app is up, and also when the app was started again by the user, and after `MAX_SECONDS` at most; a
   failure still stays until closed.
3. **Panel and window agree:** the side panel's "Updating to … Downloading … 79 of 83 MB" and the window's line show the
   same number (read the same progress) and the same sentence about what happens next (the panel says "saves your
   project, closes and opens again with the new version" – one wording in both).
4. Tests: `view` texts per stage; the close rule (up / restarted by hand / stale / max); a fake progress run end to end
   on Linux without a window; the Windows update test on GitHub (`update_test_blender.py`, part u) reads that the window
   process ended after the restart – add that check there.
5. **Independent review** of the ctypes / Windows lines by a subagent that did not write them; say so in the report.

## Done when

- [ ] the cause of both found; the Fresing look back; the window closes by itself after the restart
- [ ] panel and window show the same number and the same sentence
- [ ] tests + the Windows update part checks the window ended; independent review done
- [ ] lane runs; one `[full run]` green; version claim; merged; released; report with an **"Owner's check"** (the next
      update after this one: the window looks like Fresing and is gone once the app is open)
- [ ] TASKS.md: this row done

## Not in this task

The update's download / install steps themselves; the side panel's update box layout (only its sentence and number).

**Running beside it (lead 12 Dec 17:3x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first):**
0621b–e (workshop looks), 0579b1–b3 (Screens; `web3d.py`, `ui_topbar.py` one line), 0604f (slings: `pccheck/lines/lifting.py`),
0622d (doors), 0659a–c (PC check `runner.py`, `core.py`, `stress.py`), and the 17:2x wave: 0549b (Look; `prefs.py`,
`ui_settings.py`, one `ui_topbar.py` line), 0612 (multi-crane sheets: `lifting_plan.py` write functions,
`core/lifting_sheet.py`, `core/lifting_drawing.py`), 0536e (lifting **texts** in `core/lifting*.py`, `lifting_zones.py`,
`lifting_path.py` …), 0608 (importer), and later 0536d (`props.py` + labels), 0536f, 0536c, 0572d, 0536i.
**Shared one-line entries** (guide, search words, function / tour / PC-check lists, `fields.json`, a menu or header
line): add yours; whoever merges second merges `main` and keeps both.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 12 Dec 2026 evening.

**Findings:**
- (a) **Plain:** `update_window.py` has one commit only (task 0520) and drew its window with grey system controls from
  the start – no version of the repository ever drew it with Fresing's look, and no fallback path is taken (the owner's
  screenshot is the ctypes path). What the owner remembers as "the Fresing looks" is not in this window's history
  (possibly the app's own screens around it). Fixed by giving it the look now.
- (b) **Stays open:** not reproduced – GitHub's Windows update test closes it "by itself" 3 s after "up" (run
  48993333231, part u). Found and fixed what can keep it open: (1) the helper's heartbeat thread could write
  "installing" over "starting" (read outside any lock, same temporary file name as the main thread) – the window then
  waited, and after 3 min called the installer silent and stayed for good; (2) the app's "up" was written once, at
  register only – a lost write was never repeated; (3) nothing but that one note could close the window – an app that
  never said it (an early error in register, a file refused) left it to the stale rule, which ends in a failure that
  stays; (4) an app started by hand after a download that stopped (app gone) left the window open until stale.
  Not proven which one hit the owner's PC – the Owner's check asks for `update.log` if it happens again.

**What changed:**
- `update_window.py`: the window paints itself (double-buffered GDI): Deep Charcoal ground, Charcoal title band with
  a green line, the Fr mark drawn as polygons from the brand SVG (`mark_shapes`), "Fresing Render **update**", main
  line in Mist (amber on a failure), a Fresing-green bar, a Close button (green edge, hover, hand cursor), Esc / Enter
  close, dark title bar, the app's icon (copied beside it), system-DPI aware (sharp at 125–200 %). Colours copied from
  `site/style.css` (a test compares them). `mark_up(pid=)`: an app started by hand ends a download whose app is gone
  (`cancelled`); a second app while the old one still closes is not "up" (review). `Follow.app_running`: "starting" +
  the restarted app's process running 30 s = up (closes 3 s later). A failure stays past `MAX_SECONDS`; a failure's
  message is cut to 150 characters on the window. Shared texts `download_amount`, `after_download`.
- `update_helper.py`: one lock for all progress writes, the heartbeat re-checks its stage under it, per-thread temp
  files; after the restart `note_restart` writes `app_pid` + `restarted` (only while the file still says "starting";
  after `blender-launcher.exe` the new Blender of the install is looked for, ≤ 20 s).
- `blender/updates.py`: `tell_window()` at start and again 5 s later (timer; not while an install runs), `app_pid` and
  the save choice in the file, the icon copied; the panel uses the shared number and sentence.
- `tools/update_test_blender.py` (Windows part u): new check that the window's program has ended after the restart.
- Guide `#update-window`: the look, the same number / sentence, closes also when started by hand.

**Tested and measured** (web machine, 4 cores, Linux – no window here): `tests/test_update_window.py` 25 (7 new:
the texts, panel = window, look / mark / layout at 4 scales, closed by the restarted app's process, started by hand,
heartbeat vs "starting", a whole fake update end to end, the review's two points), `test_updates.py`,
`test_updates_blender.py`, `test_user_guide.py`, `test_ci_tools.py`, `test_words_0496.py` all green; real app
`update` 74/74. The look was checked on a picture drawn from the same layout and mark in Python (Linux cannot run the
Windows drawing); the real window is drawn on GitHub's Windows (part u, the Windows-only window test).
**Independent review** (a helper agent that did not write the code) of the ctypes / GDI lines and the file races: two
must-fixes (a Desktop start during "closing" counted as up; long failure lines clipped) and four minor ones (window's own
pid write, DPI context, log of every second, helper/app race of ms) – all fixed except the last (covered by the 5 s
re-tell and the 30 s rule); signatures, structs, GDI cleanup and callbacks found right.

**Runs:** 3 – `[full run]` red on one piece (the colour inventory wanted the window's colours classified), the second
`[full run]` green, the merge with 0.2.503 ran full (main had brought shared files) and green; then a fast-forward over
queue-file commits. On GitHub's Windows (part u) the real window logged "shown (Fresing look, 96 dpi, with icon)", "is
open again" and "closed (by itself)" 3 s later, and the new check "the window's program ended after the restart" passed.

**Open points / follow-up tasks:**
- `fresing_render/__init__.py` calls `maker_looks.register()` twice (a merge of 0621a); harmless if it is idempotent –
  for the workshop lane to check.
- The window's drawing was never seen by a person: the Owner's check is the first look.

**Owner's check:** at the next update (after this one):
1. In Fresing Render press **Update now**. The small window **Fresing Render update** shows: dark, the green-white
   Fr mark, a green bar, "Downloading … 34 of 83 MB" – the same number as the box in the side panel.
2. Wait. The app closes, the window says "Installing …", then "Starting … again".
3. Once the app is open, the window says "… is open again" and is gone within a few seconds (at most about half a
   minute).
4. If it stays: Fresing > Help, the update box's **Show the update log**, and send the lines with "window:" to the lead.
