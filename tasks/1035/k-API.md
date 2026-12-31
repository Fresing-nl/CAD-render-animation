# 1035k · Buildings made of map parts

For 1035l, 1018 and 1035z. Pure core, no network or new saved fields.

```python
from fresing_render.core import real_parts as rp

# q's Things, including the outline. Project closed rings to local east, north metres first.
outline = dict(id="way/1", rings=[[(0, 0), (12, 0), (12, 8), (0, 8)]],
               tags={"building": "church", "height": "7"})
part = dict(id="way/2", rings=[[(0, 0), (4, 0), (4, 4), (0, 4)]],
            tags={"building:part": "tower", "height": "17", "roof:shape": "spire"})
b = rp.make(outline, [part], country="NL", year=1934, edits={}, neighbours=[])
for p in b.parts:
    info = b.more["real_parts"][p.id]
    solid = rp.solid(b, p, level="normal")  # closed manifold3d.Manifold, including walls and bottom
```

* Use q's [tags](q-API.md) unchanged. Pass closed rings only, odd nesting, first point optional at end.
  Use relation member ids where available, otherwise give nearby candidates. Keep the outline inside
  the area already fitted clear of roads, water and neighbours. One common ground datum for the whole house.
  Positive z upwards in metres. Heights include roofs. Levels count from ground. Angles in degrees,
  roof direction downhill clockwise from north. Bare sizes are metres. Guessed floor height 3 m.
* Output is a [1018 Building](../1018/BUILDING-API.md) with local outlines, yards, bases, walls, rows,
  openings and looks. The first part is main. Use info["source"] (the input id) for lasting changes,
  info["role"], info["confidence"] (0–1), info["guesses"], info["shape"], info["rise"] and
  info["direction"] for dressing. p.roof gives the nearest 1018 style. For exact mapped profiles use
  solid at near, normal or far detail. Use the walls and openings once, without a second 1018 roof.
  b.left_out names discarded pieces and repairs. Missing finishes can take a list of neighbours' tag dictionaries.
* Pass the same edits on each rebuild, keyed by source id, e.g.
  `{"way/2": {"move": [1, 0], "tags": {"height": "21"}}}` or `{"way/2": {"delete": True}}`.
  Movement is in local metres before cutting. An edit does not expand the safe site.
* Limits for drawing are 900 parts, 1,200 m height and 40 rows of windows per part. Bad or unsupported
  pieces can be left out with their name. Keep the old path when there are no parts.

## For z

Resolve outline and part membership from q before calling. Retain the source ids and the edit dictionary
in the place layer. Fit the outline once, supply nearby looks, pass on the notes and draw the result in
place of the block. Reject an empty result. Keep the existing map credit. No UI change here.
For 3DBAG, project footprints into the same local frame and subtract the ground datum from absolute
heights. Keep measured roof planes where supplied, replacing the guessed cap above the eaves.
The tag path alone cannot recover surveyed ridges or dormers. Region tables supply house style by
year. They lack regional pitches, floor heights, tower, church and industrial finishes.

## Calls checked with the finished generator

* `rp.from_map(outline_thing, part_things, geo.Local(lat, lon), relation=thing, **options)`
  also accepts q's original objects. The relation is optional. When supplied, its part ids restrict
  the input and missing members are named. Open fragments stay out. Match the outline first.
* `rp.draw(b, level="near")` returns the app's 1018c Drawn. Use `.whole()` for a joined Pack.
  The levels are near (3 m), normal and far. It fits the current windows to the exposed wall bays
  and replaces the temporary lids with the mapped roof. For 1035l pass `parts=b, solid=rp.solid`
  per [its note](l-API.md). For exact height use `B.eaves(p) + info["rise"]`.
* Clip ground to the fitted site. Allow clearance for dressing such as eaves and doorstep outside it.
  A moved outline moves the whole assembly, so check the site again after such a change.
  Edits use original source ids, including after a cut splits a part. The 1018 ids are local to
  one build. Present all fragments of the same source together to the user.
* Gaps too narrow for a 4 cm inward offset can join a neighbour. Upper parts need a flat
  bearing at their base, and are cut at support boundaries. Unsupported area stays out.
  For a profile that would meet inside a yard, the rise is scaled to the mapped top.
  Shape and style are approximations. The envelope is for the skyline and outside views.
  1018's checks for stairs, daylight and room width can object to a keep, belfry or narrow return.
