"""One part again: what the window says is lost, and what is lost. (a) a body's own material group (b) faces painted
'only this copy' (c) a sticker on one copy (d) a body left out for good."""
from common import *
sys.path.insert(0, os.path.join(REPO, "tests"))
import test_split_bodies as T
from fresing_render.blender import bodies, faces, ops_bodies, decals, handlers
from fresing_render.demo_model import geom as G
def plain():
    """A supplier's unit of three bodies, no colours of its own (the usual grey file)."""
    from OCP.BRep import BRep_Builder
    from OCP.TopoDS import TopoDS_Compound
    c = TopoDS_Compound(); b = BRep_Builder(); b.MakeCompound(c)
    for sh in (G.box(0,0,0,300,160,20), G.box(100,60,20,40,40,200), G.box(200,60,20,16,24,16)): b.Add(c, sh)
    r = G.Asm("PLAIN TEST"); G.solids_was = G.solids; G.solids = lambda s: 1
    r.add(G.Part(T.UNIT, c, None)); r.add(G.Part("FRAME", G.box(0,0,-50,600,200,30), None))
    p = os.path.join(TMP, "plain.step"); G.write_step(r, p); G.solids = G.solids_was
    return p
PLAIN = plain()
def go(path=T.A, **kw):
    fresh(path); sc = T.imported(path, **kw); return sc
# (a) one body put in a group by hand (3 Looks > Assign selected)
def shown(ob):
    """{material: share of the surface} as drawn."""
    import numpy as np
    me = ob.data; n = len(me.polygons); mi = np.empty(n, int); ar = np.empty(n)
    me.polygons.foreach_get("material_index", mi); me.polygons.foreach_get("area", ar)
    out = {}
    for k in set(mi.tolist()):
        m = ob.material_slots[k].material; out[m.name if m else None] = round(float(ar[mi == k].sum() / ar.sum()), 3)
    return dict(sorted(out.items(), key=lambda t: -t[1]))
sc = go(path=PLAIN)
u = T.named(sc, T.UNIT); print("before the split:", shown(u))
bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=u.name)
kid = T.named(sc, "SENSOR") if any(o.get(build.PROP_NAME) == "SENSOR" for o in sc.objects) else T.bodies.body_parts(T.splits(sc)[0])[-1]
from fresing_render.blender import logic as L
L.ensure_group(sc.fresing, "My red").color = "#FF0000"
sc.fresing.groups_index = next(i for i, x in enumerate(sc.fresing.groups) if x.name == "My red")
for o in list(bpy.context.selected_objects): o.select_set(False)
kid.select_set(True); bpy.context.view_layer.objects.active = kid
print("assign one body", kid.get(build.PROP_NAME), bpy.ops.fresing.group_assign())
a = T.splits(sc)[0]
print("window:", ops_bodies._join_lines(bpy.context, a)[-1])
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=a.name)
u = T.named(sc, T.UNIT); print("one part again:", shown(u), "by hand:", u.get("fr_group_manual"))
# (b) only this copy
print("--- painted on one copy only")
sc = go()
u0, u1 = T.named(sc, T.UNIT, 0), T.named(sc, T.UNIT, 1)
f = T.cad_face_at(u1, T.COLUMN_SIDE, (1, 0, 0))
faces.paint(u1, [f], "Painted by hand", only_this_copy=True)
print("sets", [(x["key"], x["kind"], x["group"]) for x in faces.get_sets(u1.data) if x["kind"] == "hand"], "per copy", dict(faces.get_copy(u1)))
print("before: copy 1", faces.groups_on(u0), "copy 2", faces.groups_on(u1))
bpy.ops.fresing.split_bodies("EXEC_DEFAULT", part=u0.name)
print("split: columns", [faces.groups_on(T.named(sc, "COLUMN", k)) for k in (0, 1)])
print("window:", ops_bodies._join_lines(bpy.context, T.splits(sc)[0])[-1])
bpy.ops.fresing.one_part_again("EXEC_DEFAULT", part=T.splits(sc)[0].name)
print("sets", [(x["key"], x["kind"], x["group"]) for x in faces.get_sets(T.named(sc, T.UNIT, 1).data) if x["kind"] == "hand"], "per copy", dict(faces.get_copy(T.named(sc, T.UNIT, 1))))
print("one part: copy 1", faces.groups_on(T.named(sc, T.UNIT, 0)), "copy 2", faces.groups_on(T.named(sc, T.UNIT, 1)))
