# Fasteners – what 0859b, 0859i and 0859j need to know (task 0859c)

Kinds in the set "Fasteners" (`core/parts/fasteners.py`, no Blender): `hex_screw`, `socket_screw`, `sunk_screw`, `nut`, `washer`, `stud`, `eye_bolt`,
`levelling_foot`, `bolt_set`; 0859a's `bolt` stays. Everything of `PARTS-API.md` holds. `levelling_foot` stands on the floor and `bolt_set` on a face:
`places` = ("face",). The others also go into a clicked hole (`fit` picks the thread from the hole).

## A bolt in every hole: one click

1. The user clicks a hole of a part. `rows` = its mesh's `fr_axes` (7 numbers a row: point, direction, radius), `i` = the row of the clicked face.
2. `F.same_holes(rows, i)` → the rows that belong to it (as wide, the same way, on one even circle round another round face; else all as wide).
3. Turn those points into **mm in the world**: `holes = [(x, y, z, diameter)]`.
4. `t, frame = F.for_holes(at, normal, holes, clamp)`: `at` = a point of the face the heads stand on, `normal` = out of it, `clamp` = mm between.
   Settings as keywords: `head="hex" / "socket" / "stud"`, `nuts="washers" / "nut" / "tapped"`, `d=20`.
5. `parts.make(scene, "bolt_set", t.s, at=parts.to_m(frame), on=…)`; show `t.note`. A `ValueError` has a sentence to show.

`tests/test_parts_fasteners_blender.py` does exactly this on a leaning flange. **How thick what is clamped is, is the button's to find** (a ray from the
hole's edge along −normal to the last face; or ask): the kind only takes the number, and has a green arrow for it.

- The thread is the biggest that goes through the smallest hole; the length follows (`F.length_for(d, clamp, head, nuts)` → length, whether it is sold, how
  far it comes out) and is written in the part's line ("12 x ISO 4014 M20 x 80, 8 mm past the nut").
- Holes on an even circle become `n` + `circle`; any others `points` – then `n` cannot be typed.
- One sub-assembly per hole ("Bolt 1" …): an exploded view turns every screw out about its own middle.
- At most 64 holes; one hole is refused with a sentence: make a `hex_screw` or `bolt` there.

What the contract could not do: nothing was missing. The hole places (`points`) are a saved value, not a `Field`: nobody types them, the panel
shows none. A kind says so with `kept = ("points",)` (one line in `check.py` allows it) and keeps them in its own `settle`.
