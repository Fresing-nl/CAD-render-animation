# The drawn surf (0842b) – hand-over for 0842c and whoever draws on it

**One text of the formulas:** `core/surf.drawn(F, atlas, x, y, t, bed)`. With `surf.Arrays(atlas)` it is NumPy (tests, a tool);
with `shore.Nodes` the same lines become nodes. It gives per point: `deep` = water over the ground, m (under 0: dry),
`on` = 1 on the beach's thin sheet, `trail` / `roller` = white water 0 … 1, `level` = the water's own level with the set-up,
`fade` = 0 at the rim (open sea) … 1. `atlas = surf.pack(maps)`; the maps on show are `shore.INFO[scene.name]` (`atlas`,
`ground`, `rows`, `files`, `stamp`), empty until the first `shore_maps.sync` / background job of the session.

**For the wet sand (0842c)**
- The ground's shader must not read the sea's mesh. The run-up per place is in 0842a's maps (`Maps`, `SHORE-API.md`); the two
  pictures made here (`shore.write` → `<key>_waves.exr`, `<key>_ground.exr`, in the cache folder) can be sampled by a shader
  at the world's x / y as `shore.Shade` does. When the sand was last wet = `drawn(...)["on"]` over the last wave periods:
  work it out per point into a picture in the job (`shore_maps.Job`), not in the shader.
- New picture = made empty in `shore.frame` (inside the user's step), only its file changed later. **Never** make an image,
  tree or object when maps arrive: that is after the last undo step (task 0810).

**A coast that changes (0842c)**
- `shore_maps.on_tiles` / `stroke_end` already start the work again `WAIT` (0.6 s) after the last change, with the old waves on
  show and `shore_maps.words(scene)` in the view and under the Sea's rows. Maps that come out the same change nothing.
- `shore_maps.sync(scene)` = now and wait (tour, PC check, tests); a render calls `sync_for_render`.

**Not on the drawn shore yet:** a vessel's motion, things that float, the foam round a hull and the web page read the open sea
without the shore. The cut-away of the sea and Detail "Simple" have no surf.
