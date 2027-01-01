# River detail in metres

Keep the [river inputs and ends](../../1035/h-API.md) and [water picks](../../1035/i-API.md). The river centre runs downstream in local metres. Wind is horizontal, east and north in m/s. Detail is near, normal or far. Keep the 300 m limit. No extra map request. Use the same seed and names on regeneration, respect moves and deletions. The cut and the water share sections. The shape and wetting between observations are drawing guesses.

## Design

An independent reader compares the old pictures with ten photographs before the build and checks the new views afterwards. The builder owns all files, tests, renders and pushes.

## Details

Give a mapped drop its `waterfall` value or an edit its `style`. The ten choices are veil, horse tail, steps, block, curtain, slide, fan, strands, plunge and fork. A fall without a recognised style uses the old height and width guess. `water_colour` on the drawing tags is the chosen water kind. The peat bank follows PEAT. The normal app path takes the small-water wind at Make. Set `Options.river_wind` in m/s in a standalone builder.

The surface keeps the 0850 travel and breakup attributes. The new `fr_river_ring` stores radius in m, strength and downstream distance in m. The bed has an extra `fr_river_turf` on peat. `reach.pieces` includes the old pieces and the new slab, strata and sedge. Rock and wood origins are local in Blender, and the drawing still takes offsets in world metres. The new pieces reuse the existing replay of object names. Nothing is downloaded or added to the project settings.
