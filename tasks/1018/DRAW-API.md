# Drawing a building (task 1018c) – the note for whoever goes on: 1018d – h, 1019, 1021

`tasks/1018/BUILDING-API.md` says what a building **is**; this note says how it is **drawn**, and how to add to it.

## 1. What others call

```python
from fresing_render.core import building_draw as D
d = D.draw(b, "full")                    # "block" far away · "light" across the street · "full" from 3 m on · "close" from 1 m on
d.mesh, d.puts                           # its own faces (a Pack) · the pieces it shares ([Put])
d.whole()                                # both as one Pack: V (corners x y z), N (corners a face), look (per face, into looks), UV …
d.place(tag)                             # ("main/0/2/1", "glass"): the place of the building a face belongs to, and what it is
d.said                                   # sentences: a word of the style nobody has drawn (the plain piece stands there)

from fresing_render.blender import buildings as BL
BL.add(b, "full")                        # objects at b.at / b.turn / b.level: [its mesh, its shared pieces]
BL.street(list_of_buildings, "light")    # or level=lambda b: BL.level_at(metres_to(b), close=6)
BL.place(ob, face_index)                 # as d.place, for a face of the object (or a point of its pieces)
```

- **The four levels have the same outline and the same places.** Most triangles: `MOST` (200 / 4,000 / 60,000). Too many? The
  drawing leaves out by itself: at *full* the upper storeys get the *light* windows, at *light* lintels, sills and the bars of railings
  go first (the bars become a look on a sheet, `panel bars`), then stone round the windows, then what people added; at *block* frames and
  shutters, then the windows of a front become one sheet with the windows drawn on it (look field `grid`). A building of more than 53
  openings may take `WINDOW` triangles for each at *light* – a block of flats is many houses.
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
| `…/awnings.py`, `shops.py` | sunshades · shop windows (cut out of `around.py` and `windows.py` for 1018m) |
| `…/windows.py doors.py around.py balconies.py boxes.py shutters.py` | the openings, one file a family |
| `…/gb.py` | what only the British thirties have – the example of a style's own file (written from this note alone) |
| `…/growth.py` | the dated additions on walls and roofs, with their recorded positions and falls |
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

**A door's leaf** `"leaf/<panel word>"`: `fn(op, x0, x1, z1, y)` – the six plain ones are in `doors.leaf_of`. The piece draws its own dark slit of 1 cm
over the step (look `dark`); the letter flap comes at z 0.80 – 0.86 and the bell beside it only for the plain words.
**A bay** (`box/…`) gets words of its own beside the style's: `from` / `to` = how far its masonry goes down and up from the opening, `ground_storey`,
`hangs` (does not reach the ground), `goes on` as its roof = the next storey's bay stands on it. What it wears between the storeys: the word `apron`
(`gb.py`: `hung_tiles`, `timbered`).
**A piece of its own** (`single(name, *args)`): `def piece(op, *args)`, drawn into `op.shared`.
**Chimney tops** `fn(sh, m, look, x0, x1, y0, y1, z, w, d)`, **eaves** `fn(sh, c, i, E, ze, left, right)`, see their files. A stack on a
shared wall is **half of one**: the core draws it up to the line between the houses and cuts off what a top piece puts over it; the shared wall's line =
an edge of `sh.edges` whose `sh.role` is `party`.
**Fences** `fn(m, house, x0, x1, y, left, right)`: one run between two gaps. `left` / `right` True = there is a way in at that end (put a pier there);
False = the plot ends, the neighbour's fence goes on. How wide the way in is, is not told.

### What houses grow (1018i, q, r)

Draw the building returned by `building_grow.grow`, `change` or `again` directly. No second placement pass is needed.
`building_grow.things` filters the everyday dressing, including explicit removals, before any level draws a roof or window.
A hand-set life slot still wins. A removal records the id without a wall number. Removing door steps therefore also suppresses automatic steps at the main part’s ground-floor doors. The dated list is in [GROW-API.md](GROW-API.md).

- `building_grow.items(b)` supplies one stable id per addition. For a face of item `i` use
  `place = i["part"] or "growth/" + i["id"]`. An added part keeps its own wall and opening names under that prefix.
  A door cut in the main wall stays at `i["slot"]`. Its landing, stairs and guard belong to the addition.
- The existing part, dormer and chimney drawers own those shapes. All three lights of a dormer row share one id.
  The other pieces live in `building_pieces/growth.py`. The first two corners of a wall footprint run left to right
  as seen from outside. Local +y runs back towards the building. A bay can project beyond the nominal sill,
  so a planter's straps run from the wall to the outside of the bay.
- The feet of roof fittings refer to the structural planes. Draw through the covering, allowing for the tile relief at close.
  A dated dormer's height includes its skin and its recorded fall is rise per metre of horizontal run towards the back.
  The approach through the plot uses the moved outer door and the depth of the step or ramp.
- For a new rule, draw the piece at all four levels, using its recorded dimensions. The catalogue test in
  `tests/test_building_dated.py` looks for real faces, checks the location and removes each addition in turn.

**Looks:** a face's look is `(field, word)`: field = one of 1018b's (`roof ridge wall beam frame sill shutter door glass gutter plinth`) or
`cloth plant panel dark grid`; word = a style's look word (`"timber white"`), or a slot of the building in braces: `"{frame}"`, `"{wall}"`,
`"{trim}"`, `"louvres {shutter}"`. UV in metres.

**Rules every piece keeps:** no two faces in one plane on the same spot (stand 3 mm off); nothing open that can be seen into; light
level: a window about 25 triangles, no bevels; full level: a window under 1,200.

## 3a. The level "close" (1018j – n)

- At close, `opening()` and `single()` accept `number=`, `care=`, `frame=`. Read `op.number` (0–11 from the slot), `op.care` and `op.frame` (material, e.g. timber). Walls have `sh.care` and `house.care`.
- Pass `**sh.house.variant(sh.p, slot, level)` when calling them directly. A piece that reads none of the three shares one mesh across all twelve numbers.
- Put the room and faces wearing the house’s own look in `op.body`. Block, light and full keep their keys.

- **`op.close`** in an opening's piece or a piece of its own, **`sh.close`** in a wall's, roof's or chimney's, `house.close` elsewhere. `op.full` is
  true there as well: a piece that knows nothing of close draws what it draws at full. So: `if op.close: … elif op.full: … else: …`.
- **When a change is close only, check block, light and full:** `~/venv/bin/python tools/building_same.py --write` before you begin, and without
  `--write` after every change (every kind in every style, about 20 s).
- **Limits:** a house 400,000 triangles in its own mesh, shared pieces not counted (`MOST[CLOSE]`); above that, measure the cost of each wall facing,
  roof and opening in the house mesh. Redraw the most expensive at full first until the house fits, with the whole
  full house as a last resort. A lower level keeps the item. One shared piece 40,000 (`SHARED_MOST`); a heavier one is drawn as at full and says so in `Drawn.said` (the tests want `said` empty).
- **Blender** calls `building_looks.add_close` for the close level in both `buildings.add` and `street`. It joins
  that house on a separate mesh so changing the materials cannot alter the piece library. Keep the tags on steps and
  ledges, since the renderer uses them to distinguish cast treads and honed sills from wall stone.
- **Put in `op.shared` what can be shared,** or 400,000 is soon gone. A piece that comes out the same at close and full is one mesh for both by itself.
- An arched head has `op.arc` corners (`ARC`: 6 · 12 · 24): use it for whatever lies round the arch, or slits open beside the hole.
- Pictures: `tools/building_picture.py <names> --out <folder> --close 6` (houses up to 6 m from the camera at close, single houses too).
- What one file uses of another by name (`around._wide`, `windows.glazing`, `balconies.railing`) keeps its name and its arguments.

## 4. Traps

- An arched head takes its rise off the leaf: a round door of 1.0 m needs 2.45 m of height, or its leaf ends at 1.6 m.
- A style's words are drawn by chance one by one: "round, so no canopy over it" cannot be said; make two letters or leave one out.
- The front door is letter `D`: `at: door` and `beside door` look for it.

- A face of the wall itself in an opening's piece carries `top=0.0`: the drawing then lets the wall's pattern run on over it.
- Corners: `sh.past`, `sh.goes_on` and `_round` decide whether a band turns the corner; one that ends there needs its end drawn.
- `B.covers` says a part's height with its roof: too high for cutting the wall behind it. `_shared_walls` cuts at the eaves.
- Seen from outside every face shows its front: `tests/test_building_draw.py` shoots rays at the drawings and fails on a back.

## 1018w1 · Choosing the extended window and door set

For a **new number** the caller can keep a house with the extended opening set.

```python
from fresing_render.core import building_gen as G, building_draw as D
from fresing_render.core.building_pieces import windows

b = windows.for_number(G.make("row", 8, "nl_thirties"))
picture = D.draw(b, "close")
```

Keep the returned house. The existing extra fields carry `opening_set=1` through saving, loading and
Again. Prefer to choose it before growth. For a grown house the function checks the recorded source and
reapplies the recorded options. Opening the drawing of an existing house never enables this choice.
No version change. The caller that owns new numbers can adopt it independently of the drawing code.

`_holes` supplies temporary words for front windows and entrance doors. Hand-edited slots and edited
opening letters take precedence. One design selects a bay footprint for all storeys. The house number and
slot choose the leaf, shutters and occupation. These choices do not move a hole. 1018x owns comparisons
between neighbours. Use the actual fitted choices when comparing openings.

| Draw-time word | Values and fit |
| --- | --- |
| `division` | 1–8 follow [W01–08](variety/v1.md). 9 is a divided pair with a plain replacement on the right. Flat clear lights only. `ajar` swings the opening casement about its pivot at close. |
| `joinery` | 1–7 follow D01–07. `doors.layout` checks the fitted leaf after fan and side lights. A short or narrow door keeps its original panel. |
| `shutters` | `half vent`, `brace`, `split`, `bifold` attach to a shutter jamb. The roller takes an optional final guide flag at close. |
| `box.form` | `splayed`, `half cant`, `nose` use the same plan from block to close and reuse the supported bay and apron. |
| `interior` | Five integers in order. Treatment 0–9 as in 1018j, 10–19 for I01–10. Furniture 0–2 as before, 3–5 for F01–03. Sill −1 empty, 0 books, 1 pot, 2 jug, 3–6 for O01–04. Drop 0–2 and side 0–1. All lights in one bay share the room. |

These are private drawing choices, outside the style file vocabulary. Close-only choices stay out of the
other level keys. A shop display remains a shop display. See the [picture key](../1018_page/w1/README.md).

## Numbered roof fittings (1018w2)

For a **new** number, a caller can choose the first roof catalogue with
`b = roof_parts.varied(b)` from `core.building_pieces`. It returns a building to use at **all** levels.
Keep the returned building. The existing extra data dictionary carries `roof_set=1` through a file and
another number, including the source of a dated building. Never apply this to every house on load.
Without that choice, the old drawing and course keys remain in use.

`covering(b, kind)` and `trough(b)` follow the row design. `drop(b, wall)`, `terminal(b, slot)`,
`brow(b, dormer, index)`, `light(b)` and `mount(b)` follow the address. These return a construction
code from [the study](variety/v1.md) or `None` for the previous fitting. Consider them only where the
part exists. A dated replacement or removal takes precedence. The main water planes stay with the
generator. The drawing keeps the original daylight opening even when it changes the dormer cap.
