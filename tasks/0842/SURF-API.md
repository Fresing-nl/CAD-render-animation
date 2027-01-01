# The drawn surf (0842b) – hand-over for 0842c and whoever draws on it

**One text of the formulas:** `core/surf.drawn(F, atlas, x, y, t, bed)`. With `surf.Arrays(atlas)` it is NumPy (tests, a tool);
with `shore.Nodes` the same lines become nodes. It gives per point: `deep` = water over the ground, m (under 0: dry),
`on` = 1 on the beach's thin sheet, `trail` / `roller` = white water 0 … 1, `level` = the water's own level with the set-up,
`fade` = 0 at the rim (open sea) … 1. `atlas = surf.pack(maps)`; the maps on show are `shore.INFO[scene.name]` (`atlas`,
`ground`, `rows`, `files`, `stamp`), empty until the first `shore_maps.sync` / background job of the session.

**The wet sand (built by 0842c)**
- `core/wet_sand.py` works out how long ago the water left a place from `gusts`, the set-up, the swash and its phase: closed form, any
  frame alone. It is worked out in the shader from four numbers a point (`fr_sw` on the tiles), not from a picture.
- Whoever changes how the water's edge moves in `drawn` changes `wet_sand.wet` with it (`tests/test_wet_sand.py` compares them).

**A coast that changes (0842c)**
- `shore_maps.on_tiles` / `stroke_end` already start the work again `WAIT` (0.6 s) after the last change, with the old waves on
  show and `shore_maps.words(scene)` in the view and under the Sea's rows. Maps that come out the same change nothing.
- `shore_maps.sync(scene)` = now and wait (tour, PC check, tests); a render calls `sync_for_render`.

**Not on the drawn shore yet:** a vessel's motion, things that float, the foam round a hull and the web page read the open sea
without the shore. The cut-away of the sea and Detail "Simple" have no surf.
