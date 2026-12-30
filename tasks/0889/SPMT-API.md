# The self-propelled modular transporter: how to use it (task 0889a)

For 0889b, c, d, e and f. The code is on branch `claude/tender-hopper-s32pmf` until 0889a is on `main`: **start from it** (merge it first).
The examples below are run by `tests/test_spmt_note.py`. Metres and tonnes; x forward, y left, z up. x = 0 the first line, y = 0 the middle of all trains together, z = 0 the ground.

## In one minute

- A transporter is one short text of choices, like a truck (`tasks/0883/TRUCK-API.md`): kind `"spmt"`, one design `"spmt"`.
- **Transporter** = 1 – 4 trains side by side · **train** = modules in a row · **module** = 2 – 8 lines on one bed · **line** = two wheel pairs · **pair** = turntable, bent arm, cylinder, axle, two wheels (four small ones on "wide").
- `spmt_frame.FRAME.layout(sp)` → `Layout`: everything that is known about one, without a mesh and without Blender. **Ask it; do not work places out again.**
- Every pair of a transporter is one mesh, whatever its number of lines; a module of 6 lines is another one. 40 lines cost as many meshes as 6.

```python
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import spmt_frame as F

sp = V.new("spmt", lines=20, trains="two", beside="apart", gap=6.0, height=1.3, wheels="left", radius=60)
lay = F.FRAME.layout(sp)
assert not lay.clashes and len(lay.lines) == 80
```

| File in `core/vehicles/` | What |
| --- | --- |
| `spmt.py` | `TYPES`: one row of real sizes per kind of module, and what follows from them: `swing`, `web_half`, `end_free`, `touch`, `angles` |
| `spmt_frame.py` | the choices, what fits, `Layout`, triangle limits |
| `heavy_parts/beds.py` · `pairs.py` · `packs.py` · `marks.py` | the shapes. **Found by their name**, a file that starts with `_` is not looked at |
| `heavy_parts/_kit.py` | drawing help: `Bench`, `slab` (a plate with holes and broken edges for a third of `kit.plate`'s triangles), `bolts`, `hollow`, `figure` |

## The choices

| Choice | Values | Not said |
| --- | --- | --- |
| `type` | `normal` `light` `heavy` `wide` `wide_single` | normal |
| `lines` | 2 – 100 in a row | 4, or what `modules` add up to |
| `modules` | front to back, `"2"` `"3"` `"4"` `"5"` `"6"` `"8"` or `["spacer", {"length": 6}]` (3 – 9 m) | sixes and fours |
| `trains` | `one` `one_half` (3 m wide modules) `two` `three` `four` | one |
| `beside` · `gap` | `coupled` / `apart` · 0.2 – 12 m between the beds, only when apart | coupled |
| `pack_size` · `packs` · `pack_at` | `big` (25 lines) `small` (12) · how many a train · `rear` `front` `ends` `bed` | big · enough · rear |
| `height` | the bed's top above the ground, `TYPES[…].low` – `.high` | the middle of the stroke |
| `wheels` · `radius` · `crab` | `straight` `left` `right` `crab` `cross` `spot` · metres · degrees | straight |
| `marks` | `numbers` `flags` `boards` `beacons` `night` | numbers |
| `arms` · `wear` | `dark` / `same` · `new` `used` `worn` | dark · new |

All trains of one transporter are of one kind: unlike modules cannot be coupled. Another kind beside it is a second transporter.
What does not go together is refused with a sentence, or gives way (`V.change_said`), as with trucks.

| `TYPES` | Bed wide | Line to line | Bed low – middle – high | Edge thick | Pair at y = ± | Carries a line | Weighs a line | Between coupled trains |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `normal` | 2.43 | 1.40 | 1.15 – 1.50 – 1.85 | 0.18 | 0.75 | 48.8 t | 4.23 t | 0.47 |
| `light` | 2.43 | 1.40 | 1.175 – 1.50 – 1.825 | 0.26 | 0.755 | 40 t | 4.15 t | 0.47 |
| `heavy` | 2.43 | 1.60 | 1.165 – 1.515 – 1.865 | 0.15 | 0.74 | 60 t | 5.15 t | 0.47 |
| `wide` | 3.00 | 1.50 | 0.92 – 1.22 – 1.52 | 0.135 | 0.90 | 45 t | 4.28 t | 0.30 |
| `wide_single` | 3.00 | 1.50 | 1.125 – 1.45 – 1.775 | 0.21 | 1.04 | 48.4 t | 4.6 t | 0.30 |

## The bed: where things may stand, where chains go (0889d)

```python
xs, xe, half, z = lay.free()            # the bed that is free for a load: from x to x, half the width over all trains (the gaps between them included), its height. Packs on the bed are left out.
spots = lay.grid()                      # where a stool or a beam's end may stand
eyes = lay.eyes()                       # (x, y, z, side, train): the eyes for chains in the side blocks, side 1 = left
turn = [s for s in spots if s["over"] == "turntable"]
assert turn[0]["line"] == 1 and turn[0]["half"] == .34 and eyes[0][3] in (1, -1)
```

- `grid()` → `{"line", "train", "side", "x", "y", "z", "half", "strong", "over"}`. **Over a turntable** the deck is closed and carried by a ring and ribs: 0.68 x 0.68 m, the place for a stool.
  **Over a cross beam** (between two lines) a beam of 0.12 m finds steel. Everywhere else the deck is 22 mm with openings: put a beam or a plate under the load.
- A beam **across** all trains lies on the cross beams between two lines, or on the turntables of one line. A beam **along** lies over the turntables: y = train ± `TYPES[…].pair`.
- `eyes()`: one at every end and every boundary between two lines, both sides of every train (one and a half wide: the full bed's left and the half one's right); the hole lies in the side block's outer face. Use the outer ones (y = ± `half`); between coupled trains nobody can reach. `grid()` and `eyes()` leave out what lies under a power pack on the bed.
- `lay.per_line(load)` → (tonnes on each line, a sentence). The load is spread evenly; the sentence ends in `spmt.SAID`: **"An estimate that looks right; it is no transport plan"**. Every number of tonnes the user sees carries it.
- `lay.empty`, `lay.most` = own weight, the most it carries. `lay.count` = lines, all trains together (one and a half wide: 1.5 a line).

## What turns and rises (0889c)

`lay.lines` = every pair: `Line(number, train, side, x, y, turn, driven, half)`, `.node` = its name: `"pair_1_14L"` = first train (from the left), line 14, left; `"pair_1_14hR"` = the half module's pair in that line.

In parts (`blender.vehicles.add(scene, sp, parts=True)`) every pair is seven parts, each on the one before:

| Part | Turns | How far | On |
| --- | --- | --- | --- |
| `pair_1_14L` | upright (z) | ± 135° | `body` |
| `pair_1_14L.arm` | the hinge (y) | what the stroke needs | the pair |
| `pair_1_14L.axle` | leans along the arm (x) | ± `TYPES[…].lean`: 10° (`heavy` 7°, `wide` 8°), then a tyre meets the cylinder | the arm |
| `pair_1_14L.wheel_l` `.wheel_r` | rolls (y) | all the way | the axle |
| `pair_1_14L.barrel` · `.rod` | follow the cylinder's eyes (y) | – | the pair · the arm |

```python
from fresing_render.core.vehicles import spmt
t = lay.t                                                       # the row of TYPES
deg, back, down = spmt.swing(t, 1.30)                           # the arm's angle below level, the axle's x from the turntable, its z below the bed's top
assert abs(1.30 + down - t.r) < 1e-9                            # the wheel stands on the ground
turns = spmt.angles([(q.x, q.y, q.side) for q in lay.lines], "left", 60.0, 0.0, lay.middle)
assert abs(turns[0] - lay.lines[0].turn) < 1e-3
```

- **Bed height:** the shape is drawn at `height`; from there the arm swings `swing(t, h)[0] − swing(t, height)[0]` degrees **down**. In Blender that is a turn of **minus** as many degrees about +Y (0.0 mm off the ground; with a plus the wheels stand 0.7 m too high or too low), and the axle turns back by the same amount. Uneven ground: `h` = the bed's height above the ground *under that pair*; outside `t.low` … `t.high` it runs out of stroke.
- **Steering:** every pair stands square to the line from its turntable to **one point of the ground**. `angles(places, wheels, radius, crab, middle)` for the six ordinary ways; any point `(cx, cy)`: `folded(degrees(atan2(x − cx, cy − y)), side)`.
  `folded` keeps an angle within ± 90°: a wheel rolls backwards rather than turn right round. While it drives an angle must not jump: take the one of the two nearest to the frame before, inside ± 135°.
- **Do two pairs touch?** `spmt.touch(t, height, (x, y, degrees), (x, y, degrees))`. A layout asks it for every pair and its neighbours, those of the train beside it too, and says which lines meet. Within one train crosswise and driving round never do in the middle of the stroke; on the spot they may, and 3 m wide modules with large tyres coupled side by side may when they stand slanting. Crosswise in coupled trains all arms point the same way (`angles(…, close=True)`).
- A long one in parts is many objects (7 a pair). For 40 lines and more key the whole one instead: it is one point cloud (`"FR vehicle pieces"`), a pair's angle is the z of its point's `lean` (radians; shared with a boom's sections, 0891a). The bed's height then needs another `height`: a mesh of its own per step.

## The same wheel pair under other machines (0889b, 0889e)

A shape is asked for by role and id; `modular.Turned` stands it somewhere, turned by `spin` radians:

```python
import math
from fresing_render.core.vehicles.modular import Turned, values

def pair(kind, height, x, y, side, node, degrees=0.0, driven=True):
    m = F.SHELF.get("pair", "pair")
    v = values(m, {}, {"type": kind, "height": height, "driven": driven, "arms": "dark"})
    return Turned(m, v, (x, y, height), (1, side), node, "pair", spin=math.radians(degrees))

p = pair("heavy", 1.5, 0.0, .74, 1, "pair_1_1L", 20)
assert p.key == pair("heavy", 1.5, 9.0, .74, 1, "pair_1_7L").key                # one mesh
```

- **A pair's own zero:** the turntable's middle **on the bed's top**, wheels straight ahead; the ground lies `height` below. It hangs under a flat plate at z = −`TYPES[…].edge` (its ring: Ø 0.68 m). `side` −1 = the right one: the same mesh mirrored.
- **Room for it:** keep clear a round post of `spmt.reach(kind, below)` metres round the turntable's middle, `below` metres under the bed's top. A girder between two pairs: half `web_half(kind, below)` wide.
- Another size of wheel or stroke: add a row to `TYPES` from your own file (`spmt.TYPES["agv"] = spmt.Type(…)`). It does not come into the list of modules the user sees: that list is written out in `spmt_frame.USUAL`.
- Other machines are kinds and designs of their own in `heavy_kinds/<name>.py` with a frame of their own (`modular.Frame`; `SpmtFrame` is the shortest example). Their limits need the kinds they use (`"pair"`; `"pair4"` for the four-tyre one) in `BUDGET` and `FAR`.
- **A bed's own zero:** the middle of its front end, on its top; it reaches back to −lines x spacing. **A power pack's:** the middle of the end that is coupled, on its top; `turn=(-1, -1)` at the front.
- Modules are coupled by a pin at `TYPES[…].eye` below the top, over the bed's end; three plates at the front end, two at the rear.

## Triangles

A line = its share of the bed + two pairs.

| | Close-up | Normal | Traffic | Far |
| --- | --- | --- | --- | --- |
| a pair | 8,950 | 1,350 | 138 | 12 |
| a pair with four tyres (`wide`), kind `"pair4"` | 11,500 | 1,850 | 138 | 12 |
| a module of n lines | 2,400 + 6,700 n | 500 + 1,100 n | 130 | 24 |
| a power pack | 30,000 | 7,000 | 800 | 12 |
| **a line** (module of six, two tyres a pair) | **25,000** | **3,900** | **300** | 28 |

## What a random one obeys (0889f)

`V.random_spec(seed, {"design": "spmt"})` – hold anything: `{"type": "wide", "lines": 12}`. It has no clash by construction. The kind has weight 0: it never comes up among cars and trucks by itself.
`V.problems(sp)` = the sentences of what does not fit, `[]` = fine.

## Rules

- Own badge, name, pattern, colours; links to makers, **no picture of them** in the repository or on a page. Real sizes: `tasks/0889/REF-heavy.md`.
- A size is a number with a step, never a stretched mesh. One owner per file; `modular.py`, `assembly.py`, `vehicle_pieces.py`: only additions, said in the report.
