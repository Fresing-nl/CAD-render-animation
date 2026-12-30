# Drawing a building (task 1018c) – the note for whoever goes on: 1018d – h, 1019, 1021

`tasks/1018/BUILDING-API.md` says what a building **is**; this note says how it is **drawn**, and how to add to it.

## 1. What others call

```python
from fresing_render.core import building_draw as D
d = D.draw(b, "full")                    # "block" far away · "light" across the street · "full" from 3 m on
d.mesh, d.puts                           # its own faces (a Pack) · the pieces it shares ([Put])
d.whole()                                # both as one Pack: V (corners x y z), N (corners a face), look (per face, into looks), UV …
d.place(tag)                             # ("main/0/2/1", "glass"): the place of the building a face belongs to, and what it is
d.said                                   # sentences: a word of the style nobody has drawn (the plain piece stands there)

from fresing_render.blender import buildings as BL
BL.add(b, "full")                        # objects at b.at / b.turn / b.level: [its mesh, its shared pieces]
BL.street(list_of_buildings, "light")    # or level=lambda b: "full" if near(b) else "light"
BL.place(ob, face_index)                 # as d.place, for a face of the object (or a point of its pieces)
```

- **The three levels have the same outline and the same places.** Most triangles: `MOST` (200 / 4,000 / 60,000). Too many? The
  drawing leaves out by itself: at *full* the upper storeys get the *light* windows, at *light* frames, then recesses go, at
  *block* the windows of a front become one sheet with the windows drawn on it (look field `grid`). A front of hundreds of
  windows may take `WINDOW` triangles for each at *light*.
- **A place's name:** `main` a part · `main/0` its wall · `main/0/2/1` wall / storey / bay as `Placed.slot` · `main/0/-1/0` in the gable ·
  `main/dormer/0`, `main/chimney/0` · `main/solar`, `main/antenna` · `plot` the fence and the path. `WHATS` says what a face is.
- **Same input, same drawing.** Whatever is by chance hangs on `B.place_number(number_of(b), place)`.
- **Joined or shared:** panes and everything in the wall's own look are in the building's own mesh, because 1018b's looks
  read the building's number there. Frames, doors, shutters, railings, flower boxes … are made once for every size, look and
  age (collection `FR building pieces`, hidden) and put in place by Geometry Nodes. `joined=True` gives one mesh.

## 2. Files

| File | What it is |
| --- | --- |
| `core/building_draw.py` | the order of things, openings with their room, levels, `Drawn`, `Put` |
| `core/building_pieces/mesh.py` | `Mesh`: face, box, slab, plank, tube, lathe, ring; `Pack` |
| `…/shell.py` | a part's walls: corners, runs round a corner (`sweep`, `strip`), walls with holes |
| `…/roofs.py`, `edges.py` | roofs, gables, dormers, chimneys · eaves, gutters, bands, corners, timber |
| `…/windows.py doors.py around.py balconies.py boxes.py shutters.py` | the openings, one file a family |
| `…/life.py fences.py` | what people add · what stands along the street |
| `…/looks.py` | the styles' look words as 1018b's look and colour |
| `blender/buildings.py` | meshes, attributes, shared pieces, the few materials 1018b has not |

## 3. A new piece

A file in `core/building_pieces/` with `PIECES = {"family/word": function}`; it is found by its name, nothing else to edit. Families
and words are those of `building_styles.OPENING_WORDS` / `DETAIL_WORDS`, plus `kind/…`, `fence/…`, `life/…`. A style wants a word of its own?
The word goes into those tables first (`building_check` knows them), its piece here.

**An opening's piece** – `def piece(op)` (families kind, lintel, ledge, surround, over, rail, box, boxroof, balcony):
- its frame: x = 0 … `op.w` along the wall, z = 0 … `op.h` up, y **into** the building (y < 0 stands out over the street), the wall's face
  at y = 0. Seen from the street the corners of a face go **against the clock**.
- `op.shared` = what every window like it has in common; `op.body` = what wears the wall's look and the panes. `op.tag("frame")` first,
  then draw. `op.full` = the full level, else light. `op.words` = the letter's words, `op.word("over")`.
- the room it has: `op.left`, `op.right`, `op.up` (free wall round it), `op.floor` (how far down the ground is). Stay inside it.
- `op.shape(inset)` = the hole's outline, arch and all. The hole itself, its sides and the wall round it are drawn already.
- `op.draw("lintel", "stone")` calls another piece.

**A door's leaf** `"leaf/<panel word>"`: `fn(op, x0, x1, z1, y)` – the six plain ones are in `doors.leaf_of`.
**A piece of its own** (`single(name, *args)`): `def piece(op, *args)`, drawn into `op.shared`.
**Chimney tops** `fn(sh, m, look, x0, x1, y0, y1, z, w, d)`, **eaves** `fn(sh, c, i, E, ze, left, right)`, **fences** `fn(m, house, x0, x1, y, …)`: see their files.

**Looks:** a face's look is `(field, word)`: field = one of 1018b's (`roof ridge wall beam frame sill shutter door glass gutter plinth`) or
`cloth plant panel dark grid`; word = a style's look word (`"timber white"`), or a slot of the building in braces: `"{frame}"`, `"{wall}"`,
`"{trim}"`, `"louvres {shutter}"`. UV in metres.

**Rules every piece keeps:** no two faces in one plane on the same spot (stand 3 mm off); nothing open that can be seen into; light
level: a window about 25 triangles, no bevels; full level: a window under 1,200.

## 4. Traps

- A face of the wall itself in an opening's piece carries `top=0.0`: the drawing then lets the wall's pattern run on over it.
- Corners: `sh.past`, `sh.goes_on` and `_round` decide whether a band turns the corner; one that ends there needs its end drawn.
- `B.covers` says a part's height with its roof: too high for cutting the wall behind it. `_shared_walls` cuts at the eaves.
- Seen from outside every face shows its front: `tests/test_building_draw.py` shoots rays at the drawings and fails on a back.
