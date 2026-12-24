# Water that moves round things – hand-over note (task 0862a)

For **0862b** (the tick "Moves the water", in the app), **c** (the look), **d** (wheels and tracks), **e** (hulls), **f** (hook,
pipe, cable) and **0861** (sand). Written 23 Dec 2026 with the finished solver. It looks right; it is **no calculation** of
forces, water levels or scour – say so in the guide.

| File | What |
| --- | --- |
| `fresing_render/core/moving_water.py` (`MW`) | `Patch` = the water of one window, `lay` / `without` = into the app's river, `Film` = every picture of an animation. NumPy only, no Blender |
| `fresing_render/core/moving_water_things.py` | `Thing` = a part in the water: how much of every cell it takes up |
| `fresing_render/blender/moving_water_gpu.py` | `CardPatch`, the twin on the graphics card; `patch_class()` = which one this PC gets, `ready()` = why not |
| `tests/test_moving_water*.py` | the author's, the card's and the independent tester's |

Units: metres, seconds, kilograms; world axes, z up. Arrays are (rows = y, columns = x), float32.

## 1. In ten lines

```python
from fresing_render.core import moving_water as MW, water as W
from fresing_render.blender import moving_water_gpu as CARD

cls = CARD.patch_class()                                       # the card's, or the processor's
patch = MW.lay(terrain, W.sync(terrain), "river 1", (x0, y0, x1, y1), 0.05 if cls.CARD else 0.10, cls=cls, fps=24)
pile = MW.Thing(points, triangles, "Pile")                     # its own coordinates, triangles
film = MW.Film(patch, [pile], {frame: [matrix] for frame in …})   # one 4 x 4 world matrix per thing and frame
film.work(frame, seconds=0.03)                                 # in a timer until it says True …
pic = patch.picture()                                          # … then this is the picture at that frame
stay = MW.without(points, triangles, [patch.rect])             # the river's own mesh with its hole
```

## 2. The patch

- `lay(t, water, id, rect, dx, cls=, **kw)`: `rect` moves onto the terrain's grid lines, `dx` onto a whole share of its
  step, so its border lies on edges of the app's own water mesh: **0.0 mm** apart (measured on the mesh, 2e-8 m), and sand
  (0861) lies cell on cell with it. A window outside the ground or beside the water is refused in words (`W.WaterError`).
  Leave about 3 times the thing's width free round it, more behind it. `patch.rect` / `patch.water_id` say what it became.
  The river's flow is made from `st.speed()` with a natural profile across; a pond or lake stands still.
- **Nothing in it = the app's water, to the bit, and no work** (`patch.awake` False). It wakes when a thing touches the water,
  and goes back to sleep when the last wake has gone: from 4 s after the last thing left it is led back, about 12 s at most.
- `kw`: `fps`, `foam` and `spray` (gains, 1 = as it comes, 0 = none: the slider **Foam**), `waves` (the small waves), `manning`
  (the bed's roughness), `seed`.
- `patch.key()` = the water it lies in, as text: the same key = the same water.
- **What is drawn**: `picture()` → arrays on the cells' **corners**, (ny + 1) x (nx + 1), corner (0, 0) at `x0, y0`, `dx` apart:

| Key | What |
| --- | --- |
| `z` | the water's height (world, m); at the border exactly the river's own |
| `depth` | m of water (for its colour and see-through, as `fr_depth`) |
| `foam` | 0 … 1, white where water breaks, 14 % left after 2 s |
| `stir` | 0 … 1, how much the water differs from the river's own (ripples there) |
| `cloud` | kg/m² of stirred-up soil |
| `c1`, `c2`, `mix` | how far the surface's pattern has drifted (m, x and y), in two phases; picture = `mix` x pattern(x − c1) + (1 − `mix`) x pattern(x − c2): it flows without ever smearing |
| `spray` | (places n x 3, speeds n x 3, radii n), at most 6,000 points |

  Where the bed is dry `z` lies just under the ground: draw the whole grid, the ground hides it. Under a thing the water is
  drawn as high as beside it: the thing hides it.

## 3. A thing

`Thing(points, triangles, name, wheel=0, axle=None)`: evaluated mesh in the thing's own coordinates, made **once**; only its
matrix changes per picture (keep the object: its shape is read at every 0.02 rad of lean and kept, ~10 ms a reading for a
pile, ~0.1 s for a 6 m hull; then 1 – 5 ms a picture, 14 ms for a 30 m hull). **One mesh in many places** (four wheels, ten
piles) = the same `Thing` in the list as often as it stands there; keep its order in the list from picture to picture. A part that
changes its shape is a new `Thing` with a new `Film`.

- **How much of a cell:** the shape is read as upright columns and laid over the cells by area. Its volume under water stays
  within 0.5 % while it slides and 1 % while it turns; creeping 2 mm changes a cell by 2 mm's worth.
- **Hulls:** open ones keep the water out until their lowest rim is under water – pitching and rolling counted –; then they
  fill in about a second and stay full until they are out of the water. Every hold fills by itself: a small wet pocket at the
  stern does not sink the ship. A well right through (moonpool) and the bore of an
  open pipe stay water. **An open pipe that stands in the bed** (its foot in the ground, its top over the water, upright: a pile, a
  sheet-pile box) holds the river up like a solid one (0862c, `Columns.bore`); the water inside is not taken away. One that leans
  still lets the river through.
- **Several solids in one mesh** (a pier on its footing, stacked stones) count together, also what is under the ground.
- **Thin things** (thinner than about two cells) drag the water along and make a ring: a 10 cm cable at 1 m/s 1 – 2 cm at
  10 cm cells (the study's prototype: 35 cm).
- **A wheel:** `wheel` = its radius (it throws more spray), `axle` = the direction it turns about in its own coordinates:
  its spin then changes nothing (0847's rig knows both).
- Several rigid parts of one machine: one `Thing` each. Side by side in a cell they add up, inside one another they do not.
- `None`, not a number, a flat matrix, no triangles = not there.

## 4. A film

`Film(patch, things, path, settle=3, keep_mb=400, ground=None, cloud=None)`; `path` = {frame: [matrix per thing]} for every
frame from the first to the last.

- **The same input gives the same water, bit for bit**, played or jumped to (processor). The first picture has already
  flowed round the things for `settle` seconds.
- `work(frame, seconds)` works for about that long and says True when the frame is there; `todo(frame)` = pictures still to
  do (0 = at once). Call it from a timer with ~0.03 s: the view stays free. `at(frame)` waits for it.
- `set_path(path)` after any change of the animation: only what comes after the first changed frame is thrown away (it says which).
  `changed(frame)`: the same for the ground or the cloud.
- **A river edited later:** lay the patch again and `film.set_water(new)`: True = another water, everything again; False =
  the same. The river's mesh is written with `without(…)` **every time** it is written, never cut once.
- **`keep_mb` is a limit**: the newest pictures, and marks along the whole film (every 8 frames, further apart when they
  do not fit). A state costs ~1.7 MB at 140 x 130 cells.
- `ground(frame)` → the ground at the cells' middles then (or None: as laid); `cloud(frame)` → soil stirred up in that picture
  (kg/m², per cell) or None.
- **Dragging a part live** (no film): `patch.start(things)` once, then `patch.frame(things)` per picture. Several pictures' worth
  of way in one call is fine.

## 5. With sand (0861; study 0796, section 8)

One order per picture: the parts' places → sand → water. The water reads the ground at every picture (`frame(bed=)`), so a
rut fills by itself; it never writes it. It carries the cloud (`frame(cloud=)` adds) and says what settled where in this
picture: `patch.settled` (kg/m²; 5 % a second falls). None is made or lost: `cloud + settled + cloud_out` = what came in.
Per cell for sand and wet tracks: `patch.depth()` (m), `patch.uc`, `patch.vc` (m/s).

## 6. Measured (web machine, 4 cores, one used)

| What | Measured | The book / the limit |
| --- | --- | --- |
| A picture, 14 x 13 m of river at 10 cm cells (140 x 130), a pile 0.8 m thick | 20 – 24 ms | 25 ms |
| the same at 5 cm (280 x 260) · 40 x 16 m at 10 cm (400 x 160) | 85 – 125 · 60 – 72 ms | – |
| A 6 m hull that pitches and rolls at once, shape readings included | 39 ms a picture on average, 89 at most | – |
| `picture()` · `lay()` at that size · first reading of a shape, then per picture | 2.6 · 25 · ~10, ~1 ms | – |
| The card's twin against the processor (software card): height · speed · foam | 0.0006 mm · 0.03 mm/s · 0.000003 (the tester's 18 cases: at most 0.4 mm) | – |
| Border against the river's mesh | 0.00002 mm | 0.0 mm |
| Closed box with a wheel racing round and 5,000 drops: water gone or come | 2 parts in 100 million | 0 |
| Dam break (30 cm on a dry bed), mean error | 3 mm | Ritter |
| Rise before a pile at 0.6 · 1.2 · 2 m/s in 0.6 m of water | 25 · 87 – 100 · 248 mm | v²/2g = 18 · 73 · 204 mm |
| V behind a fast body in shallow water (Froude 1.75) · in deep water | 33.5° · 19.7° | 34.9° · 19.5° |
| Swirls behind a pile (Strouhal number) | 0.16 – 0.27 | about 0.2 |
| A pile that creeps on at 0.1 m/s, largest change between two pictures (5 cm cells) | 3 mm | – |

## 7. What does not fit (say it, do not hide it)

- **Not tried on a real graphics card.** Every machine so far had a software one. `ready()` works out a small case on both and
  takes the processor when the card's answer is 1 mm or more off.
- **Swirls:** behind a pile that stands exactly in the middle between cells in dead even flow they hardly start (nothing
  disturbs it); a hand's breadth beside, or a river's bend, is enough. At high speed they come somewhat too quickly.
- **A thin wall** (thinner than two cells: a sheet-pile wall, a plate on edge, a bucket's sides) lets water seep through as
  a drag, it does not dam. Of a river against a plate right across it, at 10 cm cells, this much runs through: 5 cm thick
  91 %, 10 cm 88 %, 20 cm 39 %, 30 cm nothing. Take cells of a third of the wall's thickness, or give the wall more body.
- The water is one height per place: no overhanging wave, no water inside a submerged pipe, none on a deck. A thing
  under water raises the bed; the water that runs under a floating hull is worked out as a shallower channel.
- Water in a **well right through a hull** and in a hull that ran full is the river's, not a filling of its own: it moves
  through the hull as if it were not there.
- **Where the app's river is no calm run** (a fall, the mouth of another river, a corner) shallow water would never stand as
  it is drawn: those cells are led back to the app's water all the time (`patch.lead`), as at the border. A thing standing
  right there makes a smaller wake (a pile rose the water half as much), and a rut in such a spot does not fill level. In
  straight rivers no cell is led back; where two rivers meet it was 17 % of the wet cells, at a fall 8 %, at a corner 6 %.
- **Water under a thing that is pressed down onto the bed** stays partly inside it (about a quarter of what it should push
  away at 1.2 m/s): the level round it comes up a little less than it should.
- A body as wide as the river dams it; past its banks the ground decides. The border ring keeps the app's river coming.
- **A film made on the card** and one made on the processor differ in the last digits, and may drift apart after many
  swirls: a film is worked out on one of the two from beginning to end (`key()` differs).
- Wind, rain, waves of a lake's own (0646) are not in it; they are drawn on top.
- One patch lies in one water. Two things far apart: two patches (their windows must not overlap).
