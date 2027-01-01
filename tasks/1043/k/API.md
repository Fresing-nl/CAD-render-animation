# 1043k · Map to drawing

Continue to pass [projected outlines and parts](../../1035/k-API.md) to `real_parts.make` or map Things to `from_map`. Local east, north, up in metres. The top includes the roof and fittings. Use the same input IDs and edits on each build. A supplied open record is a dictionary of tags, offline. User tags override the map, the map overrides record defaults. Keep the record outside saved data.

* For worship use [the existing drawing call](../../1035/l-API.md) with `parts=b, solid=real_parts.solid`. With only an outline pass the site's tags and country. Keep the doors from the street pass and the joints from the map pass. Apply glass after making the Blender mesh.
* For other uses call `real_parts.draw(b, level)`. Both give a 1018 drawing. Use `.whole()` once. `.place(face_tag)` names a part and function. Read guesses from `.said` and rejected pieces from `b.left_out`.
* Levels far, normal and near give the shell, dressed building and close detail. Keep the 900 part and 1,200 m limits. Allow for trim and steps outside the bearing walls. Only ask for a yard on checked ground, with exclusion rings. The gate connection stays as in 1035l.
* Country and year help pick a family. The region tables lack local church construction periods, denomination, tower shapes and worship fittings. Family sizes and details are examples. No new map request or setting.

## Joining the two switches

Use `place_details.Options(frozenset({"outlines", "worship"}), building_records={source_id: tags})`. Records are optional. The map pass projects the parts and chooses a door. The worship pass takes the same wall rows and roof solid. It supplies its own openings. Other sites use the core's existing windows. The joined place draws close worship and supported civic buildings, and keeps normal detail for ordinary houses.

* `real_parts.make(outline, parts, record=tags, edits=edits)` and `from_map(..., record=tags)` accept site facts. A projected part may supply its own `record`. Use string IDs, an optional `tags` dictionary and projected `move: [east, north]` or `delete: true` in the edit for a source. The projection clips against the moved site. Deleting a subdivision leaves the envelope to fill the gap.
* `worship.draw(outline=ring, tags=tags, record=defaults, country="IE")` also works alone. A rectangle with no measured roof or storeys takes a whole local composition. A measured roof or irregular shape takes the mapped shell. The first outline edge defines the gate front.
* For detail edits pass the same dictionary to `worship.draw(..., edits=edits)` or `real_parts.draw(b, level, edits=edits)`. Use a returned detail name, for example `way/1/edge/2/seats`, with `move: [east, north, up]`, `look` or `delete`. An edit to a projected source is consumed once. Stable names assume the same source IDs and edge order.
* Heights include the tip. Metres, feet and feet with inches are read. The year is a construction year. Use `start_date`, `building:architecture`, `building:material`, `building:colour` and corresponding roof tags. Short record names include `year`, `style`, `material` and `colour`. Missing values and unsupported finishes are estimates. The caller supplies public facts locally. There is no lookup or new saved setting.
