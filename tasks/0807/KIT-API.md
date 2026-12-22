# The crane makers' building kit (task 0807a)

For the sessions of 0807b – e. Two files in `fresing_render/lifting_model/`, no Blender: **`hooks.py`** (the hook block, the
ball hook, the rope's fixed end) and **`details.py`** (everything else). Everything is invented: no maker's shape, colour,
name or sign – keep it that way.

![Large parts](a/kit_large.png)

![Small parts](a/kit_small.png)

![Hook blocks: AT-100, CC-300, KB-200](a/kit_hooks.png)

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

## Cost (normal detail, as the app reads it)

TABLE

Pictures and numbers: `~/venv/bin/python tools/crane_pictures.py <folder> --kit`. Tests: `tests/test_lifting_hooks.py`.
