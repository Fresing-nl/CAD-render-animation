# The kit for lifting gear (task 0825a, for 0825b and 0825c)

`fresing_render/core/gear_hardware.py` – plain Python, metres, no Blender. Every piece is a closed `lifting_shapes.Mesh`
with normals per corner and a **look** per triangle. `lv`: `NEAR` (1) or `FAR` (2).

![The kit](a/kit.jpg)

| Piece | Call | Where it lies |
| --- | --- | --- |
| Weld bead | `bead(path, leg, closed=False, lv, out=None, most=60)` | along `path` (m, 3), the corner between two plates; `leg` = its height on both; `out` = from the corner into the room, halfway between the plates |
| Bolt, nut, washers | `bolt(d, grip, lv, nut=True)` | along z, the head's underside at 0, the nut at `-grip` |
| Hexagon, washer, thread | `hexagon(across, height)`, `washer(d)`, `thread(d, length)` | on z 0; the thread goes down |
| Rated-load plate | `load_plate(["WLL 10 t", "SB-10"], width, lv)` | x-z plane, back at y 0, looks to -y; `points["size"]` |
| Sling tag | `tag("4.75 t", size, lv)` | hangs down -z from its ring's top at 0 |
| Warning stripes | `stripes(length, height, pitch=0)` | x-z plane, on the paint, looks to -y |
| Letters | `letters(text, height, proud)` | A–Z (small letters are drawn as capitals but `t k g m`), digits, `. , : / - + % ( ) °`; an unknown sign leaves a gap |

**To make your own piece**
- `bar(path, deep, wide, e, n, closed, ends, wide_out, look)` – a forged bar along a way in the x-z plane; `e` 2 = round, 4 = a box.
- `turned(profile, n, look, phase, M)` – a turned part from (radius, z) points; `M=along(axis, at)` puts it down.
- `plate(outline, thick, hole, edge, look)` – a plate in the x-z plane, an outline seen whole from its hole at 0.
- `loft(rings, closed, ends, look)` – anything else. Then `_whole([...])` joins and gives the normals.

**Rules**
- A shell is closed and looks outwards. Pieces may stand in each other; two faces never lie on the same place (black spots).
- Looks: `BODY`, `FITTING` (bright bolts and pins), `WELD`, `PLATE`, `INK`. In Blender `gear_looks.mesh(name, m, M, kind)`
  makes the mesh with its five materials for a gear kind ("spreader", "chain" …); `gear_looks.by_slot` for pieces with own slots.
- `@_made_once` keeps a piece per size (its arguments must be numbers or texts).
- The weld's ripples are no geometry: `attrs["weld"]` says where on the weld a corner lies, and `gear_looks` gives a weld the
  body's paint with the ripples of the app's own welds (`weld_looks.painted`). Never cut scales into the shape: the first
  version did, and it looked like a dashed strip.
- A padeye costs 2,280 triangles near, 288 far; a bead `most` x 10. The gear pictures allow 20,000 a piece.
- `hook_for(chain)` = the hook's size for a chain; `padeye(wll, base=False)` = a padeye without its base plate, for a beam.
- Changed a shape? Raise `SHAPES_VERSION` in `core/lifting_pictures.py`.

## The legs of a sling (task 0825b)

`fresing_render/core/gear_slings.py` – from the same kit, `d` = the rope's or chain's diameter (m).

| Piece | Call | Where it lies |
| --- | --- | --- |
| Wire rope | `rope(points, d, lv)` | along the points; carries `fr_cable` – its object needs `gear_looks.rope(ob, parts)` for the strands |
| A leg of it | `wire(ends, d, lv)`, `wire_leg(d, length)` | between two eyes; alone: down -z from the eye's inside top at 0 |
| Thimble, ferrule | `thimble(d, Ri, lv)`, `ferrule(d, length, lv)` | x-z plane, z 0 = its inside top; from z 0 down |
| Coupling link | `coupling(length, width, bar, over, under, longer=0, hub=HUB)` | two halves, fork and tongue, on a pin; x-z plane, its middle at 0; None = no room for its pin; `hub=SLIM`: legs close side by side |
| Shortening claw | `claw(d, lv)` | z 0 = its eye's inside top, the chain hangs at -9 d, the prongs to +x |
| Set tag | `tag(text, bar, lv)` | round a standing bar at 0, +x away from the link |

**A leg between two pieces of steel:** `lifting_hook.leg(material, bar, bar, size, lv)`; in Blender `lifting_inhook.free_leg` when nothing
says what it hangs on. A loop lies where it is pulled: `Bar.facing(pull)`, never over the bar's top.

**Hand-over to 0825c** (lands after 0825b; the lead's line in `tasks/answers/2026-12-29.md`, `tasks/0976/i/REVIEW-2nd.md`):
- **`blender/lifting_wrap.py`, `in_hook`** (and `lifting_inhook.draw`): the links in the hook take **both**: the materials
  `[RG._mat("chain"), *(HK.shackle_mats() if held.plan.how == "hole" else HK.link_mats())[1:]]` (the tag and its ink have slots
  of their own) **and** the frame `held.G`. `held.F` is the hook's own frame: under a heave unit the links would hang the unit's length too high.
- **`core/lifting_hook.py`:** a straight rope has rings all along (`GS.BENDS`, `_bendy`): a slack leg is bent by shape keys (0852m).
  A new leg shape needs them too, near and far. A plate's edge is `Bar.thin` (0926): a link's width goes by it, its length by `r`.
- **An object that holds a rope** gets `gear_looks.rope(ob, parts)`, or `rope_look(ob, d)` where the pieces are no longer at hand.
- **A leg drawn as one mesh** is joined with `GS.whole(parts)`, not `SH.join`: that one loses which triangles are rope, thimble, ferrule.

## Beams, hoists, clamps (task 0825c, `core/gear_beams.py`)

| Piece | Call | Where it lies |
| --- | --- | --- |
| Spreader beam or frame | `lifting_shapes.spreader(bottom, wll_t, top, padeye_t, lv, rated)` | every hole at the x, y, z it is given; without z the beam's middle at 0. `rated=False` when nobody gave a WLL: no letters, no plate. `.far` = the light form |
| How a spreader is made up | `gear_beams.layout(bottom, wll_t, top)` | its beams (`section`, `length`, `stops`) and padeyes |
| H section | `gear_beams.section_for(moment, push, length, most, wide)`, `h_beam(section, length, lv)` | along x, middle at 0; the smallest rolled HE-B that carries it, else three plates |
| Hoist | `lifting_shapes.hoist(headroom, wll_t, kind, lv)` | the top hook's bowl on a bar whose top is 0; `points` "out", "hand" + "grip" or "lever" |
| Beam clamp | `lifting_shapes.beam_clamp(b, t, wll_t, lv)` | the flange's underside at 0, the beam along x; `points["eye"]` = its bar's top: a hoist goes there, turned 90° |
| Hook block | `lifting_shapes.crane_hook_block(wll_t, sheaves, lv)` | the hook's 0 as `hook`; `points` "seat", "top" |

**Two forms in one object:** a shape with `.far` goes through `gear_looks.mesh` as both levels; then call
`gear_looks.two_levels(ob, scene, m)` on its object.

**Rules a change of `layout` must keep** (an independent tester broke the first version on them; `tests/test_gear_beams.py` has them all):
a cross beam is never higher than the side beams it is bolted between; every padeye's foot (`eyes[…][5]` = half its length) lies whole on
its flange, also when the holes are not quite in a line; cross beams that would touch are one; the stripes stay short and the letters
clear of them; the beam carries its load where the holes leave room for it. More than about eight padeyes get a simpler form (`plain`).
