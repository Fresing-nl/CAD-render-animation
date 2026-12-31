# 1035q – What the map reader gives the other parts

Use `mapdata.read(...).of(kind, ...)`. Each Thing has an OSM `id` such as
`way/42` (a broken line can have a #1 suffix), `kind`, `what` and `tags`.
A feature can have several kinds. Keep the kind with the id when indexing.
Points are rows of latitude, longitude in degrees. A node has one row in
`points`, a line several, in map order, with node numbers in `nodes` when known.
An area has `points=None`, `rings` (odd nesting is inside) and possibly
`open` fragments. Never close a missing stretch by guess.

| New kind | what | Where to look |
| --- | --- | --- |
| building_part | building:part | Closed way or multipolygon. Read min_height, height, building:levels, building:material, building:colour and roof:* |
| building_relation | building or yes | type=building. Outline geometry where available. Its members tuple contains (role, id) pairs in source order, e.g. ('part', 'way/42'). Resolve against building and building_part. Members outside the answer can be missing. |
| water_feature | waterway value, lock or whitewater | waterfall, rapids, weir, dam, lock_gate, sluice_gate, lock, lock_name, whitewater and whitewater:* |
| terrain | natural | cliff, ridge, arete, peak, saddle, cave_entrance, spring, earth_bank |
| structure | man_made | embankment, cutting, tower, chimney, lighthouse, windmill, obelisk, water_tower, communications_tower |
| landmark | historic, tourism or heritage value | historic, artwork, attraction, heritage |
| passage | tunnel value, bridge or covered | Standalone culvert, building_passage, bridge:structure, bridge:movable or covered without an existing transport or water line |

Read all attributes directly with `thing.tags.get(key)`, including wikidata.
Missing means unknown. Values stay strings (up to 400 characters). Bare height,
width, min_height, circumference and ele are metres, ele above sea level.
Check explicit units. Levels and step_count are counts. Incline may be a
percentage, degrees or words. Ignore unfamiliar keys and values.

* On road, rail and river check bridge:structure, bridge:movable, tunnel,
  covered, segregated, foot, bicycle, cycleway*, sidewalk*, incline,
  step_count, handrail, ramp and sac_scale.
* On water, river and water_feature check height, width, intermittent,
  tidal and the lock and whitewater keys. A canal can also have a lock.
* On tree, trees and land check genus, species, leaf_type, height and circumference.

For z, select the kinds above explicitly. Keep the existing map notes,
including the reminder to use **Get it again** for older downloads. No new
server, lookup by Wikidata id or change of credit.
