# The laid cable – hand-over note (task 0870a → 0870b)

`fresing_render/core/land_lay.py`: cables that lie on the ground before a driving machine, run over it and go down through one
guide into the slot behind it. No Blender; metres, radians, NumPy. The cables lie still in the world, the machine moves along
under them. **It looks right; it is no calculation of forces** – never call it one in a text.

Pictures of the numbers: `lay_sheet.png` (made by `make_sheet.py`). Tests with an invented machine: `tests/test_land_lay.py`,
`tests/test_land_lay_break.py`.

## In

```python
from fresing_render.core import land_lay as L, paths as P

lay = L.lay(poses,                    # (F, 4, 4) the machine's coordinates -> the world, one per picture
            cables, guide,
            ground,                   # f(x, y) for arrays | a number | None: the heights BEFORE the machine came
            depth,                    # metres from that ground to the slot's bottom at the mouth: one, (F,), or None = the
                                      # guide's mouth itself lies on the bottom
            forward=(1, 0, 0),        # the way it drives, in its own coordinates
            behind=20.0,              # metres that lie behind the mouth already at picture 0 (0: the end is just there)
            draw_from="ahead")        # which end moves when the middle needs more or less: "ahead" | "behind"
```

- `L.Cable(thickness, wheels, name, ahead, line, pickup, bend, rims)` – `wheels` = `paths.Wheel(centre, axis, radius, side)` in
  the machine's coordinates in the order the cable meets them, **from the front** (as `paths.wheel_for_cable` makes them: the
  radius is that of the cable's middle). Centre and axis (3,) or (F, 3). `ahead` = metres before the machine at picture 0
  (None: it never runs out); `line` = (n, 2) where it lies on the ground (None: under its first wheel's way); `pickup` = metres
  before the first wheel's middle where it leaves the ground (None: from the wheel's height); `bend` = its smallest bend radius
  (None: 15 x its thickness); `rims` = each wheel's radius where the cable runs, for its turning only.
- `L.Guide(mouth, width, entry, radius, arrange, order, gap)` – `mouth` = the middle of the slot's bottom where the cables come
  out, `entry` = the middle of its top, (3,) or (F, 3). **Give `entry`** (the clicked top of the guide); without it a place over
  the mouth is taken. `arrange` "beside" (as few layers as fit) or "over" (a pile). `order` = the cables' numbers left to right /
  bottom to top; None = as their last wheels lie, so none has to cross another: the setting to start with.
- All 1–8 cables that share a guide go into **one** call: their places in the guide belong together.

What cannot be raises `L.LayError`; its text is a sentence for the user. What goes but is worth knowing is in `lay.notes`.

## Out

`lay.cables[i]` is a `Laid`, in the order given; `lay.mouth` (F, 3) and `lay.depth` (F,) are the slot's bottom at the mouth
(0870c cuts there); `lay.layers`; `lay.gaps(every)` = the nearest place of every two cables.

| Wanted | Ask |
| --- | --- |
| the whole cable at picture f | `p, metres = c.at(f)` (~0.3 ms) |
| one place on it through the film (a stripe, a label, a joint sleeve) | `c.mark(metres)` → (F, 3) |
| how far each wheel has turned about +its axis | `c.turn` (F, wheels), rad |
| drawn in (+) or given back (−) since picture 0 | `c.drawn` (F,) |
| the tightest bend per picture · of all | `c.smallest` (F,) · `c.tightest` = (radius, picture, metres, place, words) |
| metres that lie behind the mouth | `c.lies` (F,) |
| a picture without a way over the wheels | `c.ok[f]` False: the last good way is shown |

Metres count from the end **before** the machine (0) to the end that was laid first (`c.length`).

**Draw it in three pieces** – only the short middle changes its shape:

1. `c.ahead` (a `Line`: `points`, `s`), one still mesh, shown from `ahead_from[f]` to `ahead_to[f]` metres of its own `s` (nothing
   when to <= from).
2. `c.middle` (F, n, 3), the same number of points in every picture: a slice per picture, as `blender/paths.py` does.
   `middle_s` = metres along it. **At the film's two ends** a cable can end inside it: `at(f)` cuts there.
3. `c.versions[c.version[f]]` (a `Line`), still too, shown from `laid_from[f]` to `laid_to[f]`. Nearly always one version; a new
   one starts when the machine went back and on along another way. What lies behind that place is the same in both.

Stripes must hang on the cable's metres, not on a piece's own `s`: on 1. metres = `ahead_to[f] - s`; on 2. metres = `length -
lies[f] - (middle_s[f, -1] - middle_s[f])`; on 3. metres = `length - (s - laid_from[f])`. On the laid line that is the same number
in every picture; before the machine too, unless cable is drawn in from there.

## How it behaves

- **At rest is at rest:** what lies in the slot keeps its place and its metres to the last digit; before the machine too when
  it is drawn from behind.
- **Corners:** the ground's and the slot's corners are rounded until the cable bends no tighter than it may – upwards, never
  into the bottom; how far it lies above the bottom is said. Nothing pushes the machine or the slot: a bend, a guide's foot or a
  wheel tighter than the cable takes is **shown as it is and said**, with picture and place.
- **Depth at a standstill:** the tool going down or up on the spot pulls the metres just behind it along; they lie down again
  as it drives on.
- **Back:** the laid cable is taken up again from the same place. On along the same way: the same place again. On along
  another way: a new version behind; before the machine there is one line only, under the **later** way, so the first time the
  wheel goes beside it (said from 1 m). Ways that part by tens of metres look wrong: then give the cable a `line` of its own.
- **Sideways on the spot** (it swings, it turns where it stands): the cables are pulled along with the mouth, nothing is laid.
- **Its end** comes up over the machine and is laid when `ahead` is used up; the machine drives on. While the end is dragged
  up it can bend tighter than the cable may, which is said.
- Time: 5 cables, 1,500 pictures, 200 m of way ~1.5 s (4-core web machine). The first line that needs it: re-run it as a whole
  when a setting changes; there is nothing to keep between two runs.

## Not done here

- A cable is not pushed aside by soil and does not fall when a wall caves in (0870c).
- Crossing its own older line in the slot, or another machine's cable, is not looked for.
- `lay` looks at about ten pictures for cables that go through each other; `lay.gaps(1)` looks at all (~2 ms per picture and pair).
- On a steep way down the guide's foot leaves the slot's bottom at an angle, so its arc dips a little below the bottom ahead of
  the mouth – where the machine's tool is cutting. 0870c's tool shape must reach as deep there.
