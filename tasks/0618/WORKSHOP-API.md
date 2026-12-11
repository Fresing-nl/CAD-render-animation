# The workshop core – hand-over note (task 0618)

For the tasks that build on it: **0620** (objects in Blender + the Workshop tab), **0621** (looks), **0622** (doors that
open), **0624** (mezzanine, stairs, trusses, walkways, markings), **0625** (presets), study **0635**.
Written 10 Dec 2026 with the first working code; changes after that are listed at the bottom.

Two modules, pure Python (NumPy only in `Part.arrays()` and in the trace module), no Blender:

- `fresing_render/core/workshop.py` – the settings, the parts, the checks.
- `fresing_render/core/workshop_trace.py` – walls from a plan layer, snapping, a wall's side.

Units everywhere: **metres**, x / y on the floor, z up, angles in **degrees**. Nothing in the core formats a number.

## 1. The settings: one plain dict

A workshop is `workshop.Workshop`. `to_data(ws)` gives ONE plain dict (JSON-ready), `from_data(d)` takes it back
(`from_data(to_data(ws)) == ws`). A project, a preset, a saved workshop and a generated one all hold this dict and
nothing else – every mesh is made again from it. `FORMAT = 1` is its format number; `from_data` refuses a higher one
in words. Keys it does not know are kept (`more`) and written out again.

```
{"format": 1, "name": "…",
 "nodes":    {"A": [0.0, 0.0], "B": [26.0, 0.0], …},          corner id -> x, y
 "walls":    [{"id", "a", "b", "thickness", "bulge", "height", "plinth", "material", "lining"}, …],
 "rooms":    [{"id", "nodes", "name", "eaves", "roof", "pitch", "ridge", "roof_lights", "light_width", "parapet",
               "overhang", "roof_material", "floor", "columns", "column_bay", "column_across", "column_section",
               "lamps", "lamp_spacing", "lamp_drop"}, …],
 "openings": [{"id", "wall", "at", "width", "height", "sill", "kind", "open", "flip", "material"}, …],
 "columns":  [{"id", "x", "y", "section", "height", "turn"}, …],   single columns
 "mezzanines": [], "cranes": [], "markings": [], "plan": null}     room for 0624 / 0623 / 0619: lists of plain dicts
```

| Thing | Setting | Meaning (default) |
| --- | --- | --- |
| Wall | `a`, `b` | the two corner ids; its direction a → b decides "left" and "right" |
| | `thickness` | 0.30; checked 0.05 … 1.0 |
| | `bulge` | 0 = straight. A curved wall as in DXF: tan(a quarter of the arc's angle), + = the arc turns left. Built as straight pieces (≤ 20 mm off the arc, ≤ 48). Limit ±2.0 |
| | `height` | `null` = from the rooms beside it: the **higher room's eaves**, + the parapet where a flat roof meets the open air, a yard or a lower room; a wall round no room: 2.5. Under a sloped roof the wall's top follows that roof (a gable) – of both rooms beside it, whichever is higher at that point. Checked 0.05 … 1000 |
| | `plinth` | `null` = by the size table (the plinth outside, the dado inside) |
| | `material`, `lining` | the material **choice** of its outside face / its inside faces – a name, `""` = the default |
| Room | `nodes` | the corners of its face – this is how settings stay with a room (see "Rooms follow the walls") |
| | `eaves` | 6.0; checked 1.8 … 60 |
| | `roof` | `"flat"` (inside a parapet), `"pitched"` (2–45°), `"mono"` (1–30°), `"open"` (no roof: a yard) |
| | `pitch`, `ridge` | degrees; the ridge runs along the room's `"long"` side, its `"short"` side, or a number = degrees from +x |
| | `roof_lights`, `light_width` | strips of roof light on each slope (0–6), their width (`null` = by the span) |
| | `parapet`, `overhang` | `null` = by the size table; parapet 0 = the flat roof runs over the walls. A room standing under another room's roof gets no parapet unless one is set |
| | `roof_material`, `floor` | material choices |
| | `columns` | `"none"`, `"walls"` (along the two long walls), `"grid"`; `column_bay`, `column_across`, `column_section` (`"HEA 300"` …, `""` = by size) |
| | `lamps` | `"none"`, `"highbay"`, `"line"`; `lamp_spacing`, `lamp_drop` (below the eaves). Lamps and columns stand at least 0.5 m apart and a room gets at most about 4,000 of each (a spacing typed too small is checked, and built wider) |
| Opening | `wall`, `at` | its wall and its **middle, metres from the wall's corner `a`** along the wall |
| | `width`, `height`, `sill` | the hole |
| | `kind` | `door`, `double`, `roller`, `sectional`, `gate`, `window` (`OPENINGS`: words, default and usual sizes, leaves) |
| | `open` | 0 … 1: how far the **still** leaf stands open (0622 replaces the leaf part by its own moving one) |
| | `flip` | the leaf and its gear on the other side of the wall |
| Column | `x`, `y`, `section`, `height`, `turn` | a single column; `height` `null` = up to the roof above it |

Editing helpers on `Workshop` (the tab's drawing calls them; all refuse in words with `WorkshopError`): `add_node`,
`node_at(x, y, reach)`, `add_wall(a, b, thickness, **settings)`, `add_opening(wall, at, kind, **settings)`,
`move_node`, `remove_wall`, `remove_node`, `split_wall(wall, at)` (openings stay where they are), `new_id(prefix)`,
`sync_rooms()`, `wall(id)`, `room(id)`, `opening(id)`, `wall_between(a, b)`, `length(wall)`.
They refuse: a number that is no number (NaN, infinity, a text), an id that is in use, a setting that does not exist,
a corner / wall that is not there, a split inside an opening. **Setting a field directly** (`room.eaves = …`) is not
checked at that moment: `check()` names what does not fit and `parts()` builds with a safe value – neither raises.

Ready-made: `rectangle(width, depth, eaves, roof, pitch)` (a one-room workshop with the sizes that go with its
height – a 3 × 4 m shed … a 120 × 40 m hall), `example()` (study 0571's two-room workshop), `furnish(ws, room)`
(columns and lamps by size).

**Real sizes** come from `sizes(eaves)` (`SIZES`: wall thicknesses, plinth, parapet, overhang, roof thickness, column
section and bay, lamp kind / spacing / drop, by eaves height ≤ 3 / 5 / 8 / 12 / 18 / more) and `SECTIONS` (HE A 100 …
500: h, b, web, flange).

### Rooms follow the walls

Rooms are not drawn: they are the closed faces of the wall graph. A wall between two rooms is one wall; a wall drawn
across a room makes two. `ws.rooms` only holds the **settings**; a face takes the settings of the stored room it shares
the most corners with. **Call `ws.sync_rooms()` after walls were added or removed** – it rewrites `ws.rooms` (a new
face gets a copy of its nearest room's settings and a new id `r<n>`, a room whose face is gone is dropped).
`parts()` and `check()` never change `ws`: for a face that is not in `rooms` yet they build with a made-up room
(`layout(ws)` shows it with `synced=False`). A room standing free inside another (an office in a hall) works: its
`RoomInfo.inside` names the hall, the hall's floor is cut round it. Under the hall's roof its walls are inside walls
on both sides; standing in a **yard** (a room with roof `"open"`) it is a building outdoors: outside faces, plinth,
and a parapet with its coping on a flat roof.
**A wall that ends in the middle of a room** (a spur: a screen wall, a wall not closed yet) is built as a wall inside
that room – the room's height, inside faces on both sides – and `check()` remarks on it (`open_wall`).

## 2. The parts

```python
parts(ws, detail="full", only=None, problems=None) -> {name: Part}
part_names(ws, detail="full") -> [name, …]                 # without building
changes(ws, node=… | wall=… | room=… | opening=…, detail="full") -> {name, …}
```

`detail`: `"simple"` = the shell – walls (openings as holes), roofs, floors; `"full"` adds the plinth / dado bands, a
parapet's coping, frames and still leaves, columns, lamps, gutters / downpipes / ridge cap. The shell's shape is the
same in both.

| Part name | What | Group |
| --- | --- | --- |
| `wall <wall id>` | one wall with its holes and, under a sloped roof, its gable | walls |
| `node <corner id>` | the filled middle where three or more walls meet | walls |
| `floor <room id>` | the slab, 0.2 thick, top at z = 0 | floor |
| `roof <room id>` | the roof with its roof lights (none for `"open"`) | roof |
| `trim <room id>` | full: gutters, downpipes, ridge cap (sloped roofs) | trim |
| `columns <room id>`, `lamps <room id>` | full: the room's columns / lamps | frame / lamps |
| `columns` | full: the single columns | frame |
| `opening <id> frame` | full: the frame; a window's glass; a roller door's guides and hood; a sectional door's tracks | openings |
| `opening <id> leaf` | full: the still leaf / curtain / panels (not for a window) | openings |

**A change:** make it on `ws`, then `names = changes(ws, node="B")` and `parts(ws, only=names)`; replace those objects'
meshes. Compare `part_names` before and after for parts that are new or gone (`sync_rooms` first when walls were
added / removed). `changes` is never too small: a corner → the walls at it, the rooms beside them, every wall round
those rooms; a room setting → that room and its walls; **an opening → its wall and its own two parts**.
`parts_of_node(ws, node)` = `changes(ws, node=node)`.
**When the rooms themselves change** (a corner dragged across a wall, a wall removed): take `was = topology(ws)`
before the change and call `changes(ws, node=…, was=was)` – it names every part when the rooms are no longer the same
rooms round the same walls.

`problems`: pass a list and a part that cannot be made is left out and named there instead of raising (use this in the
redraw; tests call without it).

### A `Part`

Faces do not share points. Face `i` has `N[i]` corners, taken in order from `V` (x, y, z) and `UV`; `K[i]` is its
**surface kind**, `M[i]` its **material choice** (`""` = default). Every face is **flat and convex**, counter-clockwise
seen from outside. `part.faces()` yields `(points, uvs, kind, material)`; `tris()`, `bounds()`, `kinds()`.

`part.arrays()` → NumPy, ready for `foreach_set`: `co` (n, 3) float32, `uv` (n, 2) float32, `loop_total`,
`loop_start` (int32 per face; `vertex_index` is just 0 … n−1), `kind` (index into `KIND_IDS`), `slot` (index into
`slots` = the `(kind, material choice)` pairs this part uses → its material slots).

**UVs are metres** on every face (two points 1 m apart on a face are 1 apart in UV): on a wall u runs along the wall
(continuous along a curved wall), v = z; on a roof u runs along the ridge, v up the slope; on a floor u, v = x, y; on
small things (frames, columns) the face's own plane. A look is put on by kind (+ the choice), never by editing UVs.

### Surface kinds (`KINDS`: id, words, a plain colour to show it by)

| Kind | Where | Choice it carries |
| --- | --- | --- |
| `wall_out` | outer face of a wall; also a wall above a lower roof, a parapet's inner face | `Wall.material` |
| `wall_in` | a wall's face in a room: up to the roof's underside and on through the roof's thickness (flat roof: eaves + 0.15), so the gable under a sloped roof too; no strip of `wall_out` shows inside | `Wall.lining` |
| `plinth` | the foot of an outer face (full detail) | – |
| `dado` | the foot of an inside face (full detail) | `Wall.lining` |
| `wall_top` | top of a wall, of a node | `Wall.material` |
| `reveal` | the sides, sill and head of a hole in a wall | `Wall.material` |
| `roof_out`, `roof_in`, `roof_edge` | top, underside, the edge all round and the kerb round a roof light | `Room.roof_material` |
| `roof_light` | the roof-light strips (both skins) | `Room.roof_material` |
| `floor`, `slab` | the floor, the slab's edge | `Room.floor` (floor) |
| `frame`, `glass`, `leaf`, `hardware` | openings: frame; window glass; leaf / curtain / panels; guides, tracks, hood, handle | `Opening.material` (leaf, glass) |
| `column`, `column_base` | columns and their base plates | – |
| `lamp_body`, `lamp_glow` | lamps; the glow is the face that lights | – |
| `gutter`, `trim` | gutters and downpipes; coping and ridge cap | – |

`KIND_IDS`, `KIND_WORDS`, `KIND_COLOUR`, `KIND_INDEX`. The colours are only for a plain view until 0621 puts looks on.

### What else the tab / later tasks can ask

- `layout(ws)` → `[RoomInfo(room, outline, area, walls, inside, ridge, synced)]` – the rooms as built.
- `wall_heights(ws)` → `{wall id: height}` (without a gable).
- `opening_spec(ws, opening id)` → `centre` (on the wall's centre line, floor), `along`, `inner` (unit normal to the
  side the leaf is on), `width`, `height`, `sill`, `kind`, `open`, `thickness`, `wall_height`, `hinges` (floor points,
  one per leaf) – **for 0622**.
- `lamp_points(ws, room)` → `[(x, y, z)]` for real lights; `column_points(ws, room)` → `[(x, y, height)]` (a crane
  runway sits on them).

## 3. Checks: `check(ws) -> [Problem]`

`Problem(code, text, where, values, stops)`. `text` is a plain sentence with `{name}` where a number goes;
`values[name] = (value, kind)` with kind `"distance"`, `"size"` or `"angle"` (as `core/units.py`);
**`problem.sentence(show)`** fills them in – the window passes `show(value, kind) -> str` built on `core/units.show`;
without it plain metres / degrees. `where` = `("wall" | "room" | "opening" | "node" | "part" | "workshop", id)`.
`stops=False` is a remark. `check` never raises; `parts` still builds what it can (an opening is cut down to its wall).
A name the user typed can hold braces: in `text` they stand doubled (`{{`, `}}`) – **always show `sentence()`**, never
`text` itself.

| Code | Sentence (with the plain numbers) |
| --- | --- |
| `no_room` | The walls do not close a room yet. A room is closed when its last wall ends on a corner that is already there. |
| `gap` | The wall from C to D ends 0.45 m from the corner Z – they do not meet, so no room is closed there. Drag its end onto it. / … ends on the wall from A to B without a corner there. Put a corner where they meet. |
| | The wall from C to M ends at the same place as the corner A, but its end is a corner of its own (M): the two do not meet. Let the wall end on the corner A. |
| `open_wall` (remark) | The wall from E to F is not part of a closed room. It is built as a wall on its own. / … ends in the middle of "Hall": it closes no room of its own. It is built as a wall inside that room. |
| `short_wall` | The wall from A to B is only 0.10 m long – shorter than it is thick (0.30 m). Remove it or move one of its corners. / … is only 0.15 m long – a wall is at least 0.20 m long. … / … has no length. … |
| `wall_height` | The wall from A to B is set to 5000.00 m high – use 0.05 m to 1000.00 m, or leave its height to the rooms beside it. |
| `number` | "Hall": the eaves height is not a number. (any setting that holds what it should not: NaN, a text for a number, a number for a choice; the codes `eaves`, `roof_angle`, `roof`, `columns`, `lamps`, `thickness`, `opening_size` are used where the setting has one) / The corner A has no place: it needs two numbers. |
| `columns`, `lamps` | "Hall": the lamps are set 0.01 m apart – use 0.50 m or more. |
| `inside_height` | "Office" stands inside "Hall" but is higher than the roof over it (9.00 m against 8.67 m): that roof would run through it. Make the room lower. (a room in a yard may be any height) |
| `broken` | This workshop holds something that is not a wall, a room, an opening or a column. It is left out. (a list or an id set from code; such things are left out of the build too) / This workshop cannot be checked: one of its settings holds something that is not a number, a text or a choice. (the last net – should never show) |
| `thickness` | The wall from A to B is 1.50 m thick – use 0.05 m to 1.00 m. |
| `double_wall` | Two walls lie on top of each other between A and B. Remove one of them. |
| `crossing` | The wall from A to B and the wall from C to D cross without a corner. Put a corner where they cross. |
| `sharp` (remark) | The wall from A to B and the wall from B to C meet at a very sharp angle (9°) at B: their ends are cut square. |
| `curve` | The wall from A to B is curved further than a wall can be built. Make its curve flatter. |
| `eaves` | "Hall": the eaves are 80.00 m high – use 1.80 m to 60.00 m. |
| `roof_angle` | "Hall": the roof angle is 60° – a pitched roof takes 2° to 45°. |
| `off_wall` | The roller door in the wall from A to B reaches 1.95 m past the end of the wall. Move it or make it narrower. / … starts 0.20 m under the floor. |
| `too_high` | The window in the wall from B to C reaches 10.00 m high, but its wall is 6.50 m high. Leave at least 0.05 m of wall above it. |
| `overlap` | The roller door and the personnel door in the wall from A to B overlap by 1.00 m. Move one of them. |
| `curved_opening` | The window in the wall from B to C sits in a curved wall, which cannot take an opening yet. Make the wall straight or move the opening. |
| `opening_size`, `missing`, `roof`, `columns`, `lamps`, `lost_room` (remark), `build` | no size; a name that is not there; a setting that is no choice; a stored room without walls; a part that could not be drawn (only in `parts(problems=)`) |

Openings on one wall may sit above each other (a door under a window) – only holes that really overlap are refused.

`from_data` raises `WorkshopError` (a sentence) for: not a workshop, a newer format, a wall / opening naming what is not
there, a number that is no number (NaN, infinity, a text, a number too large), a setting of the wrong kind, an unknown
roof or opening kind, two things with one id – and for nothing else: any other garbage gives the same kind of
sentence, never a traceback.

## 4. Plan lines → walls: `workshop_trace.py`

**The line format (fixed with 0619):** a list of `(layer, x0, y0, x1, y1)` in metres – as
`tasks/0571/proto/dxf_read.py`'s `Drawing.segments`; arcs arrive as chords (7.5° steps). Unchanged by this task.

- `walls_from_layer(segments, layer=None, tmin=0.08, tmax=0.6, gap=6.0, angle=1.0, reach=0.8) -> Traced` –
  `Traced.nodes` `[(x, y)]`, `.walls` `[(node i, node j, thickness)]`, `.openings` `[(wall index, middle from node i,
  width)]`, `.lines`, `.unused`, `.words()` (one line for the window, also when nothing was found),
  `.to_workshop(eaves, roof, name)`. Pairs of parallel lines 0.08–0.6 m apart → a wall on the centre line; gaps up to
  6 m (6.0 included) on one line → openings; a gap one face is drawn across, or no wider than a wall that joins or
  crosses there (T and X joints) → no opening; **the space between two walls that both turn a corner there (a recess
  in an outline, an alley between two buildings) is not an opening** – an opening has a jamb (both faces ending within
  0.03 m of each other) on at least one side. Walls that cross are cut at the crossing. **A face drawn as several
  lines** that touch or overlap on one line (a line broken at a dimension point, a line drawn twice) is joined into
  one face first. A piece of wall from 0.1 m
  long counts when it lies on one line with a longer piece of the same wall (a door 0.45 m from a corner). A wall's two
  faces drawn parallel within 0.05° keep their own direction (a building a little out of square comes out as drawn);
  looser pairs, up to `angle`, are tried with the lines left over (a plan drawn by hand). Traced walls run left to
  right, or bottom to top. Rows that are no lines are skipped. **Known limit:** a door right in a corner, with no piece
  of wall between it and the wall it meets, leaves that wall ending at the door – trace that wall by hand. **Arcs:** a curved wall drawn as two arcs comes out as short straight walls when its chords are long enough
  to pair (≥ 0.5 m), else its lines count as unused – no `bulge` walls are made from a plan.
- `centre_lines(...)`, `corners(lines)` – its two halves.
- `Snapper(segments, workshop=None, layer=None).snap(p, radius, last=None, along=None, kinds=None) -> Snap(kind, point,
  ref)` – first that fits: `corner` (a workshop corner), `end`, `crossing`, `middle`; with `last` a right angle
  (`square`, `square+line`, `square+wall`: within 4° of x / y / `along` and square to it); then `wall`, `line`;
  `none`. `radius` is in metres (the window turns pixels into metres). `SNAP_WORDS` for the hint. `along` may be one
  direction, a list of them, or an empty list. The joints between the straight pieces of a curved wall are not
  crossings.
- `centre_points(points, thickness, side="inside" | "centre" | "outside", closed=False, inside="auto" | "left" |
  "right")` – **the wall's side**: the clicked line is that face of the wall; gives the centre line (mitred).
- `lines_of(ws)` – a workshop's walls back as plan lines (tests; drawing a workshop as a plan).

## 5. Not in the core (who does it)

Reading a DXF / PDF / picture and the scale: 0619. Objects, the tab, lights at `lamp_points`: 0620. Looks per kind and
choice: 0621. Doors that move (from `opening_spec`): 0622. Trusses and other roof steel, mezzanine, stairs, saw-tooth
roof, walkways, markings: 0624 (the dict has `mezzanines` / `markings` waiting, and a room's roof frame is in
`layout(ws)[i].ridge`). The crane: 0617 / 0623 (`cranes`). Openings in a curved wall; curved walls read from a plan.

## Changes after the first version

- 10 Dec, later: `topology(ws)` and `changes(..., was=)` (above). A room's columns stand a whole number of bays apart,
  the bay nearest to `column_bay`. Walls from a layer: a wall piece shorter than 0.5 m (or 1.5 × its thickness) between
  two openings is not seen – the two openings come out as one wide one.
- 10–11 Dec, after the independent test (two rounds, 21 faults found, all fixed): the wall's top follows both rooms' roofs; linings go
  up through the roof's thickness; a flat roof's parapet also towards a yard or a lower room; a room in a yard is a
  building outdoors; a wall ending inside a room is built as a wall in that room; wrong values never raise (new check
  codes `number`, `wall_height`, `broken`; lamps / columns at least 0.5 m apart); the editing helpers refuse more;
  braces in names (`sentence()`); the plan-tracing rules in section 4 (X joints, out of square, a door near a corner,
  recess / alley, a 6.0 m gap). The 0.5 m rule for a piece of wall between two openings became 0.1 m when the piece
  lies on one line with a longer piece of the same wall. Second round: face lines in several pieces are joined; a room
  inside a roofed room that is higher than that roof is a problem (`inside_height`); at a very sharp corner every wall
  keeps its whole end face; things in the lists that are no wall / room / opening / column are left out (`broken`).
