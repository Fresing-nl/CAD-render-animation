# The beach (0873a) – for 0874, 0879, 0868a, 0861b, 0862b

**Ask heights from the terrain, never from the beach's own sums:** `t = maker_terrain.current(scene)`, `t.height(x, y)` (arrays too),
in the scene's metres. It is the same call above and below the water, with brush strokes, tracks and pads in it. `core/coast.py`'s
`Coast.height` is the ground as first made, without changes by hand.

- `c = maker_coast.current(scene)` → the choices (`core.coast.Coast`) or None. `maker_coast.make(scene, c)` → notes in words.
- **Frame:** x along the coast, the sea towards **+y**; z = 0 is the dry beach at the machine (`c.at`); mean sea level lies at
  `c.world(0.0)` (−2.1 m), the sea now at `c.world()` – the drawn sea: `surroundings.waterline(scene)`.
- **One straight line:** `c.line(depth)` → (x, y) on the field, at the machine's place, where the water is `depth` m deep. With the gap
  on it is free for 20 m of machine: at most 1 in 10 along it, level across to 0.25 m between the dunes.
- `c.farm()`, `c.track()` = the tracks' points; as made they are the roads `maker_coast.FARM_ID`, `WAY_ID`.
- `maker_coast.put_machine(scene, "INLAND" | "DRY" | "WATER_LINE" | "IN_WATER")`; `set_water(scene, "LOW" | "MIDDLE" | "HIGH" |
  "TYPED", level)`. **Change the sea on a beach only through `set_water`:** the sea's own Water level counts from the machine's lowest
  point, so a machine that went into the sea takes it along at the next change.
- **Edge:** the bed runs out to one depth at the outer edge; there the sea's plain bed goes on. "FR coast beyond" (left, right, inland)
  is only to look at: no heights, no digging. Keep a drive or a trench inside `t.rect`.
- The sand slot is 2, shells 1, grass 0. Wet sand is the attribute `maker_water.WET` (hook `maker_water.WET_ALSO`).
- For tests: `maker_coast.set_up_test(scene)`, `check_test(scene)`.
