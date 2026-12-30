# 1018i · What houses grow

## Design and hand-over to 1018c

The builder owns `core/building_grow.py`, the automatically found families in
`core/building_grow_rules/`, the line sheet, the examples and this note.
The independent tester owns `tests/test_building_grow_break.py` in a separate worktree.
Use the public interface below and check the geometry independently on 20,000
random cases across all kinds in both Dutch thirties and Italian old town.

```python
from fresing_render.core import building_gen as G, building_grow as H
b = G.make("row", 217, "nl_thirties")
house = H.grow(b, country="NL", until=2026, neighbours=[], streets=[])
for item in H.items(house):
    print(item["id"], item["year"], item["outline"])
assert not H.check(house)
house = H.change(house, "rear_extension", {"year": 1985, "storeys": 1})
house = H.change(house, "aerial", None)
house = H.again(house)
```

- A new 1018a Building each time. Use `B.to_data` and `B.from_data` as usual.
  Use `H.again` for another number. Pass local XY polygons for roads and neighbours
  (the latter can also have heights as in 1018a). Give the actual footprints wherever known.
- Draw the resulting parts, rows, roof dormers and chimneys as usual. Items in
  `H.items(house)` are in year order. Each has a stable `id` (the rule name),
  `year`, `family`, local `outline` in metres, `z0` and `z1` above building zero,
  `wall` (main edge, −1 for free roof positions) and `detail` for the drawing.
  `part` names an added 1018a volume if present. Draw its fabric just once.
  A `slot` identifies an opening the piece belongs to. Detail pieces use real
  footprints, including those too shallow to be habitable 1018a parts.
- Pass `fixed={id: options}` to grow, or use change. None removes, an empty
  dictionary requests a piece. Keep the house returned even when a wish does
  not fit. Its `left_out` says why, and the wish survives Again.
