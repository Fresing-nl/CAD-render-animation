# Find joints – the finder's interface (task 0751, for 0753 names and 0754 the button)

Two new files, no Blender in either: `fresing_render/core/auto_contacts.py` (the input and the contacts) and
`fresing_render/core/auto_joints.py` (bodies and proposals). Nothing is saved in a project; nothing is made. The
finder only proposes; 0754 shows the proposals and makes what the user ticks.

## Units and coordinates

Everything in and out is **world coordinates, metres** (as `matrix_world` and the meshes are). Inside, the modules
work in millimetres (tolerances in `auto_contacts`: `TOUCH` 0.05, `GAP` 2, `NEAR` 3, `ROUND_GAP` 15 % …).

**Where the model stands (task 0835i).** The app hands the places in the **model's own coordinates** (`blender/auto_joints.Reading`:
`local` for the finder, `frame` = where the model stands), so the answer is the same wherever it stands;
`auto_joints.placed(finding, M)` carries an answer to another place, `moved(proposal, M)` / `along(M, d)` one proposal or
direction. A caller that hands world places gets the same joints for a model that is only moved; turned, a part that
touches nothing may go to another nearest part (upright boxes). A measure drawn exactly at a limit counts alike everywhere
(`auto_contacts.SLACK`): a gap of exactly 2.0 mm holds nothing alone, but beside a shaft in its bore it holds it along its axis.

## Input – `auto_contacts.Part` and `Shape`

```python
Shape(points, tris, face_starts=None, axes=None, axis_faces=None, axis_radii=None)
Part(key, name, shape, matrix)
auto_contacts.from_blender_like(points, tris, face_starts, axes, axis_faces, axis_radii) -> Shape  # flat lists
auto_contacts.from_cache(folder) -> list[Part]          # an import's cache (tree.json + meshes.npz); tests, tools
```

| Field | From a Blender part (0754) | Notes |
|---|---|---|
| `Shape.points` (n, 3) | `me.vertices` `co` (`foreach_get`), the mesh's own coordinates | one `Shape` per **mesh**: copies share it, its faces are read once |
| `Shape.tris` (t, 3) | `me.polygons` `vertices` (an imported part is all triangles, in the import's order) | wound outwards; a mirrored part (negative determinant) is fine |
| `Shape.face_starts` | `me["fr_face_starts"]` | None: the whole mesh is one face (then no flat faces are found on a curved part) |
| `Shape.axes` (k, 7) | `me["fr_axes"]` (7 numbers a row: point, direction, radius) | a line's radius there is the LARGEST of its faces |
| `Shape.axis_faces` (m, 3) | `me["fr_axis_faces"]` (first triangle, count, axis row) | |
| `Shape.axis_radii` (m,) | `me["fr_axis_radii"]` (`core/axis_radii.of_mesh`) | each round face's OWN radius (task 0608); missing: measured from the face's points |
| `Part.key` | `ob["fr_uid"]` (or the object's name) | unique; the finder sorts by it, so the list's order never changes the answer |
| `Part.name` | the CAD name (`ob["fr_name"]` / `build.PROP_NAME`) | the fastener rules read it (`core/fasteners.parse`) |
| `Part.matrix` (4, 4) | `ob.matrix_world` (in the CAD pose: `logic.world(ob)` for a hidden part) | |

Give every visible part of the model (or of the selection, see `chosen`). Parts without triangles are skipped.

## The call

```python
finding = auto_joints.find(parts, chosen=None)
```

`chosen`: indices of the parts the user picked – the finder then reads only those and the parts that touch them,
and proposes only joints with a chosen part on one side (CLAUDE.md: an action touches only the parts it affects).
Same answer every time: the order of `parts`, Draft or Normal import, and the whole model moved or turned do not
change the proposals (tests).

## Output – `auto_joints.Finding`

| Field | What |
|---|---|
| `parts` | the list given |
| `chosen` | the part indices looked at |
| `contacts` | `[auto_contacts.Contact]` – a, b (part indices), kind flat / round / line, touching, direction, point, area, gap, radius, hole_radius, shaft, length, normal (below) |
| `bodies` | `[Body(index, parts, volume, base)]` – parts that move as one; `base` = the body the walk starts from |
| `proposals` | `[Proposal]` in the order to make them (below) |
| `times` | seconds per step: pairs (boxes and near pairs), contacts, bodies, joints, total |
| `notes` | plain-word lines (e.g. "3 parts touch nothing: put with the nearest part") |

`Finding.joints()` = the slide and turn proposals; `Finding.get(id)`.

### `Contact` (world metres)

| kind | `direction` | `point` | others |
|---|---|---|---|
| flat – two faces facing each other | a's face normal, towards b | middle of the shared area | `area` m², `gap` m (0 when touching) |
| round – a shaft in a bore on one line | the axis (sign free) | middle of the overlap, on the axis | `shaft` = the part index that is the shaft, `radius` / `hole_radius`, `length` |
| line – a round face lying on a flat (a roller) | the roller's axis | middle of the line on the flat | `shaft` = the roller, `radius`, `length`, `normal` = the flat's normal towards the roller |

`touching` = the gap is at most `TOUCH` (0.05 mm). A line contact is kept only for a **roller**: a part with a line
contact and a bore or shaft on the same axis round a third part (its axle). Other line contacts (a bolt beside a
face, a bar lying on a plate) are dropped.

### How bodies and joints come about (in short)

1. Fasteners by name glue what they touch.
2. What each pair still lets move (`auto_joints.motion`): fixed, plane (rests on), slide (a guide: two faces facing
   each other with play, or two parallel shafts), turn, cyl (a bare shaft in a bore), roll.
3. Pins join the side they overlap most; a roller joins its axle.
4. Bodies that rest on or are fixed to each other join, biggest contact first – a body that joined is judged again
   at once with its new contacts, so a carriage between two rails is a slide, not part of the bed.
5. A shaft in a bore with two radii is a piston (slide); a telescopic stage on a piston's line, and a bare shaft
   crossed by a pin square to it within 15 mm, slide too; other bare shafts turn.
6. A walk from the biggest body gives the order and `rides_on`; loops become mechanisms, a slide line with a pin at
   each end a cylinder.

### `Proposal`

| Field | What |
|---|---|
| `id` | "J1", "J2" … joints in the order to make them; "C1" … cylinders; "M1" … mechanisms |
| `kind` | `slide` / `turn` / `cylinder` / `mechanism` |
| `origin`, `direction` | the axis, world metres (unit direction). A slide's origin is the middle of its contact |
| `moving` | part indices that move: the moving body **and everything that rides on it** |
| `against` | part indices of the body it moves against |
| `rides_on` | id of the joint below it, "" when it stands on the base |
| `why` | plain words: what was seen ("a shaft Ø40.0 in a bore Ø40.1, 60 mm long") |
| `doubts` | plain words: what speaks against it, "" when nothing ("only 0.4 mm of clearance seen") – no percentage |
| `source` | "shape", or "name" (0753): a name said it – alone, or deciding what the shapes left open (its `why` then ends "; the shapes say so too (…)") |
| `part_of` | the id of the cylinder / mechanism that makes this joint itself; "" = made as a joint |
| `members` | a cylinder's / mechanism's joint ids |
| `alternatives` | ids of other proposals for the same place (two candidates shown side by side, 0749): a name proposal and the shape proposal it disagrees with name each other (0753); show both, untick the name one by default only if you want the shapes first – both have `doubts` saying so |
| `bodies` | (moving body, other body) indices into `bodies` |
| `cylinder` | a `Cylinder` for kind cylinder (below), else None |
| `mechanism` | a `Mechanism` for kind mechanism (below), else None |

## Making them (0754) – what the app's functions need

Make in the list's order; skip what the user did not tick and anything whose `rides_on` was not made (or make it
on the base and say so).

**A joint** (`kind` slide / turn, `part_of` ""):

```python
joints.create(scene, "ROTATE" (turn) | "SLIDE" (slide), objs=[objects of p.moving], origin=Vector(p.origin), direction=Vector(p.direction))
```

`objs` = the objects of
`p.moving` (`joints.create` drops members inside other members). Leave `base` None and `stack` True: made in this
order, a joint whose parts already move with the joint below it **rides on it** (`stack_info`) – exactly
`rides_on`. A turn's origin is a point on its axis; a slide's origin only places the arrow.

**A cylinder** (`kind` cylinder, its member joints have `part_of` = its id and are **not** made as joints):

```python
c = p.cylinder
cylinders.create(scene, barrel=[objects of c.barrel], rod=[objects of c.rod],
                 barrel_pin=(Vector(c.barrel_pin[0]), Vector(c.barrel_pin[1]), <an object of c.barrel_carrier or c.barrel>),
                 rod_pin=(Vector(c.rod_pin[0]), Vector(c.rod_pin[1]), <an object of c.rod_carrier or c.rod>),
                 stages=[objects of c.stages],
                 barrel_carrier=<an object of c.barrel_carrier> or None, rod_carrier=<an object of c.rod_carrier> or None)
```

The pins are (origin, direction, the clicked object) as a click would give them. A cylinder's arm joint (the turn
the rod's end sits on) is an ordinary joint of its own and is proposed as one.

**A mechanism** (`kind` mechanism, its member joints have `part_of` = its id):

```python
m = p.mechanism
linkages.create(scene, m.kind, links=[[objects of link] for link in m.links], base=<an object of m.base>,
                drive=<an object of m.links[m.drive]> if m.drive >= 0 else None)
```

`m.kind` is one of `blender/linkages.KINDS`' keys (SCISSOR, FOURBAR, SLIDER, OTHER).

## Names and bought parts (task 0753, `core/auto_names.py`)

Step 2c of `find`. Nothing new to call: the same `Finding`, some proposals with `source="name"`.

- **What a name says** – `auto_names.role(name)`: one of `shaft`, `slew` (slewing bearing), `rotary` (rotary actuator),
  `swivel`, `hinge`, `barrel`, `rod`, `cylinder` (a cylinder drawn as one solid), `carriage`, `rail`, `bearing`,
  `tool`, or None. English, Dutch and German words and compounds (`WORDS`, `*`-words are word endings: ANTRIEBSWELLE),
  supplier codes (`CODES`: HGR20 rail, HGH20CA carriage …), then `core/part_types`' own types (`TYPE_ROLE`); words that
  keep a part out (`NOT_ROLE`: a cylinder's PIN, a CONNECTING ROD, a SWIVEL CASTER …). Fasteners, "Part12", drawing
  numbers: None – they add nothing.
- **Pairs** – `pair_rule`: carriage + rail slide, rod + barrel / cylinder slide, shaft + bearing turn. Such a pair is
  never glued for fitting with no play (step 1) nor taken as a pin (step 2); a carriage gets ONE link, to a named rail
  first, else to the longest partner (doubt: "… is not named a rail"); its direction is square to the rail's narrowest
  width. A bearing a named shaft turns in is held in its housing (whichever ring turns).
- **Bought parts drawn as one solid** (`BOUGHT`: slew, rotary, swivel, hinge, cylinder): the axis of its own largest
  round faces (or, with none – a B-spline ring –, of its shape's spread, with a doubt); the parts within 3 mm split into
  two sides – a hinge round its axis, the others along it – per body (its fasteners glue only their side: step 1 leaves
  a bought part out); the side with the bigger body stays with it (doubt when the two are about as big), the other
  turns (slides, for a cylinder). Three hinges on one door give one joint.
- **Tools** (`tool`: END MILL, BOOR, FRAESER …) in a zero-play bore the shapes would turn are clamped where they sit,
  with a note.
- A name never overrules a shape reading unsaid: the same joint → the shape proposal gets `source="name"` and says so;
  a different kind on the same two bodies → both, naming each other in `alternatives`, the name one's doubts "the
  shapes say otherwise: J4".
- **Not seen** (the stress model, `tests/test_auto_joints_score.STRESS_EXPLAINED`): a pin hidden wholly inside a solid
  housing, a hook block hanging with no rope drawn, a post standing clear of its base – they touch nothing a name could
  read.

## Limits (0751)

- Travel limits (a rail's length) are not worked out.
- A part drawn overlapping another by more than `TOUCH` (a pressed bearing drawn bigger than its bore) is read as
  touching up to `TOUCH`; deeper overlaps give no contact.
- Bought parts drawn as one solid (a hinge, a slewing bearing): seen by their names only (0753).
- A block between two others with no play (a carriage drawn touching both its rails) is fixed by shape unless its names
  say it slides (0753) – or the user. A part that touches nothing (drawn floating a few mm above its support) is put
  with the nearest body, with a note.
- A fit with zero play (a hub on a shaft, a bearing ring in its housing) may turn: the shape cannot tell a press fit
  from a running one.
