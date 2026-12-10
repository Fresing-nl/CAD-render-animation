# 0601 – the drag routes, as measured (working notes, 10 Dec 2026)

Machine: the 4-core web machine, Blender 5.2.3 real app on a virtual 2560 x 1440 screen (Xvfb, no window manager),
**real pointer and key events** through the X server's XTEST (python-xlib) – not `event_simulate` (with
`--enable-event-simulate` Blender throws real input away). Test crane, the lesson's animation "Boom up".
Harness: `drive.py` (outside) + `server.py` (inside Blender); prototypes `p1.py` (grip + drag + ghost), `p2.py` (list,
drop-down, click-a-place), `p3.py` (asset shelf).

| # | Route | Result |
|---|---|---|
| b0 | a plain operator button | fires at the **release** – a press-and-drag cannot start from it |
| b1 | a grip = a toggle (bool, emboss off) | fires at the **press**; a modal started 0.4 ms later got every move across the left panel, the 3D view and the time line; ghost bar followed; release dropped at the frame under the mouse. **Trap found:** Blender keeps the pressed toggle "waiting for a drag" – every second press was lost (3 of 6). Fix that held 7 of 7 + Esc + click: the grip always reads off (get/set), and while a drag runs the panel draws plain icons instead of grips (Blender lets the pressed button go at that redraw); the release is passed on |
| b2 | a list row (UIList) | the row is selected at the **press** (index `set=`); drag from the row: 5 of 5 dropped; a plain click only selects. No trap. Arm only when the event at the start is LEFTMOUSE PRESS (an index set by code must not arm) |
| b3 | out of a drop-down (popover) | works: press a grip in the popover, drag out, drop (frame 107). The popover stays open during the drag and closes at the next mouse move |
| e2 | Blender's `DEPENDS_ON_CURSOR` ("press, then click a place") | works: after the button the **next left press anywhere** calls the operator with the mouse place (context.area stays the button's area – find the area from the event); Esc / right-click cancel. No ghost while waiting (Blender owns the wait), and a press on another button is taken by it (that button does not fire) |
| c1 | from a **second window** to the main time line, button held | works without any grab: the handler sits in the window of the press; while the button is held the OS sends every move to that window (coordinates go negative outside it); mapped with `window.x / y` to the main window; ghost + drop at frame 96 |
| c2 | handler in the **other** window (0600's shape, no grab) | the main window's handler got **0 events** while the press from window 2 was held, also with the pointer over the main window; events only after the release |
| – | `window.x / y` | bottom-up desktop coordinates; right after a plain move; **stale once** (−6 instead of 490) after a move + resize in one step until the next move |
| a1 | asset shelf (`AssetShelf.bl_drag_operator`, 3D view) | works: after the press + a few px Blender calls our operator, with the item in `relative_asset_identifier` ("Action/Take apart"; `context.asset` is None); our drag takes over: 5 of 5 dropped. Needs a stand-in datablock marked as asset per thing; shelf = 78 + 25 px above the time line. A shelf registered for the dope sheet shows nothing (no such region) |
| a2 | Python drop targets | none: `bpy.types` has no drop box; only `FileHandler.poll_drop` (files) |
| d1 | taller time line by script | `screen.area_move` poll fails (with and without an area). **Works:** split the 3D view (factor 0.14), make the new piece a time line, close the old strip: 101 → 281 px in 3 timer steps (1.2 s), region 254 px |
| d2 | a panel in the time line's own side region | not in TIMELINE mode (UI and FOOTER regions stay 1 x 1); it shows in the full Dope Sheet mode (291 px) |
| d3 | the time line's header | `DOPESHEET_HT_header.append` works: an "Add" drop-down there |
| e1 | right-click on the time line | Blender's "Dope Sheet" menu (Copy, Keyframe Type, Mirror …); `DOPESHEET_MT_context_menu.append` adds "Add here ▸" |

Own cost of a drag move (hit test + ghost state, Python): 0.065 ms mean, 0.096 ms max (28 moves).

## Later checks (same machine, same harness; `p4.py` = the drag wired to `keystates.py`, `dd.py` = the real drags)

| # | Check | Result |
|---|---|---|
| k1 | six real drags from the left-panel list onto the time line (poses to 3, 6, 10 s, one between at 8 s; cameras to 0 and 6 s), each drop followed by a Build | all landed on the snapped time; drop 0.7–1.3 ms of its own, Build after it 14–38 ms (crane); mouse-move cost 0.06–0.08 ms mean, 0.75 ms max (80 moves) |
| k2 | joints at the key times after Build | Boom / Trolley = the saved poses exactly (0.5 / 0, 0.5 / 0.25, 0.15 / 0.25, 0 / 0) |
| k3 | undo | one Ctrl+Z (`ed.undo`) after a drop: 7 → 6 steps; redo → 7; undo → 6 |
| k4 | **room past the end** | after a Build the time line showed frames −0.6 … 102.7 for a 101-frame animation: four of the first six drops (at 6, 8, 10 s) had no place to land – the pointer stopped at the screen edge, outside the region; with the view set wider all landed |
| k5 | **the first press after the app started** | went to the region's focus only (the known xvfb / real-app rule in CLAUDE.md) – the second press started the drag |
| k6 | **200 % UI scale** (`preferences.view.ui_scale = 2`) | left panel 501 px wide (the list is below the fold: scroll), time line region **39 px** high – the ruler only, no bars; the app's own text "Drag the time line's top edge up to see all 6 steps" |
| k7 | ghost text near the right edge | cut off by the region's edge ("Hom…") – it must flip to the left of the line there |
| k8 | scrub without Build against the built animation (crane) | the prototype's own smooth curve differs from the app's by at most 0.0046 rad (0.26°) between keys – a build must use the app's own easing function; 1.3 ms per move |
| k9 | real speed | Lifted (boom 0.5 rad) at 5 s with 20 °/s → the move 3.57–5.0 s (1.43 s); Home 0.5 s after Reached → "needs 1.4 s at real speed, only 0.5 s free: faster than real" |
