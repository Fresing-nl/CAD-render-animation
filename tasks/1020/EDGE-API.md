# 1020h and 1020i – what crosses the square

Use `fresing_render.core.place_far.crossings(source, border)` before building the joint.
It returns a tuple of `place_far.Crossing` records in scene metres. The same tuple is
available on `Land.crossings`. No Blender or network. A Source has the kept map and
square. An invented place may supply the records directly.

* `id` is a lasting string per exit (map kind, thing ID, part and direction).
  `kind` is road, rail, water, trees or field. A line that leaves twice gets two records.
* `line` is a tuple of (x, y) pairs, **from the edge out**, following the known bends.
  Its first segment gives the outward tangent. `end` is the known last point or None
  for a cut or inferred line. Never turn a display limit into a known destination.
* `width` is the full width in metres. `z` is the centre level at the edge,
  `crossfall` the rise per metre to the left looking out. `wet` gives the wet
  limits relative to the centre, or None. `surface` is the surface key.
* `spacing` and `phase` are metres between marks (or trees) and to the first
  one outside. Zero spacing means no repeats. `source` says where the line comes
  from. `confidence` is map or guess. Use the finished square's values first.
* i owns the physical joint and its grade. To hand h the finished values set
  `border.crossings` to the complete tuple (use dataclasses.replace on a record)
  before `work_out`. None requests automatic extraction. An empty tuple means none.
  h owns the continuation and reserves its space before placing other things.
  Fields follow actual parcel boundaries. Only incidental detail thins over 340 m.

A road which ends inside the square gives no record. Keep a hand edit under its
existing ID when replacing the tuple. The edited square and its selection stay put.
