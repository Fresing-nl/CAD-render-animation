"""0666 W: where the time of a workshop change goes with N other objects – Blender's floor (an update after a mesh
edit, after a relations change) against the app's own work (cProfile of move_corner / add / remove a door).

    ~/venv/bin/python tasks/0666/proofs/W/big_scene_profile.py 100000
"""
import cProfile, io, os, pstats, sys, time
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "..")))
import bpy
import fresing_render
from fresing_render.core import workshop as W
N = int(sys.argv[1]) if len(sys.argv) > 1 else 100000
fresing_render.register()
from fresing_render.blender import maker_workshop as MW, workspaces
bpy.ops.wm.read_homefile(use_empty=True)
sc = bpy.context.scene; workspaces.use_all(sc); MW.forget()
me = bpy.data.meshes.new("tri"); me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
coll = bpy.data.collections.new("ship"); root = bpy.data.objects.new("SHIP", None); coll.objects.link(root)
for i in range(N):
    ob = bpy.data.objects.new(f"p{i}", me); ob.parent = root; coll.objects.link(ob)
sc.collection.children.link(coll); bpy.context.view_layer.update()
MW.new_from(sc, W.example()); bpy.context.view_layer.update()
upd = bpy.context.view_layer.update

def t(label, fn):
    t0 = time.perf_counter(); fn(); t1 = time.perf_counter(); upd(); t2 = time.perf_counter()
    print(f"{label:44s} work {t1 - t0:6.3f} s  + update {t2 - t1:6.3f} s")

wall = next(ob for ob in MW.objects(sc).values() if ob.type == "MESH")
def mesh_edit():
    v = wall.data.vertices[0]; v.co.x += 0.001; wall.data.update()
t("floor: one mesh's vertex moved", mesh_edit)
e = bpy.data.objects.new("lone", None)
t("floor: one empty linked (relations change)", lambda: sc.collection.objects.link(e))
t("floor: that empty removed", lambda: bpy.data.objects.remove(e))
t("floor: a scene custom prop set", lambda: sc.__setitem__("x", 1))

def prof(label, fn):
    pr = cProfile.Profile(); t0 = time.perf_counter(); pr.enable(); fn(); upd(); pr.disable()
    print(f"\n== {label}: {time.perf_counter() - t0:.2f} s (work + one update)")
    s = io.StringIO(); pstats.Stats(pr, stream=s).sort_stats("cumulative").print_stats(18)
    print("\n".join(l for l in s.getvalue().splitlines() if "fresing_render" in l or "{" in l)[:3000])
prof("move_corner B", lambda: MW.move_corner(sc, "B", 26.5, 0.0))
ops = []
prof("add_opening door", lambda: ops.append(MW.add_opening(sc, "wCD", 3.0, kind="door")))
prof("remove_opening door", lambda: MW.remove_opening(sc, ops[0]))
