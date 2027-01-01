# The list of what can be added – the hand-over note (task 0856b, for 0856d and g)

```python
from fresing_render.blender import ops_key_states as K

for g in K.groups(scene, context.active_object):    # g.key, g.title, g.icon, g.rows, g.empty (how to get the first one)
    for r in g.rows:                                 # r.kind, r.name, r.more, r.text, r.icon, r.side, r.inset
        thing = K.thing_of(scene, r.kind, r.name, r.more)     # a key_states.Thing, or None: gone since it was drawn
```

- **A drag from the list (0856d):** take the row's `thing` once when the drag starts, show the ghost as
  `tasks/0856/BARS-API.md` says, and at the release call **`K.add(scene, r.kind, r.name, r.more, at=t)`** → `(ok, text)`. It
  does what a click does: makes the animation when there is none, drops, builds (up to `ops_anim_bars.BIG` objects),
  keeps the playhead and the time line's room, and leaves its words in `K.SAID` for the panel. No undo step of its own:
  the button's or the drag's. `at` below 0 = the playhead.
- **A new kind of row (0856g):** a `Row` in its group (or a new `Group` in `groups`, its key also as a search string in
  `ui_add_list.FRAddFind` and in `GROUP_MENUS`), its `Thing` in `thing_of`, its tooltip in `FRESING_OT_key_add.description`.
  The left panel, the header's menu and the right-click menu follow by themselves.
- **Rows without a `Thing` (0856g):** `K.WHOLE` = the kinds SCENE, SHOWN, LABEL, CARD, TITLE, ENDCARD, MUSIC – several steps at
  once, or no step at all. `thing_of` gives None for them: a drag shows only a line at the moment and calls `K.add` at the
  release, which works for every kind.
- `K.said(scene)` = the last click's `row`, `ok`, `text`, `at`; empty once the playhead stands elsewhere, after an undo and
  in another project. `K.SAID` is session memory.
- A list row is found in a real-app test by the highlight: `highlight.point(panel="FRESING_PT_add_list",
  button="fresing.key_add", text="Lifted")`, then `highlight.found()["button"]` (`tools/ui_test_add_list.py`). Move the
  mouse there first and press in the next step.
- A menu cannot take a drag: 0856d's drag starts in the left panel.
