# 0600 – Exploded views: "Drag in the view" traps the mouse in the window

**Who:** worker · **Status:** done (0.2.459) · **Branch:** `claude/cad-render-animation-0600-mjvnpq`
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

**Chat / date:** Claude Code on the web, 10 Dec 2026. Version: see TASKS.md / CHANGELOG.

**Cause (measured on the web machine, xvfb 1800 x 1300, real X pointer moved with XTest – no simulated events):**
`fresing.xv_drag` had `BLOCKING` + `GRAB_CURSOR`. Pressed in the Exploded views window, its invoke started the drag in
the main window's 3D view and returned RUNNING_MODAL; Blender then grabbed (wrapped) the pointer for **the window the
button was pressed in** – the function window – and nothing ever let go of that grab, because the modal ran in the other
window. Measured: with a button held (X then sends the motion to the window it was pressed in, as Windows' mouse
capture does) a pointer sent right of the window, to (781, 830), came back to (323, 830) inside it; with the button's
call returning FINISHED instead it stayed at (786, 829). The drag's own grab wrapped the pointer in the main 3D view too:
(1000, 1250) → (1000, 111), (1797, 650) → (18, 650). Two more faults of the same start: the drag counted from the main
window's old mouse place (region −19, 739: the piece jumped at the first move), and a click on the window did not end it.

**What changed:**
- `ops_xviews.FRESING_OT_xv_drag`: no `BLOCKING` / `GRAB_CURSOR` (the mouse is never held). Pressed in the window it
  starts the drag in the main 3D view (`armed`: counts from where the mouse first moves inside the view – no jump),
  returns FINISHED to the window, and puts a small watcher (`fresing.xv_drag_watch`, INTERNAL) in every other window.
  Outside the 3D view the drag pauses; inside it moves as before (Shift, X / Y / Z, typed mm).
- A press in any other window (the watcher's rule, `ops_xviews.press_elsewhere`): Esc / right-click put the piece back
  (the press is used up); X / Y / Z, digits, Backspace, Return go to the drag; **anything else keeps the move first** (one
  undo step, `ops_panels.undo_step`; the operator has no UNDO flag) and then does its own work. A press outside the
  3D view in the main window does the same. Closing the window keeps the move; opening a project ends the drag (both read from the code, not in a test).
- While a drag runs, the button's row in the window shows "Move to the 3D view and drag · click: keep · Esc /
  right-click: put back" (`ui_xviews`); the status bar has the full keys.
- **(b) built:** press on the current piece straight in the 3D view and drag; let go = keep. Done with LEFTMOUSE
  CLICK_DRAG items in the add-on keyconfig's tool keymaps "3D View Tool: Select Box" / "Select Lasso" (`head=True`;
  an item in "3D View" loses the drag to the active tool's box select). A press-drag that is not on the piece, or
  while the window is closed, passes on: box select as before.
- Tests: `tests/test_xviews_drag_free.py` (the list of operators that may hold the mouse is frozen to
  `fresing.view_turn` – failed on main, which had `fresing.xv_drag` too –, the press rules); `tools/ui_test_xviews.py`
  step 6b (17 new checks, MIN_CHECKS 27 → 44): the button pressed IN the function window, the drag in the main view
  with nothing of it modal in the window, the hint row, no jump, Keep in place pressed in the window ends it (kept)
  and works, Ctrl+Z undoes Keep then the drag, Esc in the window puts back with the window open, (b) press-and-drag
  on the piece and release keeps, the same on empty space drags nothing. PC check `motion.exploded_views` extended
  (no grab flags; the press rule on the real trolley; Reset this part works after it – the PC check runs in the
  background, so a drag stands in for the modal there). Guide: Exploded views step 3.

**Sweep – modal operators one window can start in another window's 3D view** (read from the code; only `xv_drag` was tried with
the real pointer):

| Operator (where) | Starts in | Holds the mouse? | Verdict |
| --- | --- | --- | --- |
| `fresing.xv_drag` (Exploded views window) | main 3D view | was: yes, in the function window | **fixed here** |
| `fresing.place_pick_edge` (Move / turn window) | main 3D view | no (returns FINISHED) | fine |
| `fresing.place_mouse` "Move with mouse" (Move / turn window) | the window's own hidden 3D view (`_view` takes the window's VIEW_3D area) | no grab flags | **follow-up, Place lane** (read from the code, not tried): it should run in the main view |
| `place_popups._start_move` (Blender's transform, BLOCKING + GRAB) | the same window as its card | only there, released by transform | fine (not the fault) |
| `fresing.crane_make_click` (Make a crane window) | main 3D view | no (returns FINISHED) | fine |
| `fresing.measure` (`measure.start`) | main 3D view | no grab flags, but its outer call returns the inner RUNNING_MODAL without a handler | small follow-up (no trap) |
| Lifting gear window picks (`gear_window`) | the load's own 3D view in that window | no | fine |
| Web 3D export build (`ops_web3d`) | timers, no view | no | fine |
| `fresing.flex_route` (Shape the route) | the 3D view it is pressed in | no grab flags | fine |
| `fresing.view_turn` (BLOCKING + GRAB, middle mouse) | the 3D view under the mouse – also the function window's leftover ≤ 24 px strip of its own 3D view | only while the middle button is held, in its own window | follow-up (not edited: 0525 may touch `view_nav.py`); the frozen list keeps it as the one allowed |

**Tested and measured:** web machine (4 cores, xvfb, Blender 5.2.3): `ci_real_app.py --only xviews` 44 / 44 at the CI
screen (1800 x 2600); `test_xviews*.py`, `test_functions.py`, `test_xviews_drag_free.py`: 83 passed; PC check line
`motion.exploded_views` OK (bpy module, 4.4 s); `tooltip_report.py --strict` clean; guide tests green. At 1800 x 1300
the existing check "tint stays behind" fails on main's code too (a screen-size effect, not this task). Found on the way:
Blender gives a CLICK_DRAG the modifiers of the last KEY press – a simulated Ctrl+Z before a simulated drag made it a
Ctrl+drag (the test taps Esc first). No independent review: no Windows-only code changed.

**Runs:** a lane run (green); one `[full run]` (green after re-running two pieces that failed outside this change:
the Windows PC check's `web3d.surroundings` – Edge gave no answer in 45 s – and the timing test
`test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan`, 2 % over its limit); the merge with 0.2.452 ran full
(0585c brought shared files) and was **cancelled**: **double claim** – task 0585d3 and this task both got 0.2.452 in
the same minute (11 Dec 00:14); 0585d3's line was first in `tasks/MERGING.md`, and `ci_status.py --claimed` here showed
only this task's line (its `CLAIM_LINE` pattern reads `\d{4}[a-z]?`, so a task number like 0585d3 is invisible to it). The lead stopped it; the fix is task 0654. Then a new claim: the claim was free only ~7–10 s between holders and was lost to eight tasks in a row, so `--claim` was polled every 2 s until it got **0.2.459** (11 Dec 04:31); merge of main → a full run (main had brought shared files), green first time (15.5 min, 61 jobs); main then moved by task files only, merged once more (no run), fast-forward → main's docs run published the release. In all: 1 lane, 1 `[full run]` (+2 pieces re-run), 1 cancelled, 1 full after the merge. The stale 0.2.452 line of 0585d3 is cleared by its own `--unclaim` (left alone here as asked).

**On your PC (two monitors; try at 100 %, 125 % and 150 % display scaling – Windows Settings > System > Display >
Scale):**
1. Open a project with a model, Fresing > **Exploded views…**, click **Explode**.
2. Put the Exploded views window on your second monitor.
3. Click a wheel of the model in the 3D view (main window). The window shows its piece.
4. In the window, press **Drag in the view**. The button's row now says "Move to the 3D view and drag · click: keep ·
   Esc / right-click: put back".
5. Move the mouse out of the window, over to the main window and into the 3D view: the mouse moves freely the whole
   way – it never jumps back to the edge of a window. The piece does not jump when the mouse enters the 3D view.
6. Move the mouse in the 3D view: the piece slides. Move it back to the window and click **Keep in place** (or any
   button): the drag ends, the piece stays where it was drawn, and the button does its work.
7. Press **Drag in the view** again, move into the 3D view, move a little, then press **Esc** over the window: the
   piece goes back, the window stays open.
8. In the 3D view, press the left mouse button **on the piece** itself and drag; let go: the piece stays there.
   Ctrl+Z puts it back. Press-and-drag on empty space draws the usual selection box.
9. Do steps 4–6 at each scaling (log off / on if Windows asks).

**Open points / follow-up tasks:**
- Place lane: "Move with mouse" pressed in the Move / turn window runs in the window's own hidden 3D view – it should run
  in the main view the way this drag does now (read from the code, not tried).
- `measure.start` returns RUNNING_MODAL from an outer operator without a handler (no grab, nothing trapped): tidy.
- `view_turn` can start in a function window's thin leftover 3D-view strip; harmless (it lets go when the button is
  released) – look at it with 0525's view work.
- (b) is on Box / Lasso select (the app's tools); a user who switches Blender's active tool to another tool in Full
  access gets the button only.
