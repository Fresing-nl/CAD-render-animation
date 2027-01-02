# Moving water in the app – for 0862c – f and 0861 (task 0862b)

The water itself: `WATER-API.md`. Here: what the app keeps, draws and calls. Files: `blender/moving_water.py` (everything that
runs), `moving_water_look.py` (materials, drops), `ops_` / `ui_moving_water.py`, `core/moving_water_plan.py` (where the windows
lie, no Blender), `moving_water_bench.py` (test scene, its check, card against processor).

## 1. What is saved
`scene.fresing.moving_water` (`moving_water_settings.FRMovingWater`): `parts` (each an object pointer), `cells`, `down`, `foam`, and `laid`
(derived: where the windows lay and card or processor, so a render takes the same). The drawn meshes are emptied before a save.

## 2. One pass: `plan(scene, read=None)`
Parts (`_gather`: their shapes, wheels) → their places at every frame (`_read`; only when `_signature` changed) → windows
(`P.windows`) → one `Area` per window (`patch`, `film`, `things`, `reach` = last frame worked out, `pic` = what is drawn).
It changes only what changed; call `soon(scene)` after anything that may matter, never `plan` from a handler.
- `prepare(scene, progress)` before a render, `sync(scene)` = the frame shown, worked out to the end.
- The timer (`_turn`) works the shown frame first, then ahead; the frame handler works at most `PLAY` s in the window, all of it
  in the background. `mode`: film / live (moved by hand now) / held (moved without a key, calm).

## 3. The look (0862c)
- `moving_water.LAYERS`: what goes onto each corner, two numbers a **UV layer**: `fr_df` = depth (m), foam 0 … 1; `fr_c1`, `fr_c2` = the
  two drifts (m) and `fr_mix` = the first one's share, which carry the foam's pattern. `fr_mix`'s second = how much
  the water differs from the river (`stir`); `fr_uv` = its speed (m/s: ripples); `fr_sc` = stirred-up soil (kg/m2), share of mud
  in the bed (written only while there is some). ~1 ms each a picture. **Never `mesh.attributes[…].data.foreach_set` or `mesh.update()` per picture**: Blender then goes over every object of
  the scene (11,500 objects: +80 ms a picture; UV layers and `vertices.foreach_set("co")`: +12 ms).
- Read a layer in a material with an Attribute node (GEOMETRY), **Vector**, Separate XYZ: X = the first number, Y = the second.
- `look.water(river material, name)` = a copy of the river's own material with foam over it (`FROTH` = its numbers, `_pattern`, `_foam`: item 1 of
  0862c's brief is done). Raise `LOOK` when it
  changes. `fr_flow` (along, across, m) is on the points, written once per window.
- `look.drops(ob)`: three points a drop – its place, its speed (m/s), its size (m, in x; 0 = none) and the shutter (s, in y; 0
  with motion blur on). One lump + `FINER` finer drops each; `velocity` on them is what motion blur goes by.
- `core/moving_water_look.py` (NumPy only): `edge` = the white edge at a thing, `Stirs` = the soil a thing stirs up (`Film(cloud=)`; a
  bed of its own – 0861's – gives its own cloud instead), `Skin` + `Wet` = the wet band: a thing's surface round the water, the
  water's height round it in 48 directions per picture, and per point how far it lies under the wet line. A jump gives what playing
  gives. All bands lie in one object, tag `fr_moving_water` = "wet"; clicks go through it (`hover.through_wet`).
- **0850a (falls):** where a waterfall, weir or rapid draws the water (6 m above the edge to 14 m and more below the foot) it is the fall's own and
  no moving water is drawn. `maker_water.cut_out(scene, id)` = its pieces (four corners each), `Patch.leave(pieces)`: at their
  border moving water is the river's to the last digit (`lead`, `show`, as at the window's border), `core/moving_water.beside` puts the cells across that
  border onto it. Foam and waves of a pile that stands there or just below are not seen inside the pieces; a line in the panel says so.
- **One wet look per part:** what stands in the sea is wetted by `wading_machine` ("FR wet") only; the band is for things in rivers,
  ponds and lakes, never for a track (one hull in the water) or a wheel. A part that comes out of the sea into a river shows no band until
  the sea's film has dried (`wading_machine.wet_from_sea`, read from its keys).
- **Mud in rivers:** `wading.Bed` lies under every water and gives no cloud (None): then `Stirs` does it, except in the sea.
- **0862d/f:** moving painted parts and wheels use `wet_paths` and the sea’s own shader. A keyed sea coat takes priority. Standing parts keep their river band.

## 4. Wheels and cars (0862d)
`_wheels` reads a vehicle's wheels (0847's `spec`), `_turning` a round part on a lying Rotate joint. Both give `Thing(wheel=radius,
axle=…)`. `moving_water_out.vehicle` finds the powered top, `members` includes the trailers.
`Runtime.runoff` holds a `core.water_out.Film` on the same zero-based paths as the solver. Its launches and marks
are time ordered. `prints` and `runoff` are derived quad meshes. As with spray the save handler empties them.
The optional bed method `prints(scene, ob, film)` selects live sand and follows the height changes.
`core.water_lift.Lift` adds short ribbons, impact rings and crowns. A slender line below two cells gets
a None pose in the solver. Its visible contact is sampled on the drawn surface, including the sea displacement.

## 5. Ground that changes (0861)
`moving_water.BEDS.append(fn)`: `fn(scene, patch)` → None, or an object with `ground(frame)` (the bed's heights on the patch's cells,
as `patch.B`) and `cloud(frame)`. It is asked before that frame's water, frames in order; `frame` None = now, by hand. When the
ground of a frame changes: `ground_changed(scene, frame)` = the water from there on again.

## 6. The river's own mesh
`maker_water.HOLES` (fn(scene, body) → rects left out, asked each time that mesh is written), `CHANGED` (fn(scene, ids)), `cut(scene, id)`
= write one again. A hole counts only for the very river it was cut in.

## 7. Undo
Only the tick's button makes objects inside an undo step. All else goes through `live_made`; meshes are rewritten in place.
`tests/moving_water_undo_child.py` (real Blender) and `tools/ui_test_moving_water.py` (real app) hold it.

## 8. Hulls (0862e)
Rules and numbers: `core/moving_water_hulls.py`; what is one vessel: `blender/moving_water_hulls.py`.
- `rt.hulls` = {uid of her first part: `Whole`}, `rt.whole_of` = {ticked object's name: `Whole`}. In `rt.parts` one `Part` stands for all of her
  (`size` set), her propellers are parts of their own (`jet` set, `thing` a `Push`): only in rivers and lakes, never in the sea.
- `FRMovingWaterPart.body`: AUTO / PARTS / HULL. The tick chooses HULL for what floats clear of the ground (`floats`); a tick on her cargo goes
  to her (`carrier`).
- A window with `win.size` goes along: `a.patch` is a `Going` (`a.patch.whole` = the whole way, `corners()` = where the window lies in the
  drawn sheet now). `a.grid()` = the corners of the whole way. Such a window asks no `BEDS`: ground that is dug (0861) does not count in it.
- `core.moving_water_hulls.harbour` = where the app's sea moves round her and where 0838's wake stays. **0838c, d, 0839d, 0864a:** a hull in
  `moving_water.ringed(scene)`, or one without a tick, is yours; any other gets no ring of foam and no wake from the sea.
- 0862d: a wheel on a barge's deck is cargo, it moves no water.
