# Keys on the bars – the hand-over note (task 0856c, for 0856d and later parts)

The time line draws the steps in two ways: `scene.fresing.bars_view` = `"MOVES"` (task 0480d's bars, what an older project
opens with) or `"STATES"` (keys). Everything about places, rows, hits and the ghost's bars is in
`fresing_render/core/anim_bars.py` (no Blender); `fresing_render/blender/anim_bars.py` draws it;
`fresing_render/blender/ops_anim_bars.py` has the mouse. What a drop does is still only `key_states.py`
(`tasks/0856/KEYS-API.md`).

## The ghost bar, for a drag that starts outside the time line (0856d)

```python
from fresing_render.blender import anim_bars as bars, key_states as ks

a = bars.anim_of(scene)
thing = ks.sized(scene, a, ks.pose("Lifted"))              # once, when the drag starts
kept = bars.state_bars(scene, a)                            # once: the bars as they are
rows = bars.rows_now(region, scene, a)                      # once, with the time line's WINDOW region: the rows stay put

# at every mouse move over the time line (x, y in px of its WINDOW region):
view = bars.View(region, int(a.fps))
t = core.snap_key(view.seconds_of_x(x), core.ends_of(kept), (scene.frame_current - 1) / int(a.fps), int(a.fps),
                  view.px_per_s, bars.scale(), free=event.shift)      # core = fresing_render.core.anim_bars
result = ks.preview(scene, a, thing, t)                     # writes nothing
bars.show_ghost(area, bars.ghost_new(scene, a, thing, result, t, rows, kept), (x, y))

# the mouse left the time line, Esc, or it is over:
bars.hide_ghost()

# released over the time line: once
got = ks.drop(scene, a, thing, t)                           # got.refused / got.said in words
bars.hide_ghost()
ops_anim_bars.rebuild(scene, a)                             # a built film is built again; returns what to add to the message
```

| Call | Is |
| --- | --- |
| `bars.Ghost(bars, index, at, words, ok, rows)` | what is drawn: every step as it would be, the dragged one see-through and in the app colour, a line at `at`, the words beside the mouse; `ok=False` = refused: the bars as they are and a red line |
| `bars.ghost_new(scene, a, thing, result, want, rows, bars)` | for a thing that is not there yet (its bar has index −1; on a key it takes: that key's index and "instead of …") |
| `bars.ghost_step(bars, result, index, want, rows, note)` | for a step that is there |
| `bars.show_ghost(area, ghost, mouse)` / `hide_ghost()` | one ghost at a time; `area` = the time line it is drawn on |
| `core.scroll_px(x, width, pressed_x, scale)` | px to pan at one tick when the mouse is held near the side (0 = none); see `FRESING_OT_anim_bar_drag._scroll` (a timer, `view2d.pan`) |
| `ops_anim_bars.LIVE` | a number that changes at an undo, a redo and another project: a drag that sees another number than at its press ends and writes nothing |

The ghost is drawn as the **view in use** is: 0856d should switch a project in Moves to States when a drag from the list
comes over the time line, or draw the ghost there as a bar (both work; the lead or the owner picks).

**The five rules** (FINDINGS section 4) are in `FRESING_OT_anim_bar_drag.modal`: never `GRAB_CURSOR` / `BLOCKING`; the
handler in the window of the press; the release, Esc, the right button **and a second press** end it (the second press
goes on to Blender); the release is passed on; nothing is written before it. A drag from the list also has to find the
time line under the mouse itself: `context.area` stays the area of the press.

## What 0856d must decide or know

- A plain drag **never replaces** a key, it stops one frame before its neighbour (the owner's pick 7). Ctrl + drag and a drop
  from the list do replace: `Result.replaced`.
- Below about 1,200 px of window height the app's time line has no room for a row (48 px of drawing area at 1080, 51 are taken by
  the frame numbers and the marker names): there is nothing to aim at. It says so. "More rows" (study 0601 row 7) is not
  built.
- The markers under the bars stand where a step **starts** ("To pose Home" where the way home begins), the keys where
  it ends.

## Costs

Names are drawn from one sheet on the graphics card (`blender/name_sheet.py`): `blf.draw` costs 0.14 ms a name on a machine
without a graphics card. Never add a `blf.draw` per step.

## Labels, cards and music (task 0856g)

`core.Layout.extras` = bars beside the steps, in rows of their own under them; `Bar.index` ≤ `core.EXTRA` (−10), so it is never a
row of `anim.blocks`: test it before you use an index. `Bar.grips` = the ends that can be dragged. `hit` finds them like
any bar; `film_extras.ExtraDrag` is their `KeyDrag`. `Ghost.extras` = the same while one is dragged.
