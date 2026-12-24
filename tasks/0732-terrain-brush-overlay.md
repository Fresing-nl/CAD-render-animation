# 0732 – The terrain brush follows the mouse on a big model

**Who:** worker · **Model:** Opus · effort Medium · **Status:** done · **Branch:** the session's
**Started by:** lead, 22 Dec 2026 (study 0669, the owner's choice 2 ★)
**Area:** `blender/ops_maker_terrain.py`, a new `blender/maker_terrain_overlay.py`, their tests
**Not:** `blender/maker_terrain.py` (0800 changes it and waits for the owner's OK: call its functions, change nothing there) · roads (0629d) · the grounds' looks

## Goal

A stroke follows the mouse at once, also around a ship of 100,000 parts. The ground itself is written when the mouse stops.

## Background

- **Measured by 0669** (4-core web machine), one mouse point: 0.11 s on a small model, 0.29 s at 25,000 parts, **0.94 s at 100,000**. About 6 ms of it is the app. The rest is Blender's price for changing any mesh in such a scene, so writing less often is the only way.
- `modal` calls `_mt().update(scene)` after every mouse move that made a dab. `Painter` already changes only the terrain's own numbers, so a stroke can go on without writing.
- `_end_stroke` runs `STROKE_END` (water, roads) and then one undo step. That order stays.

## Do

1. **The overlay:** a draw handler shows what the stroke did so far. Raise, lower, flatten, smooth, roughen: the new surface as a light see-through skin in the brush's colour. Paint and erase: the ground's own colour. Only the touched tiles, from the terrain's numbers. Nothing in `bpy.data`.
2. **When to write:** on release, and when the mouse has stood still for about 0.25 s during a stroke.
3. **Small models stay live:** measure the stroke's first write. Under about 60 ms it writes at every move, as today. Above it, the overlay takes over for that stroke. No setting for the user.
4. The next dab counts on what is already done, not on what is drawn: the ring and the ray use the terrain's numbers, as now.
5. Esc, another project, undo, closing the window or removing the terrain during a stroke: nothing left on the screen, no half-written ground, one undo step per stroke.
6. `timed_stroke` (the PC check) gets the time per mouse point and the time of the write at the end, apart.

## Done when

- [x] the finished ground is the same number for number as a stroke written live, for every brush
- [x] time per mouse point at 11,000, 25,000 and 100,000 parts, before and after; aim: under 50 ms, apart from the write itself
- [x] a real-app test drags a stroke, stops, goes on and undoes it once
- [x] two pictures of the overlay in the report (raise, paint)
- [x] tests for what is new; `changes/0732.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [x] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

**What changed**
- A new `blender/maker_terrain_overlay.py` decides when a stroke's tiles are written (`Writing`) and draws it until then
  (`Skin`). The first write of a stroke is measured with the scene update it causes: 60 ms or more, and the overlay
  takes over. The scene's cost is remembered, so only the first stroke on a big model pays one write at the press; every
  overlay write is measured again, so a scene that became small goes back to live by itself.
- Written when the mouse has stood still for 0.25 s and at the release / Esc / right click. Then water and roads, then
  one undo step – the order is unchanged.
- Sunk ground (Lower) lies under the old ground, so its skin is drawn through it – and through a machine standing in
  front of it. In the Map view the map's picture is refreshed instead of a skin.
- Ended from outside: terrain removed or another project = nothing written, no step; window closed = the stroke is
  written with its step a moment after; an undo in the middle (a script, another window) = the ground from before the
  stroke. Without this last one, tiles written on a pause would have stayed after the undo.
- `timed_stroke` gives times per **mouse point** and the write at the end apart. The PC-check numbers have new names
  ("raise point" instead of "raise touch"), so they are not compared with older runs.

**Measured** (4-core web machine, no graphics card; Blender as a module; `tasks/0732/measure.py`). The scenes are
**made-up objects**, not the stress model or the ships; they come close to 0669's numbers on the real test models
(0.29 s at 25,000, 0.94 s at 100,000). Dabs, ring, skin numbers and scene update; **not** the drawing of the view.

| Objects | Raise, a point: before | after | the write | Paint, a point: before | after | the write |
| --- | --- | --- | --- | --- | --- | --- |
| 11,000 | 78 ms | 1.2 ms | 88 ms | 79 ms | 2.0 ms | 106 ms |
| 25,000 | 229 ms | 1.3 ms | 214 ms | 252 ms | 1.8 ms | 246 ms |
| 100,000 | 779 ms | 1.2 ms | 824 ms | 869 ms | 1.7 ms | 880 ms |

The test crane (20 parts) stays live: 2.3 ms a point.

**Pictures:** ![raise](img/0732-raise.png) ![paint](img/0732-paint.png)

**Tested:** `tests/test_maker_terrain_overlay.py` (20: all 8 brushes the same number for number, live against overlay
with a pause, in the numbers and in the tiles); `ui_test_maker_terrain.py` 24 checks (was 16): real mouse drag, pause,
on, release, one Ctrl+Z, an undo in the middle, the window closed in the middle. The big model is pretended there (its
write cost is set), so the crane test shows the overlay.

**Not added:** no tour stop, PC-check line or function entry of their own – the tour's models are small and stay live,
nothing new to see there. The guide's brush section and the function's `changed="next"` say it; Heavy "Big ground"
measures the overlay too.

**Open**
- Not tried on the owner's PC or on a real 100,000-part model in the window; how fast the view itself redraws there is
  not measured.
- On a very big model a pause during a stroke still stops the app for one write (~0.8 s at 100,000 here).
- `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` (`undo_core`) fails on this web machine, also on
  `main` without this change; GitHub's full run is green. Not looked into.
- The stored set-up of the web environment failed at this session's start (pip hung for 5 minutes); its script now tries
  once more (the owner approved it). Proven here by hand, not yet in a fresh session.

**Runs:** one `[full run]`, green the first time (run 51163363636, 12.5 min).

**Model / effort:** the brief's Opus · Medium fits the work; no subagents, no independent tester (the brief names none:
the second AI's review follows).
