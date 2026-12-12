# 0662 – The update window: its Fresing look back, and it closes when the app is up again

**Who:** worker · **Status:** open – can start · **Branch:** `task/0662-update-window`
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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
