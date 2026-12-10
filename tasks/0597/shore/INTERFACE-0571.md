# What 0571's O1 / O5 must give the Sea lane for a breaking shore (study 0597, piece S)

Draft for the lead's 0571 briefs. Measured on the invented 1 km coast of `tasks/0597/shore/` (numbers in its `results/`).

**1. Heights (O1).** One function `terrain.height(x, y)` in world metres (z up, the same frame as the sea), bilinear on the
tile grid, plus the tile list (origin, step, size) so the Sea lane can read a whole area at once as a NumPy array.
Grid step ≤ 2 m in the shore band (the rays read depth and its slope; 2 m was used here; the maps themselves are 4 m).
Outside the painted terrain: a stated rule (edge value, or "open sea at the sea's depth") – the rays start on the band's
offshore edge and read past the sides.

**2. Still-water datum.** The sea's still level is one world z (today `scene["fr_waterline_z"]`, the surroundings' sea);
depth = that z − terrain height. O5 must not keep its own sea level: a pond / lake keeps its flood-filled level (0571),
**the sea shore uses the sea's**.

**3. The shore band (O5).** O5 finds the shoreline (depth = 0 contour, connected to the open sea – 0571's `flood`) and the
**band**: wet nodes shallower than the depth where the longest mapped wave starts to feel the bottom (≈ L0 / 2 of the
sea's longest row with L0 ≥ 20 m – 30 m for the North Sea, up to the shelf for Atlantic swell), plus the run-up zone up
the beach (R2 ≤ 2.1 m above still water on our coast: up to 74 m of a 1:60 beach). O5 hands the Sea lane: the band's
polygon (or a mask on the tile grid), its **offshore edge** (a line where the maps start, depth ≈ the Spec's depth –
warn when it is much shallower), and the beach slope at the waterline per metre of shore (for the run-up).

**4. Who draws the water in the band.** The Sea lane. The sea's mesh (0405: rings round the scene camera snapped to
0.5 m, 2 / 14 / 28 / 60 m) keeps drawing; inside the band its Geometry Nodes and the water shader read the shore maps
(per map group: residual phase + amplitude factor; per coast: breaking share, white-water brightness, peak phase, the
"highest run-up" height) as **static images in the cache folder** (never saved in the project, no Python at playback).
The terrain draws the ground under the water (its own mesh, its own material); the water surface is not the terrain's.
The rings' fine sea must reach the band when the camera looks at a beach (0405's 60 m ring is too small for a 100–180 m
surf zone: a band-sized fine patch or the rings centred on the band – a Sea-lane decision).

**5. Wet sand hook (O1 material).** The terrain's ground material gets one input "wetness" 0 … 1 (darker, glossier sand)
that the Sea lane drives from its maps: `wetness = f(ground z, setup, swash, peak-phase map, t)` – the last 8 swash
crests checked in the shader (a loop of 8, no Python). O1 only needs the socket and the look (sand / gravel / rock
darken differently) and the terrain's own z available to the shader (Position z or an attribute).

**6. When the terrain is edited.** Any change of height **inside the band or seaward of it** (to the band's offshore edge)
makes every shore map stale (the rays cross the whole band: a bar dredged 100 m out changes the bay's waves). Edits on
dry land above the run-up height change nothing. O1 must give a **change stamp per tile** (or one for "height changed in
this box"); the Sea lane re-makes the maps when a band tile's stamp changed, when the sea's rows change (type, Hs, Tp,
direction, depth – a new Spec) or when the still level changes. Making them: ~0.3–0.7 s per map group on one core for
1 km² at 4 m (16–20 groups ≈ 5–11 s) – in a background step, the old maps shown meanwhile.

**7. Not for O1 / O5:** refraction, breaking, foam, run-up and the maps' format are the Sea lane's (0312's F / 0597);
the beach background (0571: 0311's P2) stays with the Sea lane too.
