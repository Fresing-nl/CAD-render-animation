# Findings A – workshop maker (0618, 0619, 0620a–e, 0617)

Reviewer A (independent: wrote none of this code), 13–14 Dec 2026. Everything was measured on the 4-core web machine,
with Blender 5.2.3 as a Python module (no real app, no graphics card), on current `main`. The clone is shallow, so later
fixes could not be looked up: every finding is on the code as it stands on `main` now. Scripts and what they printed:
`proofs/A/` (see its README). "N objects" = plain extra objects in the scene (one shared 3-point mesh), with one
view-layer update after each action, as the UI's redraw does.

Severity: W wrong result · C crash · S slow · L Client view · U undo · K cosmetic/words · T test that tests nothing · M missing entry

## In short

- **S – removing a door that opens costs a whole-scene update per joint** (proven). With 25,000 other objects: Remove
  the workshop 9.9–20.5 s (0.11 s with none), removing one personnel door 2.9 s, a double door changed to a window
  5.9 s. The path: `maker_workshop.remove_objects` / `_hooks_after` → `maker_doors.remove` → `joints.remove` → a full
  `view_layer.update()` per joint. The doors code is reviewer B's area; area A calls it once per door, with no batch.
- **L – the workshop page writes the project with the Client view's lock on** (proven: eaves, a corner's X, Detail and
  the plan's fields all change). Nothing closes the maker window when the Client view turns on (by reading).
- **W – the user's own work on a workshop part is undone silently** (all proven): a material put on a wall goes at the
  next corner move; Rebuild all does not put back a part moved by hand, though its tooltip says it is for that; a
  Shift+D copy of a part stays behind for ever.
- **W – the plan's typed X / Y / Turn move the plan but not the walls drawn on it** (proven; 0620b's own open point,
  still open).
- **S – a 363-byte DXF kept the reader busy 25 s and made it hold 40 M lines** (nested block arrays, no cap on the
  total, on the main thread). Proven; a third level would run for hours.
- **S – smaller:** the plan's Fade / X / Y / Turn / Scale are `update=` fields (142 ms a slider step at 25k, against a
  56 ms floor). Set the scale reads the whole packed DXF text again at every mouse move (73 ms a move, 100,000 lines).
- Rebuild in place itself is solid: after 650 random changes the scene equalled a fresh build every time, and 22 odd
  inputs raised nothing.

## 0618 workshop core (0.2.457)

1. **K** `fresing_render/core/workshop.py:2330` (`_section`) – a column section the table does not know is drawn as the
   size table's section without a word, and `check` says nothing. Inputs: "HEB 300", "IPE 300", "hea 300", "HEA 1000"
   (the field is free text, "for example HEA 300"). Proof: `proofs/A/column_section_typed.py` → "typed 'HEB 300': drawn
   as HEA 300; problems about it: none" (5 of 6 names). Fixed later? no.
2. **K** `fresing_render/core/workshop.py:2134` (`_light_bands`) – a typed roof-light width wider than the slope allows
   is narrowed silently (`lw = min(lw, 0.7 * span / n)`). The page keeps showing the typed width, with no problem line.
   Proof: reading, and `column_section_typed.py` prints that the field still says 8.0 m. Fixed later? no.

Checked and fine:
- **Rebuild in place** equals a fresh build after 650 random changes, seeds 1–4: 0 differ, 0 missing, 0 extra, lamps
  equal (`proofs/A/fuzz_rebuild_in_place.py`). The changes:
  - corners moved up to 1.5 m;
  - every room setting;
  - wall thickness, height, plinth and bulge;
  - openings' place, width, height and sill;
  - added doors, windows and columns;
  - Shell ↔ Full.
- **22 edge inputs**: none raised a traceback; the wrong ones get plain problem sentences (`proofs/A/edge_inputs.py`).
  The inputs:
  - a zero-length wall, corners moved across walls;
  - openings wider than their wall, past its end or above the eaves;
  - bulge ±2, eaves 1.8 m, ridge 720°, lamp and column spacing 0.5 m;
  - a garbage section, a column outside every room;
  - quotes and a line break in a room name;
  - the shared wall or a corner removed.

## 0619 maker window + floor plan + DXF reader (0.2.458)

3. **S** `fresing_render/core/dxf_read.py:463–475` – blocks nested in arrays multiply with no cap on the total. The caps
   are 256 pieces an arc, 10,000 copies an INSERT and depth 12. Input: a 363-byte DXF – a circle in a block, a 30 × 30
   array of it in a second block, a 30 × 30 array of that. Result: 39,690,000 segments in 25.4 s (one level: 44,100 in
   0.1 s). Load plan… reads on the main thread, so the app hangs; a third level (476 bytes) would be ~36 billion
   segments. It should be refused in words at, say, 2 M lines. Proof: `proofs/A/dxf_block_bomb.py`. Fixed later? no.
4. **S** `fresing_render/blender/maker_plan.py:250–251` + `ops_maker_plan.py:195` – Set the scale's click tool calls
   `maker_plan.snap` at every mouse move. Each call reads the whole packed DXF text (`_signature` → `text.as_string()`),
   filters the layers and builds a NumPy array. With a 5.9 MB DXF of 100,000 lines that is 73 ms a mouse move;
   `floor_lines` (Draw walls' start, every finished chain, every corner press) takes 100–180 ms. Draw walls' own hover
   is fine at 4.8 ms. Proof: `proofs/A/plan_snap_per_move.py`. Fixed later? no.
5. **S** `fresing_render/blender/props.py:6183–6200` – the plan's Scale, Turn, X, Y and Fade are `update=` properties
   (CLAUDE.md 8 / 0498: each set re-evaluates the whole scene). With 25,000 objects a Fade slider step costs 142 ms and a
   typed X 141 ms, against 56 ms for moving a lone empty. Proof: `proofs/A/plan_typed_place.py`. Fixed later? no.
6. **W** `fresing_render/blender/maker_plan.py:93` (`apply_place`, the update of the X / Y / Turn / Scale fields) – typed
   numbers move the plan but not the walls drawn over it. Only Move, Turn and Set the scale go through `_store_place` →
   `MOVED` → `follow_plan`. Input: walls from A-WALL, then plan X +5 m → the plan's lines move 5.00 m, the workshop's
   corners 0.00 m; Turn +17° the same. Proof: `proofs/A/plan_typed_place.py`. Fixed later? no – 0620b's and 0620e's own
   open point, still open.

Checked and fine:
- Load plan… catches `PlanError`, `DxfError`, `OSError` and `RuntimeError` (pdfium's error).
- The DXF reader turns ValueError, IndexError, KeyError, ZeroDivisionError, OverflowError, RecursionError and TypeError
  into one sentence. A binary DXF, a DWG, an empty file and a file that is not text each get their own sentence.
- A file that cannot be read leaves the old plan in place.
- The plan is packed into the project (picture packed, DXF as a Text, PDF page as pixels); the loader writes no temp
  files (reading).
- A path with a space worked ("big hall.dxf").

## 0620a workshop in the scene (in 0.2.464)

7. **W** `fresing_render/blender/maker_workshop.py:298–309` (`write_mesh`) – a material the user puts on a workshop part
   is dropped from every face at the next change that touches the part, even an unrelated one. This happens whether it
   was put in Blender's slot or by anything else that replaces the slot's material. Input: the example; the user's own
   material on all 27 faces of wall wAB; corner A moved 0.5 m → the material is on 0 faces (still in one of the 23
   slots, unused). The project changes its look by itself. The hide the user set is kept (fine). Proof:
   `proofs/A/user_edits_lost_on_change.py` (a, d). Fixed later? no.
8. **W** `fresing_render/blender/ops_maker_workshop.py:738` (`ws_rebuild`) + `maker_workshop.py:352` – the tooltip says
   "Makes every part of the workshop again from its settings – after you changed or removed some of its objects by
   hand". Rebuild all rewrites each mesh but keeps the object's transform, so a wall moved 3 m by hand stays 3 m off.
   Proof: `user_edits_lost_on_change.py` (b) → "stands at x offset 3.000 m". Fixed later? no.
9. **W** `fresing_render/blender/maker_workshop.py:240` (`objects`) – `{ob[TAG]: ob ...}` keeps one object per part
   name. A Shift+D copy of a workshop part carries the same tag, so one of the two never follows a change, not even
   Rebuild all; only Remove the workshop takes both away. Input: Shift+D of wall wCD, corner C +1 m → the two objects'
   largest x are 40.17 and 41.18 m, and the same after Rebuild all. Proof: `user_edits_lost_on_change.py` (c). Fixed
   later? no.
10. **L** `fresing_render/blender/props.py:5871–5904` (every `_ws_*` setter) + `ui_maker.py:150` (the page's `poll` asks
    only `window_of`) – with the Client view's lock on, the page's fields still change the workshop: room eaves 9 → 12 m,
    corner A's X typed −5 m, Detail → Shell (38 → 13 parts), and the stored text changes. The plan's Fade changes too.
    The page's buttons are refused (`ws_rebuild.poll()` is False); the fields are not. Nothing closes the maker window
    when the Client view turns on (reading: `maker_window.close` has no caller, and the lock does not look at
    `fr_maker` windows), so in the real app the page should stay usable. This is the 0551 pattern again. Proof:
    `proofs/A/client_view_page_fields.py`. Fixed later? no.
11. **S** `fresing_render/blender/maker_workshop.py:463–468` (`remove_objects`) and `:365` (`_hooks_after`) →
    `maker_doors.py:532` → `joints.py:1746/1754` – each door that opens is removed by itself, and each of its joints by
    a `joints.remove` that runs a whole `view_layer.update()`. With 25,000 objects:
    - Remove the workshop: 9.9 s and 20.5 s in two runs; 17.6 s under cProfile, of which 15.8 s in 10
      `joints._update` calls. With no other objects: 0.11–0.17 s.
    - Remove one personnel door: 2.9 s.
    - A double door's kind → window: 5.9 s.
    - Detail Shell: 2.1 s.

    The per-joint update breaks the owner's big-model rule, not a scene walk. Doors are reviewer B's area; the fix is
    one joint batch round the loop in `remove_objects` / `_hooks_after`. Proof: `proofs/A/measure_door_remove.py`,
    `measure_big_scene.py`, `profile_make_remove.py`. Fixed later? no.

Checked and fine:
- Nothing walks `scene.objects`: objects come from the workshop's own collection, roots from
  `panel_cache.model_roots`.
- A corner move or an eaves set rewrites only the parts `changes` names, and no slots (`SLOTS_CHANGED` unchanged).
- A part deleted by hand is made again at the next change; the hide flags the user set are kept.
- Rewriting one part's mesh costs 0.3–0.4 ms whatever the scene's size (`measure_write_mesh.py`).
- `fields.json` has every `FRMaker` field (`tools/compat_fields.py` → OK).
- A project from before 0620a has `workshop = ""` and opens as "no workshop" (reading).
- Place the machine moves roots only and leaves out doors and cranes (`NOT_MACHINE`).

## 0620b tools in the view (in 0.2.469)

12. **U** (suspected, reading) `fresing_render/blender/ops_maker_workshop.py:280–290` (`_Drag.commit` / `cancel`) – in a
    small file (< 5,000 objects) a dragged corner remakes the walls at every mouse move. Esc, or a release with no net
    move, puts them back with `move_corner` and pushes no undo step. If the drag passed a place where parts appear or go
    (a corner across a wall), objects were removed and made again after the last step, so memory no longer matches that
    step (the 0565 rule). The content equals the step, so it is probably harmless, but that needs the real app's undo to
    prove either way. The pick that sets `maker.pick` without a step is the same case; 0620e's report already calls it
    harmless.

Checked and fine:
- Every click tool has no UNDO flag and pushes `ops_panels.undo_step` after each finished change.
- Ctrl+Z is swallowed while a chain is half drawn or a corner is held, and passes otherwise.
- Draw walls' mouse move takes 4.8 ms over 100,000 plan lines.
- The live-drag test `len(bpy.data.objects)` costs 1 ms at 25,000 objects.

## 0620c page, 0620d Simple page + Place the machine (in 0.2.468 / 0.2.469)

Checked and fine:
- The page's fields are get / set (no `update=`).
- A room eaves typed with 25,000 objects takes 0.22–0.36 s including the update, roughly the 0.21 s the report and tests
  give.
- Place the machine (`ops_maker_machine.py`) moves roots only, pushes one undo step at the click and puts the roots back
  on Esc.
- The page's Client-view leak is finding 10.

## 0620e tour, PC check, guide, real-app test (0.2.486)

Checked and fine:
- Function entries `scene.maker_plan`, `maker_walls`, `maker_rooms`, `maker_openings`, `maker_machine`
  (`core/functions/scene.py:54–72`).
- PC-check lines `maker.plan` and `maker.workshop` (`pccheck/lines/scene.py:1740/1774`), and `heavy.maker_workshop`.
- Tour set "maker" with its two workshop stops; guide sections and anchors; "maker" in `COMPAT_SETS`.

13. **T** (reading) `tests/test_maker_workshop.py:647` (`test_a_change_on_a_big_scene`) – the only big-scene test times a
    corner move and an eaves set and allows 1.0 s. Nothing times, at 25,000 objects, a change that adds or removes a door
    that opens, Detail, or Remove the workshop, so the 10–20 s of finding 11 passes every test. It does test something;
    the gap is what let 11 through.

## 0617 overhead crane (0.2.465)

14. **S** (small, reading) `fresing_render/blender/workshop_crane.py:56` (`cranes`) – `build.model_roots(scene)` walks
    `scene.objects`, and `make` calls it twice (`_uid` :212, `_free_name` :449). One walk per call, a few tens of ms at
    25,000 objects: against the letter of the big-model rule, not a cost anyone would feel. `panel_cache.model_roots` is
    the kept list to use instead.

Checked and fine:
- Function entry `scene.overhead_crane`, PC-check line `scene.overhead_crane`, the tour stop, guide
  `150-overhead-crane.md`.
- The crane has no buttons of its own yet (0623), so nothing to check for the Client view or undo.
- Its root is left out of Place the machine (`fr_wcrane` in `NOT_MACHINE`).

## Measurements

4-core web machine, bpy module, one `view_layer.update()` after each action; minimum of 3 where repeated. Most rows from
`measure_big_scene.py`; door rows from `measure_door_remove.py`; plan rows from `plan_typed_place.py` /
`plan_snap_per_move.py`.

| Action | 0 other objects | 25,000 other objects |
| --- | --- | --- |
| a lone empty moved (Blender's floor) | – | 0.056 s |
| make the example workshop (Full, 7 doors) | 1.1 s | 5.1–6.1 s |
| corner moved 0.5 m | – | 0.37 s |
| room eaves typed | – | 0.22–0.36 s |
| room lamps None ↔ High-bay | – | 0.42–1.66 s |
| add a window / add a personnel door | – | 1.7 s / 2.0 s |
| Detail Shell / Full | – | 2.1 s / 2.3 s |
| Rebuild all | – | 0.42 s |
| remove one personnel door | 0.06 s | 2.9 s |
| a double door's kind → window | 0.06 s | 5.9 s |
| Remove the workshop | 0.11–0.17 s | 9.9 / 17.6 / 20.5 s |
| plan Fade step / plan X typed (`update=`) | – | 0.142 / 0.141 s |
| Set the scale, one mouse move (100,000-line DXF) | 0.073 s | – |
| floor_lines (100,000-line DXF) | 0.10–0.18 s | – |
| Draw walls, one mouse move (100,000 plan lines) | 0.005 s | – |
| one workshop part's mesh rewritten | 0.0003 s | 0.0004 s |
| DXF reader, 363-byte nested-array file | 25.4 s, 39.7 M segments | – |

Not done (budget):
- A workshop round the 100k ship model – done by the worker instead (`proofs/W/README.md`).
- Undo in the real app (finding 12).
- The real maker window under the Client view: finding 10 is proven on the fields; that the window stays open is by
  reading.
