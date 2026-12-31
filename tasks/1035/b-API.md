# 1035b · Mountain roads, hand-over to z

Local metres, Z up. Pure Python and NumPy, no new stamp, saved fields or controls.
`road_mountain.fit(way, ground, *, country="", year=2000, edits=None)` takes a dict and a height sampler
`ground(x, y)` (arrays in, heights broadcast to their shape, before the road). Keep the source dict and edits.

- Give a lasting string `id`, a map `line` of XY pairs and optional `tags` (highway, width in m, surface, lanes, incline in %, barrier, retaining_wall, start_date). Or omit line and give `a`, `b` XY and optional `span` (maximum straight traverse across the slope, default 300 m). End levels come from the ground on an automatic climb. Use a larger span if there is no room for the radii. One slope, no obstacle search.
- Explicit fields beat tag defaults. `kind` main, local, lane, gravel, forest or farm. `width` in m, `grade` and `bend_grade` positive fractions (upper limits), `wall` dry, mortared, concrete, gabion, anchored, rock or grass, `edge` steel, wood, blocks, parapet, posts or none, `snow` boolean. `gullies` is a list of crossing stations, `galleries` a list of [start, end] station pairs and `bays` a list of [station, passing/layby/view]. Station is metres along the plan from its first point. Empty lists suppress guesses. Use map crossings even where the height grid misses a stream. No tunnels.
- Edits keyed by road id override any input before fitting. The result has `s, xy, tangent, z, width, bank, crown` arrays. Positive lateral offset is left. Surface relative to z is bank × offset minus crown × absolute offset (plus ruts on tracks). `ends` gives line, level, width, cross fall (left and right outwards), direction of travel along the way and surface in plain data. `turns` groups the numbered hairpins. `guesses` names inferred choices. Reject unusable or unsafe geometry with ValueError and keep the original map road. One way up to 100 km. Split junctions first.
- Iterate `road_edges.pieces(plan, detail="normal", edits=None, window=None)`. Detail near (3 m), normal or far. Window is an optional station pair for close work. Each piece has a lasting `name`, `kind`, `vertices` (XYZ), `faces` (indices), `material` and `group`. Edits by name or group take `delete`, `move` (XYZ delta), `material`. Replay them after every generation. Keep unknown keys when a detail level omits a piece.
- Country table supplies drive side and line colours. Missing in 1020d are pass radii, signed grades, local snow, retaining systems, rail types and renewal dates. The b defaults for these are scenic guesses, never route approval.

## For z

Project way nodes first. Pass map facts and edits above, use b in place of the ordinary ribbon and edge furniture on mountain reaches only.
Clip the ground inside the outer toes of the sections (plan.sides, keyed by −1 right and +1 left), keep plants and unrelated objects clear there, join ends with 1020i, feed water crossings and omit portals supplied by d. Use the same names for selection and the edit layer. Batch faces by material after edits and cull near detail by station. No button or version in b.
