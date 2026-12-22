# 0821 – Crash when the mouse moves after a window or panel was opened or closed ("handler_panel")

**Who:** worker · **Model:** Opus · effort High (a crash inside Blender, hard to see afterwards) · **Status:** running (22 Dec) · **Branch:** `claude/cad-render-animation-0821-wicv03`
**Started by:** lead, 22 Dec 2026 (the owner's crash log and screenshot, 22 Dec ~13:5x, on his PC while making an animation)
**Area:** `blender/ops_setup.py` (how windows are opened), `blender/form_window.py`, `blender/lead_strip.py`, `blender/editors.py`, `blender/ui_left.py` (`fit_width`), `blender/app_layout.py` (step 6), a new real-app test
**Not:** the lead motions' own list (0786 fixed that crash; this is another one) · Blender's code

## Goal

Opening, closing or resizing the app's windows and panels never stops the app, wherever the mouse goes next.

## What happened

- Blender 5.2.3 on Windows, access violation, **read of address 0**, in `blender::ui::handler_panel` ← `wm_handlers_do_intern` ← `wm_event_do_handlers`. No Python in the trace.
- The last logged steps: Edit lead motions… in use (bars dragged, Test, ▶), `click_pick` in the view, Build & play, the sea depth, a joint's limit and value, Material Preview, ▶ twice. Then the crash. (Opening a window writes no line in this log.)
- **The screenshot:** the window "Lead motions" is nearly as large as the main window, its page is still only as wide as the side panel, the rest is empty view, and **the strip of bars is missing**. It looks like the moment between "the window is there" and "the page is fitted, the strip is split off" (`ops_setup._finish` → `ops_settings._settle` → `lead_strip._step`). **The owner (22 Dec): he had just opened the window and resized it, he thinks. Version 0.2.628.**
- **Why the window stayed half built (read in our code, not run):** `ops_settings._settle` fits the page to the window **once** and ends. `lead_strip._step` makes the strip only when the page is as wide as the window, and gives up after 120 tries of 0.1 s. A window resized between the two never gets its strip, and its page keeps the old width. Resized later, nothing fits the page again either. This is a fault of its own, also when there is no crash.

## Probable cause (read in Blender 5.2.3's source by the lead, not run)

- When a panel changes size or opens, Blender slides the panels to their new places for up to 0.3 s. For that it hangs a handler on the **window**, with a pointer to the panel (`panel_handle_data_ensure`).
- `handler_panel` reads the panel's `activedata` without checking it. At a mouse move the first thing read is its first field: **address 0 when `activedata` is empty.** That is this crash.
- `ED_region_exit` stops that slide before a region goes away, but **only for the top panels, not for sub-panels**: its loop does not go into `panel.children`, while `panel_active_animation_changed` does pick a child. If a sub-panel is sliding when its area is closed, the panel is freed and the handler stays on the window. The next mouse move reads freed memory.
- The app does exactly that: every window of ours is made by splitting the 3D view, copying the piece and **closing the pieces** (`area_close`), with side panels drawn in them that just changed width. `fit_width` and the strip's split change widths again.
- A second way to look at: `panel_activate_state(EXIT)` takes the handler off the window of the **context**. Called with another window in the context it empties `activedata` and leaves the handler behind.
- Blender 5.2.6 (branch of 14 Dec) and today's `main` have the same code: an update of Blender does not help.

## Do

1. **Repeat it first.** Real app under xvfb: open and close Edit lead motions…, Set-up, Settings, the gear window and Keep open a few hundred times, with sub-panels folding or changing height in the same moments, and a mouse that never stops. **Resize the window in the first seconds after it opens (what the owner did), and later too.** Also: a kept window size as large as the main window (as in the screenshot), ▶ and Build & play running meanwhile. Slow the slide's window of time if needed (many sub-panels, UI scale 1.25). Say how often per hundred it stops.
2. If it does not repeat: a check that sees the state without a crash (a handler for a panel that is gone), or a Blender built with one line of logging. Do not close the task on a guess.
3. **Repair in the app**, for every place that closes, splits or changes an area, in one shared helper. Ways to compare: hide the side regions of a piece before it is split and closed · wait until no panel slides · switch Blender's Reduce Motion on around the operation (the slide then ends at its first tick) and put the user's own setting back · open windows without splitting the main view. The user's Preferences are never changed for good.
   **The page and the strip also follow a resize**, at any moment: during the opening and later. The same for the other windows that call `ui_left.fit_width` once (Settings, function windows, Materials, gear, Multi).
4. The app keeps Reduce Motion on by itself only if the measurements say it is needed, and only after the owner's OK (panels then jump instead of slide).
5. **Text for Blender's own bug tracker** (`tasks/0821/BLENDER-REPORT.md`): the two lines, a small script that shows it in plain Blender, the proposed repair. The owner decides whether it is sent.
6. **After a crash, one click less.** Blender's Restart starts plain Blender with the last file (0563: that cannot be changed). Today the user then presses Open Fresing Render, which worked for the owner. Let the app do that by itself when the start has no layout, nothing was changed yet and a crash file of the last minutes is there; the backup offer must still come. Never in a loop: once per crash.

## Done when

- [ ] the crash is repeated on today's code, with a number, and gone with the repair: **1,000 openings and closings** without a stop, three runs
- [ ] all windows made by `ops_setup.open_window` are in the test; a short version runs on GitHub
- [ ] a window resized right after it opens, and one resized later, has its page over the full width and its strip (pictures of both)
- [ ] windows open as fast as before, at the same place and size
- [ ] step 6 tested: crash file there / not there / old, project with and without a newer backup
- [ ] a rule in CLAUDE.md section 8
- [ ] a subagent that did not write it tried other ways to close and change areas (project opened, workspace changed, window closed with X, undo)
- [ ] `changes/0821.md`; ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
