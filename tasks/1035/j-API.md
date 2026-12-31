# 1035j · Green of every kind

Use the fitted Place and the same parsed MapData as [Land in detail](../1020/LAND-API.md).
No downloads, Blender, file writes or saved fields. Keep the map credit.

```python
from fresing_render.core import green_plan as green
patches = green.plan(pl, m, country="NL", year=1900, month=6, seed=1,
                     waters=None, treeline=None, coast=None, edits=None)
trees = green.expand(pl.terrain, patches, bounds=(-25, -25, 25, 25), level="normal")
```

* East, north, up in local metres. Pass month 1–12 once for the place (southern hemisphere shifts by six).
  Country and year are optional 1020d inputs. Use map species, genus, leaf, wetland, crop, garden and
  direction tags where known. `green_kind` on a land feature can name a recipe or park directly.
  `treeline` is the height in terrain metres from 1035a (scalar or grid), `coast` a Boolean grid of exposure.
  Pass the fitted water result, including flood masks. Heights, spacing, inferred kinds and seasonal colour are guesses.
* Output is a JSON list of paint and scatter patches with 1020c frames, runs, lasting id, source, reason,
  role and recipe. Grid resolution limits edges. Keep this compact across a square kilometre.
  Ground is paint. A scatter patch carries its layers together so only one mask is needed.
  Expand only visible windows (west, south, east, north, half open). Near within 3 m, normal and far select
  0818 detailed, light and far shapes. We thin low cover at distance. Plant rows give foot xyz, size in metres,
  turn counterclockwise from east in radians, plant id, variant and seasonal appearance. Reuse mesh instances.
* Pass user edits by id to plan for patches and expand for plants. None deletes. Two coordinates follow
  the terrain, three keep the given height. Retain a complete edited record for a missing original.
  Caller owns undo and conflicts caused by deliberate edits. Do not scatter over the same ground twice.

## For z

1. Call after roads, paths, bridges, walls, water and ground fit, in place of coarse cover for these parcels.
   Keep mapped individual trees and existing non-plant pieces. Share 1020c's ownership pass when joining.
2. Feed the agreed treeline, wind exposure and local height datum. Supply one month slider for land and plants.
   Keep ids and edits across remakes. Pass the pond and path paint masks to water and surface fitting before drawing.
   There are no road ends in this part.
3. Draw the returned plant rows with 0818. Apply fall colours to foliage only, suppress leaves when bare and
   flowers out of season. Clip hedge crowns to the indicated height. Check the finished solids with 1020a.
   1020d has no historical park planting, local moisture, wind or tree-line table. Defaults here are estimates.
