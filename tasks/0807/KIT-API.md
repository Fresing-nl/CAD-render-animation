# The crane makers' building kit (task 0807a)

For the sessions of 0807b – e. Two files in `fresing_render/lifting_model/`, no Blender: **`hooks.py`** (the hook block, the
ball hook, the rope's fixed end) and **`details.py`** (everything else). Everything is invented: no maker's shape, colour,
name or sign – keep it that way.

![Large parts](a/kit_large.jpg)

![Small parts](a/kit_small.jpg)

![Hook blocks: AT-100, CC-300, KB-200](a/kit_hooks.jpg)

## How to use it

```python
from . import details as D
D.add(sup, D.cab(1700, 1000, 1750, door=+1), g.T(x, y, z))          # sup: your sub-assembly, the place: a 4 x 4
D.add(sup, D.hydraulic_hose([(0, 0, 0), (200, 0, 150), (500, 0, 0)], 32))
```

- Each function takes a few numbers in mm and gives a **list of `Part`** in its own frame (the frame is in its docstring).
  Two are **shapes** to `g.fuse` onto a rod or a barrel: `cylinder_eye`, `cylinder_gland` (they move with it: one part).
- **The same list added twice is one mesh in the app:** make a tyre once, add it at every wheel. Never call the function in the loop.
- **Every part is one closed solid** and no part of one list lies inside another. Against your own parts: `tools/model_overlaps.py`.
- **`light=True`** = the same outside size, few triangles, for far away and the 3D page. The app has no switch between the
  two yet (it would be in `blender/lifting.py`): build your crane so that one flag reaches every call.
- **Names decide the look** (`core/part_types.py`), so keep them. "OPERATOR CAB" gets the dummy's beige look (an operator is a
  person there) – the kit says "CRANE CAB". Paint stays the CAD's paint for names with WINCH / SHEAVE, LABEL / NAMEPLATE,
  STAND, HANDRAIL, LADDER, LAMP; a "PLATE" or "FRAME" inside `HOOK BLOCK.ASM` turns into bare steel.
- **Centres of gravity:** the 12 classes have fixed numbers (`cogs.py`), more detail never moves a chart. A crane made from
  other numbers is still measured from its shapes (`common.group_cogs`), where a part with the word CAB counts at 15 % of its
  volume because today's cabs are solid blocks. With the kit's hollow cab, take that share off (`common._weight`) and
  compare the made crane's centre of gravity before and after.

## `details.py`

| Function | What you get | Frame |
| --- | --- | --- |
| `cab(length, width, height, color, door=±1, name)` | shell with rounded corners, leaning windscreen, glass on all sides and in the roof, door seam + handle, seat, two consoles with joysticks, wiper | floor's rear edge in the middle, +x forward, +z up |
| `ladder(height, width=400, rung=280)` | side bars, round rungs, brackets to the wall | foot in the middle; the climber on +x, the wall at x = −150 |
| `steps(count, width, rise=250, run=200)` | side plates, open treads | foot in the middle, you climb towards −x |
| `handrail(points, height=1100, d=42, every=1500)` | posts, top rail, knee rail, toe board along a line of points | the points' own |
| `work_lamp(size)` | housing with cooling ribs, bracket, lens | bracket on z = 0, shines along +x |
| `beacon(d)` | black foot, amber dome | stands on z = 0 |
| `mirror(width, height, reach)` | head, glass, bent double arm | arm's foot at the origin, out along +y, glass looks along −x |
| `hydraulic_hose(points, d)` | a smooth hose through the points, crimped fittings at both ends | the points' own |
| `cylinder_eye(pin_d, width, neck_d, neck_l)` → shape | the eye at a rod's or barrel's end, bored for its pin, grease nipple | pin along y, neck along +x |
| `cylinder_gland(barrel_d, rod_d, length)` → shape | the barrel's head with its ring of bolts | from the barrel's end along +x |
| `pin(d, length)` | pin with collar, keeper plate, two bolts | along y, centred |
| `winch(drum_r, width, rope_d, layers, name)`, `winch_foot(…)` | drum with rope grooves and flanges, two stands, gearbox, motor. The drum is `<name> DRUM` (`HOIST WINCH DRUM` is the name the app reeves from) | drum along y; feet `winch_foot(…)` below |
| `tyre(r, w, rim_r)`, `wheel_rim(r, w, nuts)` | tyre with grooves and shoulder blocks; rim with dish, holes, hub, nuts | axle along y, outside +y (turn 180° for the other side) |
| `stripe_box(w, h, t)` → shape | the black part of hazard stripes, to lay on a yellow face | corner at 0, 0; z 0 … t |
| `load_plate(text, w, h, t)`, `stencil(…)` | a plate with letters cut out: digits, "t", "SWL", ". ! -" | centred, read from +z |
| `warning_sign(size)` | triangle with "!" | centred, read from +z |

Helpers for your own shapes: `rounded(points, r)` and `inset(points, d)` (a polygon with round corners, made smaller),
`round_rect`, `hull` (round two circles), `across(profile, y0, y1)` (a side view made solid across the crane), `forge(stations)`
(a forged bar whose section changes), `bolt_head(d)`, `hex_profile(af)`.

## `hooks.py`

- `spec_of(c)` – a hook block's numbers from a crane class or a made crane: its kind (`single`; `double` from 160 t; `ball` on
  one fall), sheaves, axle and rope from the crane's own reeving (`equipment.reeving`), so the app's drawn rope runs in them.
- `block(spec)` → rows (Part, 4 x 4), the hook point (the seat) at the origin, sheave axle along y.
- `common.hook_tree(…, H.spec_of(c), swings=…)` hangs it, as the three makers do now.
- **The rope's fixed end:** `hook_tree(…, fixed_end=True)` adds a wedge socket on a link where the app ends the rope at the head.
  **Off today:** no boom head leaves room for it (overlaps of 5 – 50 mm). 0807b and c draw new heads: leave the place free
  (y = (head sheaves + 1) / 2 x their pitch, x = −the head sheave's radius from its axle) and switch it on. A
  knuckle boom's rope ends at the ball, which has its wedge socket already.
- `sheave_shape(rope_r, rope_d, width, bore, holes)` – a sheave with web and holes (`common.sheave_part` uses it: the head sheaves
  got it too).

## Hang the pieces upright

`details.upright(rows)` draws every turn into the shapes, so the rows only move them. Use it on what you add to a crane: the web
3D model keeps turns in 16 bits, and neighbours at different turns came apart by 0.6 mm on an AT-40's page with the boom far
out (more on a taller crane). Equal turns of one piece still share one shape. The hook blocks go through it already.

## Cost (normal detail, as the app reads it)

| Piece (size on the sheets) | Triangles near | light | STEP KB near | light |
| --- | ---: | ---: | ---: | ---: |
| hook blocks AT-100 + CC-300 + KB-200 | 127,360 | 36,530 | 2,256 | 1,121 |
| `cab` | 9,548 | 1,720 | 405 | 142 |
| `ladder` | 1,292 | 164 | 44 | 51 |
| `steps` | 424 | 124 | 118 | 40 |
| `handrail` | 2,981 | 168 | 145 | 56 |
| `winch` | 82,524 | 1,492 | 455 | 29 |
| `tyre` | 13,552 | 2,208 | 567 | 9 |
| `wheel_rim` | 14,398 | 1,204 | 401 | 10 |
| `work_lamp` | 1,372 | 520 | 79 | 32 |
| `beacon` | 13,408 | 1,322 | 19 | 9 |
| `mirror` | 2,306 | 520 | 46 | 32 |
| `hydraulic_hose` | 9,768 | 1,771 | 140 | 13 |
| `cylinder_eye` | 3,131 | 544 | 36 | 35 |
| `cylinder_gland` | 1,240 | 688 | 11 | 8 |
| `pin` | 1,764 | 164 | 44 | 5 |
| `stripes` | 140 | 140 | 46 | 46 |
| `load_plate` | 840 | 252 | 129 | 14 |
| `warning_sign` | 100 | 100 | 38 | 38 |

The winch is the heaviest (every turn of rope is drawn, three layers): use the light one where a cover or the counterweight hides it.
All 12 cranes made again are 66 MB as plain files, 13 MB as they are shipped (packed, below); a test keeps them under 20 MB.

Pictures and numbers: `~/venv/bin/python tools/crane_pictures.py <folder> --kit`. Tests: `tests/test_lifting_hooks.py`.

**Gear a crane carries (0807b, `lifting_model/stowed.py`):** `duty(rated)` = what a crane of that rated load carries (slings, shackles,
wire); `sling_frame`, `shackle_rack` (heavy gear), `wooden_mats`, `outrigger_mats`, `wire_sling`, chest, cones, chocks, extinguisher, tanks, horns, aerials,
`head_mast`. Always size it with `duty`: no light slings on a big crane. `_bar` draws a round bar with ten flats: a true torus costs
nine times the triangles. A new kind of gear adds its name to `common.STOWED` (its weight is not counted).
## Added by 0807c

- **The rope's fixed end** hangs in a sub-assembly of its own, `WEDGE SOCKET.ASM`, inside the hook swing: "Set up a crane" takes a
  sub-assembly for a hook swing only while it holds three things at most (rope, fixed end, block) – keep it so.
- **Is a shape sound in a STEP file?** Look at it where it is drawn (its location taken off): placed 100 m up, OpenCascade's check can
  call a face of the hook wrong because of its own rounding.
- **`lattice.py`**: a lattice boom's pieces, x along the boom: `section(L, e0, e1, rc, rl)` (one welded solid between its pins; `e0` / `e1` =
  half across, up, down), `coupling(rc)` (the pin joint between two chords), `split(length, W)` (base, inserts, head), `slim(shape)`
  (simpler curves where round tubes meet: a quarter of the file size, within 0.3 mm) and `sound(shape)` (repairs a faulty edge).
- **The rope's fixed end** hangs on a link on the side away from the sheaves (`hooks.fixed_point`): between a head's cheek
  plates it needs `(heads + 1) / 2 x pitch + 3.6 x rope` from the middle.
- **`extras.py`**: accessories, each a list of `Part`s standing on its own origin: `locker`, `sling_rack`, `shackle`, `fuel_tank`, `extinguisher`,
  `status_lamp`, `camera`, `wind_meter`, `tools_on_rail`, `cooler`, `jack`, `power_pack`, `catwalk`; `tier(rated)` = the size class 1 – 4. Their names are in `NAMES`
  (they weigh nothing in the weight centre).
- **Part names choose the look twice:** `core/part_types.py` sorts by whole words (the textile slings of the crawlers are `SOFT LOOP`) and
  `core/condition.py` says how it wears (below).
- **`tools/crane_pictures.py --condition NEW,SLIGHT,WORN`**, shots `store` and `rack` (the storage platform).

## Added by 0807d

- **`truck.py`**: the truck under the KB cranes (frame, axles, wheels, cab, tanks, mudguards, bed, lamps), all from one `T(…)` of
  numbers. `tyre(r, w)` and `rim(…)` there are the cheap wheels: a truck has 6 – 14 of them.
- **Hollow cabs, tanks and frames move a made crane's centre of gravity** (the KB truck's by up to 0.7 m), and with it its charts.
  For the KB cranes `knuckle_mass.py` keeps the old plain solids just for weighing (`make.cogs_of`). Do the same for AT and CC.
- **`truck_gear.py`**: storage and accessories by size (`level(moment)` 0 … 3): `toolbox`, `mats`, `extinguisher`, `chocks`, `oil_cooler`,
  `winches`, `lamps`. **`stored_gear.py`** (round 3): `chain_sling`, `round_sling`, `web_sling`, `shackle`, `peg`, `lifting_beam`, `chest`, `radio`. Free to use
  for AT and CC. Never fuse two crossing round bars: their meeting curve costs ~100 KB; a chain is ONE link placed many times.
- **Names also decide a part's group and colour:** SLING, SPREADER BEAM, TOOL, REMOTE CONTROL and RAIL took parts out of their colour.

## One of each (0848)

- **One STEP writer:** `common.write_step` → `step_small.shrink`: every point, direction, line, plane and curve is written once, points
  with 9 decimals of a mm, the rest with 13 digits (7 made some shapes faulty when read back): the same shapes, much smaller. Placements of the tree are never shared.
- **The classes are shipped packed:** `make.write_class` writes `<class>.step.gz` (`importer/packed.py`); a made crane stays a plain
  `.step`. Every other piece of code says `<class>.step`; who opens the file or looks whether it is there asks `packed` (`isfile`,
  `on_disk`, `read_bytes`, `copy`, `plain`).
- **Condition (New · Slightly worn · Worn out)** goes by part names: `core/condition.py` `role_of(name)` → a role of `ROLES` (SLIDE, FRAME,
  FOOT, TREAD, …), first match wins. A new part: plain names (… PIN, … BRACKET, … CYLINDER ROD), look at `role_of` and at one worn
  picture (`tools/crane_pictures.py --condition WORN`); a name no rule knows goes by its material.
- **The drum** the app draws has the size in the crane's file (`reeving.drum` `r`, `w`): leave that room between the winch's stands.
