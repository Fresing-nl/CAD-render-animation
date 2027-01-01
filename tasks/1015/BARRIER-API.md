# Fences, walls and hedges: how to use them (task 1015f)

For 1015e (what a place gets), 1020d (countries), 0918 (Close-up). Everything is in `fresing_render/core/barrier_kinds` (`BK`), no Blender.

## A barrier in a place

```python
X.Barrier(points=((0, 0), (12, 0)), style="beech", height=1.6, width=0.0, closed=False,
          gates=((6.0, 1.1, "swing", 0.0),), age=0.4, season="summer", number=7, id="hedge 7")
X.Garden(..., style="picket", height=0.9, age=0.3, season="summer")       # its edges, one kind
```

- `style` = a kind's id (`BK.kinds()`), `width` 0 = usual. `age` 0 new … 1 neglected. `season` "summer" / "winter". `number`: another
  one of the same kind (which board is off).
- `gates` as `area_pieces.Fence` has them: (middle in m along the line, width, "swing" or "slide", 0 shut … 1 open). A leaf that would
  swing over a street turns the other way. Through a thick wall or a way under 1.8 m a "slide" gate has posts only.
- "retaining" raises the ground on the **left** of its line. As a garden's edge it is a plain low wall.
- The old five ids stay: hedge (privet), brick, stone, concrete, wood.

## Which kind where

```python
BK.mix("GB", "field")            # {"hawthorn": 0.42, "post_wire": 0.25, ...}, adds up to 1
BK.pick("GB", "field", 0.3)      # one of them by a number 0 ... 1 (use one steady number a plot)
BK.of_word("low wall", 0.3)      # 1020d's words: timber, iron, mesh, wall, low wall, hedge, beech, privet ...; "none" = ""
BK.of_map(tags, "fence")         # what a map says: fence_type, wall, material, genus, species; "" = nothing
```

Places: front, side, back, field, farm, works, public, road, site. 16 countries and the plain one; `like` in `where.json` gives others a
neighbour's row. The shares are **estimates from general knowledge**, not counted anywhere: change them in `where.json`.
1015g accepts kind IDs directly. “garden wall” means English brick and “kerb” means a low concrete edge.
Unknown words raise ValueError. Use [the garden planner](LIFE-API.md) to share a line and keep its thickness free.

## How fine

`X.shape(t, st, level)`: `BK.CLOSE`, `BK.NORMAL`, `BK.FAR`. The app draws Normal and Far by itself (`X.levels(t)`). **Close is drawn and
tested, but nothing in the app asks for it yet**: that is Close-up's part (0918). It is 1,000 to 100,000 triangles a metre: only a stretch
near the camera.

## A new kind

One new file with `KIND = Kind(id, name, about, family, draw, high=, wide=, post=, leaf=, map=, order=)`; `draw(run)` gets the unbroken
stretch between two gates. Then its id into `where.json`. The tests take it by themselves.
