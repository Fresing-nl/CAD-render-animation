# 1043k · Map to drawing

Continue to pass [projected outlines and parts](../../1035/k-API.md) to `real_parts.make` or map Things to `from_map`. Local east, north, up in metres. The top includes the roof and fittings. Use the same input IDs and edits on each build. A supplied open record is a dictionary of tags, offline. User tags override the map, the map overrides record defaults. Keep the record outside saved data.

* For worship use [the existing drawing call](../../1035/l-API.md) with `parts=b, solid=real_parts.solid`. With only an outline pass the site's tags and country. Keep the doors from the street pass and the joints from the map pass. Apply glass after making the Blender mesh.
* For other uses call `real_parts.draw(b, level)`. Both give a 1018 drawing. Use `.whole()` once. `.place(face_tag)` names a part and function. Read guesses from `.said` and rejected pieces from `b.left_out`.
* Levels far, normal and near give the shell, dressed building and close detail. Keep the 900 part and 1,200 m limits. Allow for trim and steps outside the bearing walls. Only ask for a yard on checked ground, with exclusion rings. The gate connection stays as in 1035l.
* Country and year help pick a family. The region tables lack local church construction periods, denomination, tower shapes and worship fittings. Family sizes and details are examples. No new map request or setting.
