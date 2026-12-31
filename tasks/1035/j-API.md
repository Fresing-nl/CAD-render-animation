# 1035j · Green of every kind

Use the fitted Place and the same parsed MapData as [Land in detail](../1020/LAND-API.md).
No downloads, Blender, file writes or saved fields. Keep the map credit.

```python
from fresing_render.core import green_plan as green
patches = green.plan(pl, m, country="NL", year=1900, month=6, seed=1,
                     region="temperate", waters=None, treeline=None, coast=None,
                     excluded=None, edits=None)
trees = green.expand(pl.terrain, patches, bounds=(-25, -25, 25, 25), level="normal")
```

* East, north, up in local metres. Pass month 1–12 once for the place (southern hemisphere shifts by six).
  Pass ready.country and ready.region together. A country alone uses 1020d's plant default.
  With neither, the 0818 atlas resolves the location (its initial load costs memory).
  Year is an optional 1020d input. Use map species, genus, leaf, wetland, crop, garden and
  direction tags where known. `green_kind` on a land feature can name a recipe or park directly.
  `treeline` is the height in terrain metres from 1035a (scalar or grid), `coast` a Boolean grid of exposure.
  The fallback line is estimated at max(100, 4300 − 57 × absolute latitude) metres above sea level,
  offset by pl.zero. Dwarf shrubs, then meadow at +130 m, tundra at +450 m. A northward rise over 24%
  favours dry cover. Positive terrain curvature above 0.07 per metre favours wet cover.
  Pass the fitted water result, including flood masks. Set excluded on extra path, deck and yard cells.
  A mapped height in metres or feet sets the canopy height within 0.5–110 m. Heights, spacing, inferred kinds and seasonal colour are guesses.
* Output is a JSON list of individual park trees and paint and scatter patches with 1020c frames and runs. Each has a lasting id, source, reason,
  role and landscape. Grid resolution limits edges. Keep this compact across a square kilometre.
  Ground is paint. A scatter patch carries its layers together so only one mask is needed.
  Expand only visible windows (west, south, east, north, half open). Near within 3 m, normal and far select
  0818 detailed, light and far shapes. We thin low cover at distance. Plant rows give foot xyz, size in metres,
  turn counterclockwise from east in radians, plant id, variant and seasonal appearance. The first
  two size fields are estimates of stem diameter for clearance. Scale the mesh by size[2] / plant.height.
  Pass the row to green.shape to get the 0818 mesh. Reuse meshes by plant, variant, lod, role and month.
  Use small windows (e.g. 50 m). Normal and far keep 45% and 4.5% of herbs and shrubs apart from cut
  hedges. Full detail is for nearby windows only. Do not expand an entire square kilometre at once.
* Pass user edits by id to plan for patches and expand for plants. None deletes. Two coordinates follow
  the terrain, three keep the given height. Retain a complete edited record for a missing original.
  Caller owns undo and conflicts caused by deliberate edits. Do not scatter over the same ground twice.

## For z

1. Call after roads, paths, bridges, walls, water and ground fit, in place of coarse cover for these parcels.
   Keep mapped individual trees and existing non-plant pieces. Share 1020c's ownership pass when joining.
2. Feed the agreed treeline, wind exposure and local height datum. Supply one month slider for land and plants.
   Keep ids and edits across remakes. Pass the pond and path paint masks to water and surface fitting before drawing.
   There are no road ends in this part.
3. Use green.shape for winter branches, clipped box and flowers. Apply the row's linear colours only
   to foliage. Keep 0818's own colours if colours is null. Check the finished solids with 1020a.
   1020d has no historical park planting, local moisture, wind or tree-line table. Defaults here are estimates.
