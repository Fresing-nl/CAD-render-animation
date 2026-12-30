# A machine in the sea (task 0874) – what others call: 0862c, 0862e, 0869b, 0879

It looks right. It is no calculation of forces, stability or strength.

## The sea is one of the waters

`blender/wading.water(scene)` = the terrain's waters (`maker_water`) + the body `"sea"` (`wading.SEA`) when the scene has the app's sea on the
terrain. `core/wading.SeaBody` is a `moving_water.Body` of kind `"sea"`; its patch is a `SeaPatch`: 0862a's solver, held at its border and
in the open to the sea **as it is drawn** (`Waves`: height and speed at a point and time, open sea and 0842b's surf). So "Moves the water"
(0862b) works in the sea with nothing else to call. Always the processor's (`on_card` is off for it).

- `SeaPatch.picture()`: `z` = metres **over the drawn sea** (0 at the border), `foam`, `cloud`, `deeper` (more water under it than the
  sea's own picture thinks: a trench), `slope`.
- By hand (no film) the picture stands still at the frame's time: `patch.hold_time(seconds)`; `None` = the film's own time.
- `patch.b_ref` = the bed as laid, `patch.b0` = now. The live ground tells it: `moving_water.BEDS` → `wading.Bed` → `soil.dug(scene, x, y,
  frame)` (metres dug or heaped); `soil._tell_water` says from which picture on the ground changed.
- **A state must hold all a picture was made from**: `state()["under"]` is the ground the waves were asked over (one picture older than the
  bed while a tool digs). Left out, a jump was 0.1 mm off what playing shows.

## Drawn on the sea's own mesh

No second surface, no hole, no seam: the modifier "Moves" (`wading.MOD`, last on the sea object, behind Horizon, Waves, Shore, the cut-away)
halves the sea's faces inside a window and adds `z`; foam goes into the sea's material by one node (`wading_look.attach` / `detach`, called by
`surroundings._water_material`). 0862c: change the foam's look in `wading_look._foam_group`. The numbers lie on "FR moving water sea" (four rows
of points per window), never drawn.

What moves through the sea on a terrain (`wading.names`: drives and ticked things) gets no ring of hull foam: its foam is the moving water's.
A ring that was drawn before the machine drove off also kept 0842b's surf from showing (`surroundings._sea_values` refuses).

## The ground under the sea

`wading.ground(scene)` -> `f(x, y)`: the terrain, the background's flat sea bed where that lies higher (a typed Water level), and a hollow the
sea does not reach as dry ground. Ask this, not `terrain.height`, for how much water there is.

## Tracks are one body in the water

`moving_water._tracks_whole`: a track's links are one hull (its first link stands for it), its wheels are inside. The hull is made from the links as drawn, never as they stand at a frame (that gave
another water after a jump). 0862d: wheels and tracks that
carry water start there.

## Wet and dry

`blender/wading_machine.py`; choices in `scene.fresing.wading` (`wet`, `dries`, `sand`). Build writes per part, thinned: `fr_wet_way` (a direction in the part's own axes),
`fr_wet_high` (wet where way · x <= high, x a place of the part: the mark belongs to the part, task 0934) and `fr_wet_film` (1 wet … 0 dry); sand is `fr_wet_sand`. The shader group "FR wet" stands behind a material's look
(`materials.build_nodes` → `wading_look.wet_wire`); a part without the numbers looks as before. `core/wading.wet_paths(places, lo, hi, level, dt,
dries)` is the rule without Blender. A setting changed on a built film is written at once (0.2 s: the film's places are kept in memory);
another sea after Build: `other_sea`, the panel says to build again. Only the sea wets; rivers are 0862d's.

## How deep

`core/wading.how_deep(places, deck, ground, waves, minutes)` → `Deep(water, room, touch, crest, …)`, `deep_words`. In the app:
`wading_machine.words(scene, drive)`; the deck: `deck_of`, picked = `fr_wade_deck` on the machine's top.

## The cloud under water (0861c)

Not called here: 0861c's cloud starts by itself where a ticked part moves soil below the sea. Legs it should flow round: `soil_air.STAND_IN_WAY`.

## Not there

- Track sets drive over the ground as it was before it was dug (`track_ride.GROUNDS` knows the terrain, not the live ground).
- Hulls and floating things (0862e), wake of a ship in the same water (0838).
