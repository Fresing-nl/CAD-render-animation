# 1035e – Great bridges: what goes in, what comes out

Files: `core/bridge_plan.py` (which bridge, how big, why) · `core/bridge_kinds/<kind>.py` (12 kinds, found by themselves) · `core/bridge_build.py` (the shapes) · `core/bridge_deck.py` (road,
rails, lamps, piers) · `core/bridge_members.py` (cables, ribs, lattices, fenders – **for landmarks (n) too**) · `blender/bridge_pieces.py` (objects, looks, joints). Metres, radians, z up.

## 1. In

```python
from fresing_render.core import bridge_plan as BP, bridge_build as BB
p = BP.plan("w123", line, tags, over=[BP.Over("water", 60, 380, level=0.0, cls="Va")], ground=ground, country="NL", year=1996, seed=7, edits={})
```

| What | Form |
| --- | --- |
| `key` | the way's lasting name; the bridge is `bridge/<key>` |
| `line` | [(x, y, z), …] the road's middle; the ends' heights are the finished road's |
| `tags` | the map's: `highway lanes width sidewalk cycleway bridge bridge:structure bridge:movable waterway start_date …` |
| `over` | what it crosses, m along the line: `Over(kind, a, b, level, cls="", at=None, high=0, wide=0)`; kind `water road rail path`; `cls` = waterway class `I … VII`, `RA … RD`, `sea`, `ocean`; `at` = middle of the ships' way |
| `ground` | `f(x, y) -> z` on arrays (a river's bed included), or None |
| `country`, `year` | ISO code, year built (None = about 2000, marked as a guess) |
| `edits` | the user's: `kind span at grade road foot hump lamps marks delete` and every number of the kind (`Number.key`). **They always win**. Looks and parts: `paint age rust lit stone lattice cantilever over pylon shape concrete white pivot repeat legs closed house fenders shields` |

## 2. The plan

`p.reason` = "" or one sentence why it cannot be built · `p.kind`, `p.why` · `p.span`, `p.a`, `p.b` (the opening, m along) · `p.v` = every number, `p.says` = where each comes from · `p.guesses` ·
`p.offers` = {kind: "" or why not} · `p.supports`, `p.piers` (m along) · `p.road(x)`, `p.at(x)`, `p.world(V)` · `p.ends()` for 1020i: `line level width crossfall direction surface footway` ·
`BP.plain(p)` = all as plain data. `BP.NO_PROOF` = the sentence that belongs beside it.
Kinds: `box steel_arch concrete_arch viaduct truss stayed suspension bascule lift swing draw causeway`. Numbers of a kind: `bridge_kinds.module(kind).NUMBERS`.

## 3. The shapes

`b = BB.build(p, "near" | "normal" | "far")` → `b.parts` {name: `co loops counts mat smooth at low on`} (world metres; `fixed` + one per moving piece), `b.materials`, `b.motions`
(`part kind at axis steps on by per value(percent)`), `b.lamps`, `b.stands` (`at turn half thick top foot`: what touches the ground – for the world check), `b.triangles`. `BB.posed(b, percent)` = every part's
points when open. `BB.free_way(b, percent)` = (free height, free width) **measured on the shapes**.

## 4. In Blender

`bridge_pieces.make(scene, plan, detail="near", collection=None, name="")` → the bridge's root object. Movable ones get ordinary joints of the app under one lead joint "<name> open".
`bridge_pieces.set_open(scene, root, percent)` 0 … 100 – the one slider for z's window. `get_open(scene, root)`. `refresh(root, plan, detail)` = the same bridge at another
level or changed, its joints kept. `remove(scene, root)` takes the joints along.

## 5. Members without a road (n: landmarks)

Plain numbers, no plan: `m = bridge_members.Mesh(seed, fine)` then `cable, rib, lattice, web, crosses, hangers, clamps, saddle, anchor_block, pier, bearings, fender, dolphin, ladder, wheel, house, block,
loft, ring, nosed`; `hanging(xa, za, xb, zb, load, own, pull)` and `pull_for(span, sag, load, own)` = a cable's true curve. `m.data()` = mesh arrays; materials `bridge_looks.materials(wall)`.

## 6. Limits

12 to 6,000 m long. A great opening is straight, except box, viaduct and causeway (radius 60 m and more). One deck; two decks side by side = two bridges. No tram or railway on it (0904i has those).
Usual proportions, **no proof of strength**. A bridge under 90 m that is no movable one, arch or lattice is 1015a's.

## 7. For z

- `core/bridge_place.py`: `of_place(pl, edits={key: {…}}, country, seed, least=90)` gives a plan for every long bridge of a Real place, with the waters, roads, railways and lower bridges it
  crosses (`least` = m from where they are great bridges; shorter ones stay 1015a's). Cut the road between the ends and join at `p.ends()`; leave out today's own bridge there.
- `bridge_place.pieces(built)` = its feet for the world check. One bridge adds 1 to 1.5 s to a square kilometre that takes 15 s (4 cores, no graphics card).
- Window: the kind (with `p.offers` as the reason under a kind that cannot be had), its numbers, the slider "Open" (`set_open`), `NO_PROOF`, `p.why`, `p.guesses`.
- Stands go into the world check as pieces; the water's surface must not be cut.
