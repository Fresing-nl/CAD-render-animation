# 0600 – Exploded views: "Drag in the view" traps the mouse in the window

**Who:** worker · **Status:** running · **Branch:** `claude/cad-render-animation-0600-mjvnpq`
**Started by:** lead, 10 Dec 2026 (owner 19:55, on his PC, screenshot in the lead chat: "trying to do Drag in view,
mouse is not able to leave the exploded view 3D viewport window … not allowing me to press other buttons. Every time
the mouse gets out of the view it goes back in the box") · **Model:** Opus · effort High
**Area:** `fresing_render/blender/ops_xviews.py` (`FRESING_OT_xv_drag`), `ui_xviews.py` (the drag row and its hint),
`tools/ui_test_xviews.py`, maybe a new small keymap item for (b) in the Exploded views files; the sweep (step 5) may
touch `ops_place.py`, `ops_measure.py`, `ops_setup_crane.py`, `ops_gcode.py`, `ops_route.py` **only** where the same
fault is found – else it reports. Guide: the Exploded views section of `docs/USER-GUIDE.md`.
**Not:** what a drag does to a piece (the way, X Y Z, typed mm, Shift, the tint, the 20,000-object stand-in, the stored
offset – 0480c / 0551b work stays); the Explode kinds; the time line (study 0601).
**Running beside it (10 Dec 20:0x):** **0585c** adds one class attribute line (`fr_form` / `fr_client_view`) to every
operator class in `ops_*.py`, also in `ops_xviews.py` – whoever merges second merges `main` first and keeps both lines
· 0583d (CI files) · 0585d3 (tour sets) · 0525 (Settings) · studies.

## Goal

Pressing **Drag in the view** in the Exploded views window lets the owner drag the piece in the main 3D view with the
mouse free: it can leave every window, every other button keeps working, Esc / right-click puts the piece back. And a
piece can also be dragged straight in the 3D view, without the window's button.

## Background

- The window is a function window (`form_window.open`, mark `fr_form`, a 3D view whose toolbar region holds the page).
  `ops_setup.main_view` correctly skips it and finds the main window's 3D view.
- `FRESING_OT_xv_drag` has `bl_options = {"REGISTER", "UNDO", "BLOCKING", "GRAB_CURSOR"}`. When the button is pressed
  in the window, `invoke` calls itself again inside `context.temp_override(window=<main>, area=<main 3D view>, …)` and
  the modal handler is added to the **main** window – while the press, the mouse and the OS focus are in the **function
  window**. Blender then grabs the cursor (`GRAB_CURSOR` → `WM_cursor_grab_enable` with wrap) for a window / region the
  mouse is not in, and the `BLOCKING` modal waits for events in the main window that never come while the mouse is in
  the function window. The likely result is exactly what the owner saw: the cursor wrapped back into the window, other
  buttons dead, no way to end it (Esc and right-click only reach the modal in the main window). **Prove or correct this
  first** (step 1) – it is the lead's reading of the code, not a measurement.
- **Why the tests never saw it:** `tools/ui_test_xviews.py` step `s_drag_start` starts the drag with `override()` on the
  main 3D view – the press in the function window was never tested. xvfb + `event_simulate` cannot show an OS cursor grab
  either: only the owner's PC (Windows 11, often two monitors) shows it. The test must still press the button **in the
  function window**, so the cross-window path runs.
- 0480c designed "click a part and drag it along its way"; the owner expected to drag in the view. 0551b / 0550 A made
  the drag's speed per pixel right – keep it.
- `view_nav.py` `FRESING_OT_view_turn` (owner 7 Dec, turn round the point under the pointer) is the only other
  `GRAB_CURSOR` operator: started by a mouse key in the main view itself – check it is never reachable from a function
  window's 3D view (step 5), leave it otherwise.

## Do

1. **Reproduce in the real app** (xvfb): open the Exploded views window, press **Drag in the view** with an event on the
   button **in that window** (`window.event_simulate` on the function window, as a user would), then move the mouse
   over the main window and press. Log where the modal handler sits, which window gets the events, and what Blender
   asks the OS for (`GRAB_CURSOR`'s wrap region – read it from the code path of `wm_operator_invoke`, Blender 5.2.3
   source). Write the cause in the report in plain words.
2. **(a) The button's drag never holds the mouse:** no OS cursor grab and no `BLOCKING` for a drag that was started from
   another window (simplest: none at all – a drag that pauses while the mouse is outside the main 3D view is fine; never
   a wrap). The drag runs in the main 3D view and counts from where the mouse **first moves there** (no jump). While
   the drag is armed / running, the window shows one line where the row is ("Move to the 3D view and drag · click:
   keep · Esc / right-click: put back") – the main window's status bar may be hidden or on another screen.
3. **Every other button keeps working:** a press anywhere outside the main 3D view – the window's own buttons, Close,
   another window – first ends the drag **keeping what is drawn** (one undo step, as a click does today), then does its
   own thing. Esc / right-click over either window puts the piece back. Closing the window, opening another project or
   a function window ends it cleanly (no handler left, no tint left, `xviews._S["drag"]` None).
4. **(b) Drag straight in the 3D view:** while the Exploded views window is open, a press-and-drag on the window's
   current piece in the main 3D view drags it the same way (press, drag, release = keep; Esc / right-click before the
   release = put back); a press on anything else, and a plain click, stay as today (the app's click picks the piece).
   No new grab here either. If Blender's keymaps make this unsafe in a way you cannot settle, build (a) only and write
   why in the report – the lead decides.
5. **Sweep:** every modal operator a function window, output window, Set-up window, the Lifting gear window or the
   Settings window can start in **another** window's 3D view (start from the files that call `ops_setup.main_view` and
   `modal_handler_add`: `ops_place.py`, `ops_measure.py`, `ops_setup_crane.py`, `ops_gcode.py`, `ops_web3d.py`, the
   route shaper `ops_route.py`, the hover pickers in `hover.py`): one table – operator · can it start from another
   window · grab / blocking · what a press in the other window does · fixed here or a follow-up. Fix here only the same
   fault (a grab or a dead window); anything bigger is a follow-up row for the lead.
6. **Tests (fail before the fix):** `tools/ui_test_xviews.py` gets a step that presses **Drag in the view** in the
   function window (not an override), moves the mouse in the main window (the piece moves), presses another button of
   the function window during the drag (it works, the drag ended and kept), and one where Esc in the function window puts
   the piece back. A pure test that freezes the `GRAB_CURSOR` / `BLOCKING` operators (today: `view_turn` only after this
   fix) with their reason, so a new one is a decision. Keep the old override steps for the drag's own numbers.
7. Guide: the Exploded views section (drag from the button, or straight in the view; the hint line), its picture only
   if the row changed. Tooltips of the changed buttons. PC check / tour: the existing xviews line and stop keep passing;
   add a check to the xviews PC-check line that a drag started from the window ends with the window's buttons working
   (event level), so the owner's run shows it.
8. Report: the cause (step 1), the sweep table, and **numbered steps for the owner's PC** (both monitors: window over
   the 3D view, beside it, on the second screen; 100 / 125 / 150 % Windows scaling) with what he should see.
   **Windows-only:** if the fix touches `winplace.py` or any ctypes / Windows call, an independent helper agent reviews
   it before the claim (CLAUDE.md section 6).

## Done when

- [ ] the cause is written down, measured on the real app where it can be (step 1)
- [ ] (a) from the window's button: the mouse is never held, the drag runs in the main 3D view without a jump, other
      buttons work and end the drag (kept, one undo step), Esc / right-click put back from either window
- [ ] (b) press-and-drag on the current piece in the main 3D view – or the report says why not
- [ ] the sweep table; same-fault fixes done, the rest as follow-up rows
- [ ] new real-app steps press the button **in the function window** and fail on today's `main`; the frozen
      grab / blocking list test
- [ ] guide, tooltips, PC-check line extended; lane runs, one `[full run]` green, claim, merged, released
- [ ] report with the owner's PC steps

## Not in this task

The drag's maths (way, speed per pixel, typed mm), Explode, Shown, trail lines, unscrewing; the time line (0601);
other windows' features beyond the same fault.

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**
