# The terrain core – hand-over note (task 0627a)

For the tasks that build on it: **0627b** (the Outdoor tab: tiles in Blender, brushes, Map view), **0628** (plants and
rocks), **0629** (roads), **0630** (buildings outdoors), **0631** (water), **0632** (photo grounds), **0634** (saved
areas), **0636** (a real place), **0598 V6** (vehicles on the ground). Written 11 Dec 2026 with the finished core;
changes after that are listed at the bottom.

One module, pure Python + NumPy, no Blender: `fresing_render/core/terrain.py` (`import … terrain as T` below). Tests:
`tests/test_terrain.py`, `tests/test_terrain_breakers.py` (the independent tester's).

Units everywhere: **metres**, x / y on the floor, z up; the machine's floor is z = 0. Nothing in the core formats a
number (`core/units.py` does). Every refusal is a `T.TerrainError` (a `ValueError`) with a plain sentence.

## 1. The settings: one plain dict

A terrain is `T.Terrain`. `meta, arrays = t.to_data()` gives the settings as ONE plain JSON-ready dict and the user's
work as arrays (copies); `T.Terrain.from_data(meta, arrays)` takes them back. `T.store_text(t)` packs both into one
text and `T.from_store(text)` takes it back (§6). `FORMAT = 1`; a higher one is refused in words.

```
{"format": 1,
 "step": 0.5,                        metres between points – "Detail": one of STEPS = 0.25, 0.5, 1, 2; fixed when made
 "tiles": [tx0, ty0, tx1, ty1],      the tile numbers covered (tx1, ty1 not included)
 "seed": 1,                          noise of Roughen and of the paint's ragged edge
 "slots": [{"kind": "grass", "look": "ground:grass", "name": "Grass"}, … 8 of them],
 "stamps": [{"kind": "pad", "id": "pad", "rect": [x0, y0, x1, y1], "z": 0.0, "margin": 2.0, "slope": 6.0,
             "slot": 4, "paint_margin": 1.0}, …],
 "channels": ["trees", …]}           names of the extra arrays (0628 …)
```

- **The area** is whole **tiles** of `TILE` = 64 × 64 cells (32 m at 0.5 m). Tile (tx, ty) reaches from
  (tx · 64 · step, ty · 64 · step) for 64 · step metres: tile numbers are anchored at the world origin and stay when the
  area grows. `T.Terrain.new(width, depth, step=0.5, centre=(0, 0))` covers at least width × depth round the centre.
  `t.rect` = (x0, y0, x1, y1) of the first and last points, `t.shape` = (rows, columns), `t.points`, `t.tile_ids()`.
- **Large is warned about, never refused** (owner's rule): `t.warning()` is a sentence above `POINT_BUDGET` (4 million
  points; about `BYTES_PER_POINT` = 76 bytes a point while working), else "".
- `t.grow((tx0, ty0, tx1, ty1))` covers more tiles, never fewer: the new ground continues the edge's heights, is slot
  0 and has no channel; stamps keep their world places.

## 2. The arrays (float32, `[row = y, column = x]`, row 0 = the south edge)

| Array | Shape | What | Saved |
| --- | --- | --- | --- |
| `t.base` | (rows, cols) | the heights the user made (brushes, Hills) | yes – exact |
| `t.paint` | (8, rows, cols) | the shares of the 8 slots, 0 … 1, **adding up to 1** (slot 0 = "the rest": Erase paints it) | yes – within 1/255 |
| `t.channels[name]` | (rows, cols) | 0 … 1 arrays a later task keeps on the terrain (0628's scatter densities) | yes – within 1/255 |
| `t.h` | (rows, cols) | **heights as drawn** = `base` with every stamp applied | no – worked out |
| `t.shares` | (8, rows, cols) | **paint as drawn** = `paint` with every stamp's paint | no – worked out |

Write `base` / `paint` only through the brushes (§3). A channel: `t.channel(name)` makes it on first use (name: small
letters, digits, `_`, ≤ 24 characters – it becomes part of a mesh attribute's name, `fr_tc_<name>`; a NEW channel
marks every tile dirty: each tile's mesh gains its attribute); write it with
`t.channel_dab(name, x, y, radius, value, erase=False)` (soft round brush, raises towards `value`, never lowers;
`erase` takes it to 0), or write the array yourself and call `t.touch(rect)` (marks the tiles dirty, counts a change).

**What changed:** every change marks its tiles **dirty**; `t.take_dirty()` gives them (sorted) once and forgets them –
the Blender side rewrites just those meshes, the Map view redraws just those windows. A height change counts one
point wider (the normals beside it turn too), so a tile next to a stroke may be dirty although its own points did not
move. `t.version` grows with every change of the ground as drawn, its paint, a channel or a slot (not saved): the
Vehicles lane compares it to know the ground changed under a drive.

## 3. The brushes

| Call | What | `amount` |
| --- | --- | --- |
| `t.dab("raise" / "lower", x, y, radius, amount, hardness=0)` | up / down under a soft round brush | metres at the middle |
| `t.dab("smooth", …)` | towards the mean of the 4 neighbours (the area's outermost points stay) | share 0 … 1 per dab |
| `t.dab("flatten", …, target=None)` | towards `target` (default: the height as drawn under the middle – on the pad, the pad's) | share 0 … 1 |
| `t.dab("roughen", …)` | adds noise of about radius / 3 | metres |
| `t.dab("reset", …)` | back towards z = 0 | share 0 … 1 |
| `t.paint_dab(slot, x, y, radius, amount=1, edge_noise=0.35, hardness=0.75)` | paints a slot, the others give way; `edge_noise` 0 … 1 breaks the round edge | share 0 … 1 |
| `t.hills(amp=6, scale=70, seed=3, keep_flat=25, centre=(0, 0))` | ±amp metres of hills `scale` apart over the whole area, none within `keep_flat` of the centre | – |

- `hardness` 0 … 1 = how much of the radius has full strength (1 = a hard edge: the circle's edge counts as inside).
  Every number must be a number (NaN / infinity refused in words). Every dab returns False when it misses the area
  (nothing changes). Flatten, smooth and reset work on the user's own ground (`base`): next to a stamp
  the stamp still wins.
- **A stroke:** `s = T.Stroke(dab, radius, spacing=None)`; `s.to(x, y, pressure)` for each mouse point. The first dab
  lands where the stroke starts, then one each time the path has gone `spacing` further (a quarter of the brush by
  default) – also when that is longer than one mouse step. `dab(x, y, pressure)` is your function (e.g.
  `lambda x, y, p: t.dab("raise", x, y, 8, 0.1 * p)`). The dabs depend on the path only, never on how many mouse events
  came.
- **Stroke spacing:** dab k lies at k · spacing along the path (multiplied, never added up), a dab within a billionth
  of the path length past the end counts as on it – a path cut into more mouse points gives the same dabs.
- **Deterministic:** the same calls give the same arrays bit for bit on any processor – no `hypot` / `exp` / trig in
  what a brush writes (CLAUDE.md 8, task 0184), noise only from the seed. Keep it so in a stamp kind of your own.
- **Slots:** `t.slots[i]` = `T.Slot(kind, look, name)`; `t.set_slot(i, kind=…, look=…, name=…)` changes one (the paint
  stays; a new kind brings its own look and name unless the slot had others of its own). `look` is an id the Blender
  side builds: `ground:<kind>` (the app's looks, 0627b) or a picker material's id (0632). The **kind** stays when the
  look changes – grip and "what grows here" follow the kind.

## 4. Stamps – how a road, a bump, a building or a pond shapes the ground

A **stamp** owns a piece of ground and is applied on top of the user's work. It can be moved, edited or removed
without leaving a mark: the ground it left is the user's again (tested bit for bit). `t.h` / `t.shares` are worked out
again only inside the stamp's old and new `bounds()`.

```python
@T.stamp_kind("road")                   # registers the kind; from_data / from_store find it by this name
@dataclass
class Road(T.Stamp):
    points: tuple = ((0.0, 0.0), (40.0, 0.0))    # its settings: plain numbers / tuples (to_data writes them as JSON)
    width: float = 5.0
    id: str = "road 1"                           # unique on the terrain
    order = 30                                   # lower first; the pad is 90 (last: the machine always stands level)

    def bounds(self):                     # (x0, y0, x1, y1): nothing outside changes
    def shape(self, X, Y, H):            # heights as drawn at points X, Y given the heights so far H (any shape)
    def paint(self, X, Y, W):            # shares (8, …) as drawn, or None; keep the sum 1 (T._give helps)
    def keep(self, X, Y):                # 0 … 1 scatter allowed (None = everywhere); 0628 multiplies by t.keep
    def base_changed(self, rect):        # a brush changed base in rect: return the rect to work out again, or None
    def check(self):                     # raise T.TerrainError("…") for an impossible setting
```

**A worked example – a road stamp (0629):** its `shape` lifts or cuts the ground to its profile: inside the carriageway
the height is the road's own (the base's heights along the centre line, smoothed – it reads `H` there), on the
shoulders it blends back to `H` over a few metres (`T.smoothstep`). Its `paint` gives asphalt on the carriageway and
gravel on the shoulders (`T._give(W, slot, w)`: weight w of a slot, the others give way). Its `keep` is 0 on the
corridor (no trees on the road). Because its profile follows the ground along its whole length, its `base_changed(rect)`
returns its whole `bounds()` when `rect` meets them – a raise beside the road moves the whole profile. `t.add_stamp(Road(
points=…))`; when the user drags the road, `t.move_stamp("road 1", points=…)` – only the old and new bounds are worked
out, the old place shows the user's ground again. All settings of one `move_stamp` or none: an unknown name (also `id`
and method names), or a value its `check()` refuses, raises and keeps the old settings.

`shape` is called with the grid's points AND with any points (`height_fine`, the Vehicles lane's 5 cm tiles): keep it
vectorised over any shape and exact – never bake a stamp into the grid. Two kinds come with the core:

| Kind | Settings | What |
| --- | --- | --- |
| `T.Pad` ("pad") | `rect`, `z`, `margin` 2, `slope` 6, `slot` 4 (concrete; −1 = no paint), `paint_margin` 1 | the machine's pad: flat at z over rect + margin, blending over `slope`, painted, no plants within 1.5 m; its `bounds()` reach as far as its paint. `T.pad_rect(boxes, margin)` gives its rect from the model roots' `fr_min` / `fr_max` |
| `T.Bump` ("bump") | `a`, `b` (its middle line), `length` 0.9 (along the drive), `height` 0.07 (negative: a dip) | a speed bump / pothole for 0598 – exact on 5 cm rows, missed by the 0.5 m grid |

Other calls: `t.add_stamp(st)` (its id must be new), `t.stamp(id)`, `t.move_stamp(id, **settings)`,
`t.remove_stamp(id)`, `t.keep(X, Y)` (all stamps' keep multiplied), `t.stamps` (list; do not change it by hand).

## 5. Reading (any points, vectorised) – with their costs

Costs on the web machine (4 cores, no graphics card), the 260 m site of `tasks/0627/measure_core.py` (410,881 points):

| Call | Gives | Cost |
| --- | --- | --- |
| `t.height(x, y)` | height as drawn, bilinear between grid points; outside the area: the nearest edge's | 68 ms for 1 M points |
| `t.height_fine(x, y)` | the base bilinear, then every stamp worked out AT the points – exact for a bump between grid points | 90 ms for 1 M |
| `t.normal(x, y)` | unit up-normal (…, 3) of the bilinear surface (at the area's edge from the inside only) | 0.38 s for 1 M |
| `t.shares_at(x, y)` | the 8 shares as drawn (…, 8) | 0.59 s for 1 M |
| `t.kind_at(x, y)` | the kind id of the slot with the largest share (array of str); a tie: **the lower slot wins** | 0.84 s for 1 M |
| `t.grip_at(x, y)` | the kinds' grip weighted by their shares (a muddy road lies between both) | 0.72 s for 1 M |
| `t.keep(X, Y)` | 0 … 1 scatter allowed by the stamps | 1 ms for 1 M (no stamp with a `keep`) |
| `t.ray(origin, direction)` | the first point where the ray meets the terrain as drawn **coming from above**, (x, y, z) or None – exact for the bilinear surface (cut at the grid lines, a quadratic per cell: a ridge it only grazes is found). A ray that starts under the ground counts from where it first comes above; one that enters the area under its edge never meets it from above: None. The terrain only – a brush under the machine still lands on the ground | 0.09–0.2 ms |
| `t.circle(x, y, r)` | the brush's ring lying on the ground ((n + 1) × 3, closed) | – |
| `t.tile_arrays(tx, ty)` | a tile's mesh: `co` (positions relative to the tile's corner, float32), `normal` (from the dense heights – no seams), `base`, `w0` / `w1` (shares as drawn, slots 0–3 / 4–7), `p0` / `p1` (painted shares), `c_<name>`, `corner` | 0.28 ms |
| `T.Terrain.tile_faces()` | the quads, the same for every tile, counter-clockwise from above | – |
| `T.map_window(t, win)` / `T.map_picture(t)` | the Map view, RGBA uint8, row 0 = south; a window's pixels equal that part of the whole map bit for bit (`win` = `t.tile_window(tx, ty)` of a dirty tile, or `t.whole()`) | 2.6 ms for an 8 m dab's 4 tiles; 82 ms the whole site |

Other measured costs: a 260 m site with its pad, hills, 7 painted patches and a 200 m raise stroke 0.19–0.23 s; a dab
(core alone) raise r 3 / 8 / 25 m 0.04 / 0.05 / 0.26–0.31 ms, smooth 0.05 / 0.06 / 0.32–0.39 ms, paint 0.20 / 0.37 /
3.3–4.0 ms.

**The ground kinds** (`T.KINDS`; a slot's kind, whatever its look):

| Kind | grip | bump_h / bump_l (m) | dust | spray | Map colour |
| --- | --- | --- | --- | --- | --- |
| grass | 0.45 | 0.03 / 0.8 | – | – | 96, 138, 62 |
| gravel | 0.60 | 0.02 / 0.3 | yes | – | 158, 152, 140 |
| sand | 0.50 | 0.02 / 1.2 | yes | – | 214, 196, 150 |
| asphalt | 0.85 | 0.003 / 0.5 | – | – | 70, 72, 76 |
| concrete | 0.80 | 0.003 / 1.0 | – | – | 178, 176, 170 |
| rock | 0.70 | 0.06 / 0.6 | – | – | 124, 118, 110 |
| mud | 0.30 | 0.05 / 0.7 | – | yes | 104, 84, 62 |
| snow | 0.25 | 0.02 / 1.0 | – | – | 236, 240, 244 |

`grip` = tyre-ground friction, dry – **typical textbook values, to be checked at a source by the Vehicles lane (V5)
before it uses them**. `bump_h` / `bump_l` = height and length of the ground's own unevenness that the fine tiles add;
`dust` / `spray` = a wheel throws dust / water. Every `T.Slot` and every kind is the same list in the same order.

## 6. Saving

- `T.store_text(t)` → one text: `STORE_MARK` ("FRT1:") + base85 of zlib of the settings (JSON), the heights as float32
  (exact; bytes split in planes, which packs them well), the paint as bytes adding up to exactly 255 per point (each
  share within 1/255 and still adding up to 1) and each channel as bytes. Text, because Blender 5.2.3 cuts a bytes ID
  property at its first zero byte. The 260 m site: 1.49 MB of text, 0.15 s to pack, 0.15 s to unpack.
- `T.from_store(text)`: every refusal is a `TerrainError` – a newer store ("FRT2:" …) or a damaged one is refused in words; an unknown stamp kind too
  (a later app's, or a stamp module that is not loaded – **import your stamp module before opening a project**).
- The project (0627b) keeps the store on the terrain's collection and empties the tile meshes for the save; a preset
  (0634) keeps the same text in a file.
- After an undo the Blender side reads the work back from the tiles' attributes: `t.take_tile(tx, ty, base, p0, p1,
  channels)` per tile, then `t.refresh_all()`.

## 7. Not in the core (who does it)

| What | Who |
| --- | --- |
| tiles as Blender objects, the material, the save / load / undo handlers, the brush tool, the tab, the Map view's texture | 0627b |
| the 8 app-made ground looks (`core/ground_looks.py`, ids `ground:<kind>`) | 0627b; 0638 uses them |
| the hole in the background's ground where the terrain lies (reads `t.rect`) | 0638 |
| the "grows on" table per scatter kind, scatter channels | 0628 (`core/scatter.py`) |
| road / water / footprint stamp kinds | 0629 / 0631 / 0630, each in its own module with `@T.stamp_kind` |
| photo grounds as slot looks | 0632 |
| the fine tiles under a vehicle, grip numbers from a source | 0598 V5 / V6 (`core/vehicle_ground.py`) |

## Changes after the first version

- 11 Dec 2026 (same day, after the independent tester – 20 faults fixed): `ray` exact per grid cell and "from above"
  (it marched in half steps: it missed a grazed ridge and could return a point under the ground; now also 2–4 × faster);
  a new channel marks every tile; a hard edge includes its edge (a pad with margin 0 and slope 0 is flat); a pad's
  bounds include its paint; `Stroke` places dab k at k · spacing; `normal` at the area's edge from the inside;
  NaN / infinity / wrong types refused in words everywhere; `from_data` refuses two stamps with one id and an area too
  large for memory; a refused `take_tile` changes nothing; a negative seed is refused.
- 14 Dec 2026 (task 0628a, for the plants – `tasks/0628/SCATTER-API.md`): **the store is format 2** (`STORE_MARK`
  `"FRT2:"`): the paint is kept as float32, exact (+~63 kB on a 260 m site); a `"FRT1:"` store (paint as bytes) is
  still read, and written back as format 2. `channel_dab` keeps a channel on the store's 1/255 grid
  (`T.snap_channel(a)`), so what is in memory is what comes back – a code that writes a channel itself snaps it too
  before `touch`. `t.drop_channel(name)` takes a channel off (every tile dirty). **`keep(X, Y, reach=0.0)`** on every
  stamp and on `Terrain.keep`: 0 on the stamp AND `reach` m round it (a tree's crown); a new stamp kind that keeps plants
  off takes the argument (Pad: `smoothstep(0.5 + reach, 1.5 + reach, distance outside its rect)`).
  Also (the independent tester of 0628a): heights stay within `T.HEIGHT_MAX` (10,000 km – a dab's strength above it
  is refused, the base is clipped to it), and a store with a non-finite height or paint outside 0 … 1 is refused as
  damaged.
- 14 Dec 2026 (task 0629a): `Stamp.areas()` (default `[self.bounds()]`) and `Terrain.refresh_areas(rects)`:
  `add_stamp`, `move_stamp` and `remove_stamp` work out again only the tiles the stamp's areas meet (each tile once).
  A road gives one rectangle per 24 m of line – a 1 km road dragged: 2.4 s → 0.54 s on a 1 km site (web machine).
  A stamp of your own with a long thin footprint returns several rectangles; one box stays right for any other.
