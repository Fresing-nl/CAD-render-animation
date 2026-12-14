"""Finding: rebuild in place and the user's own edits on a workshop object.
(a) a material the user puts on a wall's slot  -> lost at the next unrelated change of that wall (a corner move)?
(b) a wall object the user moved by hand       -> 'Rebuild all' (tooltip: 'after you changed ... its objects by
    hand') leaves it where the user moved it?
(c) a user's duplicate (Shift+D) of a workshop part -> a stale copy that never follows a change?
(d) the hide the user set                      -> kept? (expected: yes)"""
from _common import MW, W, bpy, example, say

sc = example()
obs = MW.objects(sc)
wall = obs["wall wAB"]
# (a) the user's own material on the slot the outside faces use
mine = bpy.data.materials.new("Users own paint")
me = wall.data
mi = [0] * len(me.polygons)
me.polygons.foreach_get("material_index", mi)
used = sorted(set(mi))
for i in used:
    me.materials[i] = mine
# (d) hide
wall.hide_viewport = True
wall.hide_render = True
# (b) moved by hand: another wall
other = obs["wall wBC"]
other.location.x += 3.0
# (c) a duplicate of the wall wCD (what Shift+D makes: the same tag)
dup_src = obs["wall wCD"]
dup = dup_src.copy()
dup.data = dup_src.data.copy()
dup_src.users_collection[0].objects.link(dup)

# an unrelated change of wall wAB: move corner A by 0.5 m
x, y = MW.get(sc).nodes["A"]
MW.move_corner(sc, "A", x - 0.5, y)
wall = MW.objects(sc)["wall wAB"]
mi2 = [0] * len(wall.data.polygons)
wall.data.polygons.foreach_get("material_index", mi2)
on_faces = sum(1 for i in mi2 if wall.data.materials[i] == mine)
in_slots = sum(1 for m in wall.data.materials if m == mine)
say("FOUND" if on_faces == 0 else "fine",
    f"(a) before: the user's material on {sum(1 for i in mi if i in used)} of {len(mi)} faces; after a corner move: "
    f"on {on_faces} faces (still in {in_slots} slot(s), {len(wall.data.materials)} slots)")
say("fine" if wall.hide_viewport and wall.hide_render else "FOUND",
    f"(d) hide kept: viewport={wall.hide_viewport} render={wall.hide_render}")

bpy.ops.fresing.ws_rebuild()
other = MW.objects(sc)["wall wBC"]
say("FOUND" if abs(other.location.x - 3.0) < 1e-6 else "fine",
    f"(b) after Rebuild all the wall moved by hand stands at x offset {other.location.x:.3f} m (0 = put back)")

# (c) move corner C: the wall wCD changes; which of the two objects follows?
x, y = MW.get(sc).nodes["C"]
MW.move_corner(sc, "C", x + 1.0, y)
both = [o for o in MW.collection(sc).objects if o.get(MW.TAG) == "wall wCD"]
xs = []
for o in both:
    v = [0.0] * (len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    xs.append(round(max(v[0::3]), 3))
say("FOUND" if len(set(xs)) > 1 else "fine",
    f"(c) {len(both)} objects carry the tag 'wall wCD' after Shift+D; their largest x after corner C moved 1 m: {xs} "
    f"(one is left behind)")
bpy.ops.fresing.ws_rebuild()
both = [o for o in MW.collection(sc).objects if o.get(MW.TAG) == "wall wCD"]
xs = []
for o in both:
    v = [0.0] * (len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", v)
    xs.append(round(max(v[0::3]), 3))
say("FOUND" if len(set(xs)) > 1 else "fine", f"(c) after Rebuild all: {xs}")
