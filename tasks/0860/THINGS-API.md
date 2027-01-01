# The things inside – hand-over note (task 0860d)

For 0860b (Generate…), 0860e (version 2 of the rules) and whoever touches `ws.more["things"]`.

**Two files.** `core/workshop_things.py` (no Blender): the shapes, what a row may hold, what is wrong with it.
`blender/maker_workshop_things.py`: one ordinary object per row, in the collection "FR workshop things".

## What happens by itself
- Every build and change of the workshop makes the objects agree with the rows (`maker_workshop.AFTER`). A generated
  workshop put in the scene with `maker_workshop.new_from(scene, made.ws)` is furnished; nothing else to call.
- A thing is a prop to the app (`fr_prop` = "THING"): click, drag over the floor (0797), turn, Shift+D, delete. It is no part
  of a model, so the clash check, the part tree and the sorting never see it. "Remove props" leaves it alone.
- They ride with their building, go with it when it is removed, go into saved workshops, and into a workshop added
  beside another one (new ids).

## The one rule: ask `current`, not the stored rows
The user moves objects; the stored rows follow only at the next change. So:

| Want | Call |
| --- | --- |
| the rows as the things stand now | `maker_workshop_things.current(scene)` |
| a workshop to change, or to save | `maker_workshop.copy(scene)` – it has them already |
| store them without a change | `maker_workshop_things.take_over(scene)` |
| "did the user move things?" | `G.changed(maker_workshop.copy(scene))` – **not** `get`, which may not know it yet |
| Again | `G.again(maker_workshop.copy(scene), what)`, then `new_from` |
| one more thing | `maker_workshop_things.add(scene, kind, x, y, turn, look)` – any kind of `T.KINDS`; no button yet |

After Again (things or everything) what the user had moved, copied or added is still there: `after` carries it over when
the new workshop is generated too, has the same source and stands within 1 m of the old one. A new thing that would stand in
it gives way. What was only deleted comes back with new things – that is what the button says it does.

## Rows
As in `GEN-API.md`. **An untouched row never gets another key** (`G.changed` compares them); its look and its small turn and
shift follow from its id and the number of the things. A row the user made his own has `hand` = true and may have
`look`, `up` (m above the floor), `z` (its height, outside every room), `tilt` (a turn as a vector), `size` (his scale), `in` (it
stood in a room). A row of an unknown kind, or a damaged one, is kept and not drawn.

`core.workshop_things.problems` (in the page's problems): a thing of the user's that now stands in a wall, a column, the way
through a door, or outside the building. Nothing is moved or taken away for it.

## Kinds
Placed by version 1 of the rules: workbench, cabinet, bin, pallet, shelf, screen, steel_rack, racking, desk.
**Ready for version 2 (0860e):** drawers, gas_rack, trolley, ibc, covered (a machine under a cover), weld_table, trestles,
pallet_truck, drums – sizes in `T.KINDS[kind].size`.
Racking also takes `levels` (1.9 m apart) and `load` 0 … 1; three pallets per bay of 2.8 m and per side.
Chairs, vices and open doors reach at most 0.75 m out in front (`T.FRONT`).

A new kind: a line in `KINDS`, a function in `_MAKE` that gives near and far shapes from a seeded `random.Random`, its materials
in `MATS`. A changed shape: raise `maker_workshop_things.SHAPES_VERSION`; a changed material: `MAT_VERSION`.

**For version 2 of the rules:** in most sheds (26 of 36 looked at) version 1 puts the shelf with its front (−y) to the wall.
The shelf's shape is therefore the same from both sides; version 2 should turn it round.

## Close up (round 2, on task 0918's switch)
`maker_workshop_things.CLOSE_UP`: every kind has a form for a photo from 0.5 – 5 m, and so has every pallet of goods on a rack (each comes
close by itself). It is drawn from **the near form's own choices**: `T.close_shapes(kind, look, …)` runs the near drawing with
Close-up asked for, and every piece marked `@_detailed()` (vice, spanner, drawers, box …) comes back as a `Detail` with what it was asked
for. `core/workshop_things_close.py` / `_b.py` say with `@draws("name")` who draws a Detail; one without a drawing gets its near
shapes with real edges. So a new kind of `_MAKE` has a Close-up form at once, if a plain one.
The trolley's is the library prop's (`core/close_trolley.py`).

## Pictures
`tasks/0860/close_sheet.py` (one or more things from any place), `close_all.py` (every kind beside today's form), `close_scene.py` (a
generated workshop through 0918's switch).
`tasks/0860/things_sheet.py` (`--row near,far,goods`, `--kinds …`, `--join`).
