# The parts library – how to write a kind, and how the app uses one (task 0859a)

Two readers: **part 1** is for whoever adds kinds (0859c – h): you need nothing else. **Part 2** is for 0859b (the panel, the
Assets window). Sizes are **mm and degrees** in `core/parts/`, metres in Blender.

# Part 1 – a new kind is one new file

`fresing_render/core/parts/<your file>.py`, plain Python and NumPy, no Blender, ending in a line `KINDS = (MyKind(),)`. It is found
by that line. **Edit no other file:** no list, no test, no `fields.json`. (Adding a kind to an existing file: only that file.)

```python
"""Handles (task 0859g). **Sizes** (mm), read <day> from <source>, <file or page>: hole distance, bar, height."""
from . import Arrow, Field, Kind
from .shapes import bar

SIZES = {100: (10, 35), 128: (12, 38), 160: (12, 40)}                 # hole distance: (bar, height)


class Handle(Kind):
    id, label, set = "handle", "Handle", "Controls"                    # id: saved in projects, never rename
    words = ("grip", "greep", "Griff")                                  # what else someone may search for
    start = {"pitch": 128, "height": 38}                                # a new one; plain JSON values
    fields = (Field("pitch", "Hole distance", 60, 400, table=tuple(SIZES)),
              Field("height", "Height", 20, 100))
    tries = ("128 x 38", "160")                                        # what a user may type; the first is the hint

    def parts(self, s):
        p, h = s["pitch"] / 2, s["height"]
        return {"": {"Handle": ("machined", bar([(-p, 0, 0), (-p, 0, h), (p, 0, h), (p, 0, 0)], 6, bend=12))}}

    def arrows(self, s):
        return [Arrow("pitch", (s["pitch"] / 2, 0, s["height"] / 2), (1, 0, 0), s["pitch"], 2.0)]


KINDS = (Handle(),)
```

Check it (seconds, no Blender), then in the app's own tests:

```bash
~/venv/bin/python -m fresing_render.core.parts.check --step handle
~/venv/bin/python -m pytest -q tests/test_parts_kinds.py tests/test_parts.py -k handle
```

The checker tries your settings, ends and middles of every range, nonsense texts, every arrow and joint, closed shapes, weight in
triangles, and the STEP solid against the mesh. Both test files run over every kind by themselves.

## The settings: `fields`

| | |
| --- | --- |
| `Field(key, label, lo, hi)` | a number; `lo` … `hi` always given. `unit="mm"` (typed inches, cm, m are turned into mm), `"deg"`, or `""` (a count, a size name such as DN: the bare number typed) |
| `table=(…)` | the sizes that exist. Another one typed becomes the nearest, is said, and can be kept with "Make it anyway". When the table depends on another setting: override `table(key, s)` |
| `whole=True` | no decimals · `step=` what pulling its arrow rounds to |
| `choices=(("a", "Words"), …)` | one of a few |
| `lo` and `choices` left out | a plain value: a tick, a text, a list. It keeps the type of the start value |

- `parts(s)` is also asked for sizes **between** the table's (Make it anyway): `between(TABLE, size)` works a row out.
- What `lo` … `hi` cannot say (a bore smaller than its wheel) goes in `fix(s)`: return `Typed(new settings, "what was changed")`; the
  same settings again must give no change and no note. `Typed(s)` when all is well. Never change the dict you got.

## What is typed: `read`

As it stands the numbers go to the number fields in their order. Names of your own ("M12 x 40", "DN 200") = override `read(text, s)`
**and** `text(s)`; `read(text(s), s)` must give `s` back. Helpers: `numbers(text)` → `.mm`, `.raw`, `.unit` (comma, inches, feet,
fractions done); `self.with_(s, key=value, …)` = the settings with those numbers, moved to sizes that exist, limits kept, notes said –
end `read`, `pull` and `fit` in it. `called(key, v, s)` = the size by name in the notes ("DN 200"). `return Typed(s, self.hint())` when
the text says nothing.

## The shape: `parts(s)`

`{sub-assembly: {part name: (look, pieces)}}`; sub-assembly `""` = straight under the part. Something that turns is a sub-assembly of
its own. **Names stay the same whatever the size** – looks, joints and stickers hang on them. Something there only sometimes (a flange)
simply is or is not in the dict.

- **Origin and direction:** the face it stands on is z = 0, z comes out of that face / along the shaft / along the drawn line.
- Pieces (`shapes.py`, its head explains each): `Turn` (outline r, z turned), `Plate` (outline x, y from z0 to z1, holes), `Bend`,
  `bar`, `Copies`; outlines `poly`, `circle`, `line`, `arc`, `curve`; frames `T`, `R`, `ring`, `along`. Closed pieces only.
- Pieces of one part may run into each other, but never two faces in one plane at one place (flickers).
- A nut, washer, stud or bolt hole: `fasteners.nut_on`, `stud`, `for_hole`.
- Looks: `LOOKS` in `__init__.py` (steel, galvanised, machined, bolts, pipe, cast, rubber, rail) or your own `looks = {"x": Look(group,
  material, RAL, wear)}`.
- Sizes that give no shape: say no in `fix`, not in `parts`.

## The rest, only when you need it

- `arrows(s)`: `Arrow(key, at, along, value, per, label)`; `value` = the setting now, `per` 2.0 for a diameter pulled at its rim.
  `pull(s, key, value)` when the arrow's value is not the setting itself (a beam pulled at its height).
- `joints(s)`: `Joint(name, moves, at, along, type="ROTATE" | "SLIDE", follows=, ratio=, low=, high=)`; `moves` = a sub-assembly;
  a leader before its follower; `ratio` = follower's turn ÷ leader's (minus = the other way round).
- `places`: `"face"` (always possible), `"round"` (on a shaft or in a hole: write `fit(s, dia)`), `"line"` (drawn: a field `"length"` is
  enough, or override `drawn(s, points)` → `(Typed, frame)`).
- `notes(s)`: what to say about the settings as they stand.
- `version`: raise it by one when the **same settings** draw another shape. Parts placed before keep the shape they have until the user
  takes the new one or changes a size. Settings renamed or re-meant: `upgrade(s, version)`. A new setting needs neither.
- **Sizes from a source you opened, never from memory**; the file's head names it with the day. LGPL / GPL tables: numbers only, no code.
  No outside CAD model. Threads are plain cylinders.

# Part 2 – in Blender: `blender/parts.py`

| | |
| --- | --- |
| `make(scene, id, settings, at=, on=, turns=, name=)` → root | `at` = a point or 4 x 4 (metres, world); `frame_on(point, normal, up)` for a clicked face, `to_m(frame)` for a frame of `drawn`; `on` = the machine part it is fixed to |
| `change(scene, root, {key: value})` → a line to say | the same objects, joints, looks, name and place. A flange that goes is said when it carried something |
| `is_old(root)`, `take_new(scene, root)` | an improved kind: the part keeps its shape until taken |
| `attach(scene, root, on)`, `let_go`, `host(root)` | rides with the machine part |
| `can_turn`, `turn(scene, root, on=True)`, `turns(scene, root)` | "Make it turn" |
| `is_part(root)`, `root_of(ob)`, `roots(scene)`, `objects(root)`, `kind_of(root)`, `settings(root)`, `data(root)` | |
| `to_step(root, path)` | 0.1 s (beam) … ~10 s (lorry wheel); `core/parts/step.write` needs no Blender, so it can run beside the app |

- **The app's box:** `k = kind_of(root); t = k.read(text, settings(root)); change(scene, root, t.s)`; show `t.note`, and a button "Make it
  anyway" when `t.anyway` is not None. An arrow: `k.arrows(s)` in the root's own frame (mm), `k.pull(s, key, value)`.
- Refusals are `PartError` with a sentence for the user. **No undo step is pushed here:** the operator does that. While an arrow is
  pulled, change once per redraw at most: 0.03 s for the shape, but Blender's update is 0.2 s at 25,000 parts – draw a light outline
  there and change at the release.
- **Saved:** on the root `fr_part` (kind, version, settings, as JSON), on its objects `fr_part_key` and `fr_part_look`. The shape is
  worked out from it; opening a project remakes nothing.
- A part is a model root like an imported one: 2 Structure, groups, looks, joints, clash check, web page, Place, Copy. Fixed to a machine
  = the constraint `build.HOLD`; walk up with `build.above(ob)`, never `ob.parent` alone. Hiding a machine does not hide a part fixed to
  it. Copied with its machine it sits on the copy; copied alone it stands free. Host gone after an update: it stays, free, and is said.
- **A resize writes the same mesh datablock again, under a new name.** Whatever keeps something per mesh keeps it under
  `build.mesh_id(me)` (or the name), never under `session_uid` alone.
- Not carried along at a resize: labels and screens put on it (decals and painted faces are).

## Measured (25,000-part ship, 4-core web machine, without a window)

A size change 0.23 – 0.28 s in all; make, attach, turn, or a change that adds or takes away a part 1.6 – 2.5 s (Blender's own update for
a new object is 1.6 s of it).
