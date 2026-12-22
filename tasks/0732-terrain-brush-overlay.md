# 0732 – The terrain brush follows the mouse on a big model

**Who:** worker · **Model:** Opus · effort Medium · **Status:** open – can start · **Branch:** the session's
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

- [ ] the finished ground is the same number for number as a stroke written live, for every brush
- [ ] time per mouse point at 11,000, 25,000 and 100,000 parts, before and after; aim: under 50 ms, apart from the write itself
- [ ] a real-app test drags a stroke, stops, goes on and undoes it once
- [ ] two pictures of the overlay in the report (raise, paint)
- [ ] tests for what is new; `changes/0732.md`; tour stop, PC-check line, function entry and guide section where the owner sees something new
- [ ] ONE green `[full run]`; report below; queued for the merge train

---

## Report (filled in by the chat that did the task)

_Not started._
