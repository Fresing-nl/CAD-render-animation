# 1035c · Foot and bicycle geometry for 1035z

Pure Python in `fresing_render.core.ways_small`. Local east, north, up in metres. No edits to the place.

```python
rows = [{"id": "way 41", "line": [(0, 0, 1), (12, 0, 1.3)],
         "tags": {"highway": "cycleway", "oneway": "no"},
         "events": [{"at": 5, "kind": "crossing", "width": 3, "z": 1.1}]}]
out = ways_small.build(rows, country="NL", seed=4, detail="normal", edits={})
```

- Each unique id names a fitted way or clipped part. Use the same id again on a remake. Line is the centre of the finished top, or of the carriageway for a street. Give street `width` including painted lanes. Left is left looking along the line. Supply road tags including sidewalk and cycleway sides, widths and surface or a separate footway, path, cycleway or steps. No extra walk for separate or absent provision unless the street explicitly supplies `urban=True` and the local default allows it. Country defaults are guesses. 1020d supplies paving, kerb, driving side and centre colour. Its tables lack bike dimensions, track colours, sidewalk presence and street periods. Age there applies to houses only.
- Events use distance along the plan in metres. Give crossing, stop, drive, door or square the full length occupied along the way and the mating top z. Also tree, puddle, root, wet, stones, plank, ford, waymark, gate and stile. Split ways at changes of type such as bridge ends. Supply bridge=yes with bridge:structure or material. Over 60 m goes to 1035e. Tunnels go to 1035d. Supply step_count or heights for steps.
- `detail` is near (3 m), normal or far. Use near on short pieces close to the camera. `edits` maps output id to a dict with optional tags, width, move (xyz delta), delete (true). Keep these rows on remake. Map beats defaults, edits beat map.
- Result has `pieces`, `ends` and `left_out`. Each piece has id, kind, line, width, surface, guesses and mesh (verts, faces, materials, one material name per face). `ways_small.FINISH` gives sRGB hex, roughness and texture scale in metres. Ends give id, line ordered outwards, level, width, cross_fall, direction outwards and surface. Left out rows say which id and why.

## For z

1. Pass clipped map lines and tags before strip painting, after road and ground fitting. Pass shared nodes with the same level. Supply split points on both ways at junctions. Keep layer crossings separate. Give 1020i the ends and the surface footprints for earthwork, clearing plant growth, trimming the road at inset lanes and cutting back overlapping junction arms. Keep road_look roundabouts.
2. Feed door, square, drive, crossing and stop contacts from fitted geometry. Carry stream extents and bank levels from water. Exclude duplicate walk and track paint, duplicate bridge decks and roadside furniture. Replace the simple gate, stile and sign with the 1028b assets at their placements when available.
3. Reapply the user layer by id, pass the camera detail and seed, make the meshes and finishes and show guesses and omissions. No project fields, registration or UI here.
