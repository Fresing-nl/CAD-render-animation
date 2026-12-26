# 0668 – area D: click pick, view navigation, Structure (0526, 0556, 0560, 0561, 0553a, 0553b, 0553d, 0564, 0658)
Measured on: the 4-core web machine; bpy module (`probe_*.py`) and the real app on Linux under xvfb (`ui_probe_d.py`,
test crane, draft). Reviewed by a helper agent that did not write the code; the worker wrote this file and ran
`probe_ray_view.py` again itself (`probe_ray_view.txt`). None of the files changed after 0.2.484
(`git log v0.2.484..main` on pick.py, view_nav.py, hover.py, find_in.py, context_menu.py, handlers.py, core/pick.py).

## 0564 Zoom and turn where the mouse is (0.2.424)
1. **W** `blender/view_nav.py` `pivot_step` (`space.clip_start = core.clip_near(...)`) + `core/view_nav.py` `clip_near`:
   the near clip is fitted to the depth under the pointer – raised to 1/100 of it whenever Blender's value lies outside
   1/1000 … 1/20 of that depth. One wheel tick (also zoom out and Shift + middle-mouse pan) over a part 1 km away (a
   turbine, the quay, the sea's far side) sets clip_start **0.010 → 9.900 m**; a part 1.75 m from the eye elsewhere in
   the view is cut away, until a tick over something near. Proven: `probe_ray_view.py` P1 → "near clip 9.900 m … 1.75 m
   from the eye -> CUT AWAY" (zoom in and pan alike). Fix idea: only ever lower the near clip on a hit, or fit it to the
   nearest box in view. Still on main: yes.
2. **S** `view_nav.hit_under`: above 5,000 objects, stale hover boxes whose last making took ≤ 0.15 s are made at the
   event; every frame change makes them stale (`hover._on_frame`), so while an animation plays (or vessel motion runs)
   every wheel tick rebuilds them. `probe_wheel_playing.py 30000` → a wheel tick with the frame changing **136–153 ms**
   (11 builds in 10 ticks), standing still 0.4–0.7 ms. Fix idea: no build at the event while the frame moves (keep the
   last pivot), or keep boxes of parts that do not move. Still on main: yes.
- Checked and fine: camera view → the app leaves it (no camera moved); the turn modal swallows Ctrl+Z and changes no ID;
  orthographic pivot keeps the distance; a part hidden with the eye is hit neither by the boxes nor by Blender's ray
  (P2); Client view: view operators change only the view.

## 0561 Hover: two parts at the same spot (0.2.410)
3. **W** `blender/hover.py` `ray()`: the tie rule (smallest box, then name) lives in `_Index.ray` only. The first ray after
   any change (frame, move, hide …) goes to `scene.ray_cast`, which takes the other part: two cubes with flush front
   faces – first ray → the big one, next ray (boxes) → the small one, both name orders (`probe_ray_view.py` P3,
   "DIFFERENT" twice). Effect: the first click after a change on a flush bolt head picks the plate; a second click at
   the same spot gets the bolt as "another part" and starts at the user's level instead of one level deeper; hover and
   click can disagree. Fix idea: make the boxes at a click, or apply the same tie after the fallback.
   **T**: `tests/test_hover_ray_ties.py` checks only the boxes path. Still on main: yes.

## 0553b The level row in the 3D view's header (0.2.481)
4. **S** (minor) `pick_header._draw` → `pick.picked_depth` → `logic.cached_tree` asks `len(scene.objects)` at every header
   redraw while a part is active: 5.3 ms at 50,551 objects; the first redraw after the kept tree is dropped (undo,
   rename, re-parent, model update) builds the whole tree there: 242 ms (`probe_big.py`). The header is not redrawn per
   frame while playing (1 call in 23 frames, `ui_probe_d.py`), so it hits selection / undo redraws only.
   Fix idea: cache the answer per (active, picked, tree generation). Still on main: yes.

## 0553a / 0553d A click picks the part under the pointer; a click on a big level is fast (0.2.423 / 0.2.483)
5. **U/K** (minor, from reading) `blender/pick.py` `FRESING_OT_click_pick.invoke`: in the Client view it returns FINISHED
   with the UNDO flag, so every click pushes an empty undo step "Select what you click" (also pick_step's row-only
   change there). Fix idea: push undo only when the selection changed. Not measured.
- Checked and fine: real app – click → Ctrl+Z → click → click again → Page Down → Ctrl+Z → Shift+click → Ctrl+Z →
  Ctrl+Shift+Z: no crash, selection and active part right after each. 50,551 objects: a level-1 click selects 1,011
  objects in 14 ms; a top-level click 492 ms the first time (49,540 changed), 16 ms the second. Hidden and unselectable
  parts are left out; a renamed assembly is selected whole at the next click (`probe_rename.py`). Client view: the click
  selects nothing (Measure only). No modal that changes IDs while passing keys through (0565 pattern).

## 0526 Sort parts keeps your own material (0.2.390)
- Checked and fine: every material the app puts on a part is marked (`fr_material` / `fr_own_key`) or named "FR …".
- Suspected: `travel_check.STAND_IN` "Grey stand-in" and the texture-folder / Poly Haven materials of
  `texture_material.build` carry no mark; if one ever lands in a part's first slot directly it counts as the user's own
  and Sort parts leaves that part alone. Today they reach groups only through marked copies.

## 0556 A click on a Structure row is instant (0.2.406)
- Checked and fine: a selection-only update keeps the tree; a rename or re-parent drops it.

## 0560 Project files and Structure words (0.2.409)
6. **M** `fresing.close_ask` ("Save changes before closing?" – New project, Quit, the splash) is a dialog the owner sees
   with no function-list entry, tour stop or PC-check line (the guide has it, `docs/guide/020-start-here.md`).
- Checked and fine: the Client view's File menu offers no New / Quit; the Structure root row reads the kept model roots.

## 0658 Right-click a part: Find in (0.2.484)
- Checked: Ctrl+Z after the jump is in its own real-app test; the Client view filters lists it does not show.
- Suspected **S**: the "All n places…" window works out `places()` (every list's rows) at every draw, so at every
  keystroke in its filter. Not measured.

## Summary
- W 2, S 2 (one minor), M 1, U/K 1, T 1, suspected 2.
- Worst: 1 (near parts vanish after one wheel tick), 3 (the first click after a change picks the wrong one of two flush
  parts), 2 (~140 ms per wheel tick while playing at 30k parts).
- Files: `blender/view_nav.py` + `core/view_nav.py` (1, 2); `blender/hover.py` + `tests/test_hover_ray_ties.py` (3);
  `blender/pick_header.py`, `blender/pick.py`, `blender/logic.py` `cached_tree` (4, 5); `core/functions/`,
  `pccheck/lines/app.py`, `blender/tour_sets/` (6).
