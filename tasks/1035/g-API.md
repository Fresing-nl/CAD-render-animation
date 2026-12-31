# Waterways for Real place (1035g)

From `fresing_render.core.waterway_banks` call

```python
p = build("w42", [(0, 0), (170, 0)], {"waterway":"canal", "CEMT":"I"},
          country="FR", level=3., items=[dict(id="n6", kind="lock", s=70, drop=2)],
          seed=1, detail="normal", edits={"n6":{"slider":50}})
```

* One ordered centre line, local east/north metres, **upstream to downstream**. Give the same starting level to joined canal ways within one pound. Use `p.ends[-1]["level"]` downstream. For a river give `fall` in metres over the unlocked part from h. Map tags as strings, including width (waterline), depth, CEMT or cemt, waterway, usage, bank, start_date. Optional `style` and `year`. See `STYLES` for names. Unknown sizes and looks are guesses.
* `items` are ordered by distance s in metres from the start. Give each a lasting id, kind, optional side (+1 left looking downstream), size for lock (narrow, barge, ship, convoy), drop in metres and slider 0–100 (enter high, lower, leave low). Pass a lock once at the centre, after pairing the two lock_gate nodes. Use one solid length of straight line for a lock. Unsupported, overlapping or out of range works are reported in `p.notes`. Keep quays on 0860g/1015a.
* `edits` is a plain dictionary keyed by lasting id. Keep it across rebuilds. On the way override tags or set style, level, line or deleted. On an item override its fields (including s) or set deleted. On a drawn group use move [dx,dy,dz], look or deleted. Use the parent edits for changes that should move the joints too. Detail near at 3 m, normal for the street, far for the horizon.
* `p.pieces` holds named meshes with vertices in local xyz metres, faces of point indices, looks per face (linear colours, surface scale and roughness in waterway_things.mesh). `p.section` carries sizes and guesses. `p.ends` hands 1020i line, level, width, cross fall, outward direction and surface at both ends. `p.bridge(s, tags)` gives e and 1015a water level, clear width, free height and required underside in metres. Use maxheight:marine when given. Class defaults are for pictures, never navigation or a strength check.

## Options and limits

* Pass the map's tags in the third argument. Styles are `ring`, `polder`, `town`, `ship`, `narrow`, `french`, `venice`, `drain`, `irrigation`, `rice`, `river` and `stream`. Banks are `reed`, `willow`, `stone`, `sheet`, `timber`, `concrete`, `gabion`, `brick` and `crumble`. Positive width up to 2,000 m, depth and clearance up to 100 m. Bare numbers, m, cm and ft work. Use `p.guesses` for the way and lock dimensions filled in. Every unmeasured fitting size is a drawing guess.
* Item kinds are `lock`, `weir`, `sluice`, `pump`, `siphon`, `flood_gate`, `buoy`, `post`, `daymark`, `light`, `sign`, `kilometre` (km), `groyne`, `training_wall`, `dolphin`, `landing`, `berth` and `ramp`. Set colour by local convention. Without a colour, marks assume green to the left looking downstream, red to the right. A lock may carry `tags` from q (lock=yes, length, width, lock:height), explicit dimensions override them. Drop up to 30 m, width 2–50 m, length at least 12 m and twice the width, at most 500 m. Set weir=False if the bypass is absent. Gate position is a fraction in `p.states[id]`. Rebuild with the slider going backwards to go uphill.
* The centre line must have positive length, at most 200 km. Work in short tiles. Omit near vegetation outside camera tiles. Split a closed ring away from its locks. Run the check on neighbouring tiles together. A long chamber and its two flared ends must fit before the next bend. Keep both approaches when cutting a tile.

## For z

1. From q pass local water lines with tags and projected nodes. Join split ways first. Pair gates by lock and reverse uphill lines. Pass a known water level or estimate it once per pound from real_water. Do not cover a replacing surface with the old river ribbon. Cut the bed and match the outer shoulders to terrain with 1020i. Leave an existing quay alone.
2. Keep the edit dictionary with 1021 names. Offer style, bank, width, depth and the single lock slider. Send bridge requests before 1015a/e chooses the deck. Check dry footprints with world_check against other streets and buildings before accepting proposed details. Use i for the final water material.
3. Tile near detail only around the eye. Split hairpins and crossings upstream of this sweep. Enforce the world budget on integrated scenes. 1020d lacks waterway eras, lining, plant spacing and navigation tables. Profile and year select local guesses until those exist.
