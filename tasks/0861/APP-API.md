# The live ground in the app – what the next tasks read and write (task 0861b)

Solver: `core/soil.py` (`SOIL-API.md`; 0869a's). App: `blender/soil.py` (engine), `blender/soil_draw.py` (drawing),
`ops_soil.py` (buttons), `ui_soil.py` (panel 4 Motion > Live ground), `soil_example.py` (test model, joints, film).

## Choices (saved) – `scene.fresing.soil`
`parts` (rows: `part`, `press`, `takes_on`, `takes` %), `kind`, `place`, `level`, `hard_on` + `hard`, `falls` % + `falls_time`,
`detail`, `show`. Nothing else is saved; the pictures are emptied before every save (`soil_draw.blank`) and drawn again.

## For what drives or lies on the ground (0868a, 0868b, 0862)
- `soil.height_at(scene, x, y)` → world z of the ground as it is drawn now, arrays in and out; None = no live ground.
- In a film ask it after the frame's own handler ran: `soil._on_frame` is a `frame_change_pre` handler. For another picture
  than the one shown: `run = soil.run_of(scene)`; `run.film.work(k, None)`, then `height_at`; put `run.film.work(shown)` back.
- What rides on the ground *and* digs in it would ask in a circle: read heights from the terrain (or `f.undug`) for its way,
  and add the sinking from the picture before.
- **Hulls:** a link of a track of 4 Motion > Tracks and belts stands for the whole track: `soil._fill` puts one convex hull
  round all its links (`_hull`). A simpler hull for a digging chain goes there: `Shape.verts / tris` in the mover's own metres,
  its `key` must change when the hull does.

## Order of one film
`after_build` → `Run.setup` (shapes, ground) → `sync_path` (`read_path`: the tools' places at every frame, from the joints'
keys alone or one `flex.read_places` pass; `_motion_sig` says whether anything moved) → the timer `_tick` works pictures ahead
(20 ms, then the view draws) → `draw` writes the tiles that changed. Background: `prepare(scene)`; before a render in the
window: `sync_for_render(scene)`.

## Drawing (0861c, 0861d)
- One object per tile of 40 x 40 cells out of a pool, all with ONE mesh; a float picture 41 x 41 per tile: R = height less
  the pool's `z0`, G / B = normal x / y over z, A = 1 as it was, 2 … 3 dug (loose 0 … 1). Never a new object per frame.
- In materials: the point attribute `fr_soil` = 0 as it was, 0.5 … 1 dug, more = looser. `soil_draw.material(kind)` is the plain
  earth to replace (0861c); raise `soil_draw.VERSION` with a changed node tree. Slot 0 = the soil; on a terrain slots 1 … = the
  terrain's looks, on a bed slot 1 = the soil a little darker (solid view only).
- The ground under the tiles gets a hole by a picture: `Holes` (terrain tiles, one point a face), `Bed` (one face a tile). Floors
  under a bed are cut by a box (`make_room`), the detailed ocean floor by faces; `bed_rect(scene)` = the bed's rectangle.
- Single grains (0861d): `C.Sim(..., crumbs=False)` in `Run.setup` / `sync_path`: switch them on there.
- `soil.run_of(scene, new=False).pool.of` = tile → object number; `numbers(field, tile)` = its picture.

## Rules it keeps
- What a timer or a frame makes goes through `live_made`; before an undo it stops (`_before_undo`), after it everything is
  written again. A run that holds something the undo took is thrown away and made anew.
- Same choices + same movement = the same ground to the bit, on every PC: places are rounded (1e-6 m) before the solver sees
  them, shapes are taken from stored numbers (`_chain`), never from where things stand now.
- A deep narrow trench (0869a) needs nothing here: a new `Tool` option is one more field on `Shape` + its `key`.

## Ctrl+Z and the hand-dug ground

Nothing of the ground is stored, but the scene carries one number, `fr_soil_step` (`soil.STAMP`): which moment of the ground it
is at. `Run.history` holds a `Was` per moment at rest (its number, the number before it, soil + parts, places, the core's
state); Blender puts the number back with an undo, and `Run.recall` finds the ground of exactly that moment (a moment that never
came to rest is worked out from the one before). A button that changes the ground by itself writes a new number inside its own
undo step, as `Run.smooth` does. Runs are kept under `scene.session_uid`, never under the scene's name.
